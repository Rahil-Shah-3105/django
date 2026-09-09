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
        self.ptr = lgeos.GEOS_init_r()
        logger.info("ENTERING: __init__() method")
        lgeos.GEOSContext_setNoticeHandler_r(self.ptr, notice_h)
        lgeos.GEOSContext_setErrorHandler_r(self.ptr, error_h)


# Defining a thread-local object and creating an instance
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
        # Create a context handle if one doesn't exist for this thread.
        logger.info("ENTERING: __call__() method")
        self.thread_context.handle = self.thread_context.handle or GEOSContextHandle()
        # Call the threaded GEOS routine with the pointer of the context handle
        # as the first argument.
        return self.cfunc(self.thread_context.handle.ptr, *args)

    def __str__(self):
        logger.warning("ENTERING: __str__() method")
        logger.info("ENTERING: __str__() method")
        return self.cfunc.__name__

    # argtypes property
    def _get_argtypes(self):
        logger.warning("ENTERING: _get_argtypes() method")
        logger.info("ENTERING: _get_argtypes() method")
        return self.cfunc.argtypes

    def _set_argtypes(self, argtypes):
        logger.warning("ENTERING: _set_argtypes() method")
        self.cfunc.argtypes = [CONTEXT_PTR, *argtypes]

    argtypes = property(_get_argtypes, _set_argtypes)

    # restype property
    def _get_restype(self):
        logger.warning("ENTERING: _get_restype() method")
        logger.info("ENTERING: _get_restype() method")
        return self.cfunc.restype

    def _set_restype(self, restype):
        logger.warning("ENTERING: _set_restype() method")
        self.cfunc.restype = restype

    restype = property(_get_restype, _set_restype)

    # errcheck property
    def _get_errcheck(self):
        logger.warning("ENTERING: _get_errcheck() method")
        logger.info("ENTERING: _get_errcheck() method")
        return self.cfunc.errcheck

    def _set_errcheck(self, errcheck):
        logger.warning("ENTERING: _set_errcheck() method")
        self.cfunc.errcheck = errcheck

    errcheck = property(_get_errcheck, _set_errcheck)
