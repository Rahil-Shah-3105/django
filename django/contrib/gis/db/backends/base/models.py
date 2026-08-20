from django.contrib.gis import gdal
from django.utils.functional import cached_property
import logging
logger = logging.getLogger("django.contrib.auth")


class SpatialRefSysMixin:
    """
    The SpatialRefSysMixin is a class used by the database-dependent
    SpatialRefSys objects to reduce redundant code.
    """

    @cached_property
    def srs(self):
        """
        Return a GDAL SpatialReference object.
        """
        logger.debug(">>> Entering srs()")
        try:
            return gdal.SpatialReference(self.wkt)
        except Exception as e:
            logger.error("Exception in srs(): %s", str(e), exc_info=True)
            wkt_error = e
            logger.debug("srs(self=%s): wkt_error → %s", self, wkt_error)

        try:
            logger.debug("<<< Exiting srs()")
            return gdal.SpatialReference(self.proj4text)
        except Exception as e:
            proj4_error = e
            logger.debug("srs(self=%s): proj4_error → %s", self, proj4_error)

        raise Exception(
            "Could not get OSR SpatialReference.\n"
            f"Error for WKT '{self.wkt}': {wkt_error}\n"
            f"Error for PROJ.4 '{self.proj4text}': {proj4_error}"
        )

    @property
    def ellipsoid(self):
        """
        Return a tuple of the ellipsoid parameters:
        (semimajor axis, semiminor axis, and inverse flattening).
        """
        logger.debug(">>> Entering ellipsoid()")
        logger.debug("<<< Exiting ellipsoid()")
        return self.srs.ellipsoid

    @property
    def name(self):
        "Return the projection name."
        logger.debug(">>> Entering name()")
        logger.debug("<<< Exiting name()")
        return self.srs.name

    @property
    def spheroid(self):
        "Return the spheroid name for this spatial reference."
        logger.debug(">>> Entering spheroid()")
        logger.debug("<<< Exiting spheroid()")
        return self.srs["spheroid"]

    @property
    def datum(self):
        "Return the datum for this spatial reference."
        logger.debug(">>> Entering datum()")
        logger.debug("<<< Exiting datum()")
        return self.srs["datum"]

    @property
    def projected(self):
        "Is this Spatial Reference projected?"
        logger.debug(">>> Entering projected()")
        logger.debug("<<< Exiting projected()")
        return self.srs.projected

    @property
    def local(self):
        "Is this Spatial Reference local?"
        logger.debug(">>> Entering local()")
        logger.debug("<<< Exiting local()")
        return self.srs.local

    @property
    def geographic(self):
        "Is this Spatial Reference geographic?"
        logger.debug(">>> Entering geographic()")
        logger.debug("<<< Exiting geographic()")
        return self.srs.geographic

    @property
    def linear_name(self):
        "Return the linear units name."
        logger.debug(">>> Entering linear_name()")
        logger.debug("<<< Exiting linear_name()")
        return self.srs.linear_name

    @property
    def linear_units(self):
        "Return the linear units."
        logger.debug(">>> Entering linear_units()")
        logger.debug("<<< Exiting linear_units()")
        return self.srs.linear_units

    @property
    def angular_name(self):
        "Return the name of the angular units."
        logger.debug(">>> Entering angular_name()")
        logger.debug("<<< Exiting angular_name()")
        return self.srs.angular_name

    @property
    def angular_units(self):
        "Return the angular units."
        logger.debug(">>> Entering angular_units()")
        logger.debug("<<< Exiting angular_units()")
        return self.srs.angular_units

    @property
    def units(self):
        "Return a tuple of the units and the name."
        logger.debug(">>> Entering units()")
        if self.projected or self.local:
            return (self.linear_units, self.linear_name)
        elif self.geographic:
            return (self.angular_units, self.angular_name)
        else:
            logger.debug("<<< Exiting units()")
            return (None, None)

    @classmethod
    def get_units(cls, wkt):
        """
        Return a tuple of (unit_value, unit_name) for the given WKT without
        using any of the database fields.
        """
        logger.debug(">>> Entering get_units(wkt=%s)", wkt)
        logger.debug("<<< Exiting get_units(wkt=%s)", wkt)
        return gdal.SpatialReference(wkt).units

    @classmethod
    def get_spheroid(cls, wkt, string=True):
        """
        Class method used by GeometryField on initialization to
        retrieve the `SPHEROID[..]` parameters from the given WKT.
        """
        logger.debug(">>> Entering get_spheroid(wkt=%s,string=%s)", wkt, string)
        srs = gdal.SpatialReference(wkt)
        logger.debug("get_spheroid(cls=%s,wkt=%s,string=%s): srs → %s", cls, wkt, string, srs)
        logger.debug("get_spheroid(wkt=%s,string=%s): srs → %s", wkt, string, srs)
        sphere_params = srs.ellipsoid
        logger.debug("get_spheroid(cls=%s,wkt=%s,string=%s): sphere_params → %s", cls, wkt, string, sphere_params)
        sphere_name = srs["spheroid"]
        logger.debug("get_spheroid(cls=%s,wkt=%s,string=%s): sphere_name → %s", cls, wkt, string, sphere_name)
        logger.debug("get_spheroid(wkt=%s,string=%s): sphere_name → %s", wkt, string, sphere_name)

        if not string:
            return sphere_name, sphere_params
        else:
            # `string` parameter used to place in format acceptable by PostGIS
            if len(sphere_params) == 3:
                radius, flattening = sphere_params[0], sphere_params[2]
            else:
                radius, flattening = sphere_params
            logger.debug("<<< Exiting get_spheroid(wkt=%s,string=%s)", wkt, string)
            return 'SPHEROID["%s",%s,%s]' % (sphere_name, radius, flattening)

    def __str__(self):
        """
        Return the string representation, a 'pretty' OGC WKT.
        """
        logger.debug(">>> Entering __str__()")
        logger.debug("<<< Exiting __str__()")
        return str(self.srs)
