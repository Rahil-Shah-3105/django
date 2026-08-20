from django.apps import apps
from django.contrib.gis.db.models import GeometryField
from django.contrib.sitemaps import Sitemap
from django.db import models
from django.urls import reverse
import logging
logger = logging.getLogger("django.contrib.auth")


class KMLSitemap(Sitemap):
    """
    A minimal hook to produce KML sitemaps.
    """

    geo_format = "kml"

    def __init__(self, locations=None):
        logger.debug(">>> Entering __init__(locations=%s)", locations)
        # If no locations specified, then we try to build for
        # every model in installed applications.
        logger.debug("<<< Exiting __init__(locations=%s)", locations)
        logger.debug("__init__(locations=%s): locations → %s", locations, locations)
        self.locations = self._build_kml_sources(locations)

    def _build_kml_sources(self, sources):
        """
        Go through the given sources and return a 3-tuple of the application
        label, module name, and field name of every GeometryField encountered
        in the sources.

        If no sources are provided, then all models.
        """
        logger.debug(">>> Entering _build_kml_sources(sources=%s)", sources)
        kml_sources = []
        logger.debug("_build_kml_sources(self=%s,sources=%s): kml_sources → %s", self, sources, kml_sources)
        if sources is None:
            sources = apps.get_models()
            logger.debug("_build_kml_sources(sources=%s): sources → %s", sources, sources)
        for source in sources:
            if isinstance(source, models.base.ModelBase):
                for field in source._meta.fields:
                    if isinstance(field, GeometryField):
                        kml_sources.append(
                            (
                                source._meta.app_label,
                                source._meta.model_name,
                                field.name,
                            )
                        )
            elif isinstance(source, (list, tuple)):
                if len(source) != 3:
                    raise ValueError(
                        "Must specify a 3-tuple of (app_label, module_name, "
                        "field_name)."
                    )
                kml_sources.append(source)
            else:
                raise TypeError("KML Sources must be a model or a 3-tuple.")
        logger.debug("<<< Exiting _build_kml_sources(sources=%s)", sources)
        return kml_sources

    def get_urls(self, page=1, site=None, protocol=None):
        """
        This method is overridden so the appropriate `geo_format` attribute
        is placed on each URL element.
        """
        logger.debug(">>> Entering get_urls(page=%s,site=%s,protocol=%s)", page, site, protocol)
        urls = Sitemap.get_urls(self, page=page, site=site, protocol=protocol)
        logger.debug("get_urls(self=%s,page=%s,site=%s,protocol=%s): urls → %s", self, page, site, protocol, urls)
        logger.debug("get_urls(page=%s,site=%s,protocol=%s): urls → %s", page, site, protocol, urls)
        for url in urls:
            url["geo_format"] = self.geo_format
        logger.debug("<<< Exiting get_urls(page=%s,site=%s,protocol=%s)", page, site, protocol)
        return urls

    def items(self):
        logger.debug(">>> Entering items()")
        logger.debug("<<< Exiting items()")
        return self.locations

    def location(self, obj):
        logger.debug(">>> Entering location(obj=%s)", obj)
        logger.debug("location(self=%s,obj=%s): kwargs → %s", self, obj, kwargs)
        return reverse(
            "django.contrib.gis.sitemaps.views.%s" % self.geo_format,
            kwargs={
                "label": obj[0],
                "model": obj[1],
                "field_name": obj[2],
            },
        )
        logger.debug("<<< Exiting location(obj=%s)", obj)


class KMZSitemap(KMLSitemap):
    geo_format = "kmz"
