import sys

from django.apps import apps
from django.core.management.base import BaseCommand
from django.db import DEFAULT_DB_ALIAS, connections
from django.db.migrations.loader import MigrationLoader
from django.db.migrations.recorder import MigrationRecorder
import logging
logger = logging.getLogger("django.contrib.auth")


class Command(BaseCommand):
    help = "Shows all available migrations for the current project"

    def add_arguments(self, parser):
        logger.debug(">>> Entering add_arguments(parser=%s)", parser)
        parser.add_argument(
            "app_label",
            nargs="*",
            help="App labels of applications to limit the output to.",
        )
        logger.debug("add_arguments(self=%s,parser=%s): nargs → %s", self, parser, nargs)
        parser.add_argument(
            "--database",
            default=DEFAULT_DB_ALIAS,
            choices=tuple(connections),
            help=(
                "Nominates a database to show migrations for. Defaults to the "
                '"default" database.'
            ),
        )
        logger.debug("add_arguments(parser=%s): nargs → %s", parser, nargs)
        logger.debug("add_arguments(self=%s,parser=%s): help → %s", self, parser, help)
        logger.debug("add_arguments(self=%s,parser=%s): default → %s", self, parser, default)

        formats = parser.add_mutually_exclusive_group()
        formats.add_argument(
            "--list",
            "-l",
            action="store_const",
            dest="format",
            const="list",
            help=(
                "Shows a list of all migrations and which are applied. "
                "With a verbosity level of 2 or above, the applied datetimes "
                "will be included."
            ),
        )
        logger.debug("add_arguments(self=%s,parser=%s): choices → %s", self, parser, choices)
        formats.add_argument(
            "--plan",
            "-p",
            action="store_const",
            dest="format",
            const="plan",
            help=(
                "Shows all migrations in the order they will be applied. With a "
                "verbosity level of 2 or above all direct migration dependencies and "
                "reverse dependencies (run_before) will be included."
            ),
        )
        logger.debug("add_arguments(parser=%s): choices → %s", parser, choices)
        logger.debug("add_arguments(parser=%s): formats → %s", parser, formats)
        logger.debug("add_arguments(self=%s,parser=%s): formats → %s", self, parser, formats)

        parser.set_defaults(format="list")
        logger.debug("<<< Exiting add_arguments(parser=%s)", parser)

    def handle(self, *args, **options):
        logger.debug(">>> Entering handle()")
        self.verbosity = options["verbosity"]
        logger.debug("handle(): self.verbosity → %s", self.verbosity)
        logger.debug("handle(self=%s): self.verbosity → %s", self, self.verbosity)

        # Get the database we're operating from
        db = options["database"]
        logger.debug("handle(): db → %s", db)
        connection = connections[db]
        logger.debug("handle(self=%s): connection → %s", self, connection)

        if options["format"] == "plan":
            return self.show_plan(connection, options["app_label"])
        else:
            logger.debug("<<< Exiting handle()")
            return self.show_list(connection, options["app_label"])

    def _validate_app_names(self, loader, app_names):
        logger.debug(">>> Entering _validate_app_names(loader=%s,app_names=%s)", loader, app_names)
        has_bad_names = False
        logger.debug("_validate_app_names(self=%s,loader=%s,app_names=%s): has_bad_names → %s", self, loader, app_names, has_bad_names)
        for app_name in app_names:
            try:
                apps.get_app_config(app_name)
            except LookupError as err:
                logger.error("Exception in _validate_app_names(loader=%s,app_names=%s): %s", loader, app_names, str(err), exc_info=True)
                self.stderr.write(str(err))
                has_bad_names = True
        if has_bad_names:
            sys.exit(2)
            logger.debug("<<< Exiting _validate_app_names(loader=%s,app_names=%s)", loader, app_names)

    def show_list(self, connection, app_names=None):
        """
        Show a list of all migrations on the system, or only those of
        some named apps.
        """
        logger.debug(">>> Entering show_list(connection=%s,app_names=%s)", connection, app_names)
        logger.debug("show_list(connection=%s,app_names=%s): recorded_migrations → %s", connection, app_names, recorded_migrations)
        logger.debug("show_list(connection=%s,app_names=%s): recorder → %s", connection, app_names, recorder)
        logger.debug("show_list(connection=%s,app_names=%s): loader → %s", connection, app_names, loader)
        logger.debug("show_list(self=%s,connection=%s,app_names=%s): loader → %s", self, connection, app_names, loader)
        logger.debug("show_list(self=%s,connection=%s,app_names=%s): recorder → %s", self, connection, app_names, recorder)
        logger.debug("show_list(self=%s,connection=%s,app_names=%s): recorded_migrations → %s", self, connection, app_names, recorded_migrations)
        logger.debug("show_list(self=%s,connection=%s,app_names=%s): graph → %s", self, connection, app_names, graph)
        # Load migrations from disk/DB
        loader = MigrationLoader(connection, ignore_no_migrations=True)
        recorder = MigrationRecorder(connection)
        recorded_migrations = recorder.applied_migrations()
        graph = loader.graph
        # If we were passed a list of apps, validate it
        if app_names:
            self._validate_app_names(loader, app_names)
        # Otherwise, show all apps in alphabetic order
        else:
            app_names = sorted(loader.migrated_apps)
            logger.debug("show_list(connection=%s,app_names=%s): app_names → %s", connection, app_names, app_names)
        # For each app, print its migrations in order from oldest (roots) to
        # newest (leaves).
        for app_name in app_names:
            self.stdout.write(app_name, self.style.MIGRATE_LABEL)
            shown = set()
            logger.debug("show_list(self=%s,connection=%s,app_names=%s): shown → %s", self, connection, app_names, shown)
            logger.debug("show_list(connection=%s,app_names=%s): shown → %s", connection, app_names, shown)
            for node in graph.leaf_nodes(app_name):
                for plan_node in graph.forwards_plan(node):
                    if plan_node not in shown and plan_node[0] == app_name:
                        # Give it a nice title if it's a squashed one
                        title = plan_node[1]
                        logger.debug("show_list(self=%s,connection=%s,app_names=%s): title → %s", self, connection, app_names, title)
                        if graph.nodes[plan_node].replaces:
                            title += " (%s squashed migrations)" % len(
                                graph.nodes[plan_node].replaces
                            )
                        applied_migration = loader.applied_migrations.get(plan_node)
                        logger.debug("show_list(self=%s,connection=%s,app_names=%s): applied_migration → %s", self, connection, app_names, applied_migration)
                        logger.debug("show_list(connection=%s,app_names=%s): applied_migration → %s", connection, app_names, applied_migration)
                        # Mark it as applied/unapplied
                        if applied_migration:
                            if plan_node in recorded_migrations:
                                output = " [X] %s" % title
                                logger.debug("show_list(self=%s,connection=%s,app_names=%s): output → %s", self, connection, app_names, output)
                                logger.debug("show_list(connection=%s,app_names=%s): output → %s", connection, app_names, output)
                            else:
                                title += " Run 'manage.py migrate' to finish recording."
                                output = " [-] %s" % title
                            if self.verbosity >= 2 and hasattr(
                                applied_migration, "applied"
                            ):
                                output += (
                                    " (applied at %s)"
                                    % applied_migration.applied.strftime(
                                        "%Y-%m-%d %H:%M:%S"
                                    )
                                )
                            self.stdout.write(output)
                        else:
                            self.stdout.write(" [ ] %s" % title)
                        shown.add(plan_node)
            # If we didn't print anything, then a small message
            if not shown:
                self.stdout.write(" (no migrations)", self.style.ERROR)
                logger.debug("<<< Exiting show_list(connection=%s,app_names=%s)", connection, app_names)

    def show_plan(self, connection, app_names=None):
        """
        Show all known migrations (or only those of the specified app_names)
        in the order they will be applied.
        """
        logger.debug(">>> Entering show_plan(connection=%s,app_names=%s)", connection, app_names)
        logger.debug("show_plan(connection=%s,app_names=%s): loader → %s", connection, app_names, loader)
        logger.debug("show_plan(self=%s,connection=%s,app_names=%s): loader → %s", self, connection, app_names, loader)
        logger.debug("show_plan(self=%s,connection=%s,app_names=%s): graph → %s", self, connection, app_names, graph)
        logger.debug("show_plan(connection=%s,app_names=%s): seen → %s", connection, app_names, seen)
        logger.debug("show_plan(connection=%s,app_names=%s): targets → %s", connection, app_names, targets)
        logger.debug("show_plan(self=%s,connection=%s,app_names=%s): targets → %s", self, connection, app_names, targets)
        # Load migrations from disk/DB
        loader = MigrationLoader(connection)
        graph = loader.graph
        if app_names:
            self._validate_app_names(loader, app_names)
            targets = [key for key in graph.leaf_nodes() if key[0] in app_names]
        else:
            targets = graph.leaf_nodes()
        plan = []
        logger.debug("show_plan(self=%s,connection=%s,app_names=%s): plan → %s", self, connection, app_names, plan)
        seen = set()
        logger.debug("show_plan(self=%s,connection=%s,app_names=%s): seen → %s", self, connection, app_names, seen)

        # Generate the plan
        for target in targets:
            for migration in graph.forwards_plan(target):
                if migration not in seen:
                    node = graph.node_map[migration]
                    logger.debug("show_plan(self=%s,connection=%s,app_names=%s): node → %s", self, connection, app_names, node)
                    plan.append(node)
                    seen.add(migration)
                    logger.debug("<<< Exiting show_plan(connection=%s,app_names=%s)", connection, app_names)

        # Output
        def print_deps(node):
            logger.debug(">>> Entering print_deps(node=%s)", node)
            out = []
            logger.debug("print_deps(node=%s): out → %s", node, out)
            for parent in sorted(node.parents):
                out.append("%s.%s" % parent.key)
            if out:
                return " ... (%s)" % ", ".join(out)
            logger.debug("<<< Exiting print_deps(node=%s)", node)
            return ""

        for node in plan:
            deps = ""
            if self.verbosity >= 2:
                deps = print_deps(node)
            if node.key in loader.applied_migrations:
                self.stdout.write("[X]  %s.%s%s" % (node.key[0], node.key[1], deps))
            else:
                self.stdout.write("[ ]  %s.%s%s" % (node.key[0], node.key[1], deps))
        if not plan:
            self.stdout.write("(no migrations)", self.style.ERROR)
