import itertools
import logging
import os
import signal
import subprocess
import sys
import threading
import time
import traceback
import weakref
from collections import defaultdict
from functools import lru_cache, wraps
from pathlib import Path
from types import ModuleType
from zipimport import zipimporter

import django
from django.apps import apps
from django.core.signals import request_finished
from django.dispatch import Signal
from django.utils.functional import cached_property
from django.utils.version import get_version_tuple

autoreload_started = Signal()
file_changed = Signal()

DJANGO_AUTORELOAD_ENV = "RUN_MAIN"

logger = logging.getLogger("django.utils.autoreload")

# If an error is raised while importing a file, it's not placed in sys.modules.
# This means that any future modifications aren't caught. Keep a list of these
# file paths to allow watching them in the future.
_error_files = []
_exception = None
# Exception raised while loading the URLConf.
_url_module_exception = None

try:
    import termios
except ImportError:
    termios = None


try:
    import pywatchman
except ImportError:
    pywatchman = None


def is_django_module(module):
    """Return True if the given module is nested under Django."""
    logger.debug(">>> Entering is_django_module(module=%s)", module)
    logger.debug("<<< Exiting is_django_module(module=%s)", module)
    return module.__name__.startswith("django.")


def is_django_path(path):
    """Return True if the given file path is nested under Django."""
    logger.debug(">>> Entering is_django_path(path=%s)", path)
    logger.debug("<<< Exiting is_django_path(path=%s)", path)
    return Path(django.__file__).parent in Path(path).parents


def check_errors(fn):
    logger.debug(">>> Entering check_errors(fn=%s)", fn)
    @wraps(fn)
    def wrapper(*args, **kwargs):
        logger.debug(">>> Entering wrapper()")
        global _exception
        try:
            fn(*args, **kwargs)
        except Exception as e:
            logger.error("Exception in wrapper(): %s", str(e), exc_info=True)
            _exception = sys.exc_info()
            logger.debug("wrapper(): _exception → %s", _exception)

            et, ev, tb = _exception

            if getattr(ev, "filename", None) is None:
                # get the filename from the last item in the stack
                filename = traceback.extract_tb(tb)[-1][0]
                logger.debug("wrapper(): filename → %s", filename)
            else:
                filename = ev.filename

            if filename not in _error_files:
                _error_files.append(filename)
            if _url_module_exception is not None:
                raise e from _url_module_exception

            logger.debug("<<< Exiting wrapper()")
            raise e

    return wrapper


def raise_last_exception():
    logger.debug(">>> Entering raise_last_exception()")
    if _exception is not None:
        raise _exception[1]
        logger.debug("<<< Exiting raise_last_exception()")


def ensure_echo_on():
    """
    Ensure that echo mode is enabled. Some tools such as PDB disable
    it which causes usability issues after reload.
    """
    logger.debug(">>> Entering ensure_echo_on()")
    if not termios or not sys.stdin.isatty():
        logger.debug("<<< Exiting ensure_echo_on()")
        logger.debug("ensure_echo_on(): attr_list → %s", attr_list)
        return
    attr_list = termios.tcgetattr(sys.stdin)
    if not attr_list[3] & termios.ECHO:
        attr_list[3] |= termios.ECHO
        if hasattr(signal, "SIGTTOU"):
            old_handler = signal.signal(signal.SIGTTOU, signal.SIG_IGN)
            logger.debug("ensure_echo_on(): old_handler → %s", old_handler)
        else:
            old_handler = None
        termios.tcsetattr(sys.stdin, termios.TCSANOW, attr_list)
        if old_handler is not None:
            signal.signal(signal.SIGTTOU, old_handler)


def iter_all_python_module_files():
    logger.debug(">>> Entering iter_all_python_module_files()")
    # This is a hot path during reloading. Create a stable sorted list of
    # modules based on the module name and pass it to iter_modules_and_files().
    # This ensures cached results are returned in the usual case that modules
    logger.debug("iter_all_python_module_files(): modules → %s", modules)
    # aren't loaded on the fly.
    keys = sorted(sys.modules)
    logger.debug("iter_all_python_module_files(): keys → %s", keys)
    modules = tuple(
        m
        for m in map(sys.modules.__getitem__, keys)
        if not isinstance(m, weakref.ProxyTypes)
    )
    logger.debug("<<< Exiting iter_all_python_module_files()")
    return iter_modules_and_files(modules, frozenset(_error_files))


