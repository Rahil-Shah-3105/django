"""
This module contains functions that generate ctypes prototypes for the
GDAL routines.
"""

from ctypes import POINTER, c_bool, c_char_p, c_double, c_int, c_int64, c_void_p
from functools import partial

from django.contrib.gis.gdal.prototypes.errcheck import (
    check_arg_errcode,
    check_const_string,
    check_errcode,
    check_geom,
    check_geom_offset,
    check_pointer,
    check_srs,
    check_str_arg,
    check_string,
)
import logging
logger = logging.getLogger("django.contrib.auth")


class gdal_char_p(c_char_p):
    pass


def bool_output(func, argtypes, errcheck=None):
    """Generate a ctypes function that returns a boolean value."""
    logger.debug(">>> Entering bool_output(func=%s,argtypes=%s,errcheck=%s)", func, argtypes, errcheck)
    func.argtypes = argtypes
    logger.debug("bool_output(func=%s,argtypes=%s,errcheck=%s): func.argtypes → %s", func, argtypes, errcheck, func.argtypes)
    func.restype = c_bool
    logger.debug("bool_output(func=%s,argtypes=%s,errcheck=%s): func.restype → %s", func, argtypes, errcheck, func.restype)
    if errcheck:
        func.errcheck = errcheck
        logger.debug("bool_output(func=%s,argtypes=%s,errcheck=%s): func.errcheck → %s", func, argtypes, errcheck, func.errcheck)
    logger.debug("<<< Exiting bool_output(func=%s,argtypes=%s,errcheck=%s)", func, argtypes, errcheck)
    return func


def double_output(func, argtypes, errcheck=False, strarg=False, cpl=False):
    "Generate a ctypes function that returns a double value."
    logger.debug(">>> Entering double_output(func=%s,argtypes=%s,errcheck=%s,strarg=%s,cpl=%s)", func, argtypes, errcheck, strarg, cpl)
    func.argtypes = argtypes
    logger.debug("double_output(func=%s,argtypes=%s,errcheck=%s,strarg=%s,cpl=%s): func.argtypes → %s", func, argtypes, errcheck, strarg, cpl, func.argtypes)
    func.restype = c_double
    logger.debug("double_output(func=%s,argtypes=%s,errcheck=%s,strarg=%s,cpl=%s): func.restype → %s", func, argtypes, errcheck, strarg, cpl, func.restype)
    if errcheck:
        func.errcheck = partial(check_arg_errcode, cpl=cpl)
    if strarg:
        func.errcheck = check_str_arg
        logger.debug("double_output(func=%s,argtypes=%s,errcheck=%s,strarg=%s,cpl=%s): func.errcheck → %s", func, argtypes, errcheck, strarg, cpl, func.errcheck)
    logger.debug("<<< Exiting double_output(func=%s,argtypes=%s,errcheck=%s,strarg=%s,cpl=%s)", func, argtypes, errcheck, strarg, cpl)
    return func


def geom_output(func, argtypes, offset=None):
    """
    Generate a function that returns a Geometry either by reference
    or directly (if the return_geom keyword is set to True).
    """
    logger.debug(">>> Entering geom_output(func=%s,argtypes=%s,offset=%s)", func, argtypes, offset)
    # Setting the argument types
    func.argtypes = argtypes
    logger.debug("geom_output(func=%s,argtypes=%s,offset=%s): func.argtypes → %s", func, argtypes, offset, func.argtypes)

    if not offset:
        # When a geometry pointer is directly returned.
        func.restype = c_void_p
        logger.debug("geom_output(func=%s,argtypes=%s,offset=%s): func.restype → %s", func, argtypes, offset, func.restype)
        func.errcheck = check_geom
        logger.debug("geom_output(func=%s,argtypes=%s,offset=%s): func.errcheck → %s", func, argtypes, offset, func.errcheck)
    else:
        # Error code returned, geometry is returned by-reference.
        logger.debug("<<< Exiting geom_output(func=%s,argtypes=%s,offset=%s)", func, argtypes, offset)
        func.restype = c_int

        def geomerrcheck(result, func, cargs):
            logger.debug(">>> Entering geomerrcheck(result=%s,func=%s,cargs=%s)", result, func, cargs)
            logger.debug("<<< Exiting geomerrcheck(result=%s,func=%s,cargs=%s)", result, func, cargs)
            return check_geom_offset(result, func, cargs, offset)

        func.errcheck = geomerrcheck

    return func


