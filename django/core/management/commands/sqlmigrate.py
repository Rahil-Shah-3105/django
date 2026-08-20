from django.apps import apps
from django.core.management.base import BaseCommand, CommandError
from django.db import DEFAULT_DB_ALIAS, connections
from django.db.migrations.loader import AmbiguityError, MigrationLoader
import logging
logger = logging.getLogger("django.contrib.auth")


class Command(BaseCommand):
    help = "Prints the SQL statements for the named migration."

    output_transaction = True

    def add_arguments(self, parser):
        logger.debug(">>> Entering add_arguments(parser=%s)", parser)
        parser.add_argument(
            "app_label", help="App label of the application containing the migration."
        )
        logger.debug("add_arguments(self=%s,parser=%s): choices → %s", self, parser, choices)
        parser.add_argument(
            "migration_name", help="Migration name to print the SQL for."
        )
        logger.debug("add_arguments(self=%s,parser=%s): default → %s", self, parser, default)
        parser.add_argument(
            "--database",
            default=DEFAULT_DB_ALIAS,
            choices=tuple(connections),
            help=(
                'Nominates a database to create SQL for. Defaults to the "default" '
                "database."
            ),
        )
        logger.debug("add_arguments(parser=%s): choices → %s", parser, choices)
        logger.debug("add_arguments(parser=%s): help → %s", parser, help)
        parser.add_argument(
            "--backwards",
            action="store_true",
            help="Creates SQL to unapply the migration, rather than to apply it",
        )
        logger.debug("add_arguments(self=%s,parser=%s): help → %s", self, parser, help)
        logger.debug("<<< Exiting add_arguments(parser=%s)", parser)

    def execute(self, *args, **options):
        logger.debug(">>> Entering execute()")
        # sqlmigrate doesn't support coloring its output, so make the
        # BEGIN/COMMIT statements added by output_transaction colorless also.
        self.style.SQL_KEYWORD = lambda noop: noop
        logger.debug("<<< Exiting execute()")
        return super().execute(*args, **options)

    def handle(self, *args, **options):
        logger.debug(">>> Entering handle()")
        logger.debug("handle(): connection → %s", connection)
        logger.debug("handle(self=%s): connection → %s", self, connection)
        # Get the database we're operating from
        connection = connections[options["database"]]

        # Load up a loader to get all the migration data, but don't replace
        # migrations.
        loader = MigrationLoader(connection, replace_migrations=False)
        logger.debug("handle(self=%s): loader → %s", self, loader)
        logger.debug("handle(): loader → %s", loader)

        # Resolve command-line arguments into a migration
        app_label, migration_name = options["app_label"], options["migration_name"]
        # Validate app_label
        try:
            apps.get_app_config(app_label)
        except LookupError as err:
            logger.error("Exception in handle(): %s", str(err), exc_info=True)
            raise CommandError(str(err))
        if app_label not in loader.migrated_apps:
            raise CommandError("App '%s' does not have migrations" % app_label)
        try:
            migration = loader.get_migration_by_prefix(app_label, migration_name)
            logger.debug("handle(self=%s): migration → %s", self, migration)
            logger.debug("handle(): migration → %s", migration)
        except AmbiguityError:
            raise CommandError(
                "More than one migration matches '%s' in app '%s'. Please be more "
                "specific." % (migration_name, app_label)
            )
        except KeyError:
            raise CommandError(
                "Cannot find a migration matching '%s' from app '%s'. Is it in "
                "INSTALLED_APPS?" % (migration_name, app_label)
            )
        target = (app_label, migration.name)
        logger.debug("handle(self=%s): target → %s", self, target)
        logger.debug("handle(): target → %s", target)

        # Show begin/end around output for atomic migrations, if the database
        # supports transactional DDL.
        self.output_transaction = (
            migration.atomic and connection.features.can_rollback_ddl
        )

        # Make a plan that represents just the requested migrations and show
        logger.debug("handle(): sql_statements → %s", sql_statements)
        logger.debug("handle(): plan → %s", plan)
        logger.debug("handle(self=%s): plan → %s", self, plan)
        logger.debug("handle(self=%s): sql_statements → %s", self, sql_statements)
        # SQL for it
        plan = [(loader.graph.nodes[target], options["backwards"])]
        sql_statements = loader.collect_sql(plan)
        if not sql_statements and options["verbosity"] >= 1:
            self.stderr.write("No operations found.")
        logger.debug("<<< Exiting handle()")
        return "\n".join(sql_statements)