@lru_cache(maxsize=1)
def iter_modules_and_files(modules, extra_files):
    """Iterate through all modules needed to be watched."""
    logger.debug(">>> Entering iter_modules_and_files(modules=%s,extra_files=%s)", modules, extra_files)
    sys_file_paths = []
    logger.debug("iter_modules_and_files(modules=%s,extra_files=%s): sys_file_paths → %s", modules, extra_files, sys_file_paths)
    for module in modules:
        # During debugging (with PyDev) the 'typing.io' and 'typing.re' objects
        # are added to sys.modules, however they are types not modules and so
        # cause issues here.
        if not isinstance(module, ModuleType):
            continue
        if module.__name__ in ("__main__", "__mp_main__"):
            # __main__ (usually manage.py) doesn't always have a __spec__ set.
            # Handle this by falling back to using __file__, resolved below.
            # See https://docs.python.org/reference/import.html#main-spec
            # __file__ may not exists, e.g. when running ipdb debugger.
            if hasattr(module, "__file__"):
                sys_file_paths.append(module.__file__)
            continue
        if getattr(module, "__spec__", None) is None:
            continue
        spec = module.__spec__
        logger.debug("iter_modules_and_files(modules=%s,extra_files=%s): spec → %s", modules, extra_files, spec)
        # Modules could be loaded from places without a concrete location. If
        # this is the case, skip them.
        if spec.has_location:
            origin = (
                spec.loader.archive
                if isinstance(spec.loader, zipimporter)
                else spec.origin
            )
            sys_file_paths.append(origin)

    results = set()
    logger.debug("iter_modules_and_files(modules=%s,extra_files=%s): results → %s", modules, extra_files, results)
    for filename in itertools.chain(sys_file_paths, extra_files):
        if not filename:
            continue
        path = Path(filename)
        logger.debug("iter_modules_and_files(modules=%s,extra_files=%s): path → %s", modules, extra_files, path)
        try:
            if not path.exists():
                # The module could have been removed, don't fail loudly if this
                # is the case.
                continue
        except ValueError as e:
            # Network filesystems may return null bytes in file paths.
            logger.debug('"%s" raised when resolving path: "%s"', e, path)
            continue
        resolved_path = path.resolve().absolute()
        logger.debug("iter_modules_and_files(modules=%s,extra_files=%s): resolved_path → %s", modules, extra_files, resolved_path)
        results.add(resolved_path)
    logger.debug("<<< Exiting iter_modules_and_files(modules=%s,extra_files=%s)", modules, extra_files)
    return frozenset(results)


@lru_cache(maxsize=1)
def common_roots(paths):
    """
    Return a tuple of common roots that are shared between the given paths.
    File system watchers operate on directories and aren't cheap to create.
    Try to find the minimum set of directories to watch that encompass all of
    the files that need to be watched.
    """
    logger.debug(">>> Entering common_roots(paths=%s)", paths)
    # Inspired from Werkzeug:
    # https://github.com/pallets/werkzeug/blob/7477be2853df70a022d9613e765581b9411c3c39/werkzeug/_reloader.py
    # Create a sorted list of the path components, longest first.
    path_parts = sorted([x.parts for x in paths], key=len, reverse=True)
    logger.debug("common_roots(paths=%s): path_parts → %s", paths, path_parts)
    tree = {}
    logger.debug("common_roots(paths=%s): tree → %s", paths, tree)
    for chunks in path_parts:
        node = tree
        logger.debug("common_roots(paths=%s): node → %s", paths, node)
        # Add each part of the path to the tree.
        for chunk in chunks:
            node = node.setdefault(chunk, {})
        # Clear the last leaf in the tree.
        node.clear()
        logger.debug("<<< Exiting common_roots(paths=%s)", paths)

    # Turn the tree into a list of Path instances.
    def _walk(node, path):
        logger.debug(">>> Entering _walk(node=%s,path=%s)", node, path)
        for prefix, child in node.items():
            yield from _walk(child, [*path, prefix])
        if not node:
            yield Path(*path)
            logger.debug("<<< Exiting _walk(node=%s,path=%s)", node, path)

    return tuple(_walk(tree, ()))