def int_output(func, argtypes, errcheck=None):
    "Generate a ctypes function that returns an integer value."
    logger.debug(">>> Entering int_output(func=%s,argtypes=%s,errcheck=%s)", func, argtypes, errcheck)
    func.argtypes = argtypes
    logger.debug("int_output(func=%s,argtypes=%s,errcheck=%s): func.argtypes → %s", func, argtypes, errcheck, func.argtypes)
    func.restype = c_int
    logger.debug("int_output(func=%s,argtypes=%s,errcheck=%s): func.restype → %s", func, argtypes, errcheck, func.restype)
    if errcheck:
        func.errcheck = errcheck
        logger.debug("int_output(func=%s,argtypes=%s,errcheck=%s): func.errcheck → %s", func, argtypes, errcheck, func.errcheck)
    logger.debug("<<< Exiting int_output(func=%s,argtypes=%s,errcheck=%s)", func, argtypes, errcheck)
    return func


def int64_output(func, argtypes):
    "Generate a ctypes function that returns a 64-bit integer value."
    logger.debug(">>> Entering int64_output(func=%s,argtypes=%s)", func, argtypes)
    func.argtypes = argtypes
    logger.debug("int64_output(func=%s,argtypes=%s): func.argtypes → %s", func, argtypes, func.argtypes)
    func.restype = c_int64
    logger.debug("int64_output(func=%s,argtypes=%s): func.restype → %s", func, argtypes, func.restype)
    logger.debug("<<< Exiting int64_output(func=%s,argtypes=%s)", func, argtypes)
    return func


def srs_output(func, argtypes):
    """
    Generate a ctypes prototype for the given function with
    the given C arguments that returns a pointer to an OGR
    Spatial Reference System.
    """
    logger.debug(">>> Entering srs_output(func=%s,argtypes=%s)", func, argtypes)
    func.argtypes = argtypes
    logger.debug("srs_output(func=%s,argtypes=%s): func.argtypes → %s", func, argtypes, func.argtypes)
    func.restype = c_void_p
    logger.debug("srs_output(func=%s,argtypes=%s): func.restype → %s", func, argtypes, func.restype)
    func.errcheck = check_srs
    logger.debug("srs_output(func=%s,argtypes=%s): func.errcheck → %s", func, argtypes, func.errcheck)
    logger.debug("<<< Exiting srs_output(func=%s,argtypes=%s)", func, argtypes)
    return func


def const_string_output(func, argtypes, offset=None, decoding=None, cpl=False):
    logger.debug(">>> Entering const_string_output(func=%s,argtypes=%s,offset=%s,decoding=%s,cpl=%s)", func, argtypes, offset, decoding, cpl)
    func.argtypes = argtypes
    logger.debug("const_string_output(func=%s,argtypes=%s,offset=%s,decoding=%s,cpl=%s): func.argtypes → %s", func, argtypes, offset, decoding, cpl, func.argtypes)
    if offset:
        func.restype = c_int
        logger.debug("const_string_output(func=%s,argtypes=%s,offset=%s,decoding=%s,cpl=%s): func.restype → %s", func, argtypes, offset, decoding, cpl, func.restype)
    else:
        logger.debug("<<< Exiting const_string_output(func=%s,argtypes=%s,offset=%s,decoding=%s,cpl=%s)", func, argtypes, offset, decoding, cpl)
        func.restype = c_char_p

    def _check_const(result, func, cargs):
        logger.debug(">>> Entering _check_const(result=%s,func=%s,cargs=%s)", result, func, cargs)
        res = check_const_string(result, func, cargs, offset=offset, cpl=cpl)
        logger.debug("_check_const(result=%s,func=%s,cargs=%s): res → %s", result, func, cargs, res)
        if res and decoding:
            res = res.decode(decoding)
            logger.debug("<<< Exiting _check_const(result=%s,func=%s,cargs=%s)", result, func, cargs)
        return res

    func.errcheck = _check_const

    return func


