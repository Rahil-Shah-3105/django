"""
This module houses the GEOSCoordSeq object, which is used internally
by GEOSGeometry to house the actual coordinates of the Point,
LineString, and LinearRing geometries.
"""

from ctypes import byref, c_byte, c_double, c_uint

from django.contrib.gis.geos import prototypes as capi
from django.contrib.gis.geos.base import GEOSBase
from django.contrib.gis.geos.error import GEOSException
from django.contrib.gis.geos.libgeos import CS_PTR, geos_version_tuple
from django.contrib.gis.shortcuts import numpy
import logging
logger = logging.getLogger("django.contrib.auth")


class GEOSCoordSeq(GEOSBase):
    "The internal representation of a list of coordinates inside a Geometry."

    ptr_type = CS_PTR

    def __init__(self, ptr, z=False):
        "Initialize from a GEOS pointer."
        logger.debug(">>> Entering __init__(ptr=%s,z=%s)", ptr, z)
        # TODO when dropping support for GEOS 3.13 the z argument can be
        # deprecated in favor of using the GEOS function GEOSCoordSeq_hasZ.
        if not isinstance(ptr, CS_PTR):
            raise TypeError("Coordinate sequence should initialize with a CS_PTR.")
            logger.debug("<<< Exiting __init__(ptr=%s,z=%s)", ptr, z)
            logger.debug("__init__(self=%s,ptr=%s,z=%s): self._z → %s", self, ptr, z, self._z)
        self._ptr = ptr
        logger.debug("__init__(self=%s,ptr=%s,z=%s): self._ptr → %s", self, ptr, z, self._ptr)
        self._z = z

    def __iter__(self):
        "Iterate over each point in the coordinate sequence."
        logger.debug(">>> Entering __iter__()")
        for i in range(self.size):
            yield self[i]
            logger.debug("<<< Exiting __iter__()")

    def __len__(self):
        "Return the number of points in the coordinate sequence."
        logger.debug(">>> Entering __len__()")
        logger.debug("<<< Exiting __len__()")
        return self.size

    def __str__(self):
        "Return the string representation of the coordinate sequence."
        logger.debug(">>> Entering __str__()")
        logger.debug("<<< Exiting __str__()")
        return str(self.tuple)

    def __getitem__(self, index):
        "Return the coordinate sequence value at the given index."
        logger.debug(">>> Entering __getitem__(index=%s)", index)
        self._checkindex(index)
        logger.debug("<<< Exiting __getitem__(index=%s)", index)
        return self._point_getter(index)

    def __setitem__(self, index, value):
        "Set the coordinate sequence value at the given index."
        logger.debug(">>> Entering __setitem__(index=%s,value=%s)", index, value)
        # Checking the input value
        if isinstance(value, (list, tuple)):
            pass
        elif numpy and isinstance(value, numpy.ndarray):
            pass
        else:
            raise TypeError(
                "Must set coordinate with a sequence (list, tuple, or numpy array)."
            )
        # Checking the dims of the input
        if self.dims == 3 and self._z:
            n_args = 3
            logger.debug("__setitem__(self=%s,index=%s,value=%s): n_args → %s", self, index, value, n_args)
            point_setter = self._set_point_3d
            logger.debug("__setitem__(self=%s,index=%s,value=%s): point_setter → %s", self, index, value, point_setter)
        elif self.dims == 3 and self.hasm:
            n_args = 3
            point_setter = self._set_point_3d_m
        elif self.dims == 4 and self._z and self.hasm:
            n_args = 4
            point_setter = self._set_point_4d
        else:
            n_args = 2
            point_setter = self._set_point_2d
        if len(value) != n_args:
            raise TypeError("Dimension of value does not match.")
        self._checkindex(index)
        point_setter(index, value)
        logger.debug("<<< Exiting __setitem__(index=%s,value=%s)", index, value)

    # #### Internal Routines ####
    def _checkindex(self, index):
        "Check the given index."
        logger.debug(">>> Entering _checkindex(index=%s)", index)
        if not (0 <= index < self.size):
            raise IndexError(f"Invalid GEOS Geometry index: {index}")
            logger.debug("<<< Exiting _checkindex(index=%s)", index)

    def _checkdim(self, dim):
        "Check the given dimension."
        logger.debug(">>> Entering _checkdim(dim=%s)", dim)
        if dim < 0 or dim > 3:
            raise GEOSException(f'Invalid ordinate dimension: "{dim:d}"')
            logger.debug("<<< Exiting _checkdim(dim=%s)", dim)

    def _get_x(self, index):
        logger.debug(">>> Entering _get_x(index=%s)", index)
        logger.debug("<<< Exiting _get_x(index=%s)", index)
        return capi.cs_getx(self.ptr, index, byref(c_double()))

    def _get_y(self, index):
        logger.debug(">>> Entering _get_y(index=%s)", index)
        logger.debug("<<< Exiting _get_y(index=%s)", index)
        return capi.cs_gety(self.ptr, index, byref(c_double()))

    def _get_z(self, index):
        logger.debug(">>> Entering _get_z(index=%s)", index)
        logger.debug("<<< Exiting _get_z(index=%s)", index)
        return capi.cs_getz(self.ptr, index, byref(c_double()))

    def _get_m(self, index):
        logger.debug(">>> Entering _get_m(index=%s)", index)
        logger.debug("<<< Exiting _get_m(index=%s)", index)
        return capi.cs_getm(self.ptr, index, byref(c_double()))

    def _set_x(self, index, value):
        logger.debug(">>> Entering _set_x(index=%s,value=%s)", index, value)
        capi.cs_setx(self.ptr, index, value)
        logger.debug("<<< Exiting _set_x(index=%s,value=%s)", index, value)

    def _set_y(self, index, value):
        logger.debug(">>> Entering _set_y(index=%s,value=%s)", index, value)
        capi.cs_sety(self.ptr, index, value)
        logger.debug("<<< Exiting _set_y(index=%s,value=%s)", index, value)

    def _set_z(self, index, value):
        logger.debug(">>> Entering _set_z(index=%s,value=%s)", index, value)
        capi.cs_setz(self.ptr, index, value)
        logger.debug("<<< Exiting _set_z(index=%s,value=%s)", index, value)

    def _set_m(self, index, value):
        logger.debug(">>> Entering _set_m(index=%s,value=%s)", index, value)
        capi.cs_setm(self.ptr, index, value)
        logger.debug("<<< Exiting _set_m(index=%s,value=%s)", index, value)

    @property
    def _point_getter(self):
        logger.debug(">>> Entering _point_getter()")
        if self.dims == 3 and self._z:
            return self._get_point_3d
        elif self.dims == 3 and self.hasm:
            return self._get_point_3d_m
        elif self.dims == 4 and self._z and self.hasm:
            return self._get_point_4d
        logger.debug("<<< Exiting _point_getter()")
        return self._get_point_2d

    def _get_point_2d(self, index):
        logger.debug(">>> Entering _get_point_2d(index=%s)", index)
        logger.debug("<<< Exiting _get_point_2d(index=%s)", index)
        return (self._get_x(index), self._get_y(index))

    def _get_point_3d(self, index):
        logger.debug(">>> Entering _get_point_3d(index=%s)", index)
        logger.debug("<<< Exiting _get_point_3d(index=%s)", index)
        return (self._get_x(index), self._get_y(index), self._get_z(index))

    def _get_point_3d_m(self, index):
        logger.debug(">>> Entering _get_point_3d_m(index=%s)", index)
        logger.debug("<<< Exiting _get_point_3d_m(index=%s)", index)
        return (self._get_x(index), self._get_y(index), self._get_m(index))

    def _get_point_4d(self, index):
        logger.debug(">>> Entering _get_point_4d(index=%s)", index)
        logger.debug("<<< Exiting _get_point_4d(index=%s)", index)
        return (
            self._get_x(index),
            self._get_y(index),
            self._get_z(index),
            self._get_m(index),
        )

    def _set_point_2d(self, index, value):
        logger.debug(">>> Entering _set_point_2d(index=%s,value=%s)", index, value)
        x, y = value
        self._set_x(index, x)
        self._set_y(index, y)
        logger.debug("<<< Exiting _set_point_2d(index=%s,value=%s)", index, value)

    def _set_point_3d(self, index, value):
        logger.debug(">>> Entering _set_point_3d(index=%s,value=%s)", index, value)
        x, y, z = value
        self._set_x(index, x)
        self._set_y(index, y)
        self._set_z(index, z)
        logger.debug("<<< Exiting _set_point_3d(index=%s,value=%s)", index, value)

    def _set_point_3d_m(self, index, value):
        logger.debug(">>> Entering _set_point_3d_m(index=%s,value=%s)", index, value)
        x, y, m = value
        self._set_x(index, x)
        self._set_y(index, y)
        self._set_m(index, m)
        logger.debug("<<< Exiting _set_point_3d_m(index=%s,value=%s)", index, value)

    def _set_point_4d(self, index, value):
        logger.debug(">>> Entering _set_point_4d(index=%s,value=%s)", index, value)
        x, y, z, m = value
        self._set_x(index, x)
        self._set_y(index, y)
        self._set_z(index, z)
        self._set_m(index, m)
        logger.debug("<<< Exiting _set_point_4d(index=%s,value=%s)", index, value)

    # #### Ordinate getting and setting routines ####
    def getOrdinate(self, dimension, index):
        "Return the value for the given dimension and index."
        logger.debug(">>> Entering getOrdinate(dimension=%s,index=%s)", dimension, index)
        self._checkindex(index)
        self._checkdim(dimension)
        logger.debug("<<< Exiting getOrdinate(dimension=%s,index=%s)", dimension, index)
        return capi.cs_getordinate(self.ptr, index, dimension, byref(c_double()))

    def setOrdinate(self, dimension, index, value):
        "Set the value for the given dimension and index."
        logger.debug(">>> Entering setOrdinate(dimension=%s,index=%s,value=%s)", dimension, index, value)
        self._checkindex(index)
        self._checkdim(dimension)
        capi.cs_setordinate(self.ptr, index, dimension, value)
        logger.debug("<<< Exiting setOrdinate(dimension=%s,index=%s,value=%s)", dimension, index, value)

    def getX(self, index):
        "Get the X value at the index."
        logger.debug(">>> Entering getX(index=%s)", index)
        logger.debug("<<< Exiting getX(index=%s)", index)
        return self.getOrdinate(0, index)

    def setX(self, index, value):
        "Set X with the value at the given index."
        logger.debug(">>> Entering setX(index=%s,value=%s)", index, value)
        self.setOrdinate(0, index, value)
        logger.debug("<<< Exiting setX(index=%s,value=%s)", index, value)

    def getY(self, index):
        "Get the Y value at the given index."
        logger.debug(">>> Entering getY(index=%s)", index)
        logger.debug("<<< Exiting getY(index=%s)", index)
        return self.getOrdinate(1, index)

    def setY(self, index, value):
        "Set Y with the value at the given index."
        logger.debug(">>> Entering setY(index=%s,value=%s)", index, value)
        self.setOrdinate(1, index, value)
        logger.debug("<<< Exiting setY(index=%s,value=%s)", index, value)

    def getZ(self, index):
        "Get Z with the value at the given index."
        logger.debug(">>> Entering getZ(index=%s)", index)
        logger.debug("<<< Exiting getZ(index=%s)", index)
        return self.getOrdinate(2, index)

    def setZ(self, index, value):
        "Set Z with the value at the given index."
        logger.debug(">>> Entering setZ(index=%s,value=%s)", index, value)
        self.setOrdinate(2, index, value)
        logger.debug("<<< Exiting setZ(index=%s,value=%s)", index, value)

    def getM(self, index):
        "Get M with the value at the given index."
        logger.debug(">>> Entering getM(index=%s)", index)
        logger.debug("<<< Exiting getM(index=%s)", index)
        return self.getOrdinate(3, index)

    def setM(self, index, value):
        "Set M with the value at the given index."
        logger.debug(">>> Entering setM(index=%s,value=%s)", index, value)
        self.setOrdinate(3, index, value)
        logger.debug("<<< Exiting setM(index=%s,value=%s)", index, value)

    # ### Dimensions ###
    @property
    def size(self):
        "Return the size of this coordinate sequence."
        logger.debug(">>> Entering size()")
        logger.debug("<<< Exiting size()")
        return capi.cs_getsize(self.ptr, byref(c_uint()))

    @property
    def dims(self):
        "Return the dimensions of this coordinate sequence."
        logger.debug(">>> Entering dims()")
        logger.debug("<<< Exiting dims()")
        return capi.cs_getdims(self.ptr, byref(c_uint()))

    @property
    def hasz(self):
        """
        Return whether this coordinate sequence is 3D. This property value is
        inherited from the parent Geometry.
        """
        logger.debug(">>> Entering hasz()")
        logger.debug("<<< Exiting hasz()")
        return self._z

    @property
    def hasm(self):
        """
        Return whether this coordinate sequence has M dimension.
        """
        logger.debug(">>> Entering hasm()")
        if geos_version_tuple() >= (3, 14):
            logger.debug("<<< Exiting hasm()")
            return capi.cs_hasm(self._ptr)
        else:
            raise NotImplementedError(
                "GEOSCoordSeq with an M dimension requires GEOS 3.14+."
            )

    # ### Other Methods ###
    def clone(self):
        "Clone this coordinate sequence."
        logger.debug(">>> Entering clone()")
        logger.debug("<<< Exiting clone()")
        return GEOSCoordSeq(capi.cs_clone(self.ptr), self.hasz)

    @property
    def kml(self):
        "Return the KML representation for the coordinates."
        logger.debug(">>> Entering kml()")
        logger.debug("kml(): coords → %s", coords)
        logger.debug("kml(self=%s): coords → %s", self, coords)
        if self.hasz:
            coords = [f"{coord[0]},{coord[1]},{coord[2]}" for coord in self]
        else:
            coords = [f"{coord[0]},{coord[1]},0" for coord in self]

        coordinate_string = " ".join(coords)
        logger.debug("kml(self=%s): coordinate_string → %s", self, coordinate_string)
        logger.debug("kml(): coordinate_string → %s", coordinate_string)
        logger.debug("<<< Exiting kml()")
        return f"<coordinates>{coordinate_string}</coordinates>"

    @property
    def tuple(self):
        "Return a tuple version of this coordinate sequence."
        logger.debug(">>> Entering tuple()")
        n = self.size
        get_point = self._point_getter
        logger.debug("tuple(self=%s): get_point → %s", self, get_point)
        if n == 1:
            return get_point(0)
        logger.debug("<<< Exiting tuple()")
        return tuple(get_point(i) for i in range(n))

    @property
    def is_counterclockwise(self):
        """Return whether this coordinate sequence is counterclockwise."""
        logger.debug(">>> Entering is_counterclockwise()")
        ret = c_byte()
        logger.debug("is_counterclockwise(self=%s): ret → %s", self, ret)
        logger.debug("is_counterclockwise(): ret → %s", ret)
        if not capi.cs_is_ccw(self.ptr, byref(ret)):
            raise GEOSException(
                'Error encountered in GEOS C function "%s".' % capi.cs_is_ccw.func_name
            )
        logger.debug("<<< Exiting is_counterclockwise()")
        return ret.value == 1