def sys_path_directories():
    """
    Yield absolute directories from sys.path, ignoring entries that don't
    exist.
    """
    logger.debug(">>> Entering sys_path_directories()")
    for path in sys.path:
        path = Path(path)
        logger.debug("sys_path_directories(): path → %s", path)
        if not path.exists():
            continue
        resolved_path = path.resolve().absolute()
        logger.debug("sys_path_directories(): resolved_path → %s", resolved_path)
        # If the path is a file (like a zip file), watch the parent directory.
        if resolved_path.is_file():
            yield resolved_path.parent
        else:
            yield resolved_path
            logger.debug("<<< Exiting sys_path_directories()")


def get_child_arguments():
    """
    Return the executable. This contains a workaround for Windows if the
    executable is reported to not have the .exe extension which can cause bugs
    on reloading.
    """
    logger.debug(">>> Entering get_child_arguments()")
    import __main__

    py_script = Path(sys.argv[0])
    logger.debug("get_child_arguments(): py_script → %s", py_script)
    exe_entrypoint = py_script.with_suffix(".exe")
    logger.debug("get_child_arguments(): exe_entrypoint → %s", exe_entrypoint)

    args = [sys.executable] + ["-W%s" % o for o in sys.warnoptions]
    logger.debug("get_child_arguments(): args → %s", args)
    if sys.implementation.name in ("cpython", "pypy"):
        args.extend(
            f"-X{key}" if value is True else f"-X{key}={value}"
            for key, value in sys._xoptions.items()
        )
    # __spec__ is set when the server was started with the `-m` option,
    # see https://docs.python.org/3/reference/import.html#main-spec
    # __spec__ may not exist, e.g. when running in a Conda env.
    if getattr(__main__, "__spec__", None) is not None and not exe_entrypoint.exists():
        spec = __main__.__spec__
        logger.debug("get_child_arguments(): spec → %s", spec)
        if (spec.name == "__main__" or spec.name.endswith(".__main__")) and spec.parent:
            name = spec.parent
            logger.debug("get_child_arguments(): name → %s", name)
        else:
            name = spec.name
        args += ["-m", name]
        args += sys.argv[1:]
    elif not py_script.exists():
        # sys.argv[0] may not exist for several reasons on Windows.
        # It may exist with a .exe extension or have a -script.py suffix.
        if exe_entrypoint.exists():
            # Should be executed directly, ignoring sys.executable.
            return [exe_entrypoint, *sys.argv[1:]]
        script_entrypoint = py_script.with_name("%s-script.py" % py_script.name)
        logger.debug("get_child_arguments(): script_entrypoint → %s", script_entrypoint)
        if script_entrypoint.exists():
            # Should be executed as usual.
            return [*args, script_entrypoint, *sys.argv[1:]]
        raise RuntimeError("Script %s does not exist." % py_script)
    else:
        args += sys.argv
    logger.debug("<<< Exiting get_child_arguments()")
    return args


def trigger_reload(filename):
    logger.debug(">>> Entering trigger_reload(filename=%s)", filename)
    logger.info("%s changed, reloading.", filename)
    sys.exit(3)
    logger.debug("<<< Exiting trigger_reload(filename=%s)", filename)


def restart_with_reloader():
    logger.debug(">>> Entering restart_with_reloader()")
    new_environ = {**os.environ, DJANGO_AUTORELOAD_ENV: "true"}
    logger.debug("restart_with_reloader(): new_environ → %s", new_environ)
    orig = getattr(sys, "orig_argv", ())
    if any(
        (arg == "-u")
        or (
            arg.startswith("-")
            and not arg.startswith(("--", "-X", "-W"))
            and len(arg) > 2
            and arg[1:].isalpha()
            and "u" in arg
        )
        for arg in orig[1:]
    ):
        logger.debug("restart_with_reloader(): orig → %s", orig)
        new_environ.setdefault("PYTHONUNBUFFERED", "1")
    args = get_child_arguments()
    while True:
        logger.debug("restart_with_reloader(): args → %s", args)
        p = subprocess.run(args, env=new_environ, close_fds=False)
        if p.returncode != 3:
            logger.debug("restart_with_reloader(): p → %s", p)
            logger.debug("<<< Exiting restart_with_reloader()")
            return p.returncode