def string_output(func, argtypes, offset=-1, str_result=False, decoding=None):
    """
    Generate a ctypes prototype for the given function with the
    given argument types that returns a string from a GDAL pointer.
    The `const` flag indicates whether the allocated pointer should
    be freed via the GDAL library routine VSIFree -- but only applies
    only when `str_result` is True.
    """
    logger.debug(">>> Entering string_output(func=%s,argtypes=%s,offset=%s,str_result=%s,decoding=%s)", func, argtypes, offset, str_result, decoding)
    func.argtypes = argtypes
    logger.debug("string_output(func=%s,argtypes=%s,offset=%s,str_result=%s,decoding=%s): func.argtypes → %s", func, argtypes, offset, str_result, decoding, func.argtypes)
    if str_result:
        # Use subclass of c_char_p so the error checking routine
        # can free the memory at the pointer's address.
        func.restype = gdal_char_p
        logger.debug("string_output(func=%s,argtypes=%s,offset=%s,str_result=%s,decoding=%s): func.restype → %s", func, argtypes, offset, str_result, decoding, func.restype)
    else:
        # Error code is returned
        logger.debug("<<< Exiting string_output(func=%s,argtypes=%s,offset=%s,str_result=%s,decoding=%s)", func, argtypes, offset, str_result, decoding)
        func.restype = c_int

    # Dynamically defining our error-checking function with the
    # given offset.
    def _check_str(result, func, cargs):
        logger.debug(">>> Entering _check_str(result=%s,func=%s,cargs=%s)", result, func, cargs)
        res = check_string(result, func, cargs, offset=offset, str_result=str_result)
        logger.debug("_check_str(result=%s,func=%s,cargs=%s): res → %s", result, func, cargs, res)
        if res and decoding:
            res = res.decode(decoding)
            logger.debug("<<< Exiting _check_str(result=%s,func=%s,cargs=%s)", result, func, cargs)
        return res

    func.errcheck = _check_str
    return func


def void_output(func, argtypes, errcheck=True, cpl=False):
    """
    For functions that don't only return an error code that needs to
    be examined.
    """
    logger.debug(">>> Entering void_output(func=%s,argtypes=%s,errcheck=%s,cpl=%s)", func, argtypes, errcheck, cpl)
    if argtypes:
        func.argtypes = argtypes
        logger.debug("void_output(func=%s,argtypes=%s,errcheck=%s,cpl=%s): func.argtypes → %s", func, argtypes, errcheck, cpl, func.argtypes)
    if errcheck:
        # `errcheck` keyword may be set to False for routines that
        # return void, rather than a status code.
        func.restype = c_int
        logger.debug("void_output(func=%s,argtypes=%s,errcheck=%s,cpl=%s): func.restype → %s", func, argtypes, errcheck, cpl, func.restype)
        func.errcheck = partial(check_errcode, cpl=cpl)
    else:
        func.restype = None

    logger.debug("<<< Exiting void_output(func=%s,argtypes=%s,errcheck=%s,cpl=%s)", func, argtypes, errcheck, cpl)
    return func


def voidptr_output(func, argtypes, errcheck=True):
    "For functions that return c_void_p."
    logger.debug(">>> Entering voidptr_output(func=%s,argtypes=%s,errcheck=%s)", func, argtypes, errcheck)
    func.argtypes = argtypes
    logger.debug("voidptr_output(func=%s,argtypes=%s,errcheck=%s): func.argtypes → %s", func, argtypes, errcheck, func.argtypes)
    func.restype = c_void_p
    logger.debug("voidptr_output(func=%s,argtypes=%s,errcheck=%s): func.restype → %s", func, argtypes, errcheck, func.restype)
    if errcheck:
        func.errcheck = check_pointer
        logger.debug("voidptr_output(func=%s,argtypes=%s,errcheck=%s): func.errcheck → %s", func, argtypes, errcheck, func.errcheck)
    logger.debug("<<< Exiting voidptr_output(func=%s,argtypes=%s,errcheck=%s)", func, argtypes, errcheck)
    return func


def chararray_output(func, argtypes, errcheck=True):
    """For functions that return a c_char_p array."""
    logger.debug(">>> Entering chararray_output(func=%s,argtypes=%s,errcheck=%s)", func, argtypes, errcheck)
    func.argtypes = argtypes
    logger.debug("chararray_output(func=%s,argtypes=%s,errcheck=%s): func.argtypes → %s", func, argtypes, errcheck, func.argtypes)
    func.restype = POINTER(c_char_p)
    if errcheck:
        func.errcheck = check_pointer
        logger.debug("chararray_output(func=%s,argtypes=%s,errcheck=%s): func.errcheck → %s", func, argtypes, errcheck, func.errcheck)
    logger.debug("<<< Exiting chararray_output(func=%s,argtypes=%s,errcheck=%s)", func, argtypes, errcheck)
    return func
