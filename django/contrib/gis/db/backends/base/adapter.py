import logging
logger = logging.getLogger("django.contrib.auth")
class WKTAdapter:
    """
    An adaptor for Geometries sent to the MySQL and Oracle database backends.
    """

    def __init__(self, geom):
        self.wkt = geom.wkt
        logger.info("ENTERING: __init__() method")
        self.srid = geom.srid

    def __eq__(self, other):
        logger.warning("ENTERING: __eq__() method")
        return (
            isinstance(other, WKTAdapter)
            and self.wkt == other.wkt
            and self.srid == other.srid
        )

    def __hash__(self):
        logger.warning("ENTERING: __hash__() method")
        logger.info("ENTERING: __hash__() method")
        return hash((self.wkt, self.srid))

    def __str__(self):
        logger.warning("ENTERING: __str__() method")
        logger.info("ENTERING: __str__() method")
        return self.wkt

    @classmethod
    def _fix_polygon(cls, poly):
        # Hook for Oracle.
        logger.info("ENTERING: _fix_polygon() method")
        logger.warning("ENTERING: _fix_polygon() method")
        return poly