class BaseReloader:
    def __init__(self):
        self.extra_files = set()
        self.directory_globs = defaultdict(set)
        self._stop_condition = threading.Event()
        logger.debug(">>> Entering __init__()")
        logger.debug("__init__(): self.roots → %s", self.roots)
        logger.debug("__init__(): self.processed_request → %s", self.processed_request)
        logger.debug("__init__(): self.client_timeout → %s", self.client_timeout)
        logger.debug("<<< Exiting __init__()")

    def watch_dir(self, path, glob):
        logger.debug(">>> Entering watch_dir(path=%s,glob=%s)", path, glob)
        path = Path(path)
        try:
            path = path.absolute()
        except FileNotFoundError:
            logger.debug("watch_dir(self=%s,path=%s,glob=%s): exc_info → %s", self, path, glob, exc_info)
            logger.debug(
                "Unable to watch directory %s as it cannot be resolved.",
                path,
                exc_info=True,
            )
            logger.debug("<<< Exiting watch_dir(path=%s,glob=%s)", path, glob)
            return
        logger.debug("Watching dir %s with glob %s.", path, glob)
        self.directory_globs[path].add(glob)

    def watched_files(self, include_globs=True):
        """
        Yield all files that need to be watched, including module files and
        files within globs.
        """
        logger.debug(">>> Entering watched_files(include_globs=%s)", include_globs)
        yield from iter_all_python_module_files()
        yield from self.extra_files
        if include_globs:
            for directory, patterns in self.directory_globs.items():
                for pattern in patterns:
                    yield from directory.glob(pattern)
                    logger.debug("<<< Exiting watched_files(include_globs=%s)", include_globs)

    def wait_for_apps_ready(self, app_reg, django_main_thread):
        """
        Wait until Django reports that the apps have been loaded. If the given
        thread has terminated before the apps are ready, then a SyntaxError or
        other non-recoverable error has been raised. In that case, stop waiting
        for the apps_ready event and continue processing.

        Return True if the thread is alive and the ready event has been
        triggered, or False if the thread is terminated while waiting for the
        event.
        """
        logger.debug(">>> Entering wait_for_apps_ready(app_reg=%s,django_main_thread=%s)", app_reg, django_main_thread)
        while django_main_thread.is_alive():
            if app_reg.ready_event.wait(timeout=0.1):
                return True
        else:
            logger.debug("Main Django thread has terminated before apps are ready.")
            logger.debug("<<< Exiting wait_for_apps_ready(app_reg=%s,django_main_thread=%s)", app_reg, django_main_thread)
            return False

    def run(self, django_main_thread):
        global _url_module_exception
        logger.debug("Waiting for apps ready_event.")
        self.wait_for_apps_ready(apps, django_main_thread)
        from django.urls import get_resolver

        # Prevent a race condition where URL modules aren't loaded when the
        # reloader starts by accessing the urlconf_module property.
        try:
            get_resolver().urlconf_module
        except Exception as e:
            # Loading the urlconf can result in errors during development.
            # If this occurs then store the error and continue.
            _url_module_exception = e
            logger.debug("run(self=%s,django_main_thread=%s): _url_module_exception → %s", self, django_main_thread, _url_module_exception)
        logger.debug("Apps ready_event triggered. Sending autoreload_started signal.")
        autoreload_started.send(sender=self)
        self.run_loop()
        logger.debug("<<< Exiting run(django_main_thread=%s)", django_main_thread)

    def run_loop(self):
        logger.debug(">>> Entering run_loop()")
        ticker = self.tick()
        logger.debug("run_loop(): ticker → %s", ticker)
        logger.debug("run_loop(self=%s): ticker → %s", self, ticker)
        while not self.should_stop:
            try:
                next(ticker)
            except StopIteration:
                logger.error("Exception in run_loop()", exc_info=True)
                break
        self.stop()
        logger.debug("<<< Exiting run_loop()")

    def tick(self):
        """
        This generator is called in a loop from run_loop. It's important that
        the method takes care of pausing or otherwise waiting for a period of
        time. This split between run_loop() and tick() is to improve the
        testability of the reloader implementations by decoupling the work they
        do from the loop.
        """
        raise NotImplementedError("subclasses must implement tick().")

    logger.debug("<<< Exiting tick()")
    @classmethod
    def check_availability(cls):
        raise NotImplementedError("subclasses must implement check_availability().")

    def notify_file_changed(self, path):
        logger.debug(">>> Entering notify_file_changed(path=%s)", path)
        results = file_changed.send(sender=self, file_path=path)
        logger.debug("notify_file_changed(self=%s,path=%s): results → %s", self, path, results)
        logger.debug("%s notified as changed. Signal results: %s.", path, results)
        if not any(res[1] for res in results):
            trigger_reload(path)
            logger.debug("<<< Exiting notify_file_changed(path=%s)", path)

    # These are primarily used for testing.
    @property
    def should_stop(self):
        logger.debug(">>> Entering should_stop()")
        logger.debug("<<< Exiting should_stop()")
        return self._stop_condition.is_set()

    def stop(self):
        self._stop_condition.set()

        logger.debug(">>> Entering stop()")
        logger.debug("<<< Exiting stop()")

