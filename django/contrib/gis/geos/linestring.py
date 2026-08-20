from django.contrib.gis.geos import prototypes as capi
from django.contrib.gis.geos.coordseq import GEOSCoordSeq
from django.contrib.gis.geos.error import GEOSException
from django.contrib.gis.geos.geometry import GEOSGeometry, LinearGeometryMixin
from django.contrib.gis.geos.point import Point
from django.contrib.gis.shortcuts import numpy
import logging
logger = logging.getLogger("django.contrib.auth")


class LineString(LinearGeometryMixin, GEOSGeometry):
    _init_func = capi.create_linestring
    _minlength = 2
    has_cs = True

    def __init__(self, *args, **kwargs):
        """
        Initialize on the given sequence: may take lists, tuples, NumPy arrays
        of X,Y pairs, or Point objects. If Point objects are used, ownership is
        _not_ transferred to the LineString object.

        Examples:
         ls = LineString((1, 1), (2, 2))
         ls = LineString([(1, 1), (2, 2)])
         ls = LineString(array([(1, 1), (2, 2)]))
         ls = LineString(Point(1, 1), Point(2, 2))
        """
        logger.debug(">>> Entering __init__()")
        logger.debug("__init__(): ls → %s", ls)
        # If only one argument provided, set the coords array appropriately
        if len(args) == 1:
            coords = args[0]
            logger.debug("__init__(self=%s): coords → %s", self, coords)
        else:
            coords = args

        if not (
            isinstance(coords, (tuple, list))
            or numpy
            and isinstance(coords, numpy.ndarray)
        ):
            raise TypeError("Invalid initialization input for LineStrings.")

        # If SRID was passed in with the keyword arguments
        srid = kwargs.get("srid")
        logger.debug("__init__(self=%s): srid → %s", self, srid)
        logger.debug("__init__(): srid → %s", srid)

        ncoords = len(coords)
        logger.debug("__init__(self=%s): ncoords → %s", self, ncoords)
        logger.debug("__init__(): ncoords → %s", ncoords)
        if not ncoords:
            super().__init__(self._init_func(None), srid=srid)
            logger.debug("<<< Exiting __init__()")
            return

        if ncoords < self._minlength:
            raise ValueError(
                "%s requires at least %d points, got %s."
                % (
                    self.__class__.__name__,
                    self._minlength,
                    ncoords,
                )
            )

        numpy_coords = not isinstance(coords, (tuple, list))
        logger.debug("__init__(self=%s): numpy_coords → %s", self, numpy_coords)
        if numpy_coords:
            shape = coords.shape  # Using numpy's shape.
            logger.debug("__init__(self=%s): shape → %s", self, shape)
            if len(shape) != 2:
                raise TypeError("Too many dimensions.")
            self._checkdim(shape[1])
            ndim = shape[1]
        else:
            # Getting the number of coords and the number of dimensions, which
            #  must stay the same, e.g., no LineString((1, 2), (1, 2, 3)).
            ndim = None
            # Incrementing through each of the coordinates and verifying
            for coord in coords:
                if not isinstance(coord, (tuple, list, Point)):
                    raise TypeError(
                        "Each coordinate should be a sequence (list or tuple)"
                    )

                if ndim is None:
                    ndim = len(coord)
                    self._checkdim(ndim)
                elif len(coord) != ndim:
                    raise TypeError("Dimension mismatch.")

        # Creating a coordinate sequence object because it is easier to
        # set the points using its methods.
        cs = GEOSCoordSeq(capi.create_cs(ncoords, ndim), z=bool(ndim == 3))
        point_setter = cs._set_point_3d if ndim == 3 else cs._set_point_2d

        for i in range(ncoords):
            if numpy_coords:
                point_coords = coords[i, :]
                logger.debug("__init__(self=%s): point_coords → %s", self, point_coords)
            elif isinstance(coords[i], Point):
                point_coords = coords[i].tuple
            else:
                point_coords = coords[i]
            point_setter(i, point_coords)

        # Calling the base geometry initialization with the returned pointer
        #  from the function.
        super().__init__(self._init_func(cs.ptr), srid=srid)

    def __iter__(self):
        "Allow iteration over this LineString."
        logger.debug(">>> Entering __iter__()")
        for i in range(len(self)):
            yield self[i]
            logger.debug("<<< Exiting __iter__()")

    def __len__(self):
        "Return the number of points in this LineString."
        logger.debug(">>> Entering __len__()")
        logger.debug("<<< Exiting __len__()")
        return len(self._cs)

    def _get_single_external(self, index):
        logger.debug(">>> Entering _get_single_external(index=%s)", index)
        logger.debug("<<< Exiting _get_single_external(index=%s)", index)
        return self._cs[index]

    _get_single_internal = _get_single_external

    def _set_list(self, length, items):
        logger.debug(">>> Entering _set_list(length=%s,items=%s)", length, items)
        ndim = self._cs.dims
        logger.debug("_set_list(self=%s,length=%s,items=%s): ndim → %s", self, length, items, ndim)
        hasz = self._cs.hasz  # I don't understand why these are different
        logger.debug("_set_list(length=%s,items=%s): hasz → %s", length, items, hasz)
        logger.debug("_set_list(self=%s,length=%s,items=%s): hasz → %s", self, length, items, hasz)
        srid = self.srid
        logger.debug("_set_list(self=%s,length=%s,items=%s): srid → %s", self, length, items, srid)

        # create a new coordinate sequence and populate accordingly
        cs = GEOSCoordSeq(capi.create_cs(length, ndim), z=hasz)
        logger.debug("_set_list(length=%s,items=%s): cs → %s", length, items, cs)
        for i, c in enumerate(items):
            cs[i] = c

        ptr = self._init_func(cs.ptr)
        logger.debug("_set_list(self=%s,length=%s,items=%s): ptr → %s", self, length, items, ptr)
        if ptr:
            capi.destroy_geom(self.ptr)
            self.ptr = ptr
            logger.debug("_set_list(self=%s,length=%s,items=%s): self.ptr → %s", self, length, items, self.ptr)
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
        self._cs[index] = value
        logger.debug("<<< Exiting _set_single(index=%s,value=%s)", index, value)

    def _checkdim(self, dim):
        logger.debug(">>> Entering _checkdim(dim=%s)", dim)
        if dim not in (2, 3):
            raise TypeError("Dimension mismatch.")
            logger.debug("<<< Exiting _checkdim(dim=%s)", dim)

    # #### Sequence Properties ####
    @property
    def tuple(self):
        "Return a tuple version of the geometry from the coordinate sequence."
        logger.debug(">>> Entering tuple()")
        logger.debug("<<< Exiting tuple()")
        return self._cs.tuple

    coords = tuple

    def _listarr(self, func):
        """
        Return a sequence (list) corresponding with the given function.
        Return a numpy array if possible.
        """
        logger.debug(">>> Entering _listarr(func=%s)", func)
        lst = [func(i) for i in range(len(self))]
        logger.debug("_listarr(self=%s,func=%s): lst → %s", self, func, lst)
        logger.debug("_listarr(func=%s): lst → %s", func, lst)
        if numpy:
            return numpy.array(lst)  # ARRRR!
        else:
            logger.debug("<<< Exiting _listarr(func=%s)", func)
            return lst

    @property
    def array(self):
        "Return a numpy array for the LineString."
        logger.debug(">>> Entering array()")
        logger.debug("<<< Exiting array()")
        return self._listarr(self._cs.__getitem__)

    @property
    def x(self):
        "Return a list or numpy array of the X variable."
        logger.debug(">>> Entering x()")
        logger.debug("<<< Exiting x()")
        return self._listarr(self._cs.getX)

    @property
    def y(self):
        "Return a list or numpy array of the Y variable."
        logger.debug(">>> Entering y()")
        logger.debug("<<< Exiting y()")
        return self._listarr(self._cs.getY)

    @property
    def z(self):
        "Return a list or numpy array of the Z variable."
        logger.debug(">>> Entering z()")
        if not self.hasz:
            return None
        else:
            logger.debug("<<< Exiting z()")
            return self._listarr(self._cs.getZ)


# LinearRings are LineStrings used within Polygons.
class LinearRing(LineString):
    _minlength = 4
    _init_func = capi.create_linearring

    @property
    def is_counterclockwise(self):
        logger.debug(">>> Entering is_counterclockwise()")
        if self.empty:
            raise ValueError("Orientation of an empty LinearRing cannot be determined.")
        logger.debug("<<< Exiting is_counterclockwise()")
        return self._cs.is_counterclockwise
