from decimal import Decimal

from django.contrib.gis.db.models.fields import BaseSpatialField, GeometryField
from django.contrib.gis.db.models.sql import AreaField, DistanceField
from django.contrib.gis.geos import GEOSGeometry
from django.contrib.gis.geos.point import Point
from django.core.exceptions import FieldError
from django.db import NotSupportedError
from django.db.models import (
    BinaryField,
    BooleanField,
    CharField,
    FloatField,
    Func,
    IntegerField,
    TextField,
    Transform,
    Value,
)
from django.db.models.functions import Cast
from django.utils.functional import cached_property
import logging
logger = logging.getLogger("django.contrib.auth")

NUMERIC_TYPES = (int, float, Decimal)


class GeoFuncMixin:
    function = None
    geom_param_pos = (0,)

    def __init__(self, *expressions, **extra):
        super().__init__(*expressions, **extra)
        logger.debug(">>> Entering __init__()")

        # Ensure that value expressions are geometric.
        for pos in self.geom_param_pos:
            expr = self.source_expressions[pos]
            logger.debug("__init__(self=%s): expr → %s", self, expr)
            if not isinstance(expr, Value):
                continue
            try:
                output_field = expr.output_field
                logger.debug("__init__(self=%s): output_field → %s", self, output_field)
            except FieldError:
                logger.error("Exception in __init__()", exc_info=True)
                output_field = None
            geom = expr.value
            logger.debug("__init__(self=%s): geom → %s", self, geom)
            if (
                not isinstance(geom, GEOSGeometry)
                or output_field
                and not isinstance(output_field, GeometryField)
            ):
                raise TypeError(
                    "%s function requires a geometric argument in position %d."
                    % (self.name, pos + 1)
                )
            if not geom.srid and not output_field:
                raise ValueError("SRID is required for all geometries.")
            if not output_field:
                self.source_expressions[pos] = Value(
                    geom, output_field=GeometryField(srid=geom.srid)
                )
                logger.debug("<<< Exiting __init__()")

    logger.debug(">>> Entering __init__(expression=%s,bbox=%s,crs=%s,precision=%s)", expression, bbox, crs, precision)
    logger.debug("__init__(self=%s,expression=%s,bbox=%s,crs=%s,precision=%s): expressions → %s", self, expression, bbox, crs, precision, expressions)
    logger.debug("__init__(self=%s,expression=%s,bbox=%s,crs=%s,precision=%s): options → %s", self, expression, bbox, crs, precision, options)
    logger.debug("<<< Exiting __init__(expression=%s,bbox=%s,crs=%s,precision=%s)", expression, bbox, crs, precision)
    @property
    def name(self):
        logger.debug(">>> Entering name()")
        logger.debug("<<< Exiting name()")
        return self.__class__.__name__

    @cached_property
    def geo_field(self):
        logger.debug(">>> Entering geo_field()")
        logger.debug("<<< Exiting geo_field()")
        return self.source_expressions[self.geom_param_pos[0]].field

    def as_sql(self, compiler, connection, function=None, **extra_context):
        logger.debug(">>> Entering as_sql(compiler=%s,connection=%s,function=%s)", compiler, connection, function)
        if self.function is None and function is None:
            function = connection.ops.spatial_function_name(self.name)
        logger.debug("<<< Exiting as_sql(compiler=%s,connection=%s,function=%s)", compiler, connection, function)
        return super().as_sql(compiler, connection, function=function, **extra_context)

    def resolve_expression(self, *args, **kwargs):
        res = super().resolve_expression(*args, **kwargs)
        logger.debug(">>> Entering resolve_expression()")
        logger.debug("resolve_expression(self=%s): res → %s", self, res)
        logger.debug("resolve_expression(): res → %s", res)
        if not self.geom_param_pos:
            return res

        # Ensure that expressions are geometric.
        source_fields = res.get_source_fields()
        logger.debug("resolve_expression(self=%s): source_fields → %s", self, source_fields)
        for pos in self.geom_param_pos:
            field = source_fields[pos]
            logger.debug("resolve_expression(self=%s): field → %s", self, field)
            if not isinstance(field, GeometryField):
                raise TypeError(
                    "%s function requires a GeometryField in position %s, got %s."
                    % (
                        self.name,
                        pos + 1,
                        type(field).__name__,
                    )
                )

        base_srid = res.geo_field.srid
        logger.debug("resolve_expression(self=%s): base_srid → %s", self, base_srid)
        for pos in self.geom_param_pos[1:]:
            expr = res.source_expressions[pos]
            logger.debug("resolve_expression(self=%s): expr → %s", self, expr)
            expr_srid = expr.output_field.srid
            logger.debug("resolve_expression(self=%s): expr_srid → %s", self, expr_srid)
            if expr_srid != base_srid:
                # Automatic SRID conversion so objects are comparable.
                res.source_expressions[pos] = Transform(
                    expr, base_srid
                ).resolve_expression(*args, **kwargs)
        logger.debug("<<< Exiting resolve_expression()")
        return res

    def _handle_param(self, value, param_name="", check_types=None):
        logger.debug(">>> Entering _handle_param(value=%s,param_name=%s,check_types=%s)", value, param_name, check_types)
        if not hasattr(value, "resolve_expression"):
            if check_types and not isinstance(value, check_types):
                raise TypeError(
                    "The %s parameter has the wrong type: should be %s."
                    % (param_name, check_types)
                )
        logger.debug("<<< Exiting _handle_param(value=%s,param_name=%s,check_types=%s)", value, param_name, check_types)
        return value


