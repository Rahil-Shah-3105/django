"""
This module contains the 'base' GEOSGeometry object -- all GEOS Geometries
inherit from this object.
"""

import re
from ctypes import addressof, byref, c_double

from django.contrib.gis import gdal
from django.contrib.gis.geometry import hex_regex, json_regex, wkt_regex
from django.contrib.gis.geos import prototypes as capi
from django.contrib.gis.geos.base import GEOSBase
from django.contrib.gis.geos.coordseq import GEOSCoordSeq
from django.contrib.gis.geos.error import GEOSException
from django.contrib.gis.geos.libgeos import GEOM_PTR, geos_version_tuple
from django.contrib.gis.geos.mutable_list import ListMixin
from django.contrib.gis.geos.prepared import PreparedGeometry
from django.contrib.gis.geos.prototypes.io import (
    MAX_GEOM_COLLECTIONS,
    ewkb_w,
    wkb_r,
    wkb_w,
    wkt_r,
    wkt_w,
)
from django.utils.deconstruct import deconstructible
from django.utils.encoding import force_bytes, force_str
import logging
logger = logging.getLogger("django.contrib.auth")


class GEOSGeometryBase(GEOSBase):
    _GEOS_CLASSES = None

    ptr_type = GEOM_PTR
    destructor = capi.destroy_geom
    has_cs = False  # Only Point, LineString, LinearRing have coordinate sequences

    def __init__(self, ptr, cls):
        logger.debug(">>> Entering __init__(ptr=%s)", ptr)
        self._ptr = ptr
        logger.debug("__init__(self=%s,ptr=%s,cls=%s): self._ptr → %s", self, ptr, cls, self._ptr)

        # Setting the class type (e.g., Point, Polygon, etc.)
        if type(self) in (GEOSGeometryBase, GEOSGeometry):
            if cls is None:
                if GEOSGeometryBase._GEOS_CLASSES is None:
                    # Inner imports avoid import conflicts with GEOSGeometry.
                    from .collections import (
                        GeometryCollection,
                        MultiLineString,
                        MultiPoint,
                        MultiPolygon,
                    )
                    from .linestring import LinearRing, LineString
                    from .point import Point
                    from .polygon import Polygon

                    GEOSGeometryBase._GEOS_CLASSES = {
                        0: Point,
                        1: LineString,
                        2: LinearRing,
                        3: Polygon,
                        4: MultiPoint,
                        5: MultiLineString,
                        6: MultiPolygon,
                        7: GeometryCollection,
                    }
                cls = GEOSGeometryBase._GEOS_CLASSES[self.geom_typeid]
            self.__class__ = cls
            logger.debug("__init__(self=%s,ptr=%s,cls=%s): self.__class__ → %s", self, ptr, cls, self.__class__)
        self._post_init()
        logger.debug("<<< Exiting __init__(ptr=%s)", ptr)

    def _post_init(self):
        "Perform post-initialization setup."
        logger.debug(">>> Entering _post_init()")
        # Setting the coordinate sequence for the geometry (will be None on
        # geometries that do not have coordinate sequences)
        self._cs = (
            GEOSCoordSeq(capi.get_cs(self.ptr), self.hasz) if self.has_cs else None
        )
        logger.debug("<<< Exiting _post_init()")

    def __copy__(self):
        """
        Return a clone because the copy of a GEOSGeometry may contain an
        invalid pointer location if the original is garbage collected.
        """
        logger.debug(">>> Entering __copy__()")
        logger.debug("<<< Exiting __copy__()")
        return self.clone()

    def __deepcopy__(self, memodict):
        """
        The `deepcopy` routine is used by the `Node` class of
        django.utils.tree; thus, the protocol routine needs to be implemented
        to return correct copies (clones) of these GEOS objects, which use C
        pointers.
        """
        logger.debug(">>> Entering __deepcopy__(memodict=%s)", memodict)
        logger.debug("<<< Exiting __deepcopy__(memodict=%s)", memodict)
        return self.clone()

    def __str__(self):
        "EWKT is used for the string representation."
        logger.debug(">>> Entering __str__()")
        logger.debug("<<< Exiting __str__()")
        return self.ewkt

    def __repr__(self):
        "Short-hand representation because WKT may be very large."
        logger.debug(">>> Entering __repr__()")
        logger.debug("<<< Exiting __repr__()")
        return "<%s object at %s>" % (self.geom_type, hex(addressof(self.ptr)))

    # Pickling support
    def _to_pickle_wkb(self):
        logger.debug(">>> Entering _to_pickle_wkb()")
        logger.debug("<<< Exiting _to_pickle_wkb()")
        return bytes(self.wkb)

    def _from_pickle_wkb(self, wkb):
        logger.debug(">>> Entering _from_pickle_wkb(wkb=%s)", wkb)
        logger.debug("<<< Exiting _from_pickle_wkb(wkb=%s)", wkb)
        return wkb_r().read(memoryview(wkb))

    def __getstate__(self):
        logger.debug(">>> Entering __getstate__()")
        # The pickled state is simply a tuple of the WKB (in string form)
        # and the SRID.
        logger.debug("<<< Exiting __getstate__()")
        return self._to_pickle_wkb(), self.srid

    def __setstate__(self, state):
        logger.debug(">>> Entering __setstate__(state=%s)", state)
        # Instantiating from the tuple state that was pickled.
        wkb, srid = state
        ptr = self._from_pickle_wkb(wkb)
        logger.debug("__setstate__(self=%s,state=%s): ptr → %s", self, state, ptr)
        if not ptr:
            raise GEOSException("Invalid Geometry loaded from pickled state.")
        self.ptr = ptr
        logger.debug("__setstate__(self=%s,state=%s): self.ptr → %s", self, state, self.ptr)
        logger.debug("__setstate__(self=%s,state=%s): self.srid → %s", self, state, self.srid)
        self._post_init()
        logger.debug("<<< Exiting __setstate__(state=%s)", state)
        self.srid = srid

    @classmethod
    def _from_wkb(cls, wkb, max_geom_collections=MAX_GEOM_COLLECTIONS):
        logger.debug(">>> Entering _from_wkb(wkb=%s,max_geom_collections=%s)", wkb, max_geom_collections)
        logger.debug("<<< Exiting _from_wkb(wkb=%s,max_geom_collections=%s)", wkb, max_geom_collections)
        return wkb_r().read(wkb, max_geom_collections)

    @staticmethod
    def from_ewkt(ewkt):
        logger.debug(">>> Entering from_ewkt(ewkt=%s)", ewkt)
        ewkt = force_bytes(ewkt)
        logger.debug("from_ewkt(ewkt=%s): ewkt → %s", ewkt, ewkt)
        srid = None
        logger.debug("from_ewkt(ewkt=%s): srid → %s", ewkt, srid)
        parts = ewkt.split(b";", 1)
        if len(parts) == 2:
            srid_part, wkt = parts
            match = re.match(rb"SRID=(?P<srid>\-?\d+)", srid_part)
            logger.debug("from_ewkt(ewkt=%s): match → %s", ewkt, match)
            if not match:
                raise ValueError("EWKT has invalid SRID part.")
            srid = int(match["srid"])
        else:
            wkt = ewkt
            logger.debug("from_ewkt(ewkt=%s): wkt → %s", ewkt, wkt)
        if not wkt:
            raise ValueError("Expected WKT but got an empty string.")
        logger.debug("<<< Exiting from_ewkt(ewkt=%s)", ewkt)
        return GEOSGeometry(GEOSGeometry._from_wkt(wkt), srid=srid)

    @staticmethod
    def _from_wkt(wkt, max_geom_collections=MAX_GEOM_COLLECTIONS):
        logger.debug(">>> Entering _from_wkt(wkt=%s,max_geom_collections=%s)", wkt, max_geom_collections)
        logger.debug("<<< Exiting _from_wkt(wkt=%s,max_geom_collections=%s)", wkt, max_geom_collections)
        return wkt_r().read(wkt, max_geom_collections)

    @classmethod
    def from_gml(cls, gml_string):
        logger.debug(">>> Entering from_gml(gml_string=%s)", gml_string)
        logger.debug("<<< Exiting from_gml(gml_string=%s)", gml_string)
        return gdal.OGRGeometry.from_gml(gml_string).geos

    # Comparison operators
    def __eq__(self, other):
        """
        Equivalence testing, a Geometry may be compared with another Geometry
        or an EWKT representation.
        """
        logger.debug(">>> Entering __eq__(other=%s)", other)
        if isinstance(other, str):
            try:
                other = GEOSGeometry.from_ewkt(other)
                logger.debug("__eq__(other=%s): other → %s", other, other)
            except (ValueError, GEOSException):
                logger.error("Exception in __eq__(other=%s)", other, exc_info=True)
                logger.debug("<<< Exiting __eq__(other=%s)", other)
                return False
        return (
            isinstance(other, GEOSGeometry)
            and self.srid == other.srid
            and self.equals_exact(other)
        )

    def __hash__(self):
        logger.debug(">>> Entering __hash__()")
        logger.debug("<<< Exiting __hash__()")
        return hash((self.srid, self.wkt))

    # ### Geometry set-like operations ###
    # Thanks to Sean Gillies for inspiration:
    #  http://lists.gispython.org/pipermail/community/2007-July/001034.html
    # g = g1 | g2
    def __or__(self, other):
        "Return the union of this Geometry and the other."
        logger.debug(">>> Entering __or__(other=%s)", other)
        logger.debug("<<< Exiting __or__(other=%s)", other)
        return self.union(other)

    # g = g1 & g2
    def __and__(self, other):
        "Return the intersection of this Geometry and the other."
        logger.debug(">>> Entering __and__(other=%s)", other)
        logger.debug("<<< Exiting __and__(other=%s)", other)
        return self.intersection(other)

    # g = g1 - g2
    def __sub__(self, other):
        "Return the difference this Geometry and the other."
        logger.debug(">>> Entering __sub__(other=%s)", other)
        logger.debug("<<< Exiting __sub__(other=%s)", other)
        return self.difference(other)

    # g = g1 ^ g2
    def __xor__(self, other):
        "Return the symmetric difference of this Geometry and the other."
        logger.debug(">>> Entering __xor__(other=%s)", other)
        logger.debug("<<< Exiting __xor__(other=%s)", other)
        return self.sym_difference(other)

    # #### Coordinate Sequence Routines ####
    @property
    def coord_seq(self):
        "Return a clone of the coordinate sequence for this Geometry."
        logger.debug(">>> Entering coord_seq()")
        if self.has_cs:
            logger.debug("<<< Exiting coord_seq()")
            return self._cs.clone()

    # #### Geometry Info ####
    @property
    def geom_type(self):
        "Return a string representing the Geometry type, e.g. 'Polygon'"
        logger.debug(">>> Entering geom_type()")
        logger.debug("<<< Exiting geom_type()")
        return capi.geos_type(self.ptr).decode()

    @property
    def geom_typeid(self):
        "Return an integer representing the Geometry type."
        logger.debug(">>> Entering geom_typeid()")
        logger.debug("<<< Exiting geom_typeid()")
        return capi.geos_typeid(self.ptr)

    @property
    def num_geom(self):
        "Return the number of geometries in the Geometry."
        logger.debug(">>> Entering num_geom()")
        logger.debug("<<< Exiting num_geom()")
        return capi.get_num_geoms(self.ptr)

    @property
    def num_coords(self):
        "Return the number of coordinates in the Geometry."
        logger.debug(">>> Entering num_coords()")
        logger.debug("<<< Exiting num_coords()")
        return capi.get_num_coords(self.ptr)

    @property
    def num_points(self):
        "Return the number of points, or coordinates, in the Geometry."
        logger.debug(">>> Entering num_points()")
        logger.debug("<<< Exiting num_points()")
        return self.num_coords

    @property
    def dims(self):
        "Return the dimension of this Geometry (0=point, 1=line, 2=surface)."
        logger.debug(">>> Entering dims()")
        logger.debug("<<< Exiting dims()")
        return capi.get_dims(self.ptr)

    def normalize(self, clone=False):
        """
        Convert this Geometry to normal form (or canonical form).
        If the `clone` keyword is set, then the geometry is not modified and a
        normalized clone of the geometry is returned instead.
        """
        logger.debug(">>> Entering normalize(clone=%s)", clone)
        if clone:
            clone = self.clone()
            logger.debug("normalize(clone=%s): clone → %s", clone, clone)
            capi.geos_normalize(clone.ptr)
            logger.debug("<<< Exiting normalize(clone=%s)", clone)
            return clone
        capi.geos_normalize(self.ptr)

    def make_valid(self):
        """
        Attempt to create a valid representation of a given invalid geometry
        without losing any of the input vertices.
        """
        logger.debug(">>> Entering make_valid()")
        logger.debug("<<< Exiting make_valid()")
        return GEOSGeometry(capi.geos_makevalid(self.ptr), srid=self.srid)

    # #### Unary predicates ####
    @property
    def empty(self):
        """
        Return a boolean indicating whether the set of points in this Geometry
        are empty.
        """
        logger.debug(">>> Entering empty()")
        logger.debug("<<< Exiting empty()")
        return capi.geos_isempty(self.ptr)

    @property
    def hasz(self):
        "Return whether the geometry has a Z dimension."
        logger.debug(">>> Entering hasz()")
        logger.debug("<<< Exiting hasz()")
        return capi.geos_hasz(self.ptr)

    @property
    def hasm(self):
        "Return whether the geometry has a M dimension."
        logger.debug(">>> Entering hasm()")
        if geos_version_tuple() < (3, 12):
            raise GEOSException("GEOSGeometry.hasm requires GEOS >= 3.12.0.")
        logger.debug("<<< Exiting hasm()")
        return capi.geos_hasm(self.ptr)

    @property
    def ring(self):
        "Return whether or not the geometry is a ring."
        logger.debug(">>> Entering ring()")
        logger.debug("<<< Exiting ring()")
        return capi.geos_isring(self.ptr)

    @property
    def simple(self):
        "Return false if the Geometry isn't simple."
        logger.debug(">>> Entering simple()")
        logger.debug("<<< Exiting simple()")
        return capi.geos_issimple(self.ptr)

    @property
    def valid(self):
        "Test the validity of this Geometry."
        logger.debug(">>> Entering valid()")
        logger.debug("<<< Exiting valid()")
        return capi.geos_isvalid(self.ptr)

    @property
    def valid_reason(self):
        """
        Return a string containing the reason for any invalidity.
        """
        logger.debug(">>> Entering valid_reason()")
        logger.debug("<<< Exiting valid_reason()")
        return capi.geos_isvalidreason(self.ptr).decode()

    # #### Binary predicates. ####
    def contains(self, other):
        "Return true if other.within(this) returns true."
        logger.debug(">>> Entering contains(other=%s)", other)
        logger.debug("<<< Exiting contains(other=%s)", other)
        return capi.geos_contains(self.ptr, other.ptr)

    def covers(self, other):
        """
        Return True if the DE-9IM Intersection Matrix for the two geometries is
        T*****FF*, *T****FF*, ***T**FF*, or ****T*FF*. If either geometry is
        empty, return False.
        """
        logger.debug(">>> Entering covers(other=%s)", other)
        logger.debug("<<< Exiting covers(other=%s)", other)
        return capi.geos_covers(self.ptr, other.ptr)

    def crosses(self, other):
        """
        Return true if the DE-9IM intersection matrix for the two Geometries
        is T*T****** (for a point and a curve,a point and an area or a line and
        an area) 0******** (for two curves).
        """
        logger.debug(">>> Entering crosses(other=%s)", other)
        logger.debug("<<< Exiting crosses(other=%s)", other)
        return capi.geos_crosses(self.ptr, other.ptr)

    def disjoint(self, other):
        """
        Return true if the DE-9IM intersection matrix for the two Geometries
        is FF*FF****.
        """
        logger.debug(">>> Entering disjoint(other=%s)", other)
        logger.debug("<<< Exiting disjoint(other=%s)", other)
        return capi.geos_disjoint(self.ptr, other.ptr)

    def equals(self, other):
        """
        Return true if the DE-9IM intersection matrix for the two Geometries
        is T*F**FFF*.
        """
        logger.debug(">>> Entering equals(other=%s)", other)
        logger.debug("<<< Exiting equals(other=%s)", other)
        return capi.geos_equals(self.ptr, other.ptr)

    def equals_exact(self, other, tolerance=0):
        """
        Return true if the two Geometries are exactly equal, up to a
        specified tolerance.
        """
        logger.debug(">>> Entering equals_exact(other=%s,tolerance=%s)", other, tolerance)
        logger.debug("<<< Exiting equals_exact(other=%s,tolerance=%s)", other, tolerance)
        return capi.geos_equalsexact(self.ptr, other.ptr, float(tolerance))

    def equals_identical(self, other):
        """
        Return true if the two Geometries are point-wise equivalent.
        """
        logger.debug(">>> Entering equals_identical(other=%s)", other)
        if geos_version_tuple() < (3, 12):
            raise GEOSException(
                "GEOSGeometry.equals_identical() requires GEOS >= 3.12.0."
            )
        logger.debug("<<< Exiting equals_identical(other=%s)", other)
        return capi.geos_equalsidentical(self.ptr, other.ptr)

    def intersects(self, other):
        "Return true if disjoint return false."
        logger.debug(">>> Entering intersects(other=%s)", other)
        logger.debug("<<< Exiting intersects(other=%s)", other)
        return capi.geos_intersects(self.ptr, other.ptr)

    def overlaps(self, other):
        """
        Return true if the DE-9IM intersection matrix for the two Geometries
        is T*T***T** (for two points or two surfaces) 1*T***T** (for two
        curves).
        """
        logger.debug(">>> Entering overlaps(other=%s)", other)
        logger.debug("<<< Exiting overlaps(other=%s)", other)
        return capi.geos_overlaps(self.ptr, other.ptr)

    def relate_pattern(self, other, pattern):
        """
        Return true if the elements in the DE-9IM intersection matrix for the
        two Geometries match the elements in pattern.
        """
        logger.debug(">>> Entering relate_pattern(other=%s,pattern=%s)", other, pattern)
        if not isinstance(pattern, str) or len(pattern) > 9:
            raise GEOSException("Invalid intersection matrix pattern.")
        logger.debug("<<< Exiting relate_pattern(other=%s,pattern=%s)", other, pattern)
        return capi.geos_relatepattern(self.ptr, other.ptr, force_bytes(pattern))

    def touches(self, other):
        """
        Return true if the DE-9IM intersection matrix for the two Geometries
        is FT*******, F**T***** or F***T****.
        """
        logger.debug(">>> Entering touches(other=%s)", other)
        logger.debug("<<< Exiting touches(other=%s)", other)
        return capi.geos_touches(self.ptr, other.ptr)

    def within(self, other):
        """
        Return true if the DE-9IM intersection matrix for the two Geometries
        is T*F**F***.
        """
        logger.debug(">>> Entering within(other=%s)", other)
        logger.debug("<<< Exiting within(other=%s)", other)
        return capi.geos_within(self.ptr, other.ptr)

    # #### SRID Routines ####
    @property
    def srid(self):
        "Get the SRID for the geometry. Return None if no SRID is set."
        logger.debug(">>> Entering srid()")
        s = capi.geos_get_srid(self.ptr)
        logger.debug("srid(): s → %s", s)
        if s == 0:
            return None
        else:
            logger.debug("<<< Exiting srid()")
            return s

    logger.debug(">>> Entering srid(srid=%s)", srid)
    @srid.setter
    def srid(self, srid):
        "Set the SRID for the geometry."
        logger.debug("<<< Exiting srid(srid=%s)", srid)
        capi.geos_set_srid(self.ptr, 0 if srid is None else srid)

    # #### Output Routines ####
    @property
    def ewkt(self):
        """
        Return the EWKT (SRID + WKT) of the Geometry.
        """
        logger.debug(">>> Entering ewkt()")
        srid = self.srid
        logger.debug("ewkt(self=%s): srid → %s", self, srid)
        logger.debug("<<< Exiting ewkt()")
        return "SRID=%s;%s" % (srid, self.wkt) if srid else self.wkt

    @property
    def wkt(self):
        "Return the WKT (Well-Known Text) representation of this Geometry."
        logger.debug(">>> Entering wkt()")
        logger.debug("<<< Exiting wkt()")
        return wkt_w(dim=3 if self.hasz else 2, trim=True).write(self).decode()

    @property
    def hex(self):
        """
        Return the WKB of this Geometry in hexadecimal form. Please note
        that the SRID is not included in this representation because it is not
        a part of the OGC specification (use the `hexewkb` property instead).
        """
        logger.debug(">>> Entering hex()")
        # A possible faster, all-python, implementation:
        #  str(self.wkb).encode('hex')
        logger.debug("<<< Exiting hex()")
        return wkb_w(dim=3 if self.hasz else 2).write_hex(self)

    @property
    def hexewkb(self):
        """
        Return the EWKB of this Geometry in hexadecimal form. This is an
        extension of the WKB specification that includes SRID value that are
        a part of this geometry.
        """
        logger.debug(">>> Entering hexewkb()")
        logger.debug("<<< Exiting hexewkb()")
        return ewkb_w(dim=3 if self.hasz else 2).write_hex(self)

    @property
    def json(self):
        """
        Return GeoJSON representation of this Geometry.
        """
        logger.debug(">>> Entering json()")
        logger.debug("<<< Exiting json()")
        return self.ogr.json

    geojson = json

    @property
    def wkb(self):
        """
        Return the WKB (Well-Known Binary) representation of this Geometry
        as a Python memoryview. SRID and Z values are not included, use the
        `ewkb` property instead.
        """
        logger.debug(">>> Entering wkb()")
        logger.debug("<<< Exiting wkb()")
        return wkb_w(3 if self.hasz else 2).write(self)

    @property
    def ewkb(self):
        """
        Return the EWKB representation of this Geometry as a Python memoryview.
        This is an extension of the WKB specification that includes any SRID
        value that are a part of this geometry.
        """
        logger.debug(">>> Entering ewkb()")
        logger.debug("<<< Exiting ewkb()")
        return ewkb_w(3 if self.hasz else 2).write(self)

    @property
    def kml(self):
        "Return the KML representation of this Geometry."
        logger.debug(">>> Entering kml()")
        gtype = self.geom_type
        logger.debug("kml(self=%s): gtype → %s", self, gtype)
        logger.debug("<<< Exiting kml()")
        return "<%s>%s</%s>" % (gtype, self.coord_seq.kml, gtype)

    @property
    def prepared(self):
        """
        Return a PreparedGeometry corresponding to this geometry -- it is
        optimized for the contains, intersects, and covers operations.
        """
        logger.debug(">>> Entering prepared()")
        logger.debug("<<< Exiting prepared()")
        return PreparedGeometry(self)

    # #### GDAL-specific output routines ####
    def _ogr_ptr(self):
        logger.debug(">>> Entering _ogr_ptr()")
        logger.debug("<<< Exiting _ogr_ptr()")
        return gdal.OGRGeometry._from_wkb(self.wkb)

    @property
    def ogr(self):
        "Return the OGR Geometry for this Geometry."
        logger.debug(">>> Entering ogr()")
        logger.debug("<<< Exiting ogr()")
        return gdal.OGRGeometry(self._ogr_ptr(), self.srs)

    @property
    def srs(self):
        "Return the OSR SpatialReference for SRID of this Geometry."
        logger.debug(">>> Entering srs()")
        if self.srid:
            try:
                return gdal.SpatialReference(self.srid)
            except (gdal.GDALException, gdal.SRSException):
                logger.error("Exception in srs()", exc_info=True)
                pass
        logger.debug("<<< Exiting srs()")
        return None

    @property
    def crs(self):
        "Alias for `srs` property."
        logger.debug(">>> Entering crs()")
        logger.debug("<<< Exiting crs()")
        return self.srs

    def transform(self, ct, clone=False):
        """
        Requires GDAL. Transform the geometry according to the given
        transformation object, which may be an integer SRID, and WKT or
        PROJ string. By default, transform the geometry in-place and return
        nothing. However if the `clone` keyword is set, don't modify the
        geometry and return a transformed clone instead.
        """
        logger.debug(">>> Entering transform(ct=%s,clone=%s)", ct, clone)
        srid = self.srid
        logger.debug("transform(self=%s,ct=%s,clone=%s): srid → %s", self, ct, clone, srid)

        if ct == srid:
            # short-circuit where source & dest SRIDs match
            if clone:
                return self.clone()
            else:
                return

        if isinstance(ct, gdal.CoordTransform):
            # We don't care about SRID because CoordTransform presupposes
            # source SRS.
            srid = None
        elif srid is None or srid < 0:
            raise GEOSException(
                "Calling transform() with no SRID set is not supported."
            )

        # Creating an OGR Geometry, which is then transformed.
        g = gdal.OGRGeometry(self._ogr_ptr(), srid)
        g.transform(ct)
        # Getting a new GEOS pointer
        ptr = g._geos_ptr()
        logger.debug("transform(self=%s,ct=%s,clone=%s): ptr → %s", self, ct, clone, ptr)
        if clone:
            # User wants a cloned transformed geometry returned.
            logger.debug("<<< Exiting transform(ct=%s,clone=%s)", ct, clone)
            return GEOSGeometry(ptr, srid=g.srid)
        if ptr:
            # Reassigning pointer, and performing post-initialization setup
            # again due to the reassignment.
            capi.destroy_geom(self.ptr)
            self.ptr = ptr
            logger.debug("transform(self=%s,ct=%s,clone=%s): self.ptr → %s", self, ct, clone, self.ptr)
            self._post_init()
            self.srid = g.srid
            logger.debug("transform(self=%s,ct=%s,clone=%s): self.srid → %s", self, ct, clone, self.srid)
        else:
            raise GEOSException("Transformed WKB was invalid.")

    # #### Topology Routines ####
    def _topology(self, gptr):
        "Return Geometry from the given pointer."
        logger.debug(">>> Entering _topology(gptr=%s)", gptr)
        logger.debug("<<< Exiting _topology(gptr=%s)", gptr)
        return GEOSGeometry(gptr, srid=self.srid)

    @property
    def boundary(self):
        "Return the boundary as a newly allocated Geometry object."
        logger.debug(">>> Entering boundary()")
        logger.debug("<<< Exiting boundary()")
        return self._topology(capi.geos_boundary(self.ptr))

    def buffer(self, width, quadsegs=8):
        """
        Return a geometry that represents all points whose distance from this
        Geometry is less than or equal to distance. Calculations are in the
        Spatial Reference System of this Geometry. The optional third parameter
        sets the number of segment used to approximate a quarter circle
        (defaults to 8). (Text from PostGIS documentation at ch. 6.1.3)
        """
        logger.debug(">>> Entering buffer(width=%s,quadsegs=%s)", width, quadsegs)
        logger.debug("<<< Exiting buffer(width=%s,quadsegs=%s)", width, quadsegs)
        return self._topology(capi.geos_buffer(self.ptr, width, quadsegs))

    def buffer_with_style(
        self, width, quadsegs=8, end_cap_style=1, join_style=1, mitre_limit=5.0
    ):
        """
        Same as buffer() but allows customizing the style of the memoryview.

        End cap style can be round (1), flat (2), or square (3).
        Join style can be round (1), mitre (2), or bevel (3).
        Mitre ratio limit only affects mitered join style.
        """
        return self._topology(
            capi.geos_bufferwithstyle(
                self.ptr, width, quadsegs, end_cap_style, join_style, mitre_limit
            ),
        )

    @property
    def centroid(self):
        """
        The centroid is equal to the centroid of the set of component
        Geometries of highest dimension (since the lower-dimension geometries
        contribute zero "weight" to the centroid).
        """
        logger.debug(">>> Entering centroid()")
        logger.debug("<<< Exiting centroid()")
        return self._topology(capi.geos_centroid(self.ptr))

    @property
    def convex_hull(self):
        """
        Return the smallest convex Polygon that contains all the points
        in the Geometry.
        """
        logger.debug(">>> Entering convex_hull()")
        logger.debug("<<< Exiting convex_hull()")
        return self._topology(capi.geos_convexhull(self.ptr))

    def difference(self, other):
        """
        Return a Geometry representing the points making up this Geometry
        that do not make up other.
        """
        logger.debug(">>> Entering difference(other=%s)", other)
        logger.debug("<<< Exiting difference(other=%s)", other)
        return self._topology(capi.geos_difference(self.ptr, other.ptr))

    @property
    def envelope(self):
        "Return the envelope for this geometry (a polygon)."
        logger.debug(">>> Entering envelope()")
        logger.debug("<<< Exiting envelope()")
        return self._topology(capi.geos_envelope(self.ptr))

    def intersection(self, other):
        """
        Return a Geometry representing the points shared by this Geometry and
        other.
        """
        logger.debug(">>> Entering intersection(other=%s)", other)
        logger.debug("<<< Exiting intersection(other=%s)", other)
        return self._topology(capi.geos_intersection(self.ptr, other.ptr))

    @property
    def point_on_surface(self):
        "Compute an interior point of this Geometry."
        logger.debug(">>> Entering point_on_surface()")
        logger.debug("<<< Exiting point_on_surface()")
        return self._topology(capi.geos_pointonsurface(self.ptr))

    def relate(self, other):
        """
        Return the DE-9IM intersection matrix for this Geometry and the other.
        """
        logger.debug(">>> Entering relate(other=%s)", other)
        logger.debug("<<< Exiting relate(other=%s)", other)
        return capi.geos_relate(self.ptr, other.ptr).decode()

    def simplify(self, tolerance=0.0, preserve_topology=False):
        """
        Return the Geometry, simplified using the Douglas-Peucker algorithm
        to the specified tolerance (higher tolerance => less points). If no
        tolerance provided, defaults to 0.

        By default, don't preserve topology - e.g. polygons can be split,
        collapse to lines or disappear holes can be created or disappear, and
        lines can cross. By specifying preserve_topology=True, the result will
        have the same dimension and number of components as the input. This is
        significantly slower.
        """
        logger.debug(">>> Entering simplify(tolerance=%s,preserve_topology=%s)", tolerance, preserve_topology)
        if preserve_topology:
            return self._topology(capi.geos_preservesimplify(self.ptr, tolerance))
        else:
            logger.debug("<<< Exiting simplify(tolerance=%s,preserve_topology=%s)", tolerance, preserve_topology)
            return self._topology(capi.geos_simplify(self.ptr, tolerance))

    def sym_difference(self, other):
        """
        Return a set combining the points in this Geometry not in other,
        and the points in other not in this Geometry.
        """
        logger.debug(">>> Entering sym_difference(other=%s)", other)
        logger.debug("<<< Exiting sym_difference(other=%s)", other)
        return self._topology(capi.geos_symdifference(self.ptr, other.ptr))

    @property
    def unary_union(self):
        "Return the union of all the elements of this geometry."
        logger.debug(">>> Entering unary_union()")
        logger.debug("<<< Exiting unary_union()")
        return self._topology(capi.geos_unary_union(self.ptr))

    def union(self, other):
        """
        Return a Geometry representing all the points in this Geometry and
        other.
        """
        logger.debug(">>> Entering union(other=%s)", other)
        logger.debug("<<< Exiting union(other=%s)", other)
        return self._topology(capi.geos_union(self.ptr, other.ptr))

    # #### Other Routines ####
    @property
    def area(self):
        "Return the area of the Geometry."
        logger.debug(">>> Entering area()")
        logger.debug("<<< Exiting area()")
        return capi.geos_area(self.ptr, byref(c_double()))

    def distance(self, other):
        """
        Return the distance between the closest points on this Geometry
        and the other. Units will be in those of the coordinate system of
        the Geometry.
        """
        logger.debug(">>> Entering distance(other=%s)", other)
        if not isinstance(other, GEOSGeometry):
            raise TypeError("distance() works only on other GEOS Geometries.")
        logger.debug("<<< Exiting distance(other=%s)", other)
        return capi.geos_distance(self.ptr, other.ptr, byref(c_double()))

    @property
    def extent(self):
        """
        Return the extent of this geometry as a 4-tuple, consisting of
        (xmin, ymin, xmax, ymax).
        """
        logger.debug(">>> Entering extent()")
        from .point import Point

        env = self.envelope
        logger.debug("extent(self=%s): env → %s", self, env)
        if isinstance(env, Point):
            xmin, ymin = env.tuple
            xmax, ymax = xmin, ymin
        else:
            xmin, ymin = env[0][0]
            xmax, ymax = env[0][2]
        logger.debug("<<< Exiting extent()")
        return (xmin, ymin, xmax, ymax)

    @property
    def length(self):
        """
        Return the length of this Geometry (e.g., 0 for point, or the
        circumference of a Polygon).
        """
        logger.debug(">>> Entering length()")
        logger.debug("<<< Exiting length()")
        return capi.geos_length(self.ptr, byref(c_double()))

    def clone(self):
        "Clone this Geometry."
        logger.debug(">>> Entering clone()")
        logger.debug("<<< Exiting clone()")
        return GEOSGeometry(capi.geom_clone(self.ptr))


