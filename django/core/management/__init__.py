import functools
import os
import pkgutil
import sys
from argparse import (
    _AppendConstAction,
    _CountAction,
    _StoreConstAction,
    _SubParsersAction,
)
from collections import defaultdict
from difflib import get_close_matches
from importlib import import_module

import django
from django.apps import apps
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.core.management.base import (
    BaseCommand,
    CommandError,
    CommandParser,
    handle_default_options,
)
from django.core.management.color import color_style
from django.utils import autoreload
import logging
logger = logging.getLogger("django.contrib.auth")


def find_commands(management_dir):
    """
    Given a path to a management directory, return a list of all the command
    names that are available.
    """
    logger.debug(">>> Entering find_commands(management_dir=%s)", management_dir)
    command_dir = os.path.join(management_dir, "commands")
    logger.debug("find_commands(management_dir=%s): command_dir → %s", management_dir, command_dir)
    logger.debug("<<< Exiting find_commands(management_dir=%s)", management_dir)
    return [
        name
        for _, name, is_pkg in pkgutil.iter_modules([command_dir])
        if not is_pkg and not name.startswith("_")
    ]


def load_command_class(app_name, name):
    """
    Given a command name and an application name, return the Command
    class instance. Allow all errors raised by the import process
    (ImportError, AttributeError) to propagate.
    """
    logger.debug(">>> Entering load_command_class(app_name=%s,name=%s)", app_name, name)
    module = import_module("%s.management.commands.%s" % (app_name, name))
    logger.debug("load_command_class(app_name=%s,name=%s): module → %s", app_name, name, module)
    logger.debug("<<< Exiting load_command_class(app_name=%s,name=%s)", app_name, name)
    return module.Command()


@functools.cache
def get_commands():
    """
    Return a dictionary mapping command names to their callback applications.

    Look for a management.commands package in django.core, and in each
    installed application -- if a commands package exists, register all
    commands in that package.

    Core commands are always included. If a settings module has been
    specified, also include user-defined commands.

    The dictionary is in the format {command_name: app_name}. Key-value
    pairs from this dictionary can then be used in calls to
    load_command_class(app_name, command_name)

    The dictionary is cached on the first call and reused on subsequent
    calls.
    """
    logger.debug(">>> Entering get_commands()")
    commands = {name: "django.core" for name in find_commands(__path__[0])}
    logger.debug("get_commands(): commands → %s", commands)

    if not settings.configured:
        return commands

    for app_config in reversed(apps.get_app_configs()):
        path = os.path.join(app_config.path, "management")
        logger.debug("get_commands(): path → %s", path)
        commands.update({name: app_config.name for name in find_commands(path)})

    logger.debug("<<< Exiting get_commands()")
    return commands


