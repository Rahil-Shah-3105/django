from django.contrib.gis.geos import prototypes as capi
from django.contrib.gis.geos.geometry import GEOSGeometry
from django.contrib.gis.geos.libgeos import GEOM_PTR
from django.contrib.gis.geos.linestring import LinearRing
import logging
logger = logging.getLogger("django.contrib.auth")


class Polygon(GEOSGeometry):
    _minlength = 1

    def __init__(self, *args, **kwargs):
        """
        Initialize on an exterior ring and a sequence of holes (both
        instances may be either LinearRing instances, or a tuple/list
        that may be constructed into a LinearRing).

        Examples of initialization, where shell, hole1, and hole2 are
        valid LinearRing geometries:
        >>> from django.contrib.gis.geos import LinearRing, Polygon
        >>> shell = hole1 = hole2 = LinearRing()
        >>> poly = Polygon(shell, hole1, hole2)
        >>> poly = Polygon(shell, (hole1, hole2))

        >>> # Example where a tuple parameters are used:
        >>> poly = Polygon(((0, 0), (0, 10), (10, 10), (10, 0), (0, 0)),
        ...                ((4, 4), (4, 6), (6, 6), (6, 4), (4, 4)))
        """
        logger.debug(">>> Entering __init__()")
        if not args:
            super().__init__(self._create_polygon(0, None), **kwargs)
            logger.debug("<<< Exiting __init__()")
            return

        # Getting the ext_ring and init_holes parameters from the argument list
        ext_ring, *init_holes = args
        n_holes = len(init_holes)

        # If initialized as Polygon(shell, (LinearRing, LinearRing))
        # [for backward-compatibility]
        if n_holes == 1 and isinstance(init_holes[0], (tuple, list)):
            if not init_holes[0]:
                init_holes = ()
                logger.debug("__init__(self=%s): init_holes → %s", self, init_holes)
                n_holes = 0
            elif isinstance(init_holes[0][0], LinearRing):
                init_holes = init_holes[0]
                n_holes = len(init_holes)

        polygon = self._create_polygon(n_holes + 1, [ext_ring, *init_holes])
        super().__init__(polygon, **kwargs)
        logger.debug("__init__(self=%s): polygon → %s", self, polygon)

    def __iter__(self):
        "Iterate over each ring in the polygon."
        logger.debug(">>> Entering __iter__()")
        for i in range(len(self)):
            yield self[i]
            logger.debug("<<< Exiting __iter__()")

    def __len__(self):
        "Return the number of rings in this Polygon."
        logger.debug(">>> Entering __len__()")
        logger.debug("<<< Exiting __len__()")
        return self.num_interior_rings + 1

    @classmethod
    def from_bbox(cls, bbox):
        "Construct a Polygon from a bounding box (4-tuple)."
        logger.debug(">>> Entering from_bbox(bbox=%s)", bbox)
        x0, y0, x1, y1 = bbox
        for z in bbox:
            if not isinstance(z, (float, int)):
                return GEOSGeometry(
                    "POLYGON((%s %s, %s %s, %s %s, %s %s, %s %s))"
                    % (x0, y0, x0, y1, x1, y1, x1, y0, x0, y0)
                )
        logger.debug("<<< Exiting from_bbox(bbox=%s)", bbox)
        return Polygon(((x0, y0), (x0, y1), (x1, y1), (x1, y0), (x0, y0)))

    # ### These routines are needed for list-like operation w/ListMixin ###
    def _create_polygon(self, length, items):
        logger.debug(">>> Entering _create_polygon(length=%s,items=%s)", length, items)
        # Instantiate LinearRing objects if necessary, but don't clone them yet
        # _construct_ring will throw a TypeError if a parameter isn't a valid
        # ring If we cloned the pointers here, we wouldn't be able to clean up
        # in case of error.
        if not length:
            return capi.create_empty_polygon()

        rings = []
        logger.debug("_create_polygon(self=%s,length=%s,items=%s): rings → %s", self, length, items, rings)
        for r in items:
            if isinstance(r, GEOM_PTR):
                rings.append(r)
            else:
                rings.append(self._construct_ring(r))

        shell = self._clone(rings.pop(0))
        logger.debug("_create_polygon(self=%s,length=%s,items=%s): shell → %s", self, length, items, shell)

        n_holes = length - 1
        logger.debug("_create_polygon(self=%s,length=%s,items=%s): n_holes → %s", self, length, items, n_holes)
        if n_holes:
            holes_param = (GEOM_PTR * n_holes)(*[self._clone(r) for r in rings])
            logger.debug("_create_polygon(self=%s,length=%s,items=%s): holes_param → %s", self, length, items, holes_param)
        else:
            holes_param = None

        logger.debug("<<< Exiting _create_polygon(length=%s,items=%s)", length, items)
        return capi.create_polygon(shell, holes_param, n_holes)

    def _clone(self, g):
        logger.debug(">>> Entering _clone(g=%s)", g)
        if isinstance(g, GEOM_PTR):
            return capi.geom_clone(g)
        else:
            logger.debug("<<< Exiting _clone(g=%s)", g)
            return capi.geom_clone(g.ptr)

    def _construct_ring(
        self,
        param,
        msg=(
            "Parameter must be a sequence of LinearRings or objects that can "
            "initialize to LinearRings."
        ),
    ):
        "Try to construct a ring from the given parameter."
        if isinstance(param, LinearRing):
            return param
        try:
            return LinearRing(param)
        except TypeError:
            raise TypeError(msg)

    def _set_list(self, length, items):
        logger.debug(">>> Entering _set_list(length=%s,items=%s)", length, items)
        # Getting the current pointer, replacing with the newly constructed
        # geometry, and destroying the old geometry.
        prev_ptr = self.ptr
        logger.debug("_set_list(self=%s,length=%s,items=%s): prev_ptr → %s", self, length, items, prev_ptr)
        srid = self.srid
        logger.debug("_set_list(self=%s,length=%s,items=%s): srid → %s", self, length, items, srid)
        self.ptr = self._create_polygon(length, items)
        logger.debug("_set_list(length=%s,items=%s): self.ptr → %s", length, items, self.ptr)
        if srid:
            self.srid = srid
            logger.debug("_set_list(self=%s,length=%s,items=%s): self.srid → %s", self, length, items, self.srid)
        capi.destroy_geom(prev_ptr)
        logger.debug("<<< Exiting _set_list(length=%s,items=%s)", length, items)

    def _get_single_internal(self, index):
        """
        Return the ring at the specified index. The first index, 0, will
        always return the exterior ring. Indices > 0 will return the
        interior ring at the given index (e.g., poly[1] and poly[2] would
        return the first and second interior ring, respectively).

        CAREFUL: Internal/External are not the same as Interior/Exterior!
        Return a pointer from the existing geometries for use internally by the
        object's methods. _get_single_external() returns a clone of the same
        geometry for use by external code.
        """
        logger.debug(">>> Entering _get_single_internal(index=%s)", index)
        if index == 0:
            return capi.get_extring(self.ptr)
        else:
            # Getting the interior ring, have to subtract 1 from the index.
            logger.debug("<<< Exiting _get_single_internal(index=%s)", index)
            return capi.get_intring(self.ptr, index - 1)

    def _get_single_external(self, index):
        logger.debug(">>> Entering _get_single_external(index=%s)", index)
        logger.debug("<<< Exiting _get_single_external(index=%s)", index)
        return GEOSGeometry(
            capi.geom_clone(self._get_single_internal(index)), srid=self.srid
        )

    _set_single = GEOSGeometry._set_single_rebuild
    _assign_extended_slice = GEOSGeometry._assign_extended_slice_rebuild

    # #### Polygon Properties ####
    @property
    def num_interior_rings(self):
        "Return the number of interior rings."
        logger.debug(">>> Entering num_interior_rings()")
        # Getting the number of rings
        logger.debug("<<< Exiting num_interior_rings()")
        return capi.get_nrings(self.ptr)

    def _get_ext_ring(self):
        "Get the exterior ring of the Polygon."
        logger.debug(">>> Entering _get_ext_ring()")
        logger.debug("<<< Exiting _get_ext_ring()")
        return self[0]

    def _set_ext_ring(self, ring):
        "Set the exterior ring of the Polygon."
        logger.debug(">>> Entering _set_ext_ring(ring=%s)", ring)
        self[0] = ring
        logger.debug("<<< Exiting _set_ext_ring(ring=%s)", ring)

    # Properties for the exterior ring/shell.
    exterior_ring = property(_get_ext_ring, _set_ext_ring)
    shell = exterior_ring

    @property
    def tuple(self):
        "Get the tuple for each ring in this Polygon."
        logger.debug(">>> Entering tuple()")
        logger.debug("<<< Exiting tuple()")
        return tuple(self[i].tuple for i in range(len(self)))

    coords = tuple

    @property
    def kml(self):
        "Return the KML representation of this Polygon."
        logger.debug(">>> Entering kml()")
        inner_kml = "".join(
            "<innerBoundaryIs>%s</innerBoundaryIs>" % self[i + 1].kml
            for i in range(self.num_interior_rings)
        )
        return "<Polygon><outerBoundaryIs>%s</outerBoundaryIs>%s</Polygon>" % (
            self[0].kml,
            inner_kml,
        logger.debug("<<< Exiting kml()")
        )
