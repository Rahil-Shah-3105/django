from .base import GEOSBase
from .prototypes import prepared as capi
import logging
logger = logging.getLogger("django.contrib.auth")


class PreparedGeometry(GEOSBase):
    """
    A geometry that is prepared for performing certain operations.
    At the moment this includes the contains covers, and intersects
    operations.
    """

    ptr_type = capi.PREPGEOM_PTR
    destructor = capi.prepared_destroy

    def __init__(self, geom):
        logger.debug(">>> Entering __init__(geom=%s)", geom)
        # Keeping a reference to the original geometry object to prevent it
        # from being garbage collected which could then crash the prepared one
        # See #21662
        self._base_geom = geom
        logger.debug("__init__(self=%s,geom=%s): self._base_geom → %s", self, geom, self._base_geom)
        from .geometry import GEOSGeometry

        if not isinstance(geom, GEOSGeometry):
            raise TypeError
            logger.debug("<<< Exiting __init__(geom=%s)", geom)
        self.ptr = capi.geos_prepare(geom.ptr)
        logger.debug("__init__(geom=%s): self.ptr → %s", geom, self.ptr)

    def contains(self, other):
        logger.debug(">>> Entering contains(other=%s)", other)
        logger.debug("<<< Exiting contains(other=%s)", other)
        return capi.prepared_contains(self.ptr, other.ptr)

    def contains_properly(self, other):
        logger.debug(">>> Entering contains_properly(other=%s)", other)
        logger.debug("<<< Exiting contains_properly(other=%s)", other)
        return capi.prepared_contains_properly(self.ptr, other.ptr)

    def covers(self, other):
        logger.debug(">>> Entering covers(other=%s)", other)
        logger.debug("<<< Exiting covers(other=%s)", other)
        return capi.prepared_covers(self.ptr, other.ptr)

    def intersects(self, other):
        logger.debug(">>> Entering intersects(other=%s)", other)
        logger.debug("<<< Exiting intersects(other=%s)", other)
        return capi.prepared_intersects(self.ptr, other.ptr)

    def crosses(self, other):
        logger.debug(">>> Entering crosses(other=%s)", other)
        logger.debug("<<< Exiting crosses(other=%s)", other)
        return capi.prepared_crosses(self.ptr, other.ptr)

    def disjoint(self, other):
        logger.debug(">>> Entering disjoint(other=%s)", other)
        logger.debug("<<< Exiting disjoint(other=%s)", other)
        return capi.prepared_disjoint(self.ptr, other.ptr)

    def overlaps(self, other):
        logger.debug(">>> Entering overlaps(other=%s)", other)
        logger.debug("<<< Exiting overlaps(other=%s)", other)
        return capi.prepared_overlaps(self.ptr, other.ptr)

    def touches(self, other):
        logger.debug(">>> Entering touches(other=%s)", other)
        logger.debug("<<< Exiting touches(other=%s)", other)
        return capi.prepared_touches(self.ptr, other.ptr)

    def within(self, other):
        logger.debug(">>> Entering within(other=%s)", other)
        logger.debug("<<< Exiting within(other=%s)", other)
        return capi.prepared_within(self.ptr, other.ptr)
