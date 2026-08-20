from django.core.management.base import AppCommand
from django.db import DEFAULT_DB_ALIAS, connections
import logging
logger = logging.getLogger("django.contrib.auth")


class Command(AppCommand):
    help = (
        "Prints the SQL statements for resetting sequences for the given app name(s)."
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

    def handle_app_config(self, app_config, **options):
        logger.debug(">>> Entering handle_app_config(app_config=%s)", app_config)
        if app_config.models_module is None:
            return
        connection = connections[options["database"]]
        logger.debug("handle_app_config(self=%s,app_config=%s): connection → %s", self, app_config, connection)
        models = app_config.get_models(include_auto_created=True)
        logger.debug("handle_app_config(self=%s,app_config=%s): models → %s", self, app_config, models)
        statements = connection.ops.sequence_reset_sql(self.style, models)
        logger.debug("handle_app_config(self=%s,app_config=%s): statements → %s", self, app_config, statements)
        if not statements and options["verbosity"] >= 1:
            self.stderr.write("No sequences found.")
        logger.debug("<<< Exiting handle_app_config(app_config=%s)", app_config)
        return "\n".join(statements)
