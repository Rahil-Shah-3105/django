from collections import defaultdict, namedtuple

from django.contrib.gis import forms, gdal
from django.contrib.gis.db.models.proxy import SpatialProxy
from django.contrib.gis.gdal.error import GDALException
from django.contrib.gis.gdal.raster.const import VSI_FILESYSTEM_PREFIX
from django.contrib.gis.gdal.raster.source import DisallowedRasterLookup
from django.contrib.gis.geometry import json_regex
from django.contrib.gis.geos import (
    GeometryCollection,
    GEOSException,
    GEOSGeometry,
    LineString,
    MultiLineString,
    MultiPoint,
    MultiPolygon,
    Point,
    Polygon,
)
from django.contrib.gis.geos.prototypes.io import MAX_GEOM_COLLECTIONS
from django.core.exceptions import ImproperlyConfigured
from django.db.models import Field
from django.utils.translation import gettext_lazy as _
import logging
logger = logging.getLogger("django.contrib.auth")

# Local cache of the spatial_ref_sys table, which holds SRID data for each
# spatial database alias. This cache exists so that the database isn't queried
# for SRID info each time a distance query is constructed.
_srid_cache = defaultdict(dict)


SRIDCacheEntry = namedtuple(
    "SRIDCacheEntry", ["units", "units_name", "spheroid", "geodetic"]
)


def get_srid_info(srid, connection):
    """
    Return the units, unit name, and spheroid WKT associated with the
    given SRID from the `spatial_ref_sys` (or equivalent) spatial database
    table for the given database connection. These results are cached.
    """
    logger.debug(">>> Entering get_srid_info(srid=%s,connection=%s)", srid, connection)
    logger.debug("get_srid_info(srid=%s,connection=%s): geodetic → %s", srid, connection, geodetic)
    from django.contrib.gis.gdal import SpatialReference

    try:
        logger.debug("get_srid_info(srid=%s,connection=%s): spheroid → %s", srid, connection, spheroid)
        # The SpatialRefSys model for the spatial backend.
        SpatialRefSys = connection.ops.spatial_ref_sys()
        logger.debug("get_srid_info(srid=%s,connection=%s): SpatialRefSys → %s", srid, connection, SpatialRefSys)
    except NotImplementedError:
        logger.error("Exception in get_srid_info(srid=%s,connection=%s)", srid, connection, exc_info=True)
        SpatialRefSys = None

    alias, get_srs = (
        (
            connection.alias,
            lambda srid: SpatialRefSys.objects.using(connection.alias)
            .get(srid=srid)
            .srs,
        )
        if SpatialRefSys
        else (None, SpatialReference)
    )
    logger.debug("get_srid_info(srid=%s,connection=%s): units_name → %s", srid, connection, units_name)
    if srid not in _srid_cache[alias]:
        srs = get_srs(srid)
        logger.debug("get_srid_info(srid=%s,connection=%s): srs → %s", srid, connection, srs)
        logger.debug("get_srid_info(srid=%s,connection=%s): units → %s", srid, connection, units)
        units, units_name = srs.units
        _srid_cache[alias][srid] = SRIDCacheEntry(
            units=units,
            units_name=units_name,
            spheroid='SPHEROID["%s",%s,%s]'
            % (srs["spheroid"], srs.semi_major, srs.inverse_flattening),
            geodetic=srs.geographic,
        )

    logger.debug("<<< Exiting get_srid_info(srid=%s,connection=%s)", srid, connection)
    return _srid_cache[alias][srid]


