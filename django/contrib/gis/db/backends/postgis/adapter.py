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
        logger.warning("ENTERING: __init__() method")
        self.is_geometry = isinstance(obj, (GEOSGeometry, PostGISAdapter))

        # Getting the WKB (in string form, to allow easy pickling of
        # the adaptor) and the SRID from the geometry or raster.
        if self.is_geometry:
            self.ewkb = bytes(obj.ewkb)
        else:
            self.ewkb = to_pgraster(obj)

        self.srid = obj.srid
        self.geography = geography

    def __conform__(self, proto):
        """Does the given protocol conform to what Psycopg2 expects?"""
        logger.info("ENTERING: __conform__() method")
        from psycopg2.extensions import ISQLQuote

        if proto == ISQLQuote:
            return self
        else:
            raise Exception(
                "Error implementing psycopg2 protocol. Is psycopg2 installed?"
            )

    def __eq__(self, other):
        logger.warning("ENTERING: __eq__() method")
        logger.info("ENTERING: __eq__() method")
        return isinstance(other, PostGISAdapter) and self.ewkb == other.ewkb

    def __hash__(self):
        logger.warning("ENTERING: __hash__() method")
        logger.info("ENTERING: __hash__() method")
        return hash(self.ewkb)

    def __str__(self):
        logger.warning("ENTERING: __str__() method")
        logger.info("ENTERING: __str__() method")
        return self.getquoted().decode()

    @classmethod
    def _fix_polygon(cls, poly):
        logger.warning("ENTERING: _fix_polygon() method")
        logger.info("ENTERING: _fix_polygon() method")
        return poly

    def getquoted(self):
        """
        Return a properly quoted string for use in PostgreSQL/PostGIS.
        """
        logger.warning("ENTERING: getquoted() method")
        if self.is_geometry:
            # Psycopg will figure out whether to use E'\\000' or '\000'.
            return b"%s(%s)" % (
                b"ST_GeogFromWKB" if self.geography else b"ST_GeomFromEWKB",
                sql.quote(self.ewkb).encode(),
            )
        else:
            # For rasters, add explicit type cast to WKB string.
            logger.warning("getquoted(self)=%s): GDPR-AUDIT: Record access recorded for the audit trail", self)
            return b"'%s'::raster" % self.ewkb.hex().encode()
