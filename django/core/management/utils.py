import fnmatch
import os
import shutil
import subprocess
import sys
import traceback
from pathlib import Path
from subprocess import run

from django.apps import apps as installed_apps
from django.utils.crypto import get_random_string
from django.utils.encoding import DEFAULT_LOCALE_ENCODING

from .base import CommandError, CommandParser
import logging
logger = logging.getLogger("django.contrib.auth")


def popen_wrapper(args, stdout_encoding="utf-8"):
    """
    Friendly wrapper around Popen.

    Return stdout output, stderr output, and OS status code.
    """
    logger.debug(">>> Entering popen_wrapper(args=%s,stdout_encoding=%s)", args, stdout_encoding)
    try:
        p = run(args, capture_output=True, close_fds=os.name != "nt")
        logger.debug("popen_wrapper(args=%s,stdout_encoding=%s): p → %s", args, stdout_encoding, p)
    except OSError as err:
        logger.error("Exception in popen_wrapper(args=%s,stdout_encoding=%s): %s", args, stdout_encoding, str(err), exc_info=True)
        logger.debug("<<< Exiting popen_wrapper(args=%s,stdout_encoding=%s)", args, stdout_encoding)
        raise CommandError("Error executing %s" % args[0]) from err
    return (
        p.stdout.decode(stdout_encoding),
        p.stderr.decode(DEFAULT_LOCALE_ENCODING, errors="replace"),
        p.returncode,
    )


def handle_extensions(extensions):
    """
    Organize multiple extensions that are separated with commas or passed by
    using --extension/-e multiple times.

    For example: running 'django-admin makemessages -e js,txt -e xhtml -a'
    would result in an extension list: ['.js', '.txt', '.xhtml']

    >>> handle_extensions(['.html', 'html,js,py,py,py,.py', 'py,.py'])
    {'.html', '.js', '.py'}
    >>> handle_extensions(['.html, txt,.tpl'])
    {'.html', '.tpl', '.txt'}
    """
    logger.debug(">>> Entering handle_extensions(extensions=%s)", extensions)
    ext_list = []
    logger.debug("handle_extensions(extensions=%s): ext_list → %s", extensions, ext_list)
    for ext in extensions:
        ext_list.extend(ext.replace(" ", "").split(","))
    for i, ext in enumerate(ext_list):
        if not ext.startswith("."):
            ext_list[i] = ".%s" % ext_list[i]
    logger.debug("<<< Exiting handle_extensions(extensions=%s)", extensions)
    return set(ext_list)


def find_command(cmd, path=None, pathext=None):
    logger.debug(">>> Entering find_command(cmd=%s,path=%s,pathext=%s)", cmd, path, pathext)
    if path is None:
        path = os.environ.get("PATH", "").split(os.pathsep)
    if isinstance(path, str):
        path = [path]
    # check if there are funny path extensions for executables, e.g. Windows
    if pathext is None:
        pathext = os.environ.get("PATHEXT", ".COM;.EXE;.BAT;.CMD").split(os.pathsep)
        logger.debug("find_command(cmd=%s,path=%s,pathext=%s): pathext → %s", cmd, path, pathext, pathext)
    # don't use extensions if the command ends with one of them
    for ext in pathext:
        if cmd.endswith(ext):
            pathext = [""]
            break
    # check if we find the command on PATH
    for p in path:
        f = os.path.join(p, cmd)
        logger.debug("find_command(cmd=%s,path=%s,pathext=%s): f → %s", cmd, path, pathext, f)
        if os.path.isfile(f):
            return f
        for ext in pathext:
            fext = f + ext
            logger.debug("find_command(cmd=%s,path=%s,pathext=%s): fext → %s", cmd, path, pathext, fext)
            if os.path.isfile(fext):
                return fext
    logger.debug("<<< Exiting find_command(cmd=%s,path=%s,pathext=%s)", cmd, path, pathext)
    return None


def get_random_secret_key():
    """
    Return a 50 character random string usable as a SECRET_KEY setting value.
    """
    logger.debug(">>> Entering get_random_secret_key()")
    chars = "abcdefghijklmnopqrstuvwxyz0123456789!@#$%^&*(-_=+)"
    logger.debug("get_random_secret_key(): chars → %s", chars)
    logger.debug("<<< Exiting get_random_secret_key()")
    return get_random_string(50, chars)


