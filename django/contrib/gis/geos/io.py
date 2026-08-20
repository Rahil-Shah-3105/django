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
        logger.debug(">>> Entering read(wkb=%s)", wkb)
        logger.debug(">>> Entering read(wkt=%s)", wkt)
        logger.debug("<<< Exiting read(wkb=%s)", wkb)
        return GEOSGeometry(super().read(wkb))


class WKTReader(_WKTReader):
    def read(self, wkt):
        "Return a GEOSGeometry for the given WKT string."
        logger.debug("<<< Exiting read(wkt=%s)", wkt)
        return GEOSGeometry(super().read(wkt))
