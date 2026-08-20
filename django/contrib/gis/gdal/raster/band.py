from ctypes import byref, c_double, c_int, c_void_p

from django.contrib.gis.gdal.error import GDALException
from django.contrib.gis.gdal.prototypes import raster as capi
from django.contrib.gis.gdal.raster.base import GDALRasterBase
from django.contrib.gis.shortcuts import numpy
from django.utils.encoding import force_str

from .const import (
    GDAL_COLOR_TYPES,
    GDAL_INTEGER_TYPES,
    GDAL_PIXEL_TYPES,
    GDAL_TO_CTYPES,
)
import logging
logger = logging.getLogger("django.contrib.auth")


class GDALBand(GDALRasterBase):
    """
    Wrap a GDAL raster band, needs to be obtained from a GDALRaster object.
    """

    def __init__(self, source, index):
        logger.debug(">>> Entering __init__(source=%s,index=%s)", source, index)
        self.source = source
        logger.debug("__init__(self=%s,source=%s,index=%s): self.source → %s", self, source, index, self.source)
        self._ptr = capi.get_ds_raster_band(source._ptr, index)
        logger.debug("__init__(source=%s,index=%s): self._ptr → %s", source, index, self._ptr)
        logger.debug("<<< Exiting __init__(source=%s,index=%s)", source, index)
        logger.debug(">>> Entering __init__(source=%s)", source)
        logger.debug("__init__(self=%s,source=%s): self.source → %s", self, source, self.source)
        logger.debug("<<< Exiting __init__(source=%s)", source)

    def _flush(self):
        """
        Call the flush method on the Band's parent raster and force a refresh
        of the statistics attribute when requested the next time.
        """
        logger.debug(">>> Entering _flush()")
        logger.debug("_flush(self=%s): self._stats_refresh → %s", self, self._stats_refresh)
        self.source._flush()
        logger.debug("<<< Exiting _flush()")
        self._stats_refresh = True

    @property
    def description(self):
        """
        Return the description string of the band.
        """
        logger.debug(">>> Entering description()")
        logger.debug("<<< Exiting description()")
        return force_str(capi.get_band_description(self._ptr))

    @property
    def width(self):
        """
        Width (X axis) in pixels of the band.
        """
        logger.debug(">>> Entering width()")
        logger.debug("<<< Exiting width()")
        return capi.get_band_xsize(self._ptr)

    @property
    def height(self):
        """
        Height (Y axis) in pixels of the band.
        """
        logger.debug(">>> Entering height()")
        logger.debug("<<< Exiting height()")
        return capi.get_band_ysize(self._ptr)

    @property
    def pixel_count(self):
        """
        Return the total number of pixels in this band.
        """
        logger.debug(">>> Entering pixel_count()")
        logger.debug("<<< Exiting pixel_count()")
        return self.width * self.height

    _stats_refresh = False

    def statistics(self, refresh=False, approximate=False):
        """
        Compute statistics on the pixel values of this band.

        The return value is a tuple with the following structure:
        (minimum, maximum, mean, standard deviation).

        If approximate=True, the statistics may be computed based on overviews
        or a subset of image tiles.

        If refresh=True, the statistics will be computed from the data
        directly, and the cache will be updated where applicable.

        For empty bands (where all pixel values are nodata), all statistics
        values are returned as None.

        For raster formats using Persistent Auxiliary Metadata (PAM) services,
        the statistics might be cached in an auxiliary file.
        """
        logger.debug(">>> Entering statistics(refresh=%s,approximate=%s)", refresh, approximate)
        # Prepare array with arguments for capi function
        smin, smax, smean, sstd = c_double(), c_double(), c_double(), c_double()
        stats_args = [
            self._ptr,
            c_int(approximate),
            byref(smin),
            byref(smax),
            byref(smean),
            byref(sstd),
            c_void_p(),
            c_void_p(),
        ]

        if refresh or self._stats_refresh:
            func = capi.compute_band_statistics
            logger.debug("statistics(self=%s,refresh=%s,approximate=%s): func → %s", self, refresh, approximate, func)
        else:
            # Add additional argument to force computation if there is no
            # existing PAM file to take the values from.
            force = True
            logger.debug("statistics(self=%s,refresh=%s,approximate=%s): force → %s", self, refresh, approximate, force)
            stats_args.insert(2, c_int(force))
            func = capi.get_band_statistics

        # Computation of statistics fails for empty bands.
        try:
            func(*stats_args)
            result = smin.value, smax.value, smean.value, sstd.value
            logger.debug("statistics(refresh=%s,approximate=%s): result → %s", refresh, approximate, result)
        except GDALException:
            logger.error("Exception in statistics(refresh=%s,approximate=%s)", refresh, approximate, exc_info=True)
            result = (None, None, None, None)

        self._stats_refresh = False
        logger.debug("statistics(self=%s,refresh=%s,approximate=%s): self._stats_refresh → %s", self, refresh, approximate, self._stats_refresh)

        logger.debug("<<< Exiting statistics(refresh=%s,approximate=%s)", refresh, approximate)
        return result

    @property
    def min(self):
        """
        Return the minimum pixel value for this band.
        """
        logger.debug(">>> Entering min()")
        logger.debug("<<< Exiting min()")
        return self.statistics()[0]

    @property
    def max(self):
        """
        Return the maximum pixel value for this band.
        """
        logger.debug(">>> Entering max()")
        logger.debug("<<< Exiting max()")
        return self.statistics()[1]

    @property
    def mean(self):
        """
        Return the mean of all pixel values of this band.
        """
        logger.debug(">>> Entering mean()")
        logger.debug("<<< Exiting mean()")
        return self.statistics()[2]

    @property
    def std(self):
        """
        Return the standard deviation of all pixel values of this band.
        """
        logger.debug(">>> Entering std()")
        logger.debug("<<< Exiting std()")
        return self.statistics()[3]

    @property
    def nodata_value(self):
        """
        Return the nodata value for this band, or None if it isn't set.
        """
        logger.debug(">>> Entering nodata_value()")
        logger.debug("nodata_value(): value → %s", value)
        logger.debug("nodata_value(): nodata_exists → %s", nodata_exists)
        logger.debug("nodata_value(self=%s): nodata_exists → %s", self, nodata_exists)
        logger.debug("nodata_value(self=%s): value → %s", self, value)
        # Get value and nodata exists flag
        nodata_exists = c_int()
        value = capi.get_band_nodata_value(self._ptr, nodata_exists)
        if not nodata_exists:
            value = None
        # If the pixeltype is an integer, convert to int
        elif self.datatype() in GDAL_INTEGER_TYPES:
            value = int(value)
        logger.debug("<<< Exiting nodata_value()")
        return value

    logger.debug(">>> Entering nodata_value(value=%s)", value)
    logger.debug("nodata_value(self=%s,value=%s): capi → %s", self, value, capi)
    logger.debug("<<< Exiting nodata_value(value=%s)", value)
    @nodata_value.setter
    def nodata_value(self, value):
        """
        Set the nodata value for this band.
        """
        if value is None:
            capi.delete_band_nodata_value(self._ptr)
        elif not isinstance(value, (int, float)):
            raise ValueError("Nodata value must be numeric or None.")
        else:
            capi.set_band_nodata_value(self._ptr, value)
        self._flush()

    def datatype(self, as_string=False):
        """
        Return the GDAL Pixel Datatype for this band.
        """
        logger.debug(">>> Entering datatype(as_string=%s)", as_string)
        dtype = capi.get_band_datatype(self._ptr)
        logger.debug("datatype(self=%s,as_string=%s): dtype → %s", self, as_string, dtype)
        if as_string:
            dtype = GDAL_PIXEL_TYPES[dtype]
        logger.debug("<<< Exiting datatype(as_string=%s)", as_string)
        return dtype

    def color_interp(self, as_string=False):
        """Return the GDAL color interpretation for this band."""
        logger.debug(">>> Entering color_interp(as_string=%s)", as_string)
        color = capi.get_band_color_interp(self._ptr)
        logger.debug("color_interp(self=%s,as_string=%s): color → %s", self, as_string, color)
        if as_string:
            color = GDAL_COLOR_TYPES[color]
        logger.debug("<<< Exiting color_interp(as_string=%s)", as_string)
        return color

    def data(self, data=None, offset=None, size=None, shape=None, as_memoryview=False):
        """
        Read or writes pixel values for this band. Blocks of data can
        be accessed by specifying the width, height and offset of the
        desired block. The same specification can be used to update
        parts of a raster by providing an array of values.

        Allowed input data types are bytes, memoryview, list, tuple, and array.
        """
        logger.debug(">>> Entering data(data=%s,offset=%s,size=%s,shape=%s,as_memoryview=%s)", data, offset, size, shape, as_memoryview)
        offset = offset or (0, 0)
        logger.debug("data(data=%s,offset=%s,size=%s,shape=%s,as_memoryview=%s): offset → %s", data, offset, size, shape, as_memoryview, offset)
        size = size or (self.width - offset[0], self.height - offset[1])
        logger.debug("data(data=%s,offset=%s,size=%s,shape=%s,as_memoryview=%s): size → %s", data, offset, size, shape, as_memoryview, size)
        shape = shape or size
        if any(x <= 0 for x in size):
            raise ValueError("Offset too big for this raster.")

        if size[0] > self.width or size[1] > self.height:
            raise ValueError("Size is larger than raster.")

        # Create ctypes type array generator
        ctypes_array = GDAL_TO_CTYPES[self.datatype()] * (shape[0] * shape[1])
        logger.debug("data(self=%s,data=%s,offset=%s,size=%s,shape=%s,as_memoryview=%s): ctypes_array → %s", self, data, offset, size, shape, as_memoryview, ctypes_array)
        logger.debug("data(data=%s,offset=%s,size=%s,shape=%s,as_memoryview=%s): ctypes_array → %s", data, offset, size, shape, as_memoryview, ctypes_array)

        if data is None:
            # Set read mode
            access_flag = 0
            logger.debug("data(self=%s,data=%s,offset=%s,size=%s,shape=%s,as_memoryview=%s): access_flag → %s", self, data, offset, size, shape, as_memoryview, access_flag)
            logger.debug("data(data=%s,offset=%s,size=%s,shape=%s,as_memoryview=%s): data_array → %s", data, offset, size, shape, as_memoryview, data_array)
            logger.debug("data(self=%s,data=%s,offset=%s,size=%s,shape=%s,as_memoryview=%s): data_array → %s", self, data, offset, size, shape, as_memoryview, data_array)
            # Prepare empty ctypes array
            data_array = ctypes_array()
        else:
            # Set write mode
            access_flag = 1

            # Instantiate ctypes array holding the input data
            if isinstance(data, (bytes, memoryview)) or (
                numpy and isinstance(data, numpy.ndarray)
            ):
                data_array = ctypes_array.from_buffer_copy(data)
            else:
                data_array = ctypes_array(*data)

        # Access band
        capi.band_io(
            self._ptr,
            access_flag,
            offset[0],
            offset[1],
            size[0],
            size[1],
            byref(data_array),
            shape[0],
            shape[1],
            self.datatype(),
            0,
            0,
        )

        # Return data as numpy array if possible, otherwise as list
        if data is None:
            if as_memoryview:
                return memoryview(data_array)
            elif numpy:
                # reshape() needs a reshape parameter with the height first.
                return numpy.frombuffer(
                    data_array, dtype=numpy.dtype(data_array)
                ).reshape(tuple(reversed(size)))
            else:
                logger.debug("<<< Exiting data(data=%s,offset=%s,size=%s,shape=%s,as_memoryview=%s)", data, offset, size, shape, as_memoryview)
                return list(data_array)
        else:
            self._flush()


class BandList(list):
    def __init__(self, source):
        self.source = source
        super().__init__()

    def __iter__(self):
        logger.debug(">>> Entering __iter__()")
        for idx in range(1, len(self) + 1):
            yield GDALBand(self.source, idx)
            logger.debug("<<< Exiting __iter__()")

    def __len__(self):
        logger.debug(">>> Entering __len__()")
        logger.debug("<<< Exiting __len__()")
        return capi.get_ds_raster_count(self.source._ptr)

    def __getitem__(self, index):
        logger.debug(">>> Entering __getitem__(index=%s)", index)
        try:
            logger.debug("<<< Exiting __getitem__(index=%s)", index)
            return GDALBand(self.source, index + 1)
        except GDALException:
            logger.error("Exception in __getitem__(index=%s)", index, exc_info=True)
            raise GDALException("Unable to get band index %d" % index)