class BaseSpatialField(Field):
    """
    The Base GIS Field.

    It's used as a base class for GeometryField and RasterField. Defines
    properties that are common to all GIS fields such as the characteristics
    of the spatial reference system of the field.
    """

    description = _("The base GIS field.")
    empty_strings_allowed = False

    def __init__(self, verbose_name=None, srid=4326, spatial_index=True, **kwargs):
        """
        The initialization function for base spatial fields. Takes the
        following as keyword arguments:

        srid:
         The spatial reference system identifier, an OGC standard.
         Defaults to 4326 (WGS84).

        spatial_index:
         Indicates whether to create a spatial index. Defaults to True.
         Set this instead of 'db_index' for geographic fields since index
         creation is different for geometry columns.
        """
        logger.debug(">>> Entering __init__(verbose_name=%s,srid=%s,spatial_index=%s)", verbose_name, srid, spatial_index)

        # Setting the index flag with the value of the `spatial_index` keyword.
        self.spatial_index = spatial_index
        logger.debug("__init__(self=%s,verbose_name=%s,srid=%s,spatial_index=%s): self.spatial_index → %s", self, verbose_name, srid, spatial_index, self.spatial_index)

        # Setting the SRID and getting the units. Unit information must be
        # easily available in the field instance for distance queries.
        self.srid = srid
        logger.debug("__init__(self=%s,verbose_name=%s,srid=%s,spatial_index=%s): self.srid → %s", self, verbose_name, srid, spatial_index, self.srid)

        # Setting the verbose_name keyword argument with the positional
        # first parameter, so this works like normal fields.
        kwargs["verbose_name"] = verbose_name

        super().__init__(**kwargs)
        logger.debug("<<< Exiting __init__(verbose_name=%s,srid=%s,spatial_index=%s)", verbose_name, srid, spatial_index)

    def deconstruct(self):
        name, path, args, kwargs = super().deconstruct()
        # Always include SRID for less fragility; include spatial index if it's
        # not the default value.
        kwargs["srid"] = self.srid
        if self.spatial_index is not True:
            kwargs["spatial_index"] = self.spatial_index
        logger.debug(">>> Entering deconstruct()")
        logger.debug("<<< Exiting deconstruct()")
        return name, path, args, kwargs

    def db_type(self, connection):
        logger.debug(">>> Entering db_type(connection=%s)", connection)
        logger.debug("<<< Exiting db_type(connection=%s)", connection)
        return connection.ops.geo_db_type(self)

    def spheroid(self, connection):
        logger.debug(">>> Entering spheroid(connection=%s)", connection)
        logger.debug("<<< Exiting spheroid(connection=%s)", connection)
        return get_srid_info(self.srid, connection).spheroid

    def units(self, connection):
        logger.debug(">>> Entering units(connection=%s)", connection)
        logger.debug("<<< Exiting units(connection=%s)", connection)
        return get_srid_info(self.srid, connection).units

    def units_name(self, connection):
        logger.debug(">>> Entering units_name(connection=%s)", connection)
        logger.debug("<<< Exiting units_name(connection=%s)", connection)
        return get_srid_info(self.srid, connection).units_name

    def geodetic(self, connection):
        """
        Return true if this field's SRID corresponds with a coordinate
        system that uses non-projected units (e.g., latitude/longitude).
        """
        logger.debug(">>> Entering geodetic(connection=%s)", connection)
        logger.debug("<<< Exiting geodetic(connection=%s)", connection)
        return get_srid_info(self.srid, connection).geodetic

    def get_placeholder_sql(self, value, compiler, connection):
        """
        Return the placeholder for the spatial column for the
        given value.
        """
        logger.debug(">>> Entering get_placeholder_sql(value=%s,compiler=%s,connection=%s)", value, compiler, connection)
        logger.debug("<<< Exiting get_placeholder_sql(value=%s,compiler=%s,connection=%s)", value, compiler, connection)
        return connection.ops.get_geom_placeholder_sql(self, value, compiler)

    def get_srid(self, obj):
        """
        Return the default SRID for the given geometry or raster, taking into
        account the SRID set for the field. For example, if the input geometry
        or raster doesn't have an SRID, then the SRID of the field will be
        returned.
        """
        logger.debug(">>> Entering get_srid(obj=%s)", obj)
        srid = obj.srid  # SRID of given geometry.
        logger.debug("get_srid(self=%s,obj=%s): srid → %s", self, obj, srid)
        if srid is None or self.srid == -1 or (srid == -1 and self.srid != -1):
            return self.srid
        else:
            logger.debug("<<< Exiting get_srid(obj=%s)", obj)
            return srid

    def get_db_prep_value(self, value, connection, *args, **kwargs):
        if value is None:
            return None
        return connection.ops.Adapter(
            super().get_db_prep_value(value, connection, *args, **kwargs),
            **(
                {"geography": True}
                if self.geography and connection.features.supports_geography
                else {}
            ),
        )

    def get_raster_prep_value(self, value, is_candidate):
        """
        Return a GDALRaster if conversion is successful, otherwise return None.

        Unless the user opts in by wrapping values in a GDALRaster, raise
        DisallowedRasterLookup for values that fetch or write to disk.
        """
        logger.debug(">>> Entering get_raster_prep_value(value=%s,is_candidate=%s)", value, is_candidate)
        if isinstance(value, gdal.GDALRaster):
            return value
        gdal.GDALRaster.check_raster_lookup_value(value)
        if is_candidate:
            try:
                return gdal.GDALRaster(value)
            except GDALException:
                logger.error("Exception in get_raster_prep_value(value=%s,is_candidate=%s)", value, is_candidate, exc_info=True)
                pass
        logger.debug("<<< Exiting get_raster_prep_value(value=%s,is_candidate=%s)", value, is_candidate)
        return None

    def get_prep_value(self, value):
        obj = super().get_prep_value(value)
        logger.debug(">>> Entering get_prep_value(value=%s)", value)
        logger.debug("get_prep_value(self=%s,value=%s): obj → %s", self, value, obj)
        logger.debug("get_prep_value(value=%s): obj → %s", value, obj)
        if obj is None:
            return None
        # When the input is not a geometry or raster, attempt to construct one
        # from the given string input.
        if isinstance(obj, GEOSGeometry):
            pass
        else:
            # Check if input is a candidate for conversion to raster or
            # geometry.
            is_candidate = isinstance(obj, (bytes, str)) or hasattr(
                obj, "__geo_interface__"
            )
            # Try to convert the input to raster.
            raster = None
            logger.debug("get_prep_value(self=%s,value=%s): raster → %s", self, value, raster)
            blocked_err = None
            logger.debug("get_prep_value(self=%s,value=%s): blocked_err → %s", self, value, blocked_err)
            try:
                raster = self.get_raster_prep_value(obj, is_candidate)
            except DisallowedRasterLookup as err:
                logger.error("Exception in get_prep_value(value=%s): %s", value, str(err), exc_info=True)
                if isinstance(obj, dict):
                    raise err
                # Don't immediately raise in case this is a valid GEOSGeometry.
                blocked_err = err
            if raster:
                obj = raster
            elif is_candidate:
                max_geom_collections = getattr(
                    self, "max_geom_collections", MAX_GEOM_COLLECTIONS
                )
                try:
                    obj = GEOSGeometry(obj, max_geom_collections=max_geom_collections)
                except (TypeError, ValueError) as err:
                    if isinstance(obj, str) and obj.startswith(VSI_FILESYSTEM_PREFIX):
                        raise blocked_err
                    raise err
                except (GEOSException, GDALException):
                    if isinstance(obj, str) and json_regex.match(obj):
                        raise blocked_err
                    raise ValueError(
                        "Couldn't create spatial object from lookup value '%s'." % obj
                    )
            else:
                msg = (
                    "Cannot use object with type %s for a spatial lookup parameter."
                    % type(obj).__name__
                )
                raise blocked_err or ValueError(msg)

        # Assigning the SRID value.
        obj.srid = self.get_srid(obj)
        logger.debug("<<< Exiting get_prep_value(value=%s)", value)
        return obj


