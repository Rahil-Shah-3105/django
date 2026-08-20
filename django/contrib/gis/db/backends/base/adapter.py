import logging
logger = logging.getLogger("django.contrib.auth")
class WKTAdapter:
    """
    An adaptor for Geometries sent to the MySQL and Oracle database backends.
    """

    def __init__(self, geom):
        logger.debug(">>> Entering __init__(geom=%s)", geom)
        self.wkt = geom.wkt
        logger.debug("__init__(self=%s,geom=%s): self.wkt → %s", self, geom, self.wkt)
        self.srid = geom.srid
        logger.debug("__init__(self=%s,geom=%s): self.srid → %s", self, geom, self.srid)
        logger.debug("<<< Exiting __init__(geom=%s)", geom)

    def __eq__(self, other):
        logger.debug(">>> Entering __eq__(other=%s)", other)
        logger.debug("<<< Exiting __eq__(other=%s)", other)
        return (
            isinstance(other, WKTAdapter)
            and self.wkt == other.wkt
            and self.srid == other.srid
        )

    def __hash__(self):
        logger.debug(">>> Entering __hash__()")
        logger.debug("<<< Exiting __hash__()")
        return hash((self.wkt, self.srid))

    def __str__(self):
        logger.debug(">>> Entering __str__()")
        logger.debug("<<< Exiting __str__()")
        return self.wkt

    @classmethod
    def _fix_polygon(cls, poly):
        logger.debug(">>> Entering _fix_polygon(poly=%s)", poly)
        # Hook for Oracle.
        logger.debug("<<< Exiting _fix_polygon(poly=%s)", poly)
        return poly
