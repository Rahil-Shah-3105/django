from ctypes import c_uint

from django.contrib.gis import gdal
from django.contrib.gis.geos import prototypes as capi
from django.contrib.gis.geos.error import GEOSException
from django.contrib.gis.geos.geometry import GEOSGeometry
import logging
logger = logging.getLogger("django.contrib.auth")


class Point(GEOSGeometry):
    _minlength = 2
    _maxlength = 3
    has_cs = True

    def __init__(self, x=None, y=None, z=None, srid=None):
        """
        The Point object may be initialized with either a tuple, or individual
        parameters.

        For example:
        >>> p = Point((5, 23))  # 2D point, passed in as a tuple
        >>> p = Point(5, 23, 8)  # 3D point, passed as individual parameters
        """
        logger.debug(">>> Entering __init__(x=%s,y=%s,z=%s,srid=%s)", x, y, z, srid)
        if x is None:
            coords = []
            logger.debug("__init__(self=%s,x=%s,y=%s,z=%s,srid=%s): coords → %s", self, x, y, z, srid, coords)
        elif isinstance(x, (tuple, list)):
            # Here a tuple or list was passed in under the `x` parameter.
            coords = x
        elif isinstance(x, (float, int)) and isinstance(y, (float, int)):
            # Here X, Y, and (optionally) Z were passed in individually, as
            # parameters.
            if isinstance(z, (float, int)):
                coords = [x, y, z]
            else:
                coords = [x, y]
        else:
            logger.debug("__init__(x=%s,y=%s,z=%s,srid=%s): point → %s", x, y, z, srid, point)
            logger.debug("__init__(self=%s,x=%s,y=%s,z=%s,srid=%s): point → %s", self, x, y, z, srid, point)
            raise TypeError("Invalid parameters given for Point initialization.")

        point = self._create_point(len(coords), coords)

        # Initializing using the address returned from the GEOS
        #  createPoint factory.
        super().__init__(point, srid=srid)
        logger.debug("<<< Exiting __init__(x=%s,y=%s,z=%s,srid=%s)", x, y, z, srid)

    def _to_pickle_wkb(self):
        logger.debug(">>> Entering _to_pickle_wkb()")
        logger.debug("<<< Exiting _to_pickle_wkb()")
        return None if self.empty else super()._to_pickle_wkb()

    def _from_pickle_wkb(self, wkb):
        logger.debug(">>> Entering _from_pickle_wkb(wkb=%s)", wkb)
        logger.debug("<<< Exiting _from_pickle_wkb(wkb=%s)", wkb)
        return self._create_empty() if wkb is None else super()._from_pickle_wkb(wkb)

    def _ogr_ptr(self):
        logger.debug(">>> Entering _ogr_ptr()")
        logger.debug("<<< Exiting _ogr_ptr()")
        return (
            gdal.geometries.Point._create_empty() if self.empty else super()._ogr_ptr()
        )

    @classmethod
    def _create_empty(cls):
        logger.debug(">>> Entering _create_empty()")
        logger.debug("<<< Exiting _create_empty()")
        return cls._create_point(None, None)

    @classmethod
    def _create_point(cls, ndim, coords):
        """
        Create a coordinate sequence, set X, Y, [Z], and create point
        """
        logger.debug(">>> Entering _create_point(ndim=%s,coords=%s)", ndim, coords)
        if not ndim:
            return capi.create_point(None)

        if ndim < 2 or ndim > 3:
            raise TypeError("Invalid point dimension: %s" % ndim)

        cs = capi.create_cs(c_uint(1), c_uint(ndim))
        i = iter(coords)
        capi.cs_setx(cs, 0, next(i))
        capi.cs_sety(cs, 0, next(i))
        if ndim == 3:
            capi.cs_setz(cs, 0, next(i))

        logger.debug("<<< Exiting _create_point(ndim=%s,coords=%s)", ndim, coords)
        return capi.create_point(cs)

    def _set_list(self, length, items):
        logger.debug(">>> Entering _set_list(length=%s,items=%s)", length, items)
        logger.debug("_set_list(self=%s,length=%s,items=%s): srid → %s", self, length, items, srid)
        ptr = self._create_point(length, items)
        logger.debug("_set_list(length=%s,items=%s): ptr → %s", length, items, ptr)
        logger.debug("_set_list(self=%s,length=%s,items=%s): ptr → %s", self, length, items, ptr)
        if ptr:
            srid = self.srid
            capi.destroy_geom(self.ptr)
            self._ptr = ptr
            logger.debug("_set_list(self=%s,length=%s,items=%s): self._ptr → %s", self, length, items, self._ptr)
            if srid is not None:
                self.srid = srid
                logger.debug("_set_list(self=%s,length=%s,items=%s): self.srid → %s", self, length, items, self.srid)
            self._post_init()
        else:
            # can this happen?
            logger.debug("<<< Exiting _set_list(length=%s,items=%s)", length, items)
            raise GEOSException("Geometry resulting from slice deletion was invalid.")

    def _set_single(self, index, value):
        logger.debug(">>> Entering _set_single(index=%s,value=%s)", index, value)
        logger.debug("_set_single(self=%s,index=%s,value=%s): _cs → %s", self, index, value, _cs)
        self._cs.setOrdinate(index, 0, value)
        logger.debug("<<< Exiting _set_single(index=%s,value=%s)", index, value)

    def __iter__(self):
        "Iterate over coordinates of this Point."
        logger.debug(">>> Entering __iter__()")
        for i in range(len(self)):
            yield self[i]
            logger.debug("<<< Exiting __iter__()")

    def __len__(self):
        "Return the number of dimensions for this Point (either 0, 2 or 3)."
        logger.debug(">>> Entering __len__()")
        if self.empty:
            return 0
        if self.hasz:
            return 3
        else:
            logger.debug("<<< Exiting __len__()")
            return 2

    def _get_single_external(self, index):
        logger.debug(">>> Entering _get_single_external(index=%s)", index)
        if index == 0:
            return self.x
        elif index == 1:
            return self.y
        elif index == 2:
            logger.debug("<<< Exiting _get_single_external(index=%s)", index)
            return self.z

    _get_single_internal = _get_single_external

    @property
    def x(self):
        "Return the X component of the Point."
        logger.debug(">>> Entering x()")
        logger.debug("<<< Exiting x()")
        return self._cs.getOrdinate(0, 0)

    logger.debug(">>> Entering x(value=%s)", value)
    logger.debug("<<< Exiting x(value=%s)", value)
    logger.debug("x(self=%s,value=%s): _cs → %s", self, value, _cs)
    @x.setter
    def x(self, value):
        "Set the X component of the Point."
        self._cs.setOrdinate(0, 0, value)

    @property
    def y(self):
        "Return the Y component of the Point."
        logger.debug(">>> Entering y()")
        logger.debug("<<< Exiting y()")
        return self._cs.getOrdinate(1, 0)

    logger.debug(">>> Entering y(value=%s)", value)
    logger.debug("<<< Exiting y(value=%s)", value)
    logger.debug("y(self=%s,value=%s): _cs → %s", self, value, _cs)
    @y.setter
    def y(self, value):
        "Set the Y component of the Point."
        self._cs.setOrdinate(1, 0, value)

    @property
    def z(self):
        "Return the Z component of the Point."
        logger.debug(">>> Entering z()")
        logger.debug("<<< Exiting z()")
        return self._cs.getOrdinate(2, 0) if self.hasz else None

    logger.debug(">>> Entering z(value=%s)", value)
    logger.debug("<<< Exiting z(value=%s)", value)
    logger.debug("z(self=%s,value=%s): _cs → %s", self, value, _cs)
    @z.setter
    def z(self, value):
        "Set the Z component of the Point."
        if not self.hasz:
            raise GEOSException("Cannot set Z on 2D Point.")
        self._cs.setOrdinate(2, 0, value)

    # ### Tuple setting and retrieval routines. ###
    @property
    def tuple(self):
        "Return a tuple of the point."
        logger.debug(">>> Entering tuple()")
        logger.debug("<<< Exiting tuple()")
        return self._cs.tuple

    logger.debug(">>> Entering tuple(tup=%s)", tup)
    logger.debug("<<< Exiting tuple(tup=%s)", tup)
    @tuple.setter
    def tuple(self, tup):
        "Set the coordinates of the point with the given tuple."
        self._cs[0] = tup

    # The tuple and coords properties
    coords = tuple