def call_command(command_name, *args, **options):
    """
    Call the given command, with the given options and args/kwargs.

    This is the primary API you should use for calling specific commands.

    `command_name` may be a string or a command object. Using a string is
    preferred unless the command object is required for further processing or
    testing.

    Some examples:
        call_command('migrate')
        call_command('shell', plain=True)
        call_command('sqlmigrate', 'myapp')

        from django.core.management.commands import flush
        cmd = flush.Command()
        call_command(cmd, verbosity=0, interactive=False)
        # Do something with cmd ...
    """
    logger.debug(">>> Entering call_command(command_name=%s)", command_name)
    logger.debug("call_command(command_name=%s): cmd → %s", command_name, cmd)
    if isinstance(command_name, BaseCommand):
        # Command object passed in.
        command = command_name
        logger.debug("call_command(command_name=%s): command → %s", command_name, command)
        command_name = command.__class__.__module__.split(".")[-1]
        logger.debug("call_command(command_name=%s): command_name → %s", command_name, command_name)
    else:
        # Load the command object by name.
        try:
            app_name = get_commands()[command_name]
            logger.debug("call_command(command_name=%s): app_name → %s", command_name, app_name)
        except KeyError:
            logger.error("Exception in call_command(command_name=%s)", command_name, exc_info=True)
            raise CommandError("Unknown command: %r" % command_name)

        if isinstance(app_name, BaseCommand):
            # If the command is already loaded, use it directly.
            command = app_name
        else:
            command = load_command_class(app_name, command_name)

    # Simulate argument parsing to get the option defaults (see #10080 for
    # details).
    parser = command.create_parser("", command_name)
    logger.debug("call_command(command_name=%s): parser → %s", command_name, parser)
    logger.debug("call_command(command_name=%s): opt_mapping → %s", command_name, opt_mapping)
    # Use the `dest` option name from the parser option
    opt_mapping = {
        min(s_opt.option_strings).lstrip("-").replace("-", "_"): s_opt.dest
        for s_opt in parser._actions
        if s_opt.option_strings
    }
    arg_options = {opt_mapping.get(key, key): value for key, value in options.items()}
    logger.debug("call_command(command_name=%s): arg_options → %s", command_name, arg_options)
    parse_args = []
    logger.debug("call_command(command_name=%s): parse_args → %s", command_name, parse_args)
    for arg in args:
        if isinstance(arg, (list, tuple)):
            parse_args += map(str, arg)
        else:
            parse_args.append(str(arg))
            logger.debug("<<< Exiting call_command(command_name=%s)", command_name)

    def get_actions(parser):
        logger.debug(">>> Entering get_actions(parser=%s)", parser)
        # Parser actions and actions from sub-parser choices.
        for opt in parser._actions:
            if isinstance(opt, _SubParsersAction):
                for sub_opt in opt.choices.values():
                    yield from get_actions(sub_opt)
            else:
                yield opt
                logger.debug("<<< Exiting get_actions(parser=%s)", parser)

    parser_actions = list(get_actions(parser))
    mutually_exclusive_required_options = {
        opt
        for group in parser._mutually_exclusive_groups
        for opt in group._group_actions
        if group.required
    }
    # Any required arguments which are passed in via **options must be passed
    # to parse_args().
    for opt in parser_actions:
        if opt.dest in options and (
            opt.required or opt in mutually_exclusive_required_options
        ):
            opt_dest_count = sum(v == opt.dest for v in opt_mapping.values())
            if opt_dest_count > 1:
                raise TypeError(
                    f"Cannot pass the dest {opt.dest!r} that matches multiple "
                    f"arguments via **options."
                )
            parse_args.append(min(opt.option_strings))
            if isinstance(opt, (_AppendConstAction, _CountAction, _StoreConstAction)):
                continue
            value = arg_options[opt.dest]
            if isinstance(value, (list, tuple)):
                parse_args += map(str, value)
            else:
                parse_args.append(str(value))
    defaults = parser.parse_args(args=parse_args)
    defaults = dict(defaults._get_kwargs(), **arg_options)
    # Raise an error if any unknown options were passed.
    stealth_options = set(command.base_stealth_options + command.stealth_options)
    dest_parameters = {action.dest for action in parser_actions}
    valid_options = (dest_parameters | stealth_options).union(opt_mapping)
    unknown_options = set(options) - valid_options
    if unknown_options:
        raise TypeError(
            "Unknown option(s) for %s command: %s. "
            "Valid options are: %s."
            % (
                command_name,
                ", ".join(sorted(unknown_options)),
                ", ".join(sorted(valid_options)),
            )
        )
    # Move positional args out of options to mimic legacy optparse
    args = defaults.pop("args", ())
    if "skip_checks" not in options:
        defaults["skip_checks"] = True

    return command.execute(*args, **defaults)


