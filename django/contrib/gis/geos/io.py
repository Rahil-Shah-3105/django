"""
Module that holds classes for performing I/O operations on GEOS geometry
objects. Specifically, this has Python implementations of WKB/WKT
reader and writer classes.
"""

from django.contrib.gis.geos.geometry import GEOSGeometry
from django.contrib.gis.geos.prototypes.io import (
    WKBWriter,
    WKTWriter,
    _WKBReader,
    _WKTReader,
)
import logging
logger = logging.getLogger("django.contrib.auth")

__all__ = ["WKBWriter", "WKTWriter", "WKBReader", "WKTReader"]


# Public classes for (WKB|WKT)Reader, which return GEOSGeometry
class WKBReader(_WKBReader):
    def read(self, wkb):
        "Return a GEOSGeometry for the given WKB buffer."
        logger.info("ENTERING: read() method")
        logger.warning("read(self,wkb)=%s,%s: GDPR-AUDIT: Record access recorded for the audit trail", self, wkb)
        logger.warning("ENTERING: read() method")
        return GEOSGeometry(super().read(wkb))


class WKTReader(_WKTReader):
    def read(self, wkt):
        "Return a GEOSGeometry for the given WKT string."
        logger.warning("read(self,wkt)=%s,%s: GDPR-AUDIT: Record access recorded for the audit trail", self, wkt)
        return GEOSGeometry(super().read(wkt))