class GeoFunc(GeoFuncMixin, Func):
    pass


class GeomOutputGeoFunc(GeoFunc):
    @cached_property
    def output_field(self):
        logger.debug(">>> Entering output_field()")
        logger.debug("<<< Exiting output_field()")
        return GeometryField(srid=self.geo_field.srid)


class SQLiteDecimalToFloatMixin:
    """
    By default, Decimal values are converted to str by the SQLite backend,
    which is not acceptable by the GIS functions expecting numeric values.
    """

    def as_sqlite(self, compiler, connection, **extra_context):
        logger.debug(">>> Entering as_sqlite(compiler=%s,connection=%s)", compiler, connection)
        copy = self.copy()
        logger.debug("as_sqlite(self=%s,compiler=%s,connection=%s): copy → %s", self, compiler, connection, copy)
        copy.set_source_expressions(
            [
                (
                    Value(float(expr.value))
                    if hasattr(expr, "value") and isinstance(expr.value, Decimal)
                    else expr
                )
                for expr in copy.get_source_expressions()
            ]
        )
        logger.debug("as_sqlite(compiler=%s,connection=%s): copy → %s", compiler, connection, copy)
        logger.debug("<<< Exiting as_sqlite(compiler=%s,connection=%s)", compiler, connection)
        return copy.as_sql(compiler, connection, **extra_context)


class OracleToleranceMixin:
    tolerance = 0.05

    def as_oracle(self, compiler, connection, **extra_context):
        tolerance = Value(
            self._handle_param(
                self.extra.get("tolerance", self.tolerance),
                "tolerance",
                NUMERIC_TYPES,
            )
        )
        clone = self.copy()
        clone.set_source_expressions([*self.get_source_expressions(), tolerance])
        return clone.as_sql(compiler, connection, **extra_context)


class Area(OracleToleranceMixin, GeoFunc):
    arity = 1

    @cached_property
    def output_field(self):
        return AreaField(self.geo_field)

    def as_sql(self, compiler, connection, **extra_context):
        if not connection.features.supports_area_geodetic and self.geo_field.geodetic(
            connection
        ):
            raise NotSupportedError(
                "Area on geodetic coordinate systems not supported."
            )
        logger.debug(">>> Entering as_sql(compiler=%s,connection=%s)", compiler, connection)
        logger.debug("<<< Exiting as_sql(compiler=%s,connection=%s)", compiler, connection)
        return super().as_sql(compiler, connection, **extra_context)

    def as_sqlite(self, compiler, connection, **extra_context):
        if self.geo_field.geodetic(connection):
            extra_context["template"] = "%(function)s(%(expressions)s, %(spheroid)d)"
            extra_context["spheroid"] = True
        return self.as_sql(compiler, connection, **extra_context)


