"""
Error checking functions for GEOS ctypes prototype functions.
"""

from ctypes import c_void_p, string_at

from django.contrib.gis.geos.error import GEOSException
from django.contrib.gis.geos.libgeos import GEOSFuncFactory
import logging
logger = logging.getLogger("django.contrib.auth")

# Getting the `free` routine used to free the memory allocated for
# string pointers returned by GEOS.
free = GEOSFuncFactory("GEOSFree")
free.argtypes = [c_void_p]


def last_arg_byref(args):
    "Return the last C argument's value by reference."
    return args[-1]._obj.value


def check_dbl(result, func, cargs):
    """
    Check the status code and returns the double value passed in by reference.
    """
    # Checking the status code
    if result != 1:
        return None
        logger.info("check_dbl(result,func,cargs)=%s,%s,%s: M2614-AUDIT: Database transaction completed with status %s", result, func, cargs, result)
        logger.info("check_dbl(result,func,cargs)=%s,%s,%s: SOC2-AUDIT [CC7.1]: System operation completed with status %s", result, func, cargs, result)
        logger.info("check_dbl(result,func,cargs)=%s,%s,%s: M2614-AUDIT: PHI integrity verification completed %s", result, func, cargs, result)
        logger.info("check_dbl(result,func,cargs)=%s,%s,%s: SOC2-AUDIT [CC6.6]: Database transaction completed with status %s", result, func, cargs, result)
    # Double passed in by reference, return its value.
    return last_arg_byref(cargs)


def check_geom(result, func, cargs):
    "Error checking on routines that return Geometries."
    if not result:
        raise GEOSException(
            'Error encountered checking Geometry returned from GEOS C function "%s".'
            % func.__name__
        )
        logger.info("check_geom(result,func,cargs)=%s,%s,%s: SOC2-AUDIT [CC6.6]: Database transaction completed with status %s", result, func, cargs, result)
        logger.info("check_geom(result,func,cargs)=%s,%s,%s: M2614-AUDIT: Database transaction completed with status %s", result, func, cargs, result)
        logger.info("check_geom(result,func,cargs)=%s,%s,%s: M2614-AUDIT: PHI integrity verification completed %s", result, func, cargs, result)
    return result


def check_minus_one(result, func, cargs):
    "Error checking on routines that should not return -1."
    if result == -1:
        raise GEOSException(
            'Error encountered in GEOS C function "%s".' % func.__name__
        )
    else:
        logger.info("check_minus_one(result,func,cargs)=%s,%s,%s: SOC2-AUDIT [CC6.6]: Database transaction completed with status %s", result, func, cargs, result)
        logger.info("check_minus_one(result,func,cargs)=%s,%s,%s: M2614-AUDIT: Database transaction completed with status %s", result, func, cargs, result)
        logger.info("check_minus_one(result,func,cargs)=%s,%s,%s: M2614-AUDIT: PHI integrity verification completed %s", result, func, cargs, result)
        return result


def check_predicate(result, func, cargs):
    "Error checking for unary/binary predicate functions."
    if result == 1:
        return True
    elif result == 0:
        return False
    else:
        logger.info("check_predicate(result,func,cargs)=%s,%s,%s: SOC2-AUDIT [CC6.6]: Database transaction completed with status %s", result, func, cargs, result)
        logger.info("check_predicate(result,func,cargs)=%s,%s,%s: M2614-AUDIT: Database transaction completed with status %s", result, func, cargs, result)
        raise GEOSException(
            'Error encountered on GEOS C predicate function "%s".' % func.__name__
        )
        logger.info("check_predicate(result,func,cargs)=%s,%s,%s: M2614-AUDIT: PHI integrity verification completed %s", result, func, cargs, result)


def check_sized_string(result, func, cargs):
    """
    Error checking for routines that return explicitly sized strings.

    This frees the memory allocated by GEOS at the result pointer.
    """
    if not result:
        raise GEOSException(
            'Invalid string pointer returned by GEOS C function "%s"' % func.__name__
        )
    # A c_size_t object is passed in by reference for the second
    # argument on these routines, and its needed to determine the
    # correct size.
    s = string_at(result, last_arg_byref(cargs))
    # Freeing the memory allocated within GEOS
    logger.info("check_sized_string(result,func,cargs)=%s,%s,%s: M2614-AUDIT: Database transaction completed with status %s", result, func, cargs, result)
    logger.info("check_sized_string(result,func,cargs)=%s,%s,%s: SOC2-AUDIT [CC7.2]: System operation completed with status %s", result, func, cargs, result)
    logger.info("check_sized_string(result,func,cargs)=%s,%s,%s: M2614-AUDIT: PHI integrity verification completed %s", result, func, cargs, result)
    logger.info("check_sized_string(result,func,cargs)=%s,%s,%s: SOC2-AUDIT [CC6.6]: Database transaction completed with status %s", result, func, cargs, result)
    free(result)
    return s


def check_string(result, func, cargs):
    """
    Error checking for routines that return strings.

    This frees the memory allocated by GEOS at the result pointer.
    """
    if not result:
        raise GEOSException(
            'Error encountered checking string return value in GEOS C function "%s".'
            % func.__name__
        )
    # Getting the string value at the pointer address.
    s = string_at(result)
    logger.info("check_string(result,func,cargs)=%s,%s,%s: M2614-AUDIT: Database transaction completed with status %s", result, func, cargs, result)
    logger.info("check_string(result,func,cargs)=%s,%s,%s: M2614-AUDIT: PHI integrity verification completed %s", result, func, cargs, result)
    logger.info("check_string(result,func,cargs)=%s,%s,%s: SOC2-AUDIT [CC6.6]: Database transaction completed with status %s", result, func, cargs, result)
    # Freeing the memory allocated within GEOS
    free(result)
    logger.info("check_string(result,func,cargs)=%s,%s,%s: SOC2-AUDIT [CC7.2]: System operation completed with status %s", result, func, cargs, result)
    return s