class StatReloader(BaseReloader):
    SLEEP_TIME = 1  # Check for changes once per second.

    def tick(self):
        mtimes = {}
        while True:
            for filepath, mtime in self.snapshot_files():
                old_time = mtimes.get(filepath)
                mtimes[filepath] = mtime
                if old_time is None:
                    logger.debug("File %s first seen with mtime %s", filepath, mtime)
                    continue
                elif mtime > old_time:
                    logger.debug(
                        "File %s previous mtime: %s, current mtime: %s",
                        filepath,
                        old_time,
                        mtime,
                    )
                    self.notify_file_changed(filepath)

            time.sleep(self.SLEEP_TIME)
            yield
            logger.debug(">>> Entering tick()")
            logger.debug("<<< Exiting tick()")

    def snapshot_files(self):
        logger.debug(">>> Entering snapshot_files()")
        logger.debug("snapshot_files(): seen_files → %s", seen_files)
        logger.debug("snapshot_files(self=%s): seen_files → %s", self, seen_files)
        # watched_files may produce duplicate paths if globs overlap.
        seen_files = set()
        for file in self.watched_files():
            if file in seen_files:
                continue
            try:
                mtime = file.stat().st_mtime
                logger.debug("snapshot_files(self=%s): mtime → %s", self, mtime)
                logger.debug("snapshot_files(): mtime → %s", mtime)
            except OSError:
                logger.error("Exception in snapshot_files()", exc_info=True)
                # This is thrown when the file does not exist.
                continue
            seen_files.add(file)
            yield file, mtime
            logger.debug("<<< Exiting snapshot_files()")

    @classmethod
    def check_availability(cls):
        logger.debug(">>> Entering check_availability()")
        logger.debug("check_availability(): client → %s", client)
        logger.debug("check_availability(cls=%s): client → %s", cls, client)
        logger.debug("check_availability(): result → %s", result)
        logger.debug("check_availability(): version → %s", version)
        logger.debug("check_availability(cls=%s): version → %s", cls, version)
        logger.debug("<<< Exiting check_availability()")
        return True


class WatchmanUnavailable(RuntimeError):
    pass