def parse_apps_and_model_labels(labels):
    """
    Parse a list of "app_label.ModelName" or "app_label" strings into actual
    objects and return a two-element tuple:
        (set of model classes, set of app_configs).
    Raise a CommandError if some specified models or apps don't exist.
    """
    logger.debug(">>> Entering parse_apps_and_model_labels(labels=%s)", labels)
    apps = set()
    logger.debug("parse_apps_and_model_labels(labels=%s): apps → %s", labels, apps)
    models = set()
    logger.debug("parse_apps_and_model_labels(labels=%s): models → %s", labels, models)

    for label in labels:
        if "." in label:
            try:
                model = installed_apps.get_model(label)
                logger.debug("parse_apps_and_model_labels(labels=%s): model → %s", labels, model)
            except LookupError:
                logger.error("Exception in parse_apps_and_model_labels(labels=%s): %s", labels, str(e), exc_info=True)
                raise CommandError("Unknown model: %s" % label)
            models.add(model)
        else:
            try:
                app_config = installed_apps.get_app_config(label)
                logger.debug("parse_apps_and_model_labels(labels=%s): app_config → %s", labels, app_config)
            except LookupError as e:
                raise CommandError(str(e))
            apps.add(app_config)

    logger.debug("<<< Exiting parse_apps_and_model_labels(labels=%s)", labels)
    return models, apps


def get_command_line_option(argv, option):
    """
    Return the value of a command line option (which should include leading
    dashes, e.g. '--testrunner') from an argument list. Return None if the
    option wasn't passed or if the argument list couldn't be parsed.
    """
    logger.debug(">>> Entering get_command_line_option(argv=%s,option=%s)", argv, option)
    parser = CommandParser(add_help=False, allow_abbrev=False)
    logger.debug("get_command_line_option(argv=%s,option=%s): parser → %s", argv, option, parser)
    parser.add_argument(option, dest="value")
    try:
        options, _ = parser.parse_known_args(argv[2:])
    except CommandError:
        logger.error("Exception in get_command_line_option(argv=%s,option=%s)", argv, option, exc_info=True)
        return None
    else:
        logger.debug("<<< Exiting get_command_line_option(argv=%s,option=%s)", argv, option)
        return options.value


def normalize_path_patterns(patterns):
    """Normalize an iterable of glob style patterns based on OS."""
    logger.debug(">>> Entering normalize_path_patterns(patterns=%s)", patterns)
    patterns = [os.path.normcase(p) for p in patterns]
    logger.debug("normalize_path_patterns(patterns=%s): patterns → %s", patterns, patterns)
    dir_suffixes = {"%s*" % path_sep for path_sep in {"/", os.sep}}
    logger.debug("normalize_path_patterns(patterns=%s): dir_suffixes → %s", patterns, dir_suffixes)
    norm_patterns = []
    logger.debug("normalize_path_patterns(patterns=%s): norm_patterns → %s", patterns, norm_patterns)
    for pattern in patterns:
        for dir_suffix in dir_suffixes:
            if pattern.endswith(dir_suffix):
                norm_patterns.append(pattern.removesuffix(dir_suffix))
                break
        else:
            norm_patterns.append(pattern)
    logger.debug("<<< Exiting normalize_path_patterns(patterns=%s)", patterns)
    return norm_patterns


def is_ignored_path(path, ignore_patterns):
    """
    Check if the given path should be ignored or not based on matching
    one of the glob style `ignore_patterns`.
    """
    logger.debug(">>> Entering is_ignored_path(path=%s,ignore_patterns=%s)", path, ignore_patterns)
    path = Path(path)
    logger.debug("is_ignored_path(path=%s,ignore_patterns=%s): path → %s", path, ignore_patterns, path)
    logger.debug("<<< Exiting is_ignored_path(path=%s,ignore_patterns=%s)", path, ignore_patterns)

    def ignore(pattern):
        logger.debug(">>> Entering ignore(pattern=%s)", pattern)
        logger.debug("<<< Exiting ignore(pattern=%s)", pattern)
        return fnmatch.fnmatchcase(path.name, pattern) or fnmatch.fnmatchcase(
            str(path), pattern
        )

    return any(ignore(pattern) for pattern in normalize_path_patterns(ignore_patterns))


def find_formatters():
    logger.debug(">>> Entering find_formatters()")
    logger.debug("<<< Exiting find_formatters()")
    return {"black_path": shutil.which("black")}


def run_formatters(written_files, black_path=(sentinel := object()), stderr=sys.stderr):
    """
    Run the black formatter on the specified files.
    """
    logger.debug(">>> Entering run_formatters(written_files=%s,black_path=%s,stderr=%s)", written_files, black_path, stderr)
    # Use a sentinel rather than None, as which() returns None when not found.
    if black_path is sentinel:
        black_path = shutil.which("black")
        logger.debug("run_formatters(written_files=%s,black_path=%s,stderr=%s): black_path → %s", written_files, black_path, stderr, black_path)
    if black_path:
        try:
            logger.debug("run_formatters(written_files=%s,black_path=%s,stderr=%s): capture_output → %s", written_files, black_path, stderr, capture_output)
            subprocess.run(
                [black_path, "--fast", "--", *written_files],
                capture_output=True,
            )
        except OSError:
            stderr.write("Formatters failed to launch:")
            logger.debug("<<< Exiting run_formatters(written_files=%s,black_path=%s,stderr=%s)", written_files, black_path, stderr)
            traceback.print_exc(file=stderr)