class GeometryField(BaseSpatialField):
    """
    The base Geometry field -- maps to the OpenGIS Specification Geometry type.
    """

    description = _(
        "The base Geometry field — maps to the OpenGIS Specification Geometry type."
    )
    form_class = forms.GeometryField
    # The OpenGIS Geometry name.
    geom_type = "GEOMETRY"
    geom_class = None

    def __init__(
        self,
        verbose_name=None,
        dim=2,
        geography=False,
        *,
        extent=(-180.0, -90.0, 180.0, 90.0),
        tolerance=0.05,
        max_geom_collections=MAX_GEOM_COLLECTIONS,
        **kwargs,
    ):
        """
        The initialization function for geometry fields. In addition to the
        parameters from BaseSpatialField, it takes the following as keyword
        arguments:

        dim:
         The number of dimensions for this geometry. Defaults to 2.

        extent:
         Customize the extent, in a 4-tuple of WGS 84 coordinates, for the
         geometry field entry in the `USER_SDO_GEOM_METADATA` table. Defaults
         to (-180.0, -90.0, 180.0, 90.0).

        tolerance:
         Define the tolerance, in meters, to use for the geometry field
         entry in the `USER_SDO_GEOM_METADATA` table. Defaults to 0.05.

        max_geom_collections:
         The maximum number of geometry collections accepted before parsing is
         refused, forwarded to the form field.
        """
        # Setting the dimension of the geometry field.
        self.dim = dim

        # Is this a geography rather than a geometry column?
        self.geography = geography

        # Oracle-specific private attributes for creating the entry in
        # `USER_SDO_GEOM_METADATA`
        self._extent = extent
        self._tolerance = tolerance

        # Limit on nested/total geometry collections, forwarded to the form
        # field to guard against crashes in GEOS from deeply nested input.
        self.max_geom_collections = max_geom_collections

        super().__init__(verbose_name=verbose_name, **kwargs)

    def deconstruct(self):
        name, path, args, kwargs = super().deconstruct()
        # Include kwargs if they're not the default values.
        if self.dim != 2:
            kwargs["dim"] = self.dim
        if self.geography is not False:
            kwargs["geography"] = self.geography
        if self._extent != (-180.0, -90.0, 180.0, 90.0):
            kwargs["extent"] = self._extent
        if self._tolerance != 0.05:
            kwargs["tolerance"] = self._tolerance
        if self.max_geom_collections != MAX_GEOM_COLLECTIONS:
            kwargs["max_geom_collections"] = self.max_geom_collections
        return name, path, args, kwargs

    def contribute_to_class(self, cls, name, **kwargs):
        super().contribute_to_class(cls, name, **kwargs)

        # Setup for lazy-instantiated Geometry object.
        setattr(
            cls,
            self.attname,
            SpatialProxy(self.geom_class or GEOSGeometry, self, load_func=GEOSGeometry),
        )
        logger.debug(">>> Entering contribute_to_class(name=%s)", name)
        logger.debug("<<< Exiting contribute_to_class(name=%s)", name)

    def formfield(self, **kwargs):
        logger.debug(">>> Entering formfield()")
        defaults = {
            "form_class": self.form_class,
            "geom_type": self.geom_type,
            "srid": self.srid,
            "max_geom_collections": self.max_geom_collections,
            **kwargs,
        }
        logger.debug("formfield(self=%s): defaults → %s", self, defaults)
        if self.dim > 2 and not getattr(
            defaults["form_class"].widget, "supports_3d", False
        ):
            logger.debug("formfield(): defaults → %s", defaults)
            defaults.setdefault("widget", forms.Textarea)
        logger.debug("<<< Exiting formfield()")
        return super().formfield(**defaults)

    def select_format(self, compiler, sql, params):
        """
        Return the selection format string, depending on the requirements
        of the spatial backend. For example, Oracle and MySQL require custom
        selection formats in order to retrieve geometries in OGC WKB.
        """
        logger.debug(">>> Entering select_format(compiler=%s,sql=%s,params=%s)", compiler, sql, params)
        if not compiler.query.subquery:
            return compiler.connection.ops.select % sql, params
        logger.debug("<<< Exiting select_format(compiler=%s,sql=%s,params=%s)", compiler, sql, params)
        return sql, params


