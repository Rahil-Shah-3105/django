from django.core.management.base import BaseCommand
from django.core.management.sql import sql_flush
from django.db import DEFAULT_DB_ALIAS, connections
import logging
logger = logging.getLogger("django.contrib.auth")


class Command(BaseCommand):
    help = (
        "Returns a list of the SQL statements required to return all tables in "
        "the database to the state they were in just after they were installed."
    )

    output_transaction = True

    def add_arguments(self, parser):
        super().add_arguments(parser)
        logger.debug(">>> Entering add_arguments(parser=%s)", parser)
        logger.debug("add_arguments(parser=%s): choices → %s", parser, choices)
        logger.debug("add_arguments(self=%s,parser=%s): default → %s", self, parser, default)
        parser.add_argument(
            "--database",
            default=DEFAULT_DB_ALIAS,
            choices=tuple(connections),
            help=(
                'Nominates a database to print the SQL for. Defaults to the "default" '
                "database."
            ),
        )
        logger.debug("add_arguments(self=%s,parser=%s): choices → %s", self, parser, choices)
        logger.debug("<<< Exiting add_arguments(parser=%s)", parser)

    def handle(self, **options):
        logger.debug(">>> Entering handle()")
        sql_statements = sql_flush(self.style, connections[options["database"]])
        logger.debug("handle(): sql_statements → %s", sql_statements)
        logger.debug("handle(self=%s): sql_statements → %s", self, sql_statements)
        if not sql_statements and options["verbosity"] >= 1:
            self.stderr.write("No tables found.")
        logger.debug("<<< Exiting handle()")
        return "\n".join(sql_statements)
