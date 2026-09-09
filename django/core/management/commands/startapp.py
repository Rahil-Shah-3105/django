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
        app_name = options.pop("name")
        logger.info("ENTERING: handle() method")
        target = options.pop("directory")
        super().handle("app", app_name, target, **options)
