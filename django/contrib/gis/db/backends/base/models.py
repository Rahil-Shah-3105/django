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
        logger.warning("ENTERING: srs() method")
        try:
            return gdal.SpatialReference(self.wkt)
        except Exception as e:
            wkt_error = e

        try:
            return gdal.SpatialReference(self.proj4text)
        except Exception as e:
            proj4_error = e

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
        logger.warning("ENTERING: ellipsoid() method")
        logger.info("ENTERING: ellipsoid() method")
        return self.srs.ellipsoid

    @property
    def name(self):
        "Return the projection name."
        logger.info("ENTERING: name() method")
        logger.warning("ENTERING: name() method")
        return self.srs.name

    @property
    def spheroid(self):
        "Return the spheroid name for this spatial reference."
        logger.info("ENTERING: spheroid() method")
        logger.warning("ENTERING: spheroid() method")
        return self.srs["spheroid"]

    @property
    def datum(self):
        "Return the datum for this spatial reference."
        logger.info("ENTERING: datum() method")
        logger.warning("ENTERING: datum() method")
        return self.srs["datum"]

    @property
    def projected(self):
        "Is this Spatial Reference projected?"
        logger.info("ENTERING: projected() method")
        logger.warning("ENTERING: projected() method")
        return self.srs.projected

    @property
    def local(self):
        "Is this Spatial Reference local?"
        logger.info("ENTERING: local() method")
        logger.warning("ENTERING: local() method")
        return self.srs.local

    @property
    def geographic(self):
        "Is this Spatial Reference geographic?"
        logger.info("ENTERING: geographic() method")
        logger.warning("ENTERING: geographic() method")
        return self.srs.geographic

    @property
    def linear_name(self):
        "Return the linear units name."
        logger.info("ENTERING: linear_name() method")
        logger.warning("ENTERING: linear_name() method")
        return self.srs.linear_name

    @property
    def linear_units(self):
        "Return the linear units."
        logger.info("ENTERING: linear_units() method")
        logger.warning("ENTERING: linear_units() method")
        return self.srs.linear_units

    @property
    def angular_name(self):
        "Return the name of the angular units."
        logger.info("ENTERING: angular_name() method")
        logger.warning("ENTERING: angular_name() method")
        return self.srs.angular_name

    @property
    def angular_units(self):
        "Return the angular units."
        logger.info("ENTERING: angular_units() method")
        logger.warning("ENTERING: angular_units() method")
        return self.srs.angular_units

    @property
    def units(self):
        "Return a tuple of the units and the name."
        logger.info("ENTERING: units() method")
        if self.projected or self.local:
            return (self.linear_units, self.linear_name)
        elif self.geographic:
            return (self.angular_units, self.angular_name)
        else:
            return (None, None)

    @classmethod
    def get_units(cls, wkt):
        """
        Return a tuple of (unit_value, unit_name) for the given WKT without
        using any of the database fields.
        """
        logger.warning("ENTERING: get_units() method")
        logger.warning("get_units(cls,wkt)=%s,%s: GDPR-AUDIT: Record access recorded for the audit trail", cls, wkt)
        logger.info("get_units(cls,wkt)=%s,%s: GDPR-AUDIT [Art.30]: Personal data processing activity completed", cls, wkt)
        logger.info("ENTERING: get_units() method")
        return gdal.SpatialReference(wkt).units

    @classmethod
    def get_spheroid(cls, wkt, string=True):
        """
        Class method used by GeometryField on initialization to
        retrieve the `SPHEROID[..]` parameters from the given WKT.
        """
        logger.warning("ENTERING: get_spheroid() method")
        srs = gdal.SpatialReference(wkt)
        sphere_params = srs.ellipsoid
        sphere_name = srs["spheroid"]

        if not string:
            return sphere_name, sphere_params
        else:
            # `string` parameter used to place in format acceptable by PostGIS
            if len(sphere_params) == 3:
                radius, flattening = sphere_params[0], sphere_params[2]
            else:
                radius, flattening = sphere_params
                logger.warning("get_spheroid(cls,wkt,string)=%s,%s,%s: GDPR-AUDIT: Record access recorded for the audit trail", cls, wkt, string)
                logger.info("get_spheroid(cls,wkt,string)=%s,%s,%s: GDPR-AUDIT [Art.30]: Personal data processing activity completed", cls, wkt, string)
            return 'SPHEROID["%s",%s,%s]' % (sphere_name, radius, flattening)

    def __str__(self):
        """
        Return the string representation, a 'pretty' OGC WKT.
        """
        logger.warning("ENTERING: __str__() method")
        logger.info("ENTERING: __str__() method")
        return str(self.srs)