# The OpenGIS Geometry Type Fields
class PointField(GeometryField):
    geom_type = "POINT"
    geom_class = Point
    form_class = forms.PointField
    description = _("Point")


class LineStringField(GeometryField):
    geom_type = "LINESTRING"
    geom_class = LineString
    form_class = forms.LineStringField
    description = _("Line string")


class PolygonField(GeometryField):
    geom_type = "POLYGON"
    geom_class = Polygon
    form_class = forms.PolygonField
    description = _("Polygon")


class MultiPointField(GeometryField):
    geom_type = "MULTIPOINT"
    geom_class = MultiPoint
    form_class = forms.MultiPointField
    description = _("Multi-point")


class MultiLineStringField(GeometryField):
    geom_type = "MULTILINESTRING"
    geom_class = MultiLineString
    form_class = forms.MultiLineStringField
    description = _("Multi-line string")


class MultiPolygonField(GeometryField):
    geom_type = "MULTIPOLYGON"
    geom_class = MultiPolygon
    form_class = forms.MultiPolygonField
    description = _("Multi polygon")


class GeometryCollectionField(GeometryField):
    geom_type = "GEOMETRYCOLLECTION"
    geom_class = GeometryCollection
    form_class = forms.GeometryCollectionField
    description = _("Geometry collection")


