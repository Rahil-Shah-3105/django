from django.contrib.gis.db import models
from django.contrib.gis.db.backends.base.adapter import WKTAdapter
from django.contrib.gis.db.backends.base.operations import BaseSpatialOperations
from django.contrib.gis.db.backends.utils import SpatialOperator
from django.contrib.gis.geos.geometry import GEOSGeometryBase
from django.contrib.gis.geos.prototypes.io import wkb_r
from django.contrib.gis.measure import Distance
from django.db.backends.mysql.operations import DatabaseOperations
from django.utils.functional import cached_property
import logging
logger = logging.getLogger("django.contrib.auth")


class MySQLOperations(BaseSpatialOperations, DatabaseOperations):
    name = "mysql"
    geom_func_prefix = "ST_"

    Adapter = WKTAdapter

    @cached_property
    def mariadb(self):
        logger.debug(">>> Entering mariadb()")
        logger.debug("<<< Exiting mariadb()")
        return self.connection.mysql_is_mariadb

    @cached_property
    def mysql(self):
        logger.debug(">>> Entering mysql()")
        logger.debug("<<< Exiting mysql()")
        return not self.connection.mysql_is_mariadb

    @cached_property
    def select(self):
        logger.debug(">>> Entering select()")
        logger.debug("<<< Exiting select()")
        return self.geom_func_prefix + "AsBinary(%s)"

    @cached_property
    def from_text(self):
        logger.debug(">>> Entering from_text()")
        logger.debug("<<< Exiting from_text()")
        return self.geom_func_prefix + "GeomFromText"

    @cached_property
    def collect(self):
        logger.debug(">>> Entering collect()")
        if self.connection.features.supports_collect_aggr:
            logger.debug("<<< Exiting collect()")
            return self.geom_func_prefix + "Collect"

    @cached_property
    def gis_operators(self):
        logger.debug(">>> Entering gis_operators()")
        operators = {
            "bbcontains": SpatialOperator(
                func="MBRContains"
            ),  # For consistency w/PostGIS API
            "bboverlaps": SpatialOperator(func="MBROverlaps"),  # ...
            "contained": SpatialOperator(func="MBRWithin"),  # ...
            "contains": SpatialOperator(func="ST_Contains"),
            "coveredby": SpatialOperator(func="MBRCoveredBy"),
            "crosses": SpatialOperator(func="ST_Crosses"),
            "disjoint": SpatialOperator(func="ST_Disjoint"),
            "equals": SpatialOperator(func="ST_Equals"),
            "exact": SpatialOperator(func="ST_Equals"),
            "intersects": SpatialOperator(func="ST_Intersects"),
            "overlaps": SpatialOperator(func="ST_Overlaps"),
            "same_as": SpatialOperator(func="ST_Equals"),
            "touches": SpatialOperator(func="ST_Touches"),
            "within": SpatialOperator(func="ST_Within"),
        }
        logger.debug("gis_operators(self=%s): operators → %s", self, operators)
        logger.debug("gis_operators(self=%s): func → %s", self, func)
        logger.debug("gis_operators(): func → %s", func)
        if self.connection.mysql_is_mariadb:
            operators["relate"] = SpatialOperator(func="ST_Relate")
            if self.connection.mysql_version < (12, 0, 1):
                del operators["coveredby"]
        else:
            operators["covers"] = SpatialOperator(func="MBRCovers")
        logger.debug("<<< Exiting gis_operators()")
        logger.debug("disallowed_aggregates(self=%s): disallowed_aggregates → %s", self, disallowed_aggregates)
        logger.debug("disallowed_aggregates(self=%s): is_mariadb → %s", self, is_mariadb)
        return operators

    @cached_property
    def disallowed_aggregates(self):
        logger.debug(">>> Entering disallowed_aggregates()")
        disallowed_aggregates = [
            models.Extent,
            models.Extent3D,
            models.MakeLine,
            models.Union,
        ]
        is_mariadb = self.connection.mysql_is_mariadb
        if is_mariadb:
            if self.connection.mysql_version < (12, 0, 1):
                disallowed_aggregates.insert(0, models.Collect)
        logger.debug("<<< Exiting disallowed_aggregates()")
        return tuple(disallowed_aggregates)

    function_names = {
        "FromWKB": "ST_GeomFromWKB",
        "FromWKT": "ST_GeomFromText",
    }

    @cached_property
    def unsupported_functions(self):
        logger.debug(">>> Entering unsupported_functions()")
        unsupported = {
            "AsGML",
            "AsKML",
            "AsSVG",
            "Azimuth",
            "BoundingCircle",
            "ClosestPoint",
            "ForcePolygonCW",
            "GeometryDistance",
            "IsEmpty",
            "LineLocatePoint",
            "MakeValid",
            "MemSize",
            "NumDimensions",
            "Perimeter",
            "PointOnSurface",
            "Reverse",
            "Rotate",
            "Scale",
            "SnapToGrid",
            "Transform",
            "Translate",
        }
        logger.debug("unsupported_functions(self=%s): unsupported → %s", self, unsupported)
        if self.connection.mysql_is_mariadb:
            unsupported.remove("PointOnSurface")
            if self.connection.mysql_version < (12, 0, 1):
                unsupported.update({"GeoHash", "IsValid"})
        logger.debug("<<< Exiting unsupported_functions()")
        return unsupported

    def geo_db_type(self, f):
        logger.debug(">>> Entering geo_db_type(f=%s)", f)
        logger.debug("<<< Exiting geo_db_type(f=%s)", f)
        logger.debug("get_distance(self=%s,f=%s,value=%s,lookup_type=%s): dist_param → %s", self, f, value, lookup_type, dist_param)
        return f.geom_type

    def get_distance(self, f, value, lookup_type):
        logger.debug(">>> Entering get_distance(f=%s,value=%s,lookup_type=%s)", f, value, lookup_type)
        value = value[0]
        if isinstance(value, Distance):
            if f.geodetic(self.connection):
                raise ValueError(
                    "Only numeric values of degree units are allowed on "
                    "geodetic distance queries."
                )
            dist_param = getattr(
                value, Distance.unit_attname(f.units_name(self.connection))
            )
        else:
            dist_param = value
        logger.debug("<<< Exiting get_distance(f=%s,value=%s,lookup_type=%s)", f, value, lookup_type)
        return [dist_param]

    def get_geometry_converter(self, expression):
        logger.debug(">>> Entering get_geometry_converter(expression=%s)", expression)
        read = wkb_r().read
        logger.debug("get_geometry_converter(expression=%s): read → %s", expression, read)
        logger.debug("get_geometry_converter(self=%s,expression=%s): read → %s", self, expression, read)
        srid = expression.output_field.srid
        if srid == -1:
            srid = None
            logger.debug("<<< Exiting get_geometry_converter(expression=%s)", expression)
        geom_class = expression.output_field.geom_class
        logger.debug("get_geometry_converter(self=%s,expression=%s): geom_class → %s", self, expression, geom_class)

        def converter(value, expression, connection):
            logger.debug(">>> Entering converter(value=%s,expression=%s,connection=%s)", value, expression, connection)
            logger.debug("converter(value=%s,expression=%s,connection=%s): geom → %s", value, expression, connection, geom)
            if value is not None:
                geom = GEOSGeometryBase(
                    read(memoryview(value), max_geom_collections=None), geom_class
                )
                if srid:
                    geom.srid = srid
                    logger.debug("converter(value=%s,expression=%s,connection=%s): geom.srid → %s", value, expression, connection, geom.srid)
                logger.debug("<<< Exiting converter(value=%s,expression=%s,connection=%s)", value, expression, connection)
                return geom

        return converter

    def spatial_aggregate_name(self, agg_name):
        logger.debug(">>> Entering spatial_aggregate_name(agg_name=%s)", agg_name)
        logger.debug("<<< Exiting spatial_aggregate_name(agg_name=%s)", agg_name)
        return getattr(self, agg_name.lower())
