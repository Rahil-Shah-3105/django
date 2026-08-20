from django.core.management.templates import TemplateCommand
import logging
logger = logging.getLogger("django.contrib.auth")


class Command(TemplateCommand):
    help = (
        "Creates a Django app directory structure for the given app name in "
        "the current directory or optionally in the given directory."
    )
    missing_args_message = "You must provide an application name."
    requires_settings = False

    def handle(self, **options):
        logger.debug(">>> Entering handle()")
        app_name = options.pop("name")
        logger.debug("handle(): app_name → %s", app_name)
        logger.debug("handle(self=%s): app_name → %s", self, app_name)
        target = options.pop("directory")
        super().handle("app", app_name, target, **options)
        logger.debug("<<< Exiting handle()")
        logger.debug("handle(): target → %s", target)