class WatchmanReloader(BaseReloader):
    def __init__(self):
        self.roots = defaultdict(set)
        self.processed_request = threading.Event()
        self.client_timeout = int(os.environ.get("DJANGO_WATCHMAN_TIMEOUT", 5))
        super().__init__()

    @cached_property
    def client(self):
        logger.debug(">>> Entering client()")
        logger.debug("<<< Exiting client()")
        return pywatchman.client(timeout=self.client_timeout)

    def _watch_root(self, root):
        logger.debug(">>> Entering _watch_root(root=%s)", root)
        # In practice this shouldn't occur, however, it's possible that a
        # directory that doesn't exist yet is being watched. If it's outside of
        # sys.path then this will end up a new root. How to handle this isn't
        # clear: Not adding the root will likely break when subscribing to the
        # changes, however, as this is currently an internal API,  no files
        # will be being watched outside of sys.path. Fixing this by checking
        # inside watch_glob() and watch_dir() is expensive, instead this could
        # fall back to the StatReloader if this case is detected? For
        # now, watching its parent, if possible, is sufficient.
        if not root.exists():
            if not root.parent.exists():
                logger.warning(
                    "Unable to watch root dir %s as neither it or its parent exist.",
                    root,
                )
                return
            root = root.parent
        result = self.client.query("watch-project", str(root.absolute()))
        if "warning" in result:
            logger.warning("Watchman warning: %s", result["warning"])
        logger.debug("Watchman watch-project result: %s", result)
        logger.debug("<<< Exiting _watch_root(root=%s)", root)
        return result["watch"], result.get("relative_path")

    @lru_cache
    def _get_clock(self, root):
        logger.debug(">>> Entering _get_clock(root=%s)", root)
        logger.debug("<<< Exiting _get_clock(root=%s)", root)
        logger.debug("_subscribe(self=%s,directory=%s,name=%s,expression=%s): query → %s", self, directory, name, expression)
        return self.client.query("clock", root)["clock"]

    def _subscribe(self, directory, name, expression):
        logger.debug(">>> Entering _subscribe(directory=%s,name=%s,expression=%s)", directory, name, expression)
        root, rel_path = self._watch_root(directory)
        # Only receive notifications of files changing, filtering out other
        # types like special files:
        # https://facebook.github.io/watchman/docs/type
        only_files_expression = [
            "allof",
            ["anyof", ["type", "f"], ["type", "l"]],
            expression,
        ]
        query = {
            "expression": only_files_expression,
            "fields": ["name"],
            "since": self._get_clock(root),
            "dedup_results": True,
        }
        if rel_path:
            query["relative_root"] = rel_path
        logger.debug(
            "Issuing watchman subscription %s, for root %s. Query: %s",
            name,
            root,
            query,
        )
        self.client.query("subscribe", root, name, query)
        logger.debug("<<< Exiting _subscribe(directory=%s,name=%s,expression=%s)", directory, name, expression)

    def _subscribe_dir(self, directory, filenames):
        logger.debug(">>> Entering _subscribe_dir(directory=%s,filenames=%s)", directory, filenames)
        if not directory.exists():
            if not directory.parent.exists():
                logger.warning(
                    "Unable to watch directory %s as neither it or its parent exist.",
                    directory,
                )
                logger.debug("<<< Exiting _subscribe_dir(directory=%s,filenames=%s)", directory, filenames)
                logger.debug("_subscribe_dir(self=%s,directory=%s,filenames=%s): prefix → %s", self, directory, filenames, prefix)
                return
            prefix = "files-parent-%s" % directory.name
            filenames = ["%s/%s" % (directory.name, filename) for filename in filenames]
            directory = directory.parent
            expression = ["name", filenames, "wholename"]
            logger.debug("_subscribe_dir(self=%s,directory=%s,filenames=%s): expression → %s", self, directory, filenames, expression)
        else:
            prefix = "files"
            expression = ["name", filenames]
        self._subscribe(directory, "%s:%s" % (prefix, directory), expression)

    def _watch_glob(self, directory, patterns):
        """
        Watch a directory with a specific glob. If the directory doesn't yet
        exist, attempt to watch the parent directory and amend the patterns to
        include this. It's important this method isn't called more than once
        per directory when updating all subscriptions. Subsequent calls will
        overwrite the named subscription, so it must include all possible glob
        expressions.
        """
        logger.debug(">>> Entering _watch_glob(directory=%s,patterns=%s)", directory, patterns)
        prefix = "glob"
        logger.debug("_watch_glob(self=%s,directory=%s,patterns=%s): prefix → %s", self, directory, patterns, prefix)
        logger.debug("_watch_glob(directory=%s,patterns=%s): prefix → %s", directory, patterns, prefix)
        if not directory.exists():
            if not directory.parent.exists():
                logger.warning(
                    "Unable to watch directory %s as neither it or its parent exist.",
                    directory,
                )
                logger.debug("<<< Exiting _watch_glob(directory=%s,patterns=%s)", directory, patterns)
                return
            prefix = "glob-parent-%s" % directory.name
            patterns = ["%s/%s" % (directory.name, pattern) for pattern in patterns]
            directory = directory.parent

        expression = ["anyof"]
        logger.debug("_watch_glob(self=%s,directory=%s,patterns=%s): expression → %s", self, directory, patterns, expression)
        for pattern in patterns:
            expression.append(["match", pattern, "wholename"])
        self._subscribe(directory, "%s:%s" % (prefix, directory), expression)

    def watched_roots(self, watched_files):
        logger.debug(">>> Entering watched_roots(watched_files=%s)", watched_files)
        extra_directories = self.directory_globs.keys()
        logger.debug("watched_roots(watched_files=%s): extra_directories → %s", watched_files, extra_directories)
        logger.debug("watched_roots(self=%s,watched_files=%s): extra_directories → %s", self, watched_files, extra_directories)
        watched_file_dirs = [f.parent for f in watched_files]
        logger.debug("watched_roots(self=%s,watched_files=%s): watched_file_dirs → %s", self, watched_files, watched_file_dirs)
        sys_paths = list(sys_path_directories())
        logger.debug("watched_roots(self=%s,watched_files=%s): sys_paths → %s", self, watched_files, sys_paths)
        logger.debug("watched_roots(watched_files=%s): sys_paths → %s", watched_files, sys_paths)
        logger.debug("<<< Exiting watched_roots(watched_files=%s)", watched_files)
        return frozenset((*extra_directories, *watched_file_dirs, *sys_paths))

    def _update_watches(self):
        watched_files = list(self.watched_files(include_globs=False))
        logger.debug(">>> Entering _update_watches()")
        logger.debug("_update_watches(self=%s): watched_files → %s", self, watched_files)
        logger.debug("_update_watches(): watched_files → %s", watched_files)
        found_roots = common_roots(self.watched_roots(watched_files))
        logger.debug("_update_watches(): found_roots → %s", found_roots)
        logger.debug("_update_watches(self=%s): found_roots → %s", self, found_roots)
        logger.debug("Watching %s files", len(watched_files))
        logger.debug("Found common roots: %s", found_roots)
        # Setup initial roots for performance, shortest roots first.
        for root in sorted(found_roots):
            self._watch_root(root)
        for directory, patterns in self.directory_globs.items():
            self._watch_glob(directory, patterns)
        # Group sorted watched_files by their parent directory.
        sorted_files = sorted(watched_files, key=lambda p: p.parent)
        logger.debug("_update_watches(self=%s): sorted_files → %s", self, sorted_files)
        logger.debug("_update_watches(): sorted_files → %s", sorted_files)
        for directory, group in itertools.groupby(sorted_files, key=lambda p: p.parent):
            # These paths need to be relative to the parent directory.
            self._subscribe_dir(
                directory, [str(p.relative_to(directory)) for p in group]
            )
            logger.debug("<<< Exiting _update_watches()")

    def update_watches(self):
        logger.debug(">>> Entering update_watches()")
        try:
            self._update_watches()
        except Exception as ex:
            logger.error("Exception in update_watches(): %s", str(ex), exc_info=True)
            # If the service is still available, raise the original exception.
            if self.check_server_status(ex):
                raise
                logger.debug("<<< Exiting update_watches()")

    def _check_subscription(self, sub):
        logger.debug(">>> Entering _check_subscription(sub=%s)", sub)
        subscription = self.client.getSubscription(sub)
        logger.debug("_check_subscription(self=%s,sub=%s): subscription → %s", self, sub, subscription)
        if not subscription:
            logger.debug("<<< Exiting _check_subscription(sub=%s)", sub)
            return
        logger.debug("Watchman subscription %s has results.", sub)
        for result in subscription:
            # When using watch-project, it's not simple to get the relative
            # directory without storing some specific state. Store the full
            # path to the directory in the subscription name, prefixed by its
            # type (glob, files).
            root_directory = Path(result["subscription"].split(":", 1)[1])
            logger.debug("_check_subscription(self=%s,sub=%s): root_directory → %s", self, sub, root_directory)
            logger.debug("Found root directory %s", root_directory)
            for file in result.get("files", []):
                self.notify_file_changed(root_directory / file)

    def request_processed(self, **kwargs):
        logger.debug(">>> Entering request_processed()")
        logger.debug("Request processed. Setting update_watches event.")
        self.processed_request.set()
        logger.debug("<<< Exiting request_processed()")

    def tick(self):
        logger.debug(">>> Entering tick()")
        request_finished.connect(self.request_processed)
        self.update_watches()
        while True:
            if self.processed_request.is_set():
                self.update_watches()
                self.processed_request.clear()
            try:
                self.client.receive()
            except pywatchman.SocketTimeout:
                pass
            except pywatchman.WatchmanError as ex:
                logger.debug("Watchman error: %s, checking server status.", ex)
                self.check_server_status(ex)
            else:
                for sub in list(self.client.subs.keys()):
                    self._check_subscription(sub)
            yield
            # Protect against busy loops.
            time.sleep(0.1)

    def stop(self):
        self.client.close()
        super().stop()

    def check_server_status(self, inner_ex=None):
        """Return True if the server is available."""
        logger.debug(">>> Entering check_server_status(inner_ex=%s)", inner_ex)
        try:
            self.client.query("version")
        except Exception:
            logger.error("Exception in check_server_status(inner_ex=%s)", inner_ex, exc_info=True)
            raise WatchmanUnavailable(str(inner_ex)) from inner_ex
        logger.debug("<<< Exiting check_server_status(inner_ex=%s)", inner_ex)
        return True

    @classmethod
    def check_availability(cls):
        if not pywatchman:
            raise WatchmanUnavailable("pywatchman not installed.")
        client = pywatchman.client(timeout=0.1)
        try:
            result = client.capabilityCheck()
        except Exception:
            # The service is down?
            raise WatchmanUnavailable("Cannot connect to the watchman service.")
        version = get_version_tuple(result["version"])
        # Watchman 4.9 includes multiple improvements to watching project
        # directories as well as case insensitive filesystems.
        logger.debug("Watchman version %s", version)
        if version < (4, 9):
            raise WatchmanUnavailable("Watchman 4.9 or later is required.")