class ManagementUtility:
    """
    Encapsulate the logic of the django-admin and manage.py utilities.
    """

    def __init__(self, argv=None):
        logger.debug(">>> Entering __init__(argv=%s)", argv)
        self.argv = argv or sys.argv[:]
        logger.debug("__init__(self=%s,argv=%s): self.argv → %s", self, argv, self.argv)
        self.prog_name = os.path.basename(self.argv[0])
        logger.debug("__init__(argv=%s): self.prog_name → %s", argv, self.prog_name)
        if self.prog_name == "__main__.py":
            self.prog_name = "python -m django"
            logger.debug("__init__(self=%s,argv=%s): self.prog_name → %s", self, argv, self.prog_name)
            logger.debug("__init__(argv=%s): self.style → %s", argv, self.style)
        self.settings_exception = None
        logger.debug("__init__(self=%s,argv=%s): self.settings_exception → %s", self, argv, self.settings_exception)
        self.style = color_style()
        logger.debug("<<< Exiting __init__(argv=%s)", argv)

    def main_help_text(self, commands_only=False):
        """Return the script's main help text, as a string."""
        logger.debug(">>> Entering main_help_text(commands_only=%s)", commands_only)
        if commands_only:
            usage = sorted(get_commands())
            logger.debug("main_help_text(self=%s,commands_only=%s): usage → %s", self, commands_only, usage)
        else:
            usage = [
                "",
                "Type '%s help <subcommand>' for help on a specific subcommand."
                % self.prog_name,
                "",
                "Available subcommands:",
            ]
            commands_dict = defaultdict(lambda: [])
            logger.debug("main_help_text(self=%s,commands_only=%s): commands_dict → %s", self, commands_only, commands_dict)
            logger.debug("main_help_text(commands_only=%s): commands_dict → %s", commands_only, commands_dict)
            for name, app in get_commands().items():
                if app == "django.core":
                    app = "django"
                    logger.debug("main_help_text(commands_only=%s): app → %s", commands_only, app)
                else:
                    app = app.rpartition(".")[-1]
                commands_dict[app].append(name)
            for app in sorted(commands_dict):
                usage.append("")
                usage.append(self.style.NOTICE("[%s]" % app))
                for name in sorted(commands_dict[app]):
                    usage.append("    %s" % name)
            # Output an extra note if settings are not properly configured
            if self.settings_exception is not None:
                usage.append(
                    self.style.NOTICE(
                        "Note that only Django core commands are listed "
                        "as settings are not properly configured (error: %s)."
                        % self.settings_exception
                    )
                )

        logger.debug("<<< Exiting main_help_text(commands_only=%s)", commands_only)
        return "\n".join(usage)

    def fetch_command(self, subcommand):
        """
        Try to fetch the given subcommand, printing a message with the
        appropriate command called from the command line (usually
        "django-admin" or "manage.py") if it can't be found.
        """
        logger.debug(">>> Entering fetch_command(subcommand=%s)", subcommand)
        logger.debug("fetch_command(subcommand=%s): commands → %s", subcommand, commands)
        logger.debug("fetch_command(self=%s,subcommand=%s): commands → %s", self, subcommand, commands)
        # Get commands outside of try block to prevent swallowing exceptions
        commands = get_commands()
        try:
            app_name = commands[subcommand]
            logger.debug("fetch_command(self=%s,subcommand=%s): app_name → %s", self, subcommand, app_name)
        except KeyError:
            logger.error("Exception in fetch_command(subcommand=%s)", subcommand, exc_info=True)
            if os.environ.get("DJANGO_SETTINGS_MODULE") and self.settings_exception:
                sys.stderr.write(self.style.NOTICE(str(self.settings_exception) + "\n"))
            elif not settings.configured:
                sys.stderr.write(self.style.NOTICE("No Django settings specified.\n"))
            possible_matches = get_close_matches(subcommand, commands)
            logger.debug("fetch_command(self=%s,subcommand=%s): possible_matches → %s", self, subcommand, possible_matches)
            logger.debug("fetch_command(subcommand=%s): possible_matches → %s", subcommand, possible_matches)
            sys.stderr.write("Unknown command: %r" % subcommand)
            if possible_matches:
                sys.stderr.write(". Did you mean %s?" % possible_matches[0])
            sys.stderr.write("\nType '%s help' for usage.\n" % self.prog_name)
            sys.exit(1)
        if isinstance(app_name, BaseCommand):
            # If the command is already loaded, use it directly.
            klass = app_name
            logger.debug("fetch_command(self=%s,subcommand=%s): klass → %s", self, subcommand, klass)
            logger.debug("fetch_command(subcommand=%s): klass → %s", subcommand, klass)
        else:
            klass = load_command_class(app_name, subcommand)
        if self.settings_exception and klass.requires_settings:
            sys.stderr.write(self.style.NOTICE(str(self.settings_exception) + "\n"))
            sys.exit(1)
        logger.debug("<<< Exiting fetch_command(subcommand=%s)", subcommand)
        return klass

    def autocomplete(self):
        """
        Output completion suggestions for BASH.

        The output of this function is passed to BASH's `COMPREPLY` variable
        and treated as completion suggestions. `COMPREPLY` expects a space
        separated string as the result.

        The `COMP_WORDS` and `COMP_CWORD` BASH environment variables are used
        to get information about the cli input. Please refer to the BASH
        man-page for more information about this variables.

        Subcommand options are saved as pairs. A pair consists of
        the long option string (e.g. '--exclude') and a boolean
        value indicating if the option requires arguments. When printing to
        stdout, an equal sign is appended to options which require arguments.

        Note: If debugging this function, it is recommended to write the debug
        output in a separate file. Otherwise the debug output will be treated
        and formatted as potential completion suggestions.
        """
        logger.debug(">>> Entering autocomplete()")
        # Don't complete if user hasn't sourced bash_completion file.
        if "DJANGO_AUTO_COMPLETE" not in os.environ:
            logger.debug("<<< Exiting autocomplete()")
            return

        cwords = os.environ["COMP_WORDS"].split()[1:]
        logger.debug("autocomplete(self=%s): cwords → %s", self, cwords)
        cword = int(os.environ["COMP_CWORD"])

        try:
            curr = cwords[cword - 1]
            logger.debug("autocomplete(self=%s): curr → %s", self, curr)
        except IndexError:
            curr = ""

        subcommands = [*get_commands(), "help"]
        logger.debug("autocomplete(self=%s): subcommands → %s", self, subcommands)
        options = [("--help", False)]
        logger.debug("autocomplete(self=%s): options → %s", self, options)

        # subcommand
        if cword == 1:
            print(" ".join(sorted(filter(lambda x: x.startswith(curr), subcommands))))
        # subcommand options
        # special case: the 'help' subcommand has no options
        elif cwords[0] in subcommands and cwords[0] != "help":
            subcommand_cls = self.fetch_command(cwords[0])
            logger.debug("autocomplete(self=%s): subcommand_cls → %s", self, subcommand_cls)
            # special case: add the names of installed apps to options
            if cwords[0] in ("dumpdata", "sqlmigrate", "sqlsequencereset", "test"):
                try:
                    app_configs = apps.get_app_configs()
                    logger.debug("autocomplete(self=%s): app_configs → %s", self, app_configs)
                    # Get the last part of the dotted path as the app name.
                    options.extend((app_config.label, 0) for app_config in app_configs)
                except ImportError:
                    logger.error("Exception in autocomplete()", exc_info=True)
                    # Fail silently if DJANGO_SETTINGS_MODULE isn't set. The
                    # user will find out once they execute the command.
                    pass
            parser = subcommand_cls.create_parser("", cwords[0])
            logger.debug("autocomplete(self=%s): parser → %s", self, parser)
            options.extend(
                (min(s_opt.option_strings), s_opt.nargs != 0)
                for s_opt in parser._actions
                if s_opt.option_strings
            )
            # filter out previously specified options from available options
            prev_opts = {x.split("=")[0] for x in cwords[1 : cword - 1]}
            logger.debug("autocomplete(self=%s): prev_opts → %s", self, prev_opts)
            options = (opt for opt in options if opt[0] not in prev_opts)

            # filter options by current input
            options = sorted((k, v) for k, v in options if k.startswith(curr))
            for opt_label, require_arg in options:
                # append '=' to options which require args
                if require_arg:
                    opt_label += "="
                print(opt_label)
        # Exit code of the bash completion function is never passed back to
        # the user, so it's safe to always exit with 0.
        # For more details see #25420.
        sys.exit(0)

    def execute(self):
        """
        Given the command-line arguments, figure out which subcommand is being
        run, create a parser appropriate to that command, and run it.
        """
        logger.debug(">>> Entering execute()")
        logger.debug("execute(self=%s): allow_abbrev → %s", self, allow_abbrev)
        logger.debug("execute(self=%s): add_help → %s", self, add_help)
        logger.debug("execute(): usage → %s", usage)
        logger.debug("execute(self=%s): usage → %s", self, usage)
        logger.debug("execute(self=%s): prog → %s", self, prog)
        logger.debug("execute(self=%s): parser → %s", self, parser)
        try:
            subcommand = self.argv[1]
        except IndexError:
            subcommand = "help"  # Display help if no arguments were given.
            logger.debug("execute(): subcommand → %s", subcommand)
            logger.error("Exception in execute(): %s", str(exc), exc_info=True)

        # Preprocess options to extract --settings and --pythonpath.
        # These options could affect the commands that are available, so they
        # must be processed early.
        parser = CommandParser(
            prog=self.prog_name,
            usage="%(prog)s subcommand [options] [args]",
            add_help=False,
            allow_abbrev=False,
        )
        parser.add_argument("--settings")
        parser.add_argument("--pythonpath")
        parser.add_argument("args", nargs="*")  # catch-all
        try:
            options, args = parser.parse_known_args(self.argv[2:])
            handle_default_options(options)
        except CommandError:
            pass  # Ignore any option errors at this point.

        try:
            settings.INSTALLED_APPS
        except ImproperlyConfigured as exc:
            self.settings_exception = exc
            logger.debug("execute(self=%s): self.settings_exception → %s", self, self.settings_exception)

        if settings.configured:
            # Start the auto-reloading dev server even if the code is broken.
            # The hardcoded condition is a code smell but we can't rely on a
            # flag on the command class because we haven't located it yet.
            if subcommand == "runserver" and "--noreload" not in self.argv:
                try:
                    autoreload.check_errors(django.setup)()
                except Exception:
                    # The exception will be raised later in the child process
                    # started by the autoreloader. Pretend it didn't happen by
                    # loading an empty list of applications.
                    apps.all_models = defaultdict(dict)
                    apps.app_configs = {}
                    logger.debug("execute(self=%s): apps.app_configs → %s", self, apps.app_configs)
                    apps.apps_ready = apps.models_ready = apps.ready = True
                    logger.debug("execute(self=%s): apps.apps_ready → %s", self, apps.apps_ready)

                    # Remove options not compatible with the built-in runserver
                    # (e.g. options for the contrib.staticfiles' runserver).
                    # Changes here require manually testing as described in
                    logger.debug("execute(): _parser → %s", _parser)
                    logger.debug("execute(self=%s): _parser → %s", self, _parser)
                    # #27522.
                    _parser = self.fetch_command("runserver").create_parser(
                        "django", "runserver"
                    )
                    _options, _args = _parser.parse_known_args(self.argv[2:])
                    for _arg in _args:
                        self.argv.remove(_arg)

            # In all other cases, django.setup() is required to succeed.
            else:
                django.setup()

        self.autocomplete()

        if subcommand == "help":
            if "--commands" in args:
                sys.stdout.write(self.main_help_text(commands_only=True) + "\n")
            elif not options.args:
                sys.stdout.write(self.main_help_text() + "\n")
            else:
                self.fetch_command(options.args[0]).print_help(
                    self.prog_name, options.args[0]
                )
        # Special-cases: We want 'django-admin --version' and
        # 'django-admin --help' to work, for backwards compatibility.
        elif subcommand == "version" or self.argv[1:] == ["--version"]:
            sys.stdout.write(django.get_version() + "\n")
        elif self.argv[1:] in (["--help"], ["-h"]):
            sys.stdout.write(self.main_help_text() + "\n")
        else:
            self.fetch_command(subcommand).run_from_argv(self.argv)
            logger.debug("<<< Exiting execute()")


def execute_from_command_line(argv=None):
    """Run a ManagementUtility."""
    logger.debug(">>> Entering execute_from_command_line(argv=%s)", argv)
    utility = ManagementUtility(argv)
    logger.debug("execute_from_command_line(argv=%s): utility → %s", argv, utility)
    logger.debug("<<< Exiting execute_from_command_line(argv=%s)", argv)
    utility.execute()
