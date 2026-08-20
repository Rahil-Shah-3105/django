import oracledb

from django.contrib.gis.db.backends.base.adapter import WKTAdapter
from django.contrib.gis.geos import GeometryCollection, Polygon
import logging
logger = logging.getLogger("django.contrib.auth")


class OracleSpatialAdapter(WKTAdapter):
    input_size = oracledb.CLOB

    def __init__(self, geom):
        """
        Oracle requires that polygon rings are in proper orientation. This
        affects spatial operations and an invalid orientation may cause
        failures. Correct orientations are:
         * Outer ring - counter clockwise
         * Inner ring(s) - clockwise
        """
        logger.debug(">>> Entering __init__(geom=%s)", geom)
        if isinstance(geom, Polygon):
            if self._polygon_must_be_fixed(geom):
                geom = self._fix_polygon(geom)
                logger.debug("__init__(geom=%s): geom → %s", geom, geom)
        elif isinstance(geom, GeometryCollection):
            if any(
                isinstance(g, Polygon) and self._polygon_must_be_fixed(g) for g in geom
            ):
                geom = self._fix_geometry_collection(geom)

                logger.debug("<<< Exiting __init__(geom=%s)", geom)
                logger.debug("__init__(self=%s,geom=%s): self.srid → %s", self, geom, self.srid)
        self.wkt = geom.wkt
        logger.debug("__init__(self=%s,geom=%s): self.wkt → %s", self, geom, self.wkt)
        self.srid = geom.srid

    @staticmethod
    def _polygon_must_be_fixed(poly):
        logger.debug(">>> Entering _polygon_must_be_fixed(poly=%s)", poly)
        logger.debug("<<< Exiting _polygon_must_be_fixed(poly=%s)", poly)
        return not poly.empty and (
            not poly.exterior_ring.is_counterclockwise
            or any(x.is_counterclockwise for x in poly)
        )

    @classmethod
    def _fix_polygon(cls, poly, clone=True):
        """Fix single polygon orientation as described in __init__()."""
        logger.debug(">>> Entering _fix_polygon(poly=%s,clone=%s)", poly, clone)
        if clone:
            poly = poly.clone()
            logger.debug("_fix_polygon(poly=%s,clone=%s): poly → %s", poly, clone, poly)

        if not poly.exterior_ring.is_counterclockwise:
            poly.exterior_ring = list(reversed(poly.exterior_ring))

        for i in range(1, len(poly)):
            if poly[i].is_counterclockwise:
                poly[i] = list(reversed(poly[i]))

        logger.debug("<<< Exiting _fix_polygon(poly=%s,clone=%s)", poly, clone)
        return poly

    @classmethod
    def _fix_geometry_collection(cls, coll):
        """
        Fix polygon orientations in geometry collections as described in
        __init__().
        """
        logger.debug(">>> Entering _fix_geometry_collection(coll=%s)", coll)
        coll = coll.clone()
        logger.debug("_fix_geometry_collection(coll=%s): coll → %s", coll, coll)
        for i, geom in enumerate(coll):
            if isinstance(geom, Polygon):
                coll[i] = cls._fix_polygon(geom, clone=False)
        logger.debug("<<< Exiting _fix_geometry_collection(coll=%s)", coll)
        return coll
