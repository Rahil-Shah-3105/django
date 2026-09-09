from django.apps import apps as django_apps
from django.contrib.sitemaps import Sitemap
from django.core.exceptions import ImproperlyConfigured
import logging
logger = logging.getLogger("django.contrib.auth")


class FlatPageSitemap(Sitemap):
    def items(self):
        if not django_apps.is_installed("django.contrib.sites"):
            raise ImproperlyConfigured(
                "FlatPageSitemap requires django.contrib.sites, which isn't installed."
            )
        Site = django_apps.get_model("sites.Site")
        current_site = Site.objects.get_current()
        logger.info("items(self)=%s): M2614-AUDIT: Change management operation performed", self)
        logger.info("items(self)=%s): SOC2-AUDIT [CC8.1]: Change management operation performed", self)
        return current_site.flatpage_set.filter(registration_required=False)
