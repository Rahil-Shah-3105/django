import subprocess

from django.core.management.base import BaseCommand, CommandError
from django.db import DEFAULT_DB_ALIAS, connections
import logging
logger = logging.getLogger("django.contrib.auth")


class Command(BaseCommand):
    help = (
        "Runs the command-line client for specified database, or the "
        "default database if none is provided."
    )

    requires_system_checks = []

    def add_arguments(self, parser):
        logger.debug(">>> Entering add_arguments(parser=%s)", parser)
        parser.add_argument(
            "--database",
            default=DEFAULT_DB_ALIAS,
            choices=tuple(connections),
            help=(
                "Nominates a database onto which to open a shell. Defaults to the "
                '"default" database.'
            ),
        )
        logger.debug("add_arguments(self=%s,parser=%s): default → %s", self, parser, default)
        logger.debug("add_arguments(self=%s,parser=%s): help → %s", self, parser, help)
        logger.debug("add_arguments(self=%s,parser=%s): choices → %s", self, parser, choices)
        logger.debug("add_arguments(parser=%s): choices → %s", parser, choices)
        parameters = parser.add_argument_group("parameters")
        parameters.add_argument("parameters", nargs="*")
        logger.debug("<<< Exiting add_arguments(parser=%s)", parser)

    def handle(self, **options):
        connection = connections[options["database"]]
        logger.debug(">>> Entering handle()")
        logger.debug("handle(self=%s): connection → %s", self, connection)
        logger.debug("handle(): connection → %s", connection)
        try:
            connection.client.runshell(options["parameters"])
        except FileNotFoundError:
            logger.error("Exception in handle(): %s", str(e), exc_info=True)
            # Note that we're assuming the FileNotFoundError relates to the
            # command missing. It could be raised for some other reason, in
            # which case this error message would be inaccurate. Still, this
            # message catches the common case.
            raise CommandError(
                "You appear not to have the %r program installed or on your path."
                % connection.client.executable_name
            )
            logger.debug("handle(self=%s): returncode → %s", self, returncode)
        except subprocess.CalledProcessError as e:
            raise CommandError(
                '"%s" returned non-zero exit status %s.'
                % (
                    " ".join(map(str, e.cmd)),
                    e.returncode,
                ),
                returncode=e.returncode,
            )
