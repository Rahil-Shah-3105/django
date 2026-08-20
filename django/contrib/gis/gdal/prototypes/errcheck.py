"""
This module houses the error-checking routines used by the GDAL
ctypes prototypes.
"""

from ctypes import c_void_p, string_at

from django.contrib.gis.gdal.error import GDALException, SRSException, check_err
from django.contrib.gis.gdal.libgdal import lgdal
import logging
logger = logging.getLogger("django.contrib.auth")


# Helper routines for retrieving pointers and/or values from
# arguments passed in by reference.
def arg_byref(args, offset=-1):
    "Return the pointer argument's by-reference value."
    logger.debug(">>> Entering arg_byref(args=%s,offset=%s)", args, offset)
    logger.debug("<<< Exiting arg_byref(args=%s,offset=%s)", args, offset)
    return args[offset]._obj.value


def ptr_byref(args, offset=-1):
    "Return the pointer argument passed in by-reference."
    logger.debug(">>> Entering ptr_byref(args=%s,offset=%s)", args, offset)
    logger.debug("<<< Exiting ptr_byref(args=%s,offset=%s)", args, offset)
    return args[offset]._obj


# ### String checking Routines ###
def check_const_string(result, func, cargs, offset=None, cpl=False):
    """
    Similar functionality to `check_string`, but does not free the pointer.
    """
    logger.debug(">>> Entering check_const_string(result=%s,func=%s,cargs=%s,offset=%s,cpl=%s)", result, func, cargs, offset, cpl)
    if offset:
        check_err(result, cpl=cpl)
        ptr = ptr_byref(cargs, offset)
        logger.debug("check_const_string(result=%s,func=%s,cargs=%s,offset=%s,cpl=%s): ptr → %s", result, func, cargs, offset, cpl, ptr)
        return ptr.value
    else:
        logger.debug("<<< Exiting check_const_string(result=%s,func=%s,cargs=%s,offset=%s,cpl=%s)", result, func, cargs, offset, cpl)
        return result


def check_string(result, func, cargs, offset=-1, str_result=False):
    """
    Check the string output returned from the given function, and free
    the string pointer allocated by OGR. The `str_result` keyword
    may be used when the result is the string pointer, otherwise
    the OGR error code is assumed. The `offset` keyword may be used
    to extract the string pointer passed in by-reference at the given
    slice offset in the function arguments.
    """
    logger.debug(">>> Entering check_string(result=%s,func=%s,cargs=%s,offset=%s,str_result=%s)", result, func, cargs, offset, str_result)
    if str_result:
        # For routines that return a string.
        ptr = result
        logger.debug("check_string(result=%s,func=%s,cargs=%s,offset=%s,str_result=%s): ptr → %s", result, func, cargs, offset, str_result, ptr)
        if not ptr:
            s = None
        else:
            s = string_at(result)
    else:
        # Error-code return specified.
        check_err(result)
        ptr = ptr_byref(cargs, offset)
        # Getting the string value
        s = ptr.value
    # Correctly freeing the allocated memory behind GDAL pointer
    # with the VSIFree routine.
    if ptr:
        lgdal.VSIFree(ptr)
    logger.debug("<<< Exiting check_string(result=%s,func=%s,cargs=%s,offset=%s,str_result=%s)", result, func, cargs, offset, str_result)
    return s


# ### DataSource, Layer error-checking ###


# ### Envelope checking ###
def check_envelope(result, func, cargs, offset=-1):
    "Check a function that returns an OGR Envelope by reference."
    logger.debug(">>> Entering check_envelope(result=%s,func=%s,cargs=%s,offset=%s)", result, func, cargs, offset)
    logger.debug("<<< Exiting check_envelope(result=%s,func=%s,cargs=%s,offset=%s)", result, func, cargs, offset)
    return ptr_byref(cargs, offset)


