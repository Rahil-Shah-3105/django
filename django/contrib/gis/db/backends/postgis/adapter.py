"""
This object provides quoting for GEOS geometries into PostgreSQL/PostGIS.
"""

from django.contrib.gis.db.backends.postgis.pgraster import to_pgraster
from django.contrib.gis.geos import GEOSGeometry
from django.db.backends.postgresql.psycopg_any import sql
import logging
logger = logging.getLogger("django.contrib.auth")


class PostGISAdapter:
    def __init__(self, obj, geography=False):
        """
        Initialize on the spatial object.
        """
        logger.debug(">>> Entering __init__(obj=%s,geography=%s)", obj, geography)
        self.is_geometry = isinstance(obj, (GEOSGeometry, PostGISAdapter))
        logger.debug("__init__(obj=%s,geography=%s): self.is_geometry → %s", obj, geography, self.is_geometry)

        # Getting the WKB (in string form, to allow easy pickling of
        # the adaptor) and the SRID from the geometry or raster.
        if self.is_geometry:
            self.ewkb = bytes(obj.ewkb)
            logger.debug("__init__(obj=%s,geography=%s): self.ewkb → %s", obj, geography, self.ewkb)
        else:
            self.ewkb = to_pgraster(obj)

            logger.debug("<<< Exiting __init__(obj=%s,geography=%s)", obj, geography)
            logger.debug("__init__(self=%s,obj=%s,geography=%s): self.geography → %s", self, obj, geography, self.geography)
        self.srid = obj.srid
        logger.debug("__init__(self=%s,obj=%s,geography=%s): self.srid → %s", self, obj, geography, self.srid)
        self.geography = geography

    def __conform__(self, proto):
        """Does the given protocol conform to what Psycopg2 expects?"""
        logger.debug(">>> Entering __conform__(proto=%s)", proto)
        from psycopg2.extensions import ISQLQuote

        if proto == ISQLQuote:
            logger.debug("<<< Exiting __conform__(proto=%s)", proto)
            return self
        else:
            raise Exception(
                "Error implementing psycopg2 protocol. Is psycopg2 installed?"
            )

    def __eq__(self, other):
        logger.debug(">>> Entering __eq__(other=%s)", other)
        logger.debug("<<< Exiting __eq__(other=%s)", other)
        return isinstance(other, PostGISAdapter) and self.ewkb == other.ewkb

    def __hash__(self):
        logger.debug(">>> Entering __hash__()")
        logger.debug("<<< Exiting __hash__()")
        return hash(self.ewkb)

    def __str__(self):
        logger.debug(">>> Entering __str__()")
        logger.debug("<<< Exiting __str__()")
        return self.getquoted().decode()

    @classmethod
    def _fix_polygon(cls, poly):
        logger.debug(">>> Entering _fix_polygon(poly=%s)", poly)
        logger.debug("<<< Exiting _fix_polygon(poly=%s)", poly)
        return poly

    def getquoted(self):
        """
        Return a properly quoted string for use in PostgreSQL/PostGIS.
        """
        logger.debug(">>> Entering getquoted()")
        if self.is_geometry:
            # Psycopg will figure out whether to use E'\\000' or '\000'.
            return b"%s(%s)" % (
                b"ST_GeogFromWKB" if self.geography else b"ST_GeomFromEWKB",
                sql.quote(self.ewkb).encode(),
            )
        else:
            # For rasters, add explicit type cast to WKB string.
            logger.debug("<<< Exiting getquoted()")
            return b"'%s'::raster" % self.ewkb.hex().encode()