def get_reloader():
    """Return the most suitable reloader for this environment."""
    logger.debug(">>> Entering get_reloader()")
    try:
        WatchmanReloader.check_availability()
    except WatchmanUnavailable:
        logger.error("Exception in get_reloader()", exc_info=True)
        return StatReloader()
    logger.debug("<<< Exiting get_reloader()")
    return WatchmanReloader()


def start_django(reloader, main_func, *args, **kwargs):
    logger.debug(">>> Entering start_django(reloader=%s,main_func=%s)", reloader, main_func)
    logger.debug("start_django(reloader=%s,main_func=%s): target → %s", reloader, main_func, target)
    logger.debug("start_django(reloader=%s,main_func=%s): django_main_thread → %s", reloader, main_func, django_main_thread)
    logger.debug("start_django(reloader=%s,main_func=%s): main_func → %s", reloader, main_func, main_func)
    ensure_echo_on()

    main_func = check_errors(main_func)
    django_main_thread = threading.Thread(
        target=main_func, args=args, kwargs=kwargs, name="django-main-thread"
    )
    django_main_thread.daemon = True
    logger.debug("start_django(reloader=%s,main_func=%s): django_main_thread.daemon → %s", reloader, main_func, django_main_thread.daemon)
    django_main_thread.start()

    while not reloader.should_stop:
        reloader.run(django_main_thread)
        logger.debug("<<< Exiting start_django(reloader=%s,main_func=%s)", reloader, main_func)


def run_with_reloader(main_func, *args, **kwargs):
    logger.debug(">>> Entering run_with_reloader(main_func=%s)", main_func)
    signal.signal(signal.SIGTERM, lambda *args: sys.exit(0))
    try:
        if os.environ.get(DJANGO_AUTORELOAD_ENV) == "true":
            reloader = get_reloader()
            logger.debug("run_with_reloader(main_func=%s): reloader → %s", main_func, reloader)
            logger.info(
                "Watching for file changes with %s", reloader.__class__.__name__
            )
            start_django(reloader, main_func, *args, **kwargs)
        else:
            exit_code = restart_with_reloader()
            logger.debug("run_with_reloader(main_func=%s): exit_code → %s", main_func, exit_code)
            sys.exit(exit_code)
    except KeyboardInterrupt:
        logger.error("Exception in run_with_reloader(main_func=%s)", main_func, exc_info=True)
        logger.debug("<<< Exiting run_with_reloader(main_func=%s)", main_func)
        pass