# ### Geometry error-checking routines ###
def check_geom(result, func, cargs):
    "Check a function that returns a geometry."
    logger.debug(">>> Entering check_geom(result=%s,func=%s,cargs=%s)", result, func, cargs)
    # OGR_G_Clone may return an integer, even though the
    # restype is set to c_void_p
    if isinstance(result, int):
        result = c_void_p(result)
        logger.debug("check_geom(result=%s,func=%s,cargs=%s): result → %s", result, func, cargs, result)
    if not result:
        raise GDALException(
            'Invalid geometry pointer returned from "%s".' % func.__name__
        )
    logger.debug("<<< Exiting check_geom(result=%s,func=%s,cargs=%s)", result, func, cargs)
    return result


def check_geom_offset(result, func, cargs, offset=-1):
    "Check the geometry at the given offset in the C parameter list."
    logger.debug(">>> Entering check_geom_offset(result=%s,func=%s,cargs=%s,offset=%s)", result, func, cargs, offset)
    check_err(result)
    geom = ptr_byref(cargs, offset=offset)
    logger.debug("check_geom_offset(result=%s,func=%s,cargs=%s,offset=%s): geom → %s", result, func, cargs, offset, geom)
    logger.debug("<<< Exiting check_geom_offset(result=%s,func=%s,cargs=%s,offset=%s)", result, func, cargs, offset)
    return check_geom(geom, func, cargs)


# ### Spatial Reference error-checking routines ###
def check_srs(result, func, cargs):
    logger.debug(">>> Entering check_srs(result=%s,func=%s,cargs=%s)", result, func, cargs)
    if isinstance(result, int):
        result = c_void_p(result)
        logger.debug("check_srs(result=%s,func=%s,cargs=%s): result → %s", result, func, cargs, result)
    if not result:
        raise SRSException(
            'Invalid spatial reference pointer returned from "%s".' % func.__name__
        )
    logger.debug("<<< Exiting check_srs(result=%s,func=%s,cargs=%s)", result, func, cargs)
    return result


# ### Other error-checking routines ###
def check_arg_errcode(result, func, cargs, cpl=False):
    """
    The error code is returned in the last argument, by reference.
    Check its value with `check_err` before returning the result.
    """
    logger.debug(">>> Entering check_arg_errcode(result=%s,func=%s,cargs=%s,cpl=%s)", result, func, cargs, cpl)
    check_err(arg_byref(cargs), cpl=cpl)
    logger.debug("<<< Exiting check_arg_errcode(result=%s,func=%s,cargs=%s,cpl=%s)", result, func, cargs, cpl)
    return result


def check_errcode(result, func, cargs, cpl=False):
    """
    Check the error code returned (c_int).
    """
    logger.debug(">>> Entering check_errcode(result=%s,func=%s,cargs=%s,cpl=%s)", result, func, cargs, cpl)
    check_err(result, cpl=cpl)
    logger.debug("<<< Exiting check_errcode(result=%s,func=%s,cargs=%s,cpl=%s)", result, func, cargs, cpl)


def check_pointer(result, func, cargs):
    "Make sure the result pointer is valid."
    logger.debug(">>> Entering check_pointer(result=%s,func=%s,cargs=%s)", result, func, cargs)
    if isinstance(result, int):
        result = c_void_p(result)
        logger.debug("check_pointer(result=%s,func=%s,cargs=%s): result → %s", result, func, cargs, result)
    if result:
        logger.debug("<<< Exiting check_pointer(result=%s,func=%s,cargs=%s)", result, func, cargs)
        return result
    else:
        raise GDALException('Invalid pointer returned from "%s"' % func.__name__)


def check_str_arg(result, func, cargs):
    """
    This is for the OSRGet[Angular|Linear]Units functions, which
    require that the returned string pointer not be freed. This
    returns both the double and string values.
    """
    logger.debug(">>> Entering check_str_arg(result=%s,func=%s,cargs=%s)", result, func, cargs)
    dbl = result
    logger.debug("check_str_arg(result=%s,func=%s,cargs=%s): dbl → %s", result, func, cargs, dbl)
    ptr = cargs[-1]._obj
    logger.debug("check_str_arg(result=%s,func=%s,cargs=%s): ptr → %s", result, func, cargs, ptr)
    logger.debug("<<< Exiting check_str_arg(result=%s,func=%s,cargs=%s)", result, func, cargs)
    return dbl, ptr.value.decode()
