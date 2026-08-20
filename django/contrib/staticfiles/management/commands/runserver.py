from django.conf import settings
from django.contrib.staticfiles.handlers import StaticFilesHandler
from django.core.management.commands.runserver import Command as RunserverCommand
import logging
logger = logging.getLogger("django.contrib.auth")


class Command(RunserverCommand):
    help = (
        "Starts a lightweight web server for development and also serves static files."
    )

    def add_arguments(self, parser):
        super().add_arguments(parser)
        logger.debug(">>> Entering add_arguments(parser=%s)", parser)
        logger.debug("add_arguments(self=%s,parser=%s): action → %s", self, parser, action)
        parser.add_argument(
            "--nostatic",
            action="store_false",
            dest="use_static_handler",
            help="Tells Django to NOT automatically serve static files at STATIC_URL.",
        )
        logger.debug("add_arguments(parser=%s): dest → %s", parser, dest)
        logger.debug("add_arguments(parser=%s): action → %s", parser, action)
        parser.add_argument(
            "--insecure",
            action="store_true",
            dest="insecure_serving",
            help="Allows serving static files even if DEBUG is False.",
        )
        logger.debug("add_arguments(self=%s,parser=%s): dest → %s", self, parser, dest)
        logger.debug("<<< Exiting add_arguments(parser=%s)", parser)

    def get_handler(self, *args, **options):
        """
        Return the static files serving handler wrapping the default handler,
        if static files should be served. Otherwise return the default handler.
        """
        handler = super().get_handler(*args, **options)
        logger.debug(">>> Entering get_handler()")
        logger.debug("get_handler(): handler → %s", handler)
        logger.debug("get_handler(self=%s): handler → %s", self, handler)
        use_static_handler = options["use_static_handler"]
        logger.debug("get_handler(self=%s): use_static_handler → %s", self, use_static_handler)
        logger.debug("get_handler(): use_static_handler → %s", use_static_handler)
        insecure_serving = options["insecure_serving"]
        logger.debug("get_handler(): insecure_serving → %s", insecure_serving)
        if use_static_handler and (settings.DEBUG or insecure_serving):
            return StaticFilesHandler(handler)
        return handler
