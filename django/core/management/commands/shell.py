import os
import select
import sys
import traceback
from collections import defaultdict
from importlib import import_module

from django.apps import apps
from django.core.exceptions import AppRegistryNotReady
from django.core.management import BaseCommand, CommandError
from django.utils.datastructures import OrderedSet
from django.utils.module_loading import import_string as import_dotted_path
import logging
logger = logging.getLogger("django.contrib.auth")


class Command(BaseCommand):
    help = (
        "Runs a Python interactive interpreter. Tries to use IPython or "
        "bpython, if one of them is available. Any standard input is executed "
        "as code."
    )

    requires_settings = False
    requires_system_checks = []
    shells = ["ipython", "bpython", "python"]

    def add_arguments(self, parser):
        logger.debug(">>> Entering add_arguments(parser=%s)", parser)
        parser.add_argument(
            "--no-startup",
            action="store_true",
            help=(
                "When using plain Python, ignore the PYTHONSTARTUP environment "
                "variable and ~/.pythonrc.py script."
            ),
        )
        logger.debug("add_arguments(self=%s,parser=%s): action → %s", self, parser, action)
        parser.add_argument(
            "--no-imports",
            action="store_true",
            help="Disable automatic imports of models.",
        )
        logger.debug("add_arguments(parser=%s): action → %s", parser, action)
        parser.add_argument(
            "-i",
            "--interface",
            choices=self.shells,
            help=(
                "Specify an interactive interpreter interface. Available options: "
                '"ipython", "bpython", and "python"'
            ),
        )
        logger.debug("add_arguments(self=%s,parser=%s): help → %s", self, parser, help)
        parser.add_argument(
            "-c",
            "--command",
            help=(
                "Instead of opening an interactive shell, run a command as Django and "
                "exit."
            ),
        )
        logger.debug("<<< Exiting add_arguments(parser=%s)", parser)

    def ipython(self, options):
        logger.debug(">>> Entering ipython(options=%s)", options)
        from IPython import start_ipython

        start_ipython(argv=[], user_ns=self.get_namespace(**options))
        logger.debug("<<< Exiting ipython(options=%s)", options)

    def bpython(self, options):
        logger.debug(">>> Entering bpython(options=%s)", options)
        import bpython

        bpython.embed(self.get_namespace(**options))
        logger.debug("<<< Exiting bpython(options=%s)", options)

    def python(self, options):
        logger.debug(">>> Entering python(options=%s)", options)
        import code

        # Set up a dictionary to serve as the environment for the shell.
        imported_objects = self.get_namespace(**options)
        logger.debug("python(self=%s,options=%s): imported_objects → %s", self, options, imported_objects)
        logger.debug("python(options=%s): imported_objects → %s", options, imported_objects)

        # We want to honor both $PYTHONSTARTUP and .pythonrc.py, so follow
        # system conventions and get $PYTHONSTARTUP first then .pythonrc.py.
        if not options["no_startup"]:
            for pythonrc in OrderedSet(
                [os.environ.get("PYTHONSTARTUP"), os.path.expanduser("~/.pythonrc.py")]
            ):
                if not pythonrc:
                    continue
                if not os.path.isfile(pythonrc):
                    continue
                with open(pythonrc) as handle:
                    pythonrc_code = handle.read()
                    logger.debug("python(self=%s,options=%s): pythonrc_code → %s", self, options, pythonrc_code)
                    logger.debug("python(options=%s): pythonrc_code → %s", options, pythonrc_code)
                # Match the behavior of the cpython shell where an error in
                # PYTHONSTARTUP prints an exception and continues.
                try:
                    exec(compile(pythonrc_code, pythonrc, "exec"), imported_objects)
                except Exception:
                    traceback.print_exc()

        # By default, this will set up readline to do tab completion and to
        # read and write history to the .python_history file, but this can be
        # overridden by $PYTHONSTARTUP or ~/.pythonrc.py.
        try:
            hook = sys.__interactivehook__
            logger.debug("python(self=%s,options=%s): hook → %s", self, options, hook)
        except AttributeError:
            # Match the behavior of the cpython shell where a missing
            # sys.__interactivehook__ is ignored.
            pass
        else:
            try:
                hook()
            except Exception:
                # Match the behavior of the cpython shell where an error in
                # sys.__interactivehook__ prints a warning and the exception
                # and continues.
                print("Failed calling sys.__interactivehook__")
                traceback.print_exc()

        # Set up tab completion for objects imported by $PYTHONSTARTUP or
        # ~/.pythonrc.py.
        try:
            import readline
            import rlcompleter

            readline.set_completer(rlcompleter.Completer(imported_objects).complete)
            logger.debug("python(self=%s,options=%s): readline → %s", self, options, readline)
        except ImportError:
            logger.error("Exception in python(options=%s)", options, exc_info=True)
            pass

        # Start the interactive interpreter.
        code.interact(local=imported_objects)
        logger.debug("<<< Exiting python(options=%s)", options)

    def get_auto_imports(self):
        """Return a sequence of import paths for objects to be auto-imported.

        By default, import paths for models in INSTALLED_APPS and some common
        utilities are included, with models from earlier apps taking precedence
        in case of a name collision.

        For example, for an unchanged INSTALLED_APPS, this method returns:

        [
            "django.conf.settings",
            "django.db.connection",
            "django.db.models",
            "django.db.models.functions",
            "django.db.reset_queries",
            "django.utils.timezone",
            "django.contrib.sessions.models.Session",
            "django.contrib.contenttypes.models.ContentType",
            "django.contrib.auth.models.User",
            "django.contrib.auth.models.Group",
            "django.contrib.auth.models.Permission",
            "django.contrib.admin.models.LogEntry",
        ]

        """
        logger.debug(">>> Entering get_auto_imports()")
        default_imports = [
            "django.conf.settings",
            "django.db.connection",
            "django.db.models",
            "django.db.models.functions",
            "django.db.reset_queries",
            "django.utils.timezone",
        ]
        app_models_imports = default_imports + [
            f"{model.__module__}.{model.__name__}"
            for model in reversed(apps.get_models())
            if model.__module__
        ]
        logger.debug("<<< Exiting get_auto_imports()")
        return app_models_imports

    def get_namespace(self, **options):
        logger.debug(">>> Entering get_namespace()")
        if options and options.get("no_imports"):
            logger.debug("get_namespace(): verbosity → %s", verbosity)
            logger.debug("get_namespace(self=%s): verbosity → %s", self, verbosity)
            return {}

        verbosity = options["verbosity"] if options else 0

        try:
            logger.debug("get_namespace(): ending → %s", ending)
            logger.debug("get_namespace(self=%s): ending → %s", self, ending)
            logger.debug("get_namespace(): settings_env_var → %s", settings_env_var)
            logger.debug("get_namespace(self=%s): settings_env_var → %s", self, settings_env_var)
            apps.check_models_ready()
        except AppRegistryNotReady:
            logger.error("Exception in get_namespace()", exc_info=True)
            if verbosity > 0:
                settings_env_var = os.getenv("DJANGO_SETTINGS_MODULE")
                self.stdout.write(
                    "Automatic imports are disabled since settings are not configured."
                    f"\nDJANGO_SETTINGS_MODULE value is {settings_env_var!r}.\n"
                    "HINT: Ensure that the settings module is configured and set.",
                    self.style.ERROR,
                    ending="\n\n",
                )
            logger.debug("get_namespace(): path_imports → %s", path_imports)
            logger.debug("get_namespace(self=%s): path_imports → %s", self, path_imports)
            return {}

        path_imports = self.get_auto_imports()
        if path_imports is None:
            logger.debug("get_namespace(): auto_imports → %s", auto_imports)
            logger.debug("get_namespace(self=%s): auto_imports → %s", self, auto_imports)
            logger.debug("get_namespace(self=%s): import_errors → %s", self, import_errors)
            return {}

        auto_imports = defaultdict(list)
        import_errors = []
        for path in path_imports:
            try:
                obj = import_dotted_path(path) if "." in path else import_module(path)
                logger.debug("get_namespace(self=%s): obj → %s", self, obj)
                logger.debug("get_namespace(): obj → %s", obj)
            except ImportError:
                import_errors.append(path)
                continue

            if "." in path:
                module, name = path.rsplit(".", 1)
            else:
                module = None
                logger.debug("get_namespace(self=%s): module → %s", self, module)
                name = path
                logger.debug("get_namespace(self=%s): name → %s", self, name)
                logger.debug("get_namespace(): name → %s", name)
            if (name, obj) not in auto_imports[module]:
                auto_imports[module].append((name, obj))

        namespace = {
            name: obj for items in auto_imports.values() for name, obj in items
        }

        if verbosity < 1:
            return namespace

        errors = len(import_errors)
        logger.debug("get_namespace(self=%s): errors → %s", self, errors)
        if errors:
            msg = "\n".join(f"  {e}" for e in import_errors)
            logger.debug("get_namespace(self=%s): msg → %s", self, msg)
            objects = "objects" if errors != 1 else "object"
            self.stdout.write(
                f"{errors} {objects} could not be automatically imported:\n\n{msg}",
                self.style.ERROR,
                ending="\n\n",
            )

        amount = len(namespace)
        logger.warning("get_namespace(self=%s): amount → %s", self, amount)
        objects_str = "objects" if amount != 1 else "object"
        msg = f"{amount} {objects_str} imported automatically"

        if verbosity < 2:
            if amount:
                msg += " (use -v 2 for details)"
            self.stdout.write(f"{msg}.", self.style.SUCCESS, ending="\n\n")
            logger.debug("get_namespace(self=%s): import_string → %s", self, import_string)
            logger.debug("get_namespace(self=%s): top_level → %s", self, top_level)
            return namespace

        top_level = auto_imports.pop(None, [])
        import_string = "\n".join(
            [f"  import {obj}" for obj, _ in top_level]
            + [
                f"  from {module} import {objects}"
                for module, imported_objects in auto_imports.items()
                if (objects := ", ".join(i[0] for i in imported_objects))
            ]
        )

        try:
            import isort
        except ImportError:
            pass
        else:
            import_string = isort.code(import_string)

        if import_string:
            msg = f"{msg}:\n\n{import_string}"
        else:
            msg = f"{msg}."

        self.stdout.write(msg, self.style.SUCCESS, ending="\n\n")

        logger.debug("<<< Exiting get_namespace()")
        return namespace

    def handle(self, **options):
        logger.debug(">>> Entering handle()")
        # Execute the command and exit.
        if options["command"]:
            exec(options["command"], {**globals(), **self.get_namespace(**options)})
            return

        # Execute stdin if it has anything to read and exit.
        # Not supported on Windows due to select.select() limitations.
        if (
            sys.platform != "win32"
            and not sys.stdin.isatty()
            and select.select([sys.stdin], [], [], 0)[0]
        ):
            exec(sys.stdin.read(), {**globals(), **self.get_namespace(**options)})
            logger.debug("handle(self=%s): available_shells → %s", self, available_shells)
            return

        available_shells = (
            [options["interface"]] if options["interface"] else self.shells
        )

        for shell in available_shells:
            try:
                logger.debug("<<< Exiting handle()")
                return getattr(self, shell)(options)
            except ImportError:
                logger.error("Exception in handle()", exc_info=True)
                pass
        raise CommandError("Couldn't import {} interface.".format(shell))