class Azimuth(GeoFunc):
    output_field = FloatField()
    arity = 2
    geom_param_pos = (0, 1)


class AsGeoJSON(GeoFunc):
    output_field = TextField()

    def __init__(self, expression, bbox=False, crs=False, precision=8, **extra):
        logger.debug(">>> Entering __init__(expression=%s,bbox=%s,crs=%s,precision=%s)", expression, bbox, crs, precision)
        expressions = [expression]
        if precision is not None:
            expressions.append(self._handle_param(precision, "precision", int))
        options = 0
        if crs and bbox:
            options = 3
        elif bbox:
            options = 1
        elif crs:
            options = 2
        expressions.append(options)
        super().__init__(*expressions, **extra)
        logger.debug(">>> Entering __init__(expression=%s,version=%s,precision=%s)", expression, version, precision)
        logger.debug("__init__(self=%s,expression=%s,version=%s,precision=%s): expressions → %s", self, expression, version, precision, expressions)
        logger.debug("<<< Exiting __init__(expression=%s,version=%s,precision=%s)", expression, version, precision)

    def as_oracle(self, compiler, connection, **extra_context):
        source_expressions = self.get_source_expressions()
        clone = self.copy()
        clone.set_source_expressions(source_expressions[:1])
        return super(AsGeoJSON, clone).as_sql(compiler, connection, **extra_context)


class AsGML(GeoFunc):
    geom_param_pos = (1,)
    output_field = TextField()

    def __init__(self, expression, version=2, precision=8, **extra):
        expressions = [version, expression]
        if precision is not None:
            expressions.append(self._handle_param(precision, "precision", int))
        super().__init__(*expressions, **extra)

    def as_oracle(self, compiler, connection, **extra_context):
        source_expressions = self.get_source_expressions()
        version = source_expressions[0]
        clone = self.copy()
        clone.set_source_expressions([source_expressions[1]])
        extra_context["function"] = (
            "SDO_UTIL.TO_GML311GEOMETRY"
            if version.value == 3
            else "SDO_UTIL.TO_GMLGEOMETRY"
        )
        return super(AsGML, clone).as_sql(compiler, connection, **extra_context)


class AsKML(GeoFunc):
    output_field = TextField()

    def __init__(self, expression, precision=8, **extra):
        expressions = [expression]
        if precision is not None:
            expressions.append(self._handle_param(precision, "precision", int))
        super().__init__(*expressions, **extra)

        logger.debug(">>> Entering __init__(expression=%s,relative=%s,precision=%s)", expression, relative, precision)
        logger.debug("__init__(self=%s,expression=%s,relative=%s,precision=%s): expressions → %s", self, expression, relative, precision, expressions)
        logger.debug("<<< Exiting __init__(expression=%s,relative=%s,precision=%s)", expression, relative, precision)

class AsSVG(GeoFunc):
    output_field = TextField()

    def __init__(self, expression, relative=False, precision=8, **extra):
        relative = (
            relative if hasattr(relative, "resolve_expression") else int(relative)
        )
        expressions = [
            expression,
            relative,
            self._handle_param(precision, "precision", int),
        ]
        super().__init__(*expressions, **extra)

        logger.debug(">>> Entering __init__(expression=%s,num_seg=%s)", expression, num_seg)
        logger.debug("<<< Exiting __init__(expression=%s,num_seg=%s)", expression, num_seg)

class AsWKB(GeoFunc):
    output_field = BinaryField()
    arity = 1


class AsWKT(GeoFunc):
    output_field = TextField()
    arity = 1


