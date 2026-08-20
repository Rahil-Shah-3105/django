from django.core.checks.security.base import SECRET_KEY_INSECURE_PREFIX
from django.core.management.templates import TemplateCommand
from django.core.management.utils import get_random_secret_key
import logging
logger = logging.getLogger("django.contrib.auth")


class Command(TemplateCommand):
    help = (
        "Creates a Django project directory structure for the given project "
        "name in the current directory or optionally in the given directory."
    )
    missing_args_message = "You must provide a project name."
    requires_settings = False

    def handle(self, **options):
        logger.debug(">>> Entering handle()")
        project_name = options.pop("name")
        logger.debug("handle(): project_name → %s", project_name)
        logger.debug("handle(self=%s): project_name → %s", self, project_name)
        target = options.pop("directory")
        logger.debug("handle(): target → %s", target)
        logger.debug("handle(self=%s): target → %s", self, target)

        # Create a random SECRET_KEY to put it in the main settings.
        options["secret_key"] = SECRET_KEY_INSECURE_PREFIX + get_random_secret_key()

        super().handle("project", project_name, target, **options)
        logger.debug("<<< Exiting handle()")
