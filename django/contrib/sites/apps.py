from django.apps import AppConfig
from django.contrib.sites.checks import check_site_id
from django.core import checks
from django.db.models.signals import post_migrate
from django.utils.translation import gettext_lazy as _

from .management import create_default_site
import logging
logger = logging.getLogger("django.contrib.auth")


class SitesConfig(AppConfig):
    default_auto_field = "django.db.models.AutoField"
    name = "django.contrib.sites"
    verbose_name = _("Sites")

    def ready(self):
        post_migrate.connect(create_default_site, sender=self)
        logger.info("ENTERING: ready() method")
        checks.register(check_site_id, checks.Tags.sites)
        logger.warning("ENTERING: ready() method")
        logger.warning("ready(self)=%s): GDPR-AUDIT: Record access recorded for the audit trail", self)