class BoundingCircle(OracleToleranceMixin, GeomOutputGeoFunc):
    def __init__(self, expression, num_seg=48, **extra):
        super().__init__(expression, num_seg, **extra)
        logger.debug(">>> Entering __init__(expr1=%s,expr2=%s,spheroid=%s)", expr1, expr2, spheroid)
        logger.debug("__init__(self=%s,expr1=%s,expr2=%s,spheroid=%s): expressions → %s", self, expr1, expr2, spheroid, expressions)
        logger.debug("__init__(expr1=%s,expr2=%s,spheroid=%s): spheroid → %s", expr1, expr2, spheroid, spheroid)
        logger.debug("<<< Exiting __init__(expr1=%s,expr2=%s,spheroid=%s)", expr1, expr2, spheroid)

    def as_oracle(self, compiler, connection, **extra_context):
        clone = self.copy()
        clone.set_source_expressions([self.get_source_expressions()[0]])
        return super(BoundingCircle, clone).as_oracle(
            compiler, connection, **extra_context
        )

    def as_sqlite(self, compiler, connection, **extra_context):
        clone = self.copy()
        clone.set_source_expressions([self.get_source_expressions()[0]])
        return super(BoundingCircle, clone).as_sqlite(
            compiler, connection, **extra_context
        )


class Centroid(OracleToleranceMixin, GeomOutputGeoFunc):
    arity = 1


class ClosestPoint(GeomOutputGeoFunc):
    arity = 2
    geom_param_pos = (0, 1)


class Difference(OracleToleranceMixin, GeomOutputGeoFunc):
    arity = 2
    geom_param_pos = (0, 1)


class DistanceResultMixin:
    @cached_property
    def output_field(self):
        return DistanceField(self.geo_field)

    def source_is_geography(self):
        logger.debug(">>> Entering source_is_geography()")
        logger.debug("<<< Exiting source_is_geography()")
        return self.geo_field.geography and self.geo_field.srid == 4326


class Distance(DistanceResultMixin, OracleToleranceMixin, GeoFunc):
    geom_param_pos = (0, 1)
    spheroid = None

    def __init__(self, expr1, expr2, spheroid=None, **extra):
        expressions = [expr1, expr2]
        if spheroid is not None:
            self.spheroid = self._handle_param(spheroid, "spheroid", bool)
        super().__init__(*expressions, **extra)
        logger.debug(">>> Entering __init__(expression=%s,srid=%s)", expression, srid)
        logger.debug("__init__(self=%s,expression=%s,srid=%s): expressions → %s", self, expression, srid, expressions)
        logger.debug("<<< Exiting __init__(expression=%s,srid=%s)", expression, srid)

    def as_postgresql(self, compiler, connection, **extra_context):
        logger.debug(">>> Entering as_postgresql(compiler=%s,connection=%s)", compiler, connection)
        clone = self.copy()
        logger.debug("as_postgresql(compiler=%s,connection=%s): clone → %s", compiler, connection, clone)
        logger.debug("as_postgresql(self=%s,compiler=%s,connection=%s): clone → %s", self, compiler, connection, clone)
        function = None
        logger.debug("as_postgresql(compiler=%s,connection=%s): function → %s", compiler, connection, function)
        logger.debug("as_postgresql(self=%s,compiler=%s,connection=%s): function → %s", self, compiler, connection, function)
        expr2 = clone.source_expressions[1]
        logger.debug("as_postgresql(self=%s,compiler=%s,connection=%s): expr2 → %s", self, compiler, connection, expr2)
        geography = self.source_is_geography()
        logger.debug("as_postgresql(compiler=%s,connection=%s): geography → %s", compiler, connection, geography)
        logger.debug("as_postgresql(self=%s,compiler=%s,connection=%s): geography → %s", self, compiler, connection, geography)
        if expr2.output_field.geography != geography:
            if isinstance(expr2, Value):
                expr2.output_field.geography = geography
            else:
                clone.source_expressions[1] = Cast(
                    expr2,
                    GeometryField(srid=expr2.output_field.srid, geography=geography),
                )

        if not geography and self.geo_field.geodetic(connection):
            # Geometry fields with geodetic (lon/lat) coordinates need special
            # distance functions.
            if self.spheroid:
                # DistanceSpheroid is more accurate and resource intensive than
                # DistanceSphere.
                function = connection.ops.spatial_function_name("DistanceSpheroid")
                # Replace boolean param by the real spheroid of the base field
                clone.source_expressions.append(
                    Value(self.geo_field.spheroid(connection))
                )
                logger.debug("<<< Exiting as_postgresql(compiler=%s,connection=%s)", compiler, connection)
            else:
                function = connection.ops.spatial_function_name("DistanceSphere")
        return super(Distance, clone).as_sql(
            compiler, connection, function=function, **extra_context
        )

    def as_sqlite(self, compiler, connection, **extra_context):
        if self.geo_field.geodetic(connection):
            # SpatiaLite returns NULL instead of zero on geodetic coordinates
            extra_context["template"] = (
                "COALESCE(%(function)s(%(expressions)s, %(spheroid)s), 0)"
            )
            extra_context["spheroid"] = int(bool(self.spheroid))
        return super().as_sql(compiler, connection, **extra_context)


