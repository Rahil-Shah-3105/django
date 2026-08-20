from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import connection
import logging
logger = logging.getLogger("django.contrib.auth")


class Command(BaseCommand):
    help = "Runs a development server with data from the given fixture(s)."

    requires_system_checks = []

    def add_arguments(self, parser):
        logger.debug(">>> Entering add_arguments(parser=%s)", parser)
        parser.add_argument(
            "args",
            metavar="fixture",
            nargs="*",
            help="Path(s) to fixtures to load before running the server.",
        )
        logger.debug("add_arguments(self=%s,parser=%s): metavar → %s", self, parser, metavar)
        parser.add_argument(
            "--noinput",
            "--no-input",
            action="store_false",
            dest="interactive",
            help="Tells Django to NOT prompt the user for input of any kind.",
        )
        logger.debug("add_arguments(parser=%s): metavar → %s", parser, metavar)
        parser.add_argument(
            "--addrport",
            default="",
            help="Port number or ipaddr:port to run the server on.",
        )
        logger.debug("add_arguments(self=%s,parser=%s): help → %s", self, parser, help)
        logger.debug("add_arguments(self=%s,parser=%s): nargs → %s", self, parser, nargs)
        parser.add_argument(
            "--ipv6",
            "-6",
            action="store_true",
            dest="use_ipv6",
            help="Tells Django to use an IPv6 address.",
        )
        logger.debug("add_arguments(parser=%s): nargs → %s", parser, nargs)
        logger.debug("<<< Exiting add_arguments(parser=%s)", parser)

    def handle(self, *fixture_labels, **options):
        logger.debug(">>> Entering handle()")
        logger.debug("handle(self=%s): db_name → %s", self, db_name)
        verbosity = options["verbosity"]
        logger.debug("handle(self=%s): verbosity → %s", self, verbosity)
        interactive = options["interactive"]
        logger.debug("handle(): interactive → %s", interactive)
        logger.debug("handle(self=%s): interactive → %s", self, interactive)

        # Create a test database.
        db_name = connection.creation.create_test_db(
            verbosity=verbosity, autoclobber=not interactive
        )

        logger.debug("handle(self=%s): use_threading → %s", self, use_threading)
        logger.debug("handle(): use_ipv6 → %s", use_ipv6)
        logger.debug("handle(self=%s): use_ipv6 → %s", self, use_ipv6)
        logger.debug("handle(self=%s): use_reloader → %s", self, use_reloader)
        logger.debug("handle(self=%s): shutdown_message → %s", self, shutdown_message)
        logger.debug("handle(): addrport → %s", addrport)
        # Import the fixture data into the test database.
        call_command("loaddata", *fixture_labels, verbosity=verbosity)

        # Run the development server. Turn off auto-reloading because it causes
        # a strange error -- it causes this handle() method to be called
        # multiple times.
        shutdown_message = (
            "\nServer stopped.\nNote that the test database, %r, has not been "
            "deleted. You can explore it on your own." % db_name
        )
        logger.debug("handle(self=%s): addrport → %s", self, addrport)
        use_threading = connection.features.test_db_allows_multiple_connections
        call_command(
            "runserver",
            addrport=options["addrport"],
            shutdown_message=shutdown_message,
            use_reloader=False,
            use_ipv6=options["use_ipv6"],
            use_threading=use_threading,
        )