class LinearGeometryMixin:
    """
    Used for LineString and MultiLineString.
    """

    def interpolate(self, distance):
        logger.debug(">>> Entering interpolate(distance=%s)", distance)
        logger.debug("<<< Exiting interpolate(distance=%s)", distance)
        return self._topology(capi.geos_interpolate(self.ptr, distance))

    def interpolate_normalized(self, distance):
        logger.debug(">>> Entering interpolate_normalized(distance=%s)", distance)
        logger.debug("<<< Exiting interpolate_normalized(distance=%s)", distance)
        return self._topology(capi.geos_interpolate_normalized(self.ptr, distance))

    def project(self, point):
        logger.debug(">>> Entering project(point=%s)", point)
        from .point import Point

        if not isinstance(point, Point):
            raise TypeError("locate_point argument must be a Point")
        logger.debug("<<< Exiting project(point=%s)", point)
        return capi.geos_project(self.ptr, point.ptr)

    def project_normalized(self, point):
        logger.debug(">>> Entering project_normalized(point=%s)", point)
        from .point import Point

        if not isinstance(point, Point):
            raise TypeError("locate_point argument must be a Point")
        logger.debug("<<< Exiting project_normalized(point=%s)", point)
        return capi.geos_project_normalized(self.ptr, point.ptr)

    @property
    def merged(self):
        """
        Return the line merge of this Geometry.
        """
        logger.debug(">>> Entering merged()")
        logger.debug("<<< Exiting merged()")
        return self._topology(capi.geos_linemerge(self.ptr))

    @property
    def closed(self):
        """
        Return whether or not this Geometry is closed.
        """
        logger.debug(">>> Entering closed()")
        logger.debug("<<< Exiting closed()")
        return capi.geos_isclosed(self.ptr)