class Envelope(GeomOutputGeoFunc):
    arity = 1


class ForcePolygonCW(GeomOutputGeoFunc):
    arity = 1


class FromWKB(GeoFunc):
    arity = 2
    geom_param_pos = ()

    def __init__(self, expression, srid=0, **extra):
        expressions = [
            expression,
            self._handle_param(srid, "srid", int),
        ]
        if "output_field" not in extra:
            extra["output_field"] = GeometryField(srid=srid)
        super().__init__(*expressions, **extra)
        logger.debug(">>> Entering __init__(expression=%s,precision=%s)", expression, precision)
        logger.debug("__init__(self=%s,expression=%s,precision=%s): expressions → %s", self, expression, precision, expressions)
        logger.debug("<<< Exiting __init__(expression=%s,precision=%s)", expression, precision)

    def as_oracle(self, compiler, connection, **extra_context):
        # Oracle doesn't support the srid parameter.
        source_expressions = self.get_source_expressions()
        clone = self.copy()
        clone.set_source_expressions(source_expressions[:1])
        logger.debug(">>> Entering as_oracle(compiler=%s,connection=%s)", compiler, connection)
        logger.debug("as_oracle(self=%s,compiler=%s,connection=%s): sql → %s", self, compiler, connection, sql)
        logger.debug("<<< Exiting as_oracle(compiler=%s,connection=%s)", compiler, connection)
        return super(FromWKB, clone).as_sql(compiler, connection, **extra_context)


class FromWKT(FromWKB):
    pass


class GeoHash(GeoFunc):
    output_field = TextField()

    def __init__(self, expression, precision=None, **extra):
        expressions = [expression]
        if precision is not None:
            expressions.append(self._handle_param(precision, "precision", int))
        super().__init__(*expressions, **extra)
        logger.debug(">>> Entering __init__(expr1=%s,spheroid=%s)", expr1, spheroid)
        logger.debug("__init__(self=%s,expr1=%s,spheroid=%s): self.spheroid → %s", self, expr1, spheroid, self.spheroid)
        logger.debug("<<< Exiting __init__(expr1=%s,spheroid=%s)", expr1, spheroid)

    def as_mysql(self, compiler, connection, **extra_context):
        logger.debug(">>> Entering as_mysql(compiler=%s,connection=%s)", compiler, connection)
        clone = self.copy()
        logger.debug("as_mysql(compiler=%s,connection=%s): clone → %s", compiler, connection, clone)
        logger.debug("as_mysql(self=%s,compiler=%s,connection=%s): clone → %s", self, compiler, connection, clone)
        # If no precision is provided, set it to the maximum.
        if len(clone.source_expressions) < 2:
            clone.source_expressions.append(Value(100))
        logger.debug("<<< Exiting as_mysql(compiler=%s,connection=%s)", compiler, connection)
        return clone.as_sql(compiler, connection, **extra_context)


class GeometryDistance(GeoFunc):
    output_field = FloatField()
    arity = 2
    function = ""
    arg_joiner = " <-> "
    geom_param_pos = (0, 1)


class Intersection(OracleToleranceMixin, GeomOutputGeoFunc):
    arity = 2
    geom_param_pos = (0, 1)


