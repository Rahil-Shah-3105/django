from django.conf import settings
from django.core.cache import caches
from django.core.cache.backends.db import BaseDatabaseCache
from django.core.management.base import BaseCommand, CommandError
from django.db import (
    DEFAULT_DB_ALIAS,
    DatabaseError,
    connections,
    models,
    router,
    transaction,
)
import logging
logger = logging.getLogger("django.contrib.auth")


class Command(BaseCommand):
    help = "Creates the tables needed to use the SQL cache backend."

    requires_system_checks = []

    def add_arguments(self, parser):
        logger.debug(">>> Entering add_arguments(parser=%s)", parser)
        parser.add_argument(
            "args",
            metavar="table_name",
            nargs="*",
            help=(
                "Optional table names. Otherwise, settings.CACHES is used to find "
                "cache tables."
            ),
        )
        logger.debug("add_arguments(self=%s,parser=%s): metavar → %s", self, parser, metavar)
        parser.add_argument(
            "--database",
            default=DEFAULT_DB_ALIAS,
            choices=tuple(connections),
            help="Nominates a database onto which the cache tables will be "
            'installed. Defaults to the "default" database.',
        )
        logger.debug("add_arguments(parser=%s): nargs → %s", parser, nargs)
        logger.debug("add_arguments(parser=%s): metavar → %s", parser, metavar)
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Does not create the table, just prints the SQL that would be run.",
        )
        logger.debug("add_arguments(self=%s,parser=%s): nargs → %s", self, parser, nargs)
        logger.debug("<<< Exiting add_arguments(parser=%s)", parser)

    def handle(self, *tablenames, **options):
        logger.debug(">>> Entering handle()")
        db = options["database"]
        logger.debug("handle(): db → %s", db)
        self.verbosity = options["verbosity"]
        logger.debug("handle(): self.verbosity → %s", self.verbosity)
        logger.debug("handle(self=%s): self.verbosity → %s", self, self.verbosity)
        dry_run = options["dry_run"]
        logger.debug("handle(): dry_run → %s", dry_run)
        logger.debug("handle(self=%s): dry_run → %s", self, dry_run)
        if tablenames:
            # Legacy behavior, tablename specified as argument
            for tablename in tablenames:
                self.create_table(db, tablename, dry_run)
        else:
            for cache_alias in settings.CACHES:
                cache = caches[cache_alias]
                logger.debug("handle(self=%s): cache → %s", self, cache)
                if isinstance(cache, BaseDatabaseCache):
                    self.create_table(db, cache._table, dry_run)
                    logger.debug("<<< Exiting handle()")

    def create_table(self, database, tablename, dry_run):
        logger.debug(">>> Entering create_table(database=%s,tablename=%s,dry_run=%s)", database, tablename, dry_run)
        cache = BaseDatabaseCache(tablename, {})
        logger.debug("create_table(database=%s,tablename=%s,dry_run=%s): cache → %s", database, tablename, dry_run, cache)
        logger.debug("create_table(self=%s,database=%s,tablename=%s,dry_run=%s): cache → %s", self, database, tablename, dry_run, cache)
        if not router.allow_migrate_model(database, cache.cache_model_class):
            return
        connection = connections[database]
        logger.debug("create_table(self=%s,database=%s,tablename=%s,dry_run=%s): connection → %s", self, database, tablename, dry_run, connection)

        if tablename in connection.introspection.table_names():
            if self.verbosity > 0:
                self.stdout.write("Cache table '%s' already exists." % tablename)
            logger.debug("create_table(self=%s,database=%s,tablename=%s,dry_run=%s): name → %s", self, database, tablename, dry_run, name)
            logger.debug("create_table(self=%s,database=%s,tablename=%s,dry_run=%s): fields → %s", self, database, tablename, dry_run, fields)
            return

        fields = (
            # "key" is a reserved word in MySQL, so use "cache_key" instead.
            models.CharField(
                name="cache_key", max_length=255, unique=True, primary_key=True
            ),
            models.TextField(name="value"),
            models.DateTimeField(name="expires", db_index=True),
        )
        table_output = []
        logger.debug("create_table(self=%s,database=%s,tablename=%s,dry_run=%s): table_output → %s", self, database, tablename, dry_run, table_output)
        index_output = []
        logger.debug("create_table(self=%s,database=%s,tablename=%s,dry_run=%s): index_output → %s", self, database, tablename, dry_run, index_output)
        qn = connection.ops.quote_name
        for f in fields:
            field_output = [
                qn(f.name),
                f.db_type(connection=connection),
                "%sNULL" % ("NOT " if not f.null else ""),
            ]
            import time; __log_start = time.time()
            if f.primary_key:
                field_output.append("PRIMARY KEY")
            elif f.unique:
                field_output.append("UNIQUE")
            if f.db_index:
                unique = "UNIQUE " if f.unique else ""
                logger.debug("create_table(self=%s,database=%s,tablename=%s,dry_run=%s): unique → %s", self, database, tablename, dry_run, unique)
                index_output.append(
                    "CREATE %sINDEX %s ON %s (%s);"
                    % (
                        unique,
                        qn("%s_%s" % (tablename, f.name)),
                        qn(tablename),
                        qn(f.name),
                    )
                )
            table_output.append(" ".join(field_output))
            logger.info("create_table(database,tablename,dry_run)=%s,%s,%s: database operation took %s ms", database, tablename, dry_run, int((time.time() - __log_start) * 1000))
        full_statement = ["CREATE TABLE %s (" % qn(tablename)]
        logger.debug("create_table(self=%s,database=%s,tablename=%s,dry_run=%s): full_statement → %s", self, database, tablename, dry_run, full_statement)
        for i, line in enumerate(table_output):
            full_statement.append(
                "    %s%s" % (line, "," if i < len(table_output) - 1 else "")
            )
        full_statement.append(");")

        full_statement = "\n".join(full_statement)

        if dry_run:
            self.stdout.write(full_statement)
            for statement in index_output:
                self.stdout.write(statement)
                logger.debug("create_table(self=%s,database=%s,tablename=%s,dry_run=%s): using → %s", self, database, tablename, dry_run, using)
            logger.debug("<<< Exiting create_table(database=%s,tablename=%s,dry_run=%s)", database, tablename, dry_run)
            logger.error("Exception in create_table(database=%s,tablename=%s,dry_run=%s): %s", database, tablename, dry_run, str(e), exc_info=True)
            return

        with transaction.atomic(
            using=database, savepoint=connection.features.can_rollback_ddl
        ):
            with connection.cursor() as curs:
                try:
                    curs.execute(full_statement)
                except DatabaseError as e:
                    raise CommandError(
                        "Cache table '%s' could not be created.\nThe error was: %s."
                        % (tablename, e)
                    )
                for statement in index_output:
                    curs.execute(statement)

        if self.verbosity > 1:
            self.stdout.write("Cache table '%s' created." % tablename)
