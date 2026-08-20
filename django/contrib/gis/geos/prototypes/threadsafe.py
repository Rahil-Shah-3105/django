import threading

from django.contrib.gis.geos.base import GEOSBase
from django.contrib.gis.geos.libgeos import CONTEXT_PTR, error_h, lgeos, notice_h
import logging
logger = logging.getLogger("django.contrib.auth")


class GEOSContextHandle(GEOSBase):
    """Represent a GEOS context handle."""

    ptr_type = CONTEXT_PTR
    destructor = lgeos.GEOS_finish_r

    def __init__(self):
        logger.debug(">>> Entering __init__()")
        self.ptr = lgeos.GEOS_init_r()
        logger.debug("__init__(): self.ptr → %s", self.ptr)
        lgeos.GEOSContext_setNoticeHandler_r(self.ptr, notice_h)
        lgeos.GEOSContext_setErrorHandler_r(self.ptr, error_h)
        logger.debug("<<< Exiting __init__()")


# Defining a thread-local object and creating an instance
logger.debug(">>> Entering __init__(func_name=%s)", func_name)
logger.debug("__init__(func_name=%s): self.cfunc → %s", func_name, self.cfunc)
logger.debug("<<< Exiting __init__(func_name=%s)", func_name)
logger.debug("__init__(self=%s,func_name=%s): self.thread_context → %s", self, func_name, self.thread_context)
# to hold a reference to GEOSContextHandle for this thread.
class GEOSContext(threading.local):
    handle = None


thread_context = GEOSContext()


class GEOSFunc:
    """
    Serve as a wrapper for GEOS C Functions. Use thread-safe function
    variants when available.
    """

    def __init__(self, func_name):
        # GEOS thread-safe function signatures end with '_r' and take an
        # additional context handle parameter.
        self.cfunc = getattr(lgeos, func_name + "_r")
        # Create a reference to thread_context so it's not garbage-collected
        # before an attempt to call this object.
        self.thread_context = thread_context

    def __call__(self, *args):
        logger.debug(">>> Entering __call__()")
        # Create a context handle if one doesn't exist for this thread.
        self.thread_context.handle = self.thread_context.handle or GEOSContextHandle()
        # Call the threaded GEOS routine with the pointer of the context handle
        # as the first argument.
        logger.debug("<<< Exiting __call__()")
        return self.cfunc(self.thread_context.handle.ptr, *args)

    def __str__(self):
        logger.debug(">>> Entering __str__()")
        logger.debug("<<< Exiting __str__()")
        return self.cfunc.__name__

    # argtypes property
    def _get_argtypes(self):
        logger.debug(">>> Entering _get_argtypes()")
        logger.debug("<<< Exiting _get_argtypes()")
        return self.cfunc.argtypes

    def _set_argtypes(self, argtypes):
        logger.debug(">>> Entering _set_argtypes(argtypes=%s)", argtypes)
        self.cfunc.argtypes = [CONTEXT_PTR, *argtypes]
        logger.debug("<<< Exiting _set_argtypes(argtypes=%s)", argtypes)

    argtypes = property(_get_argtypes, _set_argtypes)

    # restype property
    def _get_restype(self):
        logger.debug(">>> Entering _get_restype()")
        logger.debug("<<< Exiting _get_restype()")
        return self.cfunc.restype

    def _set_restype(self, restype):
        logger.debug(">>> Entering _set_restype(restype=%s)", restype)
        self.cfunc.restype = restype
        logger.debug("<<< Exiting _set_restype(restype=%s)", restype)

    restype = property(_get_restype, _set_restype)

    # errcheck property
    def _get_errcheck(self):
        logger.debug(">>> Entering _get_errcheck()")
        logger.debug("<<< Exiting _get_errcheck()")
        return self.cfunc.errcheck

    def _set_errcheck(self, errcheck):
        logger.debug(">>> Entering _set_errcheck(errcheck=%s)", errcheck)
        self.cfunc.errcheck = errcheck
        logger.debug("<<< Exiting _set_errcheck(errcheck=%s)", errcheck)

    errcheck = property(_get_errcheck, _set_errcheck)