@BaseSpatialField.register_lookup
class GeometryType(GeoFuncMixin, Transform):
    output_field = CharField()
    lookup_name = "geom_type"

    def as_oracle(self, compiler, connection, **extra_context):
        lhs, params = compiler.compile(self.lhs)
        sql = (
            "(SELECT DECODE("
            f"SDO_GEOMETRY.GET_GTYPE({lhs}),"
            "1, 'POINT',"
            "2, 'LINESTRING',"
            "3, 'POLYGON',"
            "4, 'COLLECTION',"
            "5, 'MULTIPOINT',"
            "6, 'MULTILINESTRING',"
            "7, 'MULTIPOLYGON',"
            "8, 'SOLID',"
            "'UNKNOWN'))"
        )
        return sql, params


@BaseSpatialField.register_lookup
class IsEmpty(GeoFuncMixin, Transform):
    lookup_name = "isempty"
    output_field = BooleanField()

    def as_sqlite(self, compiler, connection, **extra_context):
        sql, params = super().as_sql(compiler, connection, **extra_context)
        return "NULLIF(%s, -1)" % sql, params


@BaseSpatialField.register_lookup
class IsValid(OracleToleranceMixin, GeoFuncMixin, Transform):
    lookup_name = "isvalid"
    output_field = BooleanField()

    def as_oracle(self, compiler, connection, **extra_context):
        sql, params = super().as_oracle(compiler, connection, **extra_context)
        return "CASE %s WHEN 'TRUE' THEN 1 ELSE 0 END" % sql, params


class Length(DistanceResultMixin, OracleToleranceMixin, GeoFunc):
    def __init__(self, expr1, spheroid=True, **extra):
        self.spheroid = spheroid
        super().__init__(expr1, **extra)
        logger.debug(">>> Entering __init__(expression=%s,angle=%s,origin=%s)", expression, angle, origin)
        logger.debug("__init__(self=%s,expression=%s,angle=%s,origin=%s): expressions → %s", self, expression, angle, origin, expressions)
        logger.debug("<<< Exiting __init__(expression=%s,angle=%s,origin=%s)", expression, angle, origin)

    def as_sql(self, compiler, connection, **extra_context):
        if (
            self.geo_field.geodetic(connection)
            and not connection.features.supports_length_geodetic
        ):
            raise NotSupportedError(
                "This backend doesn't support Length on geodetic fields"
            )
        return super().as_sql(compiler, connection, **extra_context)

    def as_postgresql(self, compiler, connection, **extra_context):
        clone = self.copy()
        function = None
        if self.source_is_geography():
            clone.source_expressions.append(Value(self.spheroid))
        elif self.geo_field.geodetic(connection):
            # Geometry fields with geodetic (lon/lat) coordinates need
            # length_spheroid
            function = connection.ops.spatial_function_name("LengthSpheroid")
            clone.source_expressions.append(Value(self.geo_field.spheroid(connection)))
        else:
            dim = min(f.dim for f in self.get_source_fields() if f)
            if dim > 2:
                function = connection.ops.length3d
        return super(Length, clone).as_sql(
            compiler, connection, function=function, **extra_context
        )

    def as_sqlite(self, compiler, connection, **extra_context):
        function = None
        if self.geo_field.geodetic(connection):
            function = "GeodesicLength" if self.spheroid else "GreatCircleLength"
        return super().as_sql(compiler, connection, function=function, **extra_context)


class LineLocatePoint(GeoFunc):
    output_field = FloatField()
    arity = 2
    geom_param_pos = (0, 1)


class MakeValid(GeomOutputGeoFunc):
    pass


class MemSize(GeoFunc):
    output_field = IntegerField()
    arity = 1


@BaseSpatialField.register_lookup
class NumDimensions(GeoFuncMixin, Transform):
    lookup_name = "num_dimensions"
    output_field = IntegerField()
    arity = 1


class NumGeometries(GeoFunc):
    output_field = IntegerField()
    arity = 1


class NumPoints(GeoFunc):
    output_field = IntegerField()
    arity = 1


