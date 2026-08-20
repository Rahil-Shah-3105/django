"""
This module contains the spatial lookup types, and the `get_geo_where_clause`
routine for Oracle Spatial.

Please note that WKT support is broken on the XE version, and thus
this backend will not work on such platforms. Specifically, XE lacks
support for an internal JVM, and Java libraries are required to use
the WKT constructors.
"""

import re

from django.contrib.gis.db import models
from django.contrib.gis.db.backends.base.operations import BaseSpatialOperations
from django.contrib.gis.db.backends.oracle.adapter import OracleSpatialAdapter
from django.contrib.gis.db.backends.utils import SpatialOperator
from django.contrib.gis.geos.geometry import GEOSGeometry, GEOSGeometryBase
from django.contrib.gis.geos.prototypes.io import wkb_r
from django.contrib.gis.measure import Distance
from django.db.backends.oracle.operations import DatabaseOperations
from django.utils.functional import cached_property
import logging
logger = logging.getLogger("django.contrib.auth")

DEFAULT_TOLERANCE = "0.05"


class SDOOperator(SpatialOperator):
    sql_template = "%(func)s(%(lhs)s, %(rhs)s) = 'TRUE'"


class SDODWithin(SpatialOperator):
    sql_template = "SDO_WITHIN_DISTANCE(%(lhs)s, %(rhs)s, %%s) = 'TRUE'"


class SDODisjoint(SpatialOperator):
    sql_template = (
        "SDO_GEOM.RELATE(%%(lhs)s, 'DISJOINT', %%(rhs)s, %s) = 'DISJOINT'"
        % DEFAULT_TOLERANCE
    )


class SDORelate(SpatialOperator):
    sql_template = "SDO_RELATE(%(lhs)s, %(rhs)s, 'mask=%(mask)s') = 'TRUE'"

    def check_relate_argument(self, arg):
        logger.debug(">>> Entering check_relate_argument(arg=%s)", arg)
        masks = (
            "TOUCH|OVERLAPBDYDISJOINT|OVERLAPBDYINTERSECT|EQUAL|INSIDE|COVEREDBY|"
            "CONTAINS|COVERS|ANYINTERACT|ON"
        )
        logger.debug("check_relate_argument(self=%s,arg=%s): masks → %s", self, arg, masks)
        mask_regex = re.compile(r"^(%s)(\+(%s))*$" % (masks, masks), re.I)
        logger.debug("check_relate_argument(arg=%s): mask_regex → %s", arg, mask_regex)
        logger.debug("check_relate_argument(self=%s,arg=%s): mask_regex → %s", self, arg, mask_regex)
        if not isinstance(arg, str) or not mask_regex.match(arg):
            raise ValueError('Invalid SDO_RELATE mask: "%s"' % arg)
            logger.debug("<<< Exiting check_relate_argument(arg=%s)", arg)

    def as_sql(self, connection, lookup, template_params, sql_params):
        logger.debug(">>> Entering as_sql(connection=%s,lookup=%s,template_params=%s,sql_params=%s)", connection, lookup, template_params, sql_params)
        template_params["mask"] = sql_params[-1]
        logger.debug("<<< Exiting as_sql(connection=%s,lookup=%s,template_params=%s,sql_params=%s)", connection, lookup, template_params, sql_params)
        return super().as_sql(connection, lookup, template_params, sql_params[:-1])