@deconstructible
class GEOSGeometry(GEOSGeometryBase, ListMixin):
    "A class that, generally, encapsulates a GEOS geometry."

    def __init__(
        self, geo_input, srid=None, *, max_geom_collections=MAX_GEOM_COLLECTIONS
    ):
        """
        The base constructor for GEOS geometry objects. It may take the
        following inputs:

         * strings:
            - WKT
            - HEXEWKB (a PostGIS-specific canonical form)
            - GeoJSON (requires GDAL)
         * memoryview:
            - WKB

        The `srid` keyword specifies the Source Reference Identifier (SRID)
        number for this Geometry. If not provided, it defaults to None.

        The `max_geom_collections` keyword limits how many nested (WKT) or
        total (WKB) geometry collections the input may contain before parsing
        is refused, guarding against segfaults from deeply nested input.
        """
        input_srid = None
        if isinstance(geo_input, bytes):
            geo_input = force_str(geo_input)
        if isinstance(geo_input, str):
            wkt_m = wkt_regex.match(geo_input)
            if wkt_m:
                # Handle WKT input.
                if wkt_m["srid"]:
                    input_srid = int(wkt_m["srid"])
                g = self._from_wkt(force_bytes(wkt_m["wkt"]), max_geom_collections)
            elif hex_regex.match(geo_input):
                # Handle HEXEWKB input.
                g = wkb_r().read(force_bytes(geo_input), max_geom_collections)
            elif json_regex.match(geo_input):
                # Handle GeoJSON input.
                ogr = gdal.OGRGeometry.from_json(geo_input)
                g = ogr._geos_ptr()
                input_srid = ogr.srid
            else:
                raise ValueError("String input unrecognized as WKT EWKT, and HEXEWKB.")
        elif isinstance(geo_input, GEOM_PTR):
            # When the input is a pointer to a geometry (GEOM_PTR).
            g = geo_input
        elif isinstance(geo_input, memoryview):
            # When the input is a memoryview (WKB).
            g = wkb_r().read(geo_input, max_geom_collections)
        elif isinstance(geo_input, GEOSGeometry):
            g = capi.geom_clone(geo_input.ptr)
        else:
            raise TypeError("Improper geometry input type: %s" % type(geo_input))

        if not g:
            raise GEOSException("Could not initialize GEOS Geometry with given input.")

        input_srid = input_srid or capi.geos_get_srid(g) or None
        if input_srid and srid and input_srid != srid:
            raise ValueError("Input geometry already has SRID: %d." % input_srid)

        super().__init__(g, None)
        # Set the SRID, if given.
        srid = input_srid or srid
        if srid and isinstance(srid, int):
            self.srid = srid