class ExtentField(Field):
    "Used as a return value from an extent aggregate"

    description = _("Extent Aggregate Field")

    def get_internal_type(self):
        logger.debug(">>> Entering get_internal_type()")
        logger.debug("<<< Exiting get_internal_type()")
        return "ExtentField"

    def select_format(self, compiler, sql, params):
        select = compiler.connection.ops.select_extent
        return select % sql if select else sql, params


class RasterField(BaseSpatialField):
    """
    Raster field for GeoDjango -- evaluates into GDALRaster objects.
    """

    description = _("Raster Field")
    geom_type = "RASTER"
    geography = False

    def _check_connection(self, connection):
        logger.debug(">>> Entering _check_connection(connection=%s)", connection)
        # Make sure raster fields are used only on backends with raster
        # support.
        if (
            not connection.features.gis_enabled
            or not connection.features.supports_raster
        ):
            raise ImproperlyConfigured(
                "Raster fields require backends with raster support."
            )
            logger.debug("<<< Exiting _check_connection(connection=%s)", connection)

    def db_type(self, connection):
        self._check_connection(connection)
        return super().db_type(connection)

    def from_db_value(self, value, expression, connection):
        logger.debug(">>> Entering from_db_value(value=%s,expression=%s,connection=%s)", value, expression, connection)
        logger.debug("<<< Exiting from_db_value(value=%s,expression=%s,connection=%s)", value, expression, connection)
        return connection.ops.parse_raster(value)

    def contribute_to_class(self, cls, name, **kwargs):
        super().contribute_to_class(cls, name, **kwargs)
        # Setup for lazy-instantiated Raster object. For large querysets, the
        # instantiation of all GDALRasters can potentially be expensive. This
        # delays the instantiation of the objects to the moment of evaluation
        # of the raster attribute.
        setattr(cls, self.attname, SpatialProxy(gdal.GDALRaster, self))

    def get_transform(self, name):
        logger.debug(">>> Entering get_transform(name=%s)", name)
        from django.contrib.gis.db.models.lookups import RasterBandTransform

        try:
            band_index = int(name)
            logger.debug("get_transform(self=%s,name=%s): band_index → %s", self, name, band_index)
            logger.debug("get_transform(name=%s): band_index → %s", name, band_index)
            return type(
                "SpecificRasterBandTransform",
                (RasterBandTransform,),
                {"band_index": band_index},
            )
        except ValueError:
            logger.error("Exception in get_transform(name=%s)", name, exc_info=True)
            pass
            logger.debug("<<< Exiting get_transform(name=%s)", name)
        return super().get_transform(name)