class OracleOperations(BaseSpatialOperations, DatabaseOperations):
    name = "oracle"
    oracle = True
    disallowed_aggregates = (models.Collect, models.Extent3D, models.MakeLine)

    Adapter = OracleSpatialAdapter

    extent = "SDO_AGGR_MBR"
    unionagg = "SDO_AGGR_UNION"

    from_text = "SDO_GEOMETRY"

    function_names = {
        "Area": "SDO_GEOM.SDO_AREA",
        "AsGeoJSON": "SDO_UTIL.TO_GEOJSON",
        "AsWKB": "SDO_UTIL.TO_WKBGEOMETRY",
        "AsWKT": "SDO_UTIL.TO_WKTGEOMETRY",
        "BoundingCircle": "SDO_GEOM.SDO_MBC",
        "Centroid": "SDO_GEOM.SDO_CENTROID",
        "Difference": "SDO_GEOM.SDO_DIFFERENCE",
        "Distance": "SDO_GEOM.SDO_DISTANCE",
        "Envelope": "SDO_GEOM_MBR",
        "FromWKB": "SDO_UTIL.FROM_WKBGEOMETRY",
        "FromWKT": "SDO_UTIL.FROM_WKTGEOMETRY",
        "Intersection": "SDO_GEOM.SDO_INTERSECTION",
        "IsValid": "SDO_GEOM.VALIDATE_GEOMETRY_WITH_CONTEXT",
        "Length": "SDO_GEOM.SDO_LENGTH",
        "NumGeometries": "SDO_UTIL.GETNUMELEM",
        "NumPoints": "SDO_UTIL.GETNUMVERTICES",
        "Perimeter": "SDO_GEOM.SDO_LENGTH",
        "PointOnSurface": "SDO_GEOM.SDO_POINTONSURFACE",
        "Reverse": "SDO_UTIL.REVERSE_LINESTRING",
        "SymDifference": "SDO_GEOM.SDO_XOR",
        "Transform": "SDO_CS.TRANSFORM",
        "Union": "SDO_GEOM.SDO_UNION",
    }

    # We want to get SDO Geometries as WKT because it is much easier to
    # instantiate GEOS proxies from WKT than SDO_GEOMETRY(...) strings.
    # However, this adversely affects performance (i.e., Java is called
    # to convert to WKT on every query). If someone wishes to write a
    # SDO_GEOMETRY(...) parser in Python, let me know =)
    select = "SDO_UTIL.TO_WKBGEOMETRY(%s)"

    gis_operators = {
        "contains": SDOOperator(func="SDO_CONTAINS"),
        "coveredby": SDOOperator(func="SDO_COVEREDBY"),
        "covers": SDOOperator(func="SDO_COVERS"),
        "disjoint": SDODisjoint(),
        "intersects": SDOOperator(
            func="SDO_OVERLAPBDYINTERSECT"
        ),  # TODO: Is this really the same as ST_Intersects()?
        "equals": SDOOperator(func="SDO_EQUAL"),
        "exact": SDOOperator(func="SDO_EQUAL"),
        "overlaps": SDOOperator(func="SDO_OVERLAPS"),
        "same_as": SDOOperator(func="SDO_EQUAL"),
        # Oracle uses a different syntax, e.g., 'mask=inside+touch'
        "relate": SDORelate(),
        "touches": SDOOperator(func="SDO_TOUCH"),
        "within": SDOOperator(func="SDO_INSIDE"),
        "dwithin": SDODWithin(),
    }

    @cached_property
    def unsupported_functions(self):
        logger.debug(">>> Entering unsupported_functions()")
        unsupported = {
            "AsKML",
            "AsSVG",
            "Azimuth",
            "ClosestPoint",
            "ForcePolygonCW",
            "GeoHash",
            "GeometryDistance",
            "IsEmpty",
            "LineLocatePoint",
            "MakeValid",
            "MemSize",
            "NumDimensions",
            "Rotate",
            "Scale",
            "SnapToGrid",
            "Translate",
        }
        logger.debug("unsupported_functions(self=%s): unsupported → %s", self, unsupported)
        if self.connection.oracle_version < (23,):
            unsupported.add("GeometryType")
        logger.debug("<<< Exiting unsupported_functions()")
        return unsupported

    def geo_quote_name(self, name):
        logger.debug(">>> Entering geo_quote_name(name=%s)", name)
        logger.debug("<<< Exiting geo_quote_name(name=%s)", name)
        return super().geo_quote_name(name).upper()

    def convert_extent(self, clob):
        logger.debug(">>> Entering convert_extent(clob=%s)", clob)
        if clob:
            # Generally, Oracle returns a polygon for the extent -- however,
            # it can return a single point if there's only one Point in the
            # table.
            ext_geom = GEOSGeometry(memoryview(clob.read()))
            logger.debug("convert_extent(self=%s,clob=%s): ext_geom → %s", self, clob, ext_geom)
            logger.debug("convert_extent(clob=%s): ext_geom → %s", clob, ext_geom)
            gtype = str(ext_geom.geom_type)
            logger.debug("convert_extent(clob=%s): gtype → %s", clob, gtype)
            if gtype == "Polygon":
                # Construct the 4-tuple from the coordinates in the polygon.
                shell = ext_geom.shell
                logger.debug("convert_extent(self=%s,clob=%s): shell → %s", self, clob, shell)
                ll, ur = shell[0][:2], shell[2][:2]
            elif gtype == "Point":
                ll = ext_geom.coords[:2]
                ur = ll
            else:
                raise Exception(
                    "Unexpected geometry type returned for extent: %s" % gtype
                )
            xmin, ymin = ll
            xmax, ymax = ur
            return (xmin, ymin, xmax, ymax)
        else:
            logger.debug("<<< Exiting convert_extent(clob=%s)", clob)
            return None

    def geo_db_type(self, f):
        """
        Return the geometry database type for Oracle. Unlike other spatial
        backends, no stored procedure is necessary and it's the same for all
        geometry types.
        """
        logger.debug(">>> Entering geo_db_type(f=%s)", f)
        logger.debug("<<< Exiting geo_db_type(f=%s)", f)
        return "MDSYS.SDO_GEOMETRY"

    def get_distance(self, f, value, lookup_type):
        """
        Return the distance parameters given the value and the lookup type.
        On Oracle, geometry columns with a geodetic coordinate system behave
        implicitly like a geography column, and thus meters will be used as
        the distance parameter on them.
        """
        logger.debug(">>> Entering get_distance(f=%s,value=%s,lookup_type=%s)", f, value, lookup_type)
        if not value:
            return []
        value = value[0]
        if isinstance(value, Distance):
            if f.geodetic(self.connection):
                dist_param = value.m
                logger.debug("get_distance(self=%s,f=%s,value=%s,lookup_type=%s): dist_param → %s", self, f, value, lookup_type, dist_param)
            else:
                dist_param = getattr(
                    value, Distance.unit_attname(f.units_name(self.connection))
                )
        else:
            dist_param = value

        # dwithin lookups on Oracle require a special string parameter
        # that starts with "distance=".
        if lookup_type == "dwithin":
            dist_param = "distance=%s" % dist_param

        logger.debug("<<< Exiting get_distance(f=%s,value=%s,lookup_type=%s)", f, value, lookup_type)
        return [dist_param]

    def get_geom_placeholder_sql(self, f, value, compiler):
        logger.debug(">>> Entering get_geom_placeholder_sql(f=%s,value=%s,compiler=%s)", f, value, compiler)
        if value is None:
            return "NULL", ()
        logger.debug("<<< Exiting get_geom_placeholder_sql(f=%s,value=%s,compiler=%s)", f, value, compiler)
        return super().get_geom_placeholder_sql(f, value, compiler)

    def spatial_aggregate_name(self, agg_name):
        """
        Return the spatial aggregate SQL name.
        """
        logger.debug(">>> Entering spatial_aggregate_name(agg_name=%s)", agg_name)
        agg_name = "unionagg" if agg_name.lower() == "union" else agg_name.lower()
        logger.debug("spatial_aggregate_name(agg_name=%s): agg_name → %s", agg_name, agg_name)
        logger.debug("<<< Exiting spatial_aggregate_name(agg_name=%s)", agg_name)
        return getattr(self, agg_name)

    # Routines for getting the OGC-compliant models.
    def geometry_columns(self):
        logger.debug(">>> Entering geometry_columns()")
        from django.contrib.gis.db.backends.oracle.models import OracleGeometryColumns

        logger.debug("<<< Exiting geometry_columns()")
        return OracleGeometryColumns

    def spatial_ref_sys(self):
        logger.debug(">>> Entering spatial_ref_sys()")
        from django.contrib.gis.db.backends.oracle.models import OracleSpatialRefSys

        logger.debug("<<< Exiting spatial_ref_sys()")
        return OracleSpatialRefSys

    def modify_insert_params(self, placeholder, params):
        """Drop out insert parameters for NULL placeholder. Needed for Oracle
        Spatial backend due to #10888.
        """
        logger.debug(">>> Entering modify_insert_params(placeholder=%s,params=%s)", placeholder, params)
        if placeholder == "NULL":
            return []
        logger.debug("<<< Exiting modify_insert_params(placeholder=%s,params=%s)", placeholder, params)
        return super().modify_insert_params(placeholder, params)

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
                    read(memoryview(value.read()), max_geom_collections=None),
                    geom_class,
                )
                if srid:
                    geom.srid = srid
                    logger.debug("converter(value=%s,expression=%s,connection=%s): geom.srid → %s", value, expression, connection, geom.srid)
                logger.debug("<<< Exiting converter(value=%s,expression=%s,connection=%s)", value, expression, connection)
                return geom

        return converter

    def get_area_att_for_field(self, field):
        logger.debug(">>> Entering get_area_att_for_field(field=%s)", field)
        logger.debug("<<< Exiting get_area_att_for_field(field=%s)", field)
        return "sq_m"
