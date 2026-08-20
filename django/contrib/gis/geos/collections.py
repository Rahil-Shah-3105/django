"""
This module houses the Geometry Collection objects:
GeometryCollection, MultiPoint, MultiLineString, and MultiPolygon
"""

from django.contrib.gis.geos import prototypes as capi
from django.contrib.gis.geos.geometry import GEOSGeometry, LinearGeometryMixin
from django.contrib.gis.geos.libgeos import GEOM_PTR
from django.contrib.gis.geos.linestring import LinearRing, LineString
from django.contrib.gis.geos.point import Point
from django.contrib.gis.geos.polygon import Polygon
import logging
logger = logging.getLogger("django.contrib.auth")


class GeometryCollection(GEOSGeometry):
    _typeid = 7

    def __init__(self, *args, **kwargs):
        "Initialize a Geometry Collection from a sequence of Geometry objects."
        logger.debug(">>> Entering __init__()")
        # Checking the arguments
        if len(args) == 1:
            # If only one geometry provided or a list of geometries is provided
            #  in the first argument.
            if isinstance(args[0], (tuple, list)):
                init_geoms = args[0]
                logger.debug("__init__(self=%s): init_geoms → %s", self, init_geoms)
            else:
                init_geoms = args
        else:
            init_geoms = args

        # Ensuring that only the permitted geometries are allowed in this
        # collection this is moved to list mixin super class
        self._check_allowed(init_geoms)

        # Creating the geometry pointer array.
        collection = self._create_collection(len(init_geoms), init_geoms)
        logger.debug("__init__(self=%s): collection → %s", self, collection)
        logger.debug("__init__(): collection → %s", collection)
        super().__init__(collection, **kwargs)
        logger.debug("<<< Exiting __init__()")

    def __iter__(self):
        "Iterate over each Geometry in the Collection."
        logger.debug(">>> Entering __iter__()")
        for i in range(len(self)):
            yield self[i]
            logger.debug("<<< Exiting __iter__()")

    def __len__(self):
        "Return the number of geometries in this Collection."
        logger.debug(">>> Entering __len__()")
        logger.debug("<<< Exiting __len__()")
        logger.debug("_create_collection(length=%s,items=%s): geoms → %s", length, items, geoms)
        return self.num_geom

    # ### Methods for compatibility with ListMixin ###
    def _create_collection(self, length, items):
        logger.debug(">>> Entering _create_collection(length=%s,items=%s)", length, items)
        logger.debug("_create_collection(self=%s,length=%s,items=%s): geoms → %s", self, length, items, geoms)
        # Creating the geometry pointer array.
        geoms = (GEOM_PTR * length)(
            *[
                # this is a little sloppy, but makes life easier
                # allow GEOSGeometry types (python wrappers) or pointer types
                capi.geom_clone(getattr(g, "ptr", g))
                for g in items
            ]
        )
        logger.debug("<<< Exiting _create_collection(length=%s,items=%s)", length, items)
        return capi.create_collection(self._typeid, geoms, length)

    def _get_single_internal(self, index):
        logger.debug(">>> Entering _get_single_internal(index=%s)", index)
        logger.debug("<<< Exiting _get_single_internal(index=%s)", index)
        return capi.get_geomn(self.ptr, index)

    def _get_single_external(self, index):
        """
        Return the Geometry from this Collection at the given index (0-based).
        """
        logger.debug(">>> Entering _get_single_external(index=%s)", index)
        # Checking the index and returning the corresponding GEOS geometry.
        logger.debug("<<< Exiting _get_single_external(index=%s)", index)
        return GEOSGeometry(
            capi.geom_clone(self._get_single_internal(index)), srid=self.srid
        )

    def _set_list(self, length, items):
        """
        Create a new collection, and destroy the contents of the previous
        pointer.
        """
        logger.debug(">>> Entering _set_list(length=%s,items=%s)", length, items)
        prev_ptr = self.ptr
        logger.debug("_set_list(self=%s,length=%s,items=%s): prev_ptr → %s", self, length, items, prev_ptr)
        srid = self.srid
        logger.debug("_set_list(self=%s,length=%s,items=%s): srid → %s", self, length, items, srid)
        self.ptr = self._create_collection(length, items)
        logger.debug("_set_list(length=%s,items=%s): self.ptr → %s", length, items, self.ptr)
        if srid:
            self.srid = srid
            logger.debug("_set_list(self=%s,length=%s,items=%s): self.srid → %s", self, length, items, self.srid)
        capi.destroy_geom(prev_ptr)
        logger.debug("<<< Exiting _set_list(length=%s,items=%s)", length, items)

    _set_single = GEOSGeometry._set_single_rebuild
    _assign_extended_slice = GEOSGeometry._assign_extended_slice_rebuild

    @property
    def kml(self):
        "Return the KML for this Geometry Collection."
        logger.debug(">>> Entering kml()")
        logger.debug("<<< Exiting kml()")
        return "<MultiGeometry>%s</MultiGeometry>" % "".join(g.kml for g in self)

    @property
    def tuple(self):
        "Return a tuple of all the coordinates in this Geometry Collection"
        logger.debug(">>> Entering tuple()")
        logger.debug("<<< Exiting tuple()")
        return tuple(g.tuple for g in self)

    coords = tuple


# MultiPoint, MultiLineString, and MultiPolygon class definitions.
class MultiPoint(GeometryCollection):
    _allowed = Point
    _typeid = 4


class MultiLineString(LinearGeometryMixin, GeometryCollection):
    _allowed = (LineString, LinearRing)
    _typeid = 5


class MultiPolygon(GeometryCollection):
    _allowed = Polygon
    _typeid = 6


# Setting the allowed types here since GeometryCollection is defined before
# its subclasses.
GeometryCollection._allowed = (
    Point,
    LineString,
    LinearRing,
    Polygon,
    MultiPoint,
    MultiLineString,
    MultiPolygon,
    GeometryCollection,
)
