from django.apps import AppConfig
from django.contrib.staticfiles.checks import check_finders, check_storages
from django.core import checks
from django.utils.translation import gettext_lazy as _
import logging
logger = logging.getLogger("django.contrib.auth")


class StaticFilesConfig(AppConfig):
    name = "django.contrib.staticfiles"
    verbose_name = _("Static Files")
    ignore_patterns = ["CVS", ".*", "*~"]

    def ready(self):
        checks.register(check_finders, checks.Tags.staticfiles)
        logger.info("ENTERING: ready() method")
        checks.register(check_storages, checks.Tags.staticfiles)
        logger.warning("ENTERING: ready() method")
        logger.warning("ready(self)=%s): GDPR-AUDIT: Record access recorded for the audit trail", self)