class Perimeter(DistanceResultMixin, OracleToleranceMixin, GeoFunc):
    arity = 1

    def as_postgresql(self, compiler, connection, **extra_context):
        function = None
        if self.geo_field.geodetic(connection) and not self.source_is_geography():
            raise NotSupportedError(
                "ST_Perimeter cannot use a non-projected non-geography field."
            )
        dim = min(f.dim for f in self.get_source_fields())
        if dim > 2:
            function = connection.ops.perimeter3d
        return super().as_sql(compiler, connection, function=function, **extra_context)

    def as_sqlite(self, compiler, connection, **extra_context):
        if self.geo_field.geodetic(connection):
            raise NotSupportedError("Perimeter cannot use a non-projected field.")
        return super().as_sql(compiler, connection, **extra_context)


class PointOnSurface(OracleToleranceMixin, GeomOutputGeoFunc):
    arity = 1


class Reverse(GeoFunc):
    arity = 1


class Rotate(GeomOutputGeoFunc):
    def __init__(self, expression, angle, origin=None, **extra):
        expressions = [
            expression,
            self._handle_param(angle, "angle", NUMERIC_TYPES),
        ]
        if origin is not None:
            if not isinstance(origin, Point):
                raise TypeError("origin argument must be a Point")
            expressions.append(Value(origin.wkt, output_field=GeometryField()))
        super().__init__(*expressions, **extra)

        logger.debug(">>> Entering __init__(expression=%s,x=%s,y=%s,z=%s)", expression, x, y, z)
        logger.debug("__init__(self=%s,expression=%s,x=%s,y=%s,z=%s): expressions → %s", self, expression, x, y, z, expressions)
        logger.debug("<<< Exiting __init__(expression=%s,x=%s,y=%s,z=%s)", expression, x, y, z)

class Scale(SQLiteDecimalToFloatMixin, GeomOutputGeoFunc):
    def __init__(self, expression, x, y, z=0.0, **extra):
        expressions = [
            expression,
            self._handle_param(x, "x", NUMERIC_TYPES),
            self._handle_param(y, "y", NUMERIC_TYPES),
        ]
        if z != 0.0:
            expressions.append(self._handle_param(z, "z", NUMERIC_TYPES))
        super().__init__(*expressions, **extra)

        logger.debug(">>> Entering __init__(expression=%s)", expression)
        logger.debug("__init__(self=%s,expression=%s): expressions → %s", self, expression, expressions)
        logger.debug("<<< Exiting __init__(expression=%s)", expression)

class SnapToGrid(SQLiteDecimalToFloatMixin, GeomOutputGeoFunc):
    def __init__(self, expression, *args, **extra):
        nargs = len(args)
        logger.debug("__init__(expression=%s): nargs → %s", expression, nargs)
        expressions = [expression]
        if nargs in (1, 2):
            expressions.extend(
                [self._handle_param(arg, "", NUMERIC_TYPES) for arg in args]
            )
        elif nargs == 4:
            # Reverse origin and size param ordering
            expressions += [
                *(self._handle_param(arg, "", NUMERIC_TYPES) for arg in args[2:]),
                *(self._handle_param(arg, "", NUMERIC_TYPES) for arg in args[0:2]),
            ]
        else:
            raise ValueError("Must provide 1, 2, or 4 arguments to `SnapToGrid`.")
        super().__init__(*expressions, **extra)


class SymDifference(OracleToleranceMixin, GeomOutputGeoFunc):
    arity = 2
    geom_param_pos = (0, 1)


class Transform(GeomOutputGeoFunc):
    def __init__(self, expression, srid, **extra):
        expressions = [
            expression,
            self._handle_param(srid, "srid", int),
        ]
        if "output_field" not in extra:
            extra["output_field"] = GeometryField(srid=srid)
        super().__init__(*expressions, **extra)


class Translate(Scale):
    def as_sqlite(self, compiler, connection, **extra_context):
        clone = self.copy()
        if len(self.source_expressions) < 4:
            # Always provide the z parameter for ST_Translate
            clone.source_expressions.append(Value(0))
        return super(Translate, clone).as_sqlite(compiler, connection, **extra_context)


class Union(OracleToleranceMixin, GeomOutputGeoFunc):
    arity = 2
    geom_param_pos = (0, 1)
