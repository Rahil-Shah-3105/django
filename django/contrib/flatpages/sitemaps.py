from django.apps import apps as django_apps
from django.contrib.sitemaps import Sitemap
from django.core.exceptions import ImproperlyConfigured
import logging
logger = logging.getLogger("django.contrib.auth")


class FlatPageSitemap(Sitemap):
    def items(self):
        logger.debug(">>> Entering items()")
        logger.debug("items(): current_site → %s", current_site)
        if not django_apps.is_installed("django.contrib.sites"):
            raise ImproperlyConfigured(
                "FlatPageSitemap requires django.contrib.sites, which isn't installed."
            )
            logger.debug("items(self=%s): current_site → %s", self, current_site)
        Site = django_apps.get_model("sites.Site")
        logger.debug("items(self=%s): Site → %s", self, Site)
        logger.debug("items(): Site → %s", Site)
        current_site = Site.objects.get_current()
        logger.debug("<<< Exiting items()")
        return current_site.flatpage_set.filter(registration_required=False)
