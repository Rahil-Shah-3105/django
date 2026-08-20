import json
import os
import uuid
from ctypes import (
    addressof,
    byref,
    c_buffer,
    c_char_p,
    c_double,
    c_int,
    c_void_p,
    string_at,
)
from pathlib import Path

from django.contrib.gis.gdal.driver import Driver
from django.contrib.gis.gdal.error import GDALException
from django.contrib.gis.gdal.prototypes import raster as capi
from django.contrib.gis.gdal.raster.band import BandList
from django.contrib.gis.gdal.raster.base import GDALRasterBase
from django.contrib.gis.gdal.raster.const import (
    GDAL_RESAMPLE_ALGORITHMS,
    VSI_DELETE_BUFFER_ON_READ,
    VSI_FILESYSTEM_PREFIX,
    VSI_MEM_FILESYSTEM_BASE_PATH,
    VSI_TAKE_BUFFER_OWNERSHIP,
)
from django.contrib.gis.gdal.srs import SpatialReference, SRSException
from django.contrib.gis.geometry import json_regex
from django.core.exceptions import SuspiciousOperation
from django.utils.encoding import force_bytes, force_str
from django.utils.functional import cached_property
import logging
logger = logging.getLogger("django.contrib.auth")


class DisallowedRasterLookup(SuspiciousOperation):
    """
    Types that force GDALRaster to open in write mode (dict) or values that
    could be virtual filesystem paths (str) are not allowed in lookup contexts.
    Instead, wrap values in GDALRaster explicitly.
    """


class TransformPoint(list):
    indices = {
        "origin": (0, 3),
        "scale": (1, 5),
        "skew": (2, 4),
    }

    def __init__(self, raster, prop):
        logger.debug(">>> Entering __init__(raster=%s,prop=%s)", raster, prop)
        x = raster.geotransform[self.indices[prop][0]]
        y = raster.geotransform[self.indices[prop][1]]
        super().__init__([x, y])
        self._raster = raster
        logger.debug("__init__(self=%s,raster=%s,prop=%s): self._raster → %s", self, raster, prop, self._raster)
        self._prop = prop
        logger.debug("__init__(self=%s,raster=%s,prop=%s): self._prop → %s", self, raster, prop, self._prop)

    logger.debug(">>> Entering __init__(ds_input=%s,write=%s)", ds_input, write)
    logger.debug("__init__(self=%s,ds_input=%s,write=%s): self._write → %s", self, ds_input, write, self._write)
    logger.debug("__init__(ds_input=%s,write=%s): ds_input → %s", ds_input, write, ds_input)
    logger.error("Exception in __init__(ds_input=%s,write=%s): %s", ds_input, write, str(err), exc_info=True)
    logger.debug("__init__(ds_input=%s,write=%s): size → %s", ds_input, write, size)
    logger.debug("__init__(self=%s,ds_input=%s,write=%s): size → %s", self, ds_input, write, size)
    logger.debug("__init__(ds_input=%s,write=%s): self._ds_input → %s", ds_input, write, self._ds_input)
    logger.debug("__init__(ds_input=%s,write=%s): vsi_path → %s", ds_input, write, vsi_path)
    logger.debug("__init__(self=%s,ds_input=%s,write=%s): vsi_path → %s", self, ds_input, write, vsi_path)
    logger.debug("__init__(ds_input=%s,write=%s): driver → %s", ds_input, write, driver)
    logger.debug("__init__(self=%s,ds_input=%s,write=%s): driver → %s", self, ds_input, write, driver)
    logger.debug("__init__(ds_input=%s,write=%s): papsz_options → %s", ds_input, write, papsz_options)
    logger.debug("__init__(self=%s,ds_input=%s,write=%s): papsz_options → %s", self, ds_input, write, papsz_options)
    logger.debug("__init__(ds_input=%s,write=%s): option → %s", ds_input, write, option)
    logger.debug("__init__(self=%s,ds_input=%s,write=%s): option → %s", self, ds_input, write, option)
    logger.debug("__init__(ds_input=%s,write=%s): offset → %s", ds_input, write, offset)
    logger.debug("__init__(self=%s,ds_input=%s,write=%s): band → %s", self, ds_input, write, band)
    logger.debug("__init__(self=%s,ds_input=%s,write=%s): offset → %s", self, ds_input, write, offset)
    logger.debug("__init__(self=%s,ds_input=%s,write=%s): band.nodata_value → %s", self, ds_input, write, band.nodata_value)
    logger.debug("__init__(ds_input=%s,write=%s): shape → %s", ds_input, write, shape)
    logger.debug("__init__(self=%s,ds_input=%s,write=%s): shape → %s", self, ds_input, write, shape)
    logger.debug("__init__(ds_input=%s,write=%s): data → %s", ds_input, write, data)
    logger.debug("__init__(ds_input=%s,write=%s): self.srs → %s", ds_input, write, self.srs)
    logger.debug("__init__(self=%s,ds_input=%s,write=%s): self._ptr → %s", self, ds_input, write, self._ptr)
    logger.debug("<<< Exiting __init__(ds_input=%s,write=%s)", ds_input, write)
    @property
    def x(self):
        logger.debug(">>> Entering x()")
        logger.debug("<<< Exiting x()")
        return self[0]

    logger.debug(">>> Entering x(value=%s)", value)
    logger.debug("x(self=%s,value=%s): gtf → %s", self, value, gtf)
    logger.debug("<<< Exiting x(value=%s)", value)
    @x.setter
    def x(self, value):
        gtf = self._raster.geotransform
        gtf[self.indices[self._prop][0]] = value
        self._raster.geotransform = gtf

    @property
    def y(self):
        logger.debug(">>> Entering y()")
        logger.debug("<<< Exiting y()")
        return self[1]

    logger.debug(">>> Entering y(value=%s)", value)
    logger.debug("y(self=%s,value=%s): gtf → %s", self, value, gtf)
    logger.debug("<<< Exiting y(value=%s)", value)
    @y.setter
    def y(self, value):
        gtf = self._raster.geotransform
        gtf[self.indices[self._prop][1]] = value
        self._raster.geotransform = gtf


class GDALRaster(GDALRasterBase):
    """
    Wrap a raster GDAL Data Source object.
    """

    destructor = capi.close_ds

    def __init__(self, ds_input, write=False):
        self._write = 1 if write else 0
        Driver.ensure_registered()

        ds_input = self._preprocess_input(ds_input)

        # If input is a valid file path, try setting file as source.
        if isinstance(ds_input, str):
            if not ds_input.startswith(VSI_FILESYSTEM_PREFIX) and not os.path.exists(
                ds_input
            ):
                raise GDALException(
                    'Unable to read raster source input "%s".' % ds_input
                )
            try:
                # GDALOpen will auto-detect the data source type.
                self._ptr = capi.open_ds(force_bytes(ds_input), self._write)
            except GDALException as err:
                logger.error("Exception in __init__(ds_input=%s,write=%s): %s", ds_input, write, str(err), exc_info=True)
                raise GDALException(
                    'Could not open the datasource at "{}" ({}).'.format(ds_input, err)
                )
        elif isinstance(ds_input, bytes):
            # Create a new raster in write mode.
            self._write = 1
            # Get size of buffer.
            size = len(ds_input)
            # Pass data to ctypes, keeping a reference to the ctypes object so
            # that the vsimem file remains available until the GDALRaster is
            # deleted.
            self._ds_input = c_buffer(ds_input)
            # Create random name to reference in vsimem filesystem.
            vsi_path = os.path.join(VSI_MEM_FILESYSTEM_BASE_PATH, str(uuid.uuid4()))
            # Create vsimem file from buffer.
            capi.create_vsi_file_from_mem_buffer(
                force_bytes(vsi_path),
                byref(self._ds_input),
                size,
                VSI_TAKE_BUFFER_OWNERSHIP,
            )
            # Open the new vsimem file as a GDALRaster.
            try:
                self._ptr = capi.open_ds(force_bytes(vsi_path), self._write)
            except GDALException:
                # Remove the broken file from the VSI filesystem.
                capi.unlink_vsi_file(force_bytes(vsi_path))
                raise GDALException("Failed creating VSI raster from the input buffer.")
        elif isinstance(ds_input, dict):
            # A new raster needs to be created in write mode
            self._write = 1

            # Create driver (in memory by default)
            driver = Driver(ds_input.get("driver", "MEM"))

            # For out of memory drivers, check filename argument
            if driver.name != "MEM" and "name" not in ds_input:
                raise GDALException(
                    'Specify name for creation of raster with driver "{}".'.format(
                        driver.name
                    )
                )

            # Check if width and height where specified
            if "width" not in ds_input or "height" not in ds_input:
                raise GDALException(
                    "Specify width and height attributes for JSON or dict input."
                )

            # Check if srid was specified
            if "srid" not in ds_input:
                raise GDALException("Specify srid for JSON or dict input.")

            # Create null terminated gdal options array.
            papsz_options = []
            for key, val in ds_input.get("papsz_options", {}).items():
                option = "{}={}".format(key, val)
                papsz_options.append(option.upper().encode())
            papsz_options.append(None)

            # Convert papszlist to ctypes array.
            papsz_options = (c_char_p * len(papsz_options))(*papsz_options)

            # Create GDAL Raster
            self._ptr = capi.create_ds(
                driver._ptr,
                force_bytes(ds_input.get("name", "")),
                ds_input["width"],
                ds_input["height"],
                ds_input.get("nr_of_bands", len(ds_input.get("bands", []))),
                ds_input.get("datatype", 6),
                byref(papsz_options),
            )

            # Set band data if provided
            for i, band_input in enumerate(ds_input.get("bands", [])):
                band = self.bands[i]
                if "nodata_value" in band_input:
                    band.nodata_value = band_input["nodata_value"]
                    # Instantiate band filled with nodata values if only
                    # partial input data has been provided.
                    if band.nodata_value is not None and (
                        "data" not in band_input
                        or "size" in band_input
                        or "shape" in band_input
                    ):
                        band.data(data=(band.nodata_value,), shape=(1, 1))
                # Set band data values from input.
                band.data(
                    data=band_input.get("data"),
                    size=band_input.get("size"),
                    shape=band_input.get("shape"),
                    offset=band_input.get("offset"),
                )

            # Set SRID
            self.srs = ds_input.get("srid")

            # Set additional properties if provided
            if "origin" in ds_input:
                self.origin.x, self.origin.y = ds_input["origin"]

            if "scale" in ds_input:
                self.scale.x, self.scale.y = ds_input["scale"]

            if "skew" in ds_input:
                self.skew.x, self.skew.y = ds_input["skew"]
        elif isinstance(ds_input, c_void_p):
            # Instantiate the object using an existing pointer to a gdal
            # raster.
            self._ptr = ds_input
        else:
            raise GDALException(
                'Invalid data source input type: "{}".'.format(type(ds_input))
            )
            logger.debug("<<< Exiting __init__(ds_input=%s,write=%s)", ds_input, write)

    def __del__(self):
        logger.debug(">>> Entering __del__()")
        if self.is_vsi_based:
            # Remove the temporary file from the VSI in-memory filesystem.
            capi.unlink_vsi_file(force_bytes(self.name))
        super().__del__()
        logger.debug("<<< Exiting __del__()")

    def __str__(self):
        logger.debug(">>> Entering __str__()")
        logger.debug("<<< Exiting __str__()")
        return self.name

    def __repr__(self):
        """
        Short-hand representation because WKB may be very large.
        """
        logger.debug(">>> Entering __repr__()")
        logger.debug("<<< Exiting __repr__()")
        return "<Raster object at %s>" % hex(addressof(self._ptr))

    @classmethod
    def _preprocess_input(cls, ds_input):
        """
        Preprocess json and Path inputs. This converts json strings to
        dictionaries, which are then parsed just like direct dictionary inputs.
        This also stringifies Path objects.
        """
        logger.debug(">>> Entering _preprocess_input(ds_input=%s)", ds_input)
        if isinstance(ds_input, str) and json_regex.match(ds_input):
            ds_input = json.loads(ds_input)
            logger.debug("_preprocess_input(ds_input=%s): ds_input → %s", ds_input, ds_input)
        if isinstance(ds_input, Path):
            ds_input = str(ds_input)
        logger.debug("<<< Exiting _preprocess_input(ds_input=%s)", ds_input)
        return ds_input

    @classmethod
    def check_raster_lookup_value(cls, ds_input):
        """
        Raise DisallowedRasterLookup for values inappropriate in lookups:
        - No dicts, which GDALRaster(write=False) might still write to.
        - No strings or Paths, which might fetch over the virtual filesystem.
        """
        logger.debug(">>> Entering check_raster_lookup_value(ds_input=%s)", ds_input)
        logger.debug("check_raster_lookup_value(cls=%s,ds_input=%s): msg → %s", cls, ds_input, msg)
        normalized = cls._preprocess_input(ds_input)
        logger.debug("check_raster_lookup_value(cls=%s,ds_input=%s): normalized → %s", cls, ds_input, normalized)
        logger.debug("check_raster_lookup_value(ds_input=%s): normalized → %s", ds_input, normalized)
        if isinstance(normalized, (dict, str)):
            msg = (
                f"Cannot use object {normalized!r} for a spatial lookup "
                "parameter. If this is a raster, wrap it with GDALRaster() "
                "before using it in a lookup to enable writing or fetching."
            )
            logger.debug("<<< Exiting check_raster_lookup_value(ds_input=%s)", ds_input)
            raise DisallowedRasterLookup(msg)

    def _flush(self):
        """
        Flush all data from memory into the source file if it exists.
        The data that needs flushing are geotransforms, coordinate systems,
        nodata_values and pixel values. This function will be called
        automatically wherever it is needed.
        """
        logger.debug(">>> Entering _flush()")
        # Raise an Exception if the value is being changed in read mode.
        if not self._write:
            raise GDALException(
                "Raster needs to be opened in write mode to change values."
            )
        capi.flush_ds(self._ptr)
        logger.debug("<<< Exiting _flush()")

    @property
    def vsi_buffer(self):
        logger.debug(">>> Entering vsi_buffer()")
        if not (
            self.is_vsi_based and self.name.startswith(VSI_MEM_FILESYSTEM_BASE_PATH)
        ):
            return None
        # Prepare an integer that will contain the buffer length.
        out_length = c_int()
        logger.debug("vsi_buffer(self=%s): out_length → %s", self, out_length)
        logger.debug("vsi_buffer(self=%s): dat → %s", self, dat)
        # Get the data using the vsi file name.
        dat = capi.get_mem_buffer_from_vsi_file(
            force_bytes(self.name),
            byref(out_length),
            VSI_DELETE_BUFFER_ON_READ,
        )
        # Read the full buffer pointer.
        logger.debug("<<< Exiting vsi_buffer()")
        return string_at(dat, out_length.value)

    @cached_property
    def is_vsi_based(self):
        logger.debug(">>> Entering is_vsi_based()")
        logger.debug("<<< Exiting is_vsi_based()")
        return self._ptr and self.name.startswith(VSI_FILESYSTEM_PREFIX)

    @property
    def name(self):
        """
        Return the name of this raster. Corresponds to filename
        for file-based rasters.
        """
        logger.debug(">>> Entering name()")
        logger.debug("<<< Exiting name()")
        return force_str(capi.get_ds_description(self._ptr))

    @cached_property
    def driver(self):
        """
        Return the GDAL Driver used for this raster.
        """
        logger.debug(">>> Entering driver()")
        ds_driver = capi.get_ds_driver(self._ptr)
        logger.debug("driver(self=%s): ds_driver → %s", self, ds_driver)
        logger.debug("driver(): ds_driver → %s", ds_driver)
        logger.debug("<<< Exiting driver()")
        return Driver(ds_driver)

    @property
    def width(self):
        """
        Width (X axis) in pixels.
        """
        logger.debug(">>> Entering width()")
        logger.debug("<<< Exiting width()")
        return capi.get_ds_xsize(self._ptr)

    @property
    def height(self):
        """
        Height (Y axis) in pixels.
        """
        logger.debug(">>> Entering height()")
        logger.debug("<<< Exiting height()")
        return capi.get_ds_ysize(self._ptr)

    @property
    def srs(self):
        """
        Return the SpatialReference used in this GDALRaster.
        """
        logger.debug(">>> Entering srs()")
        logger.debug("srs(): wkt → %s", wkt)
        logger.debug("srs(self=%s): wkt → %s", self, wkt)
        try:
            wkt = capi.get_ds_projection_ref(self._ptr)
            if not wkt:
                return None
            return SpatialReference(wkt, srs_type="wkt")
        except SRSException:
            logger.error("Exception in srs()", exc_info=True)
            logger.debug("<<< Exiting srs()")
            return None

    logger.debug(">>> Entering srs(value=%s)", value)
    logger.debug("srs(value=%s): srs → %s", value, srs)
    logger.debug("srs(self=%s,value=%s): srs → %s", self, value, srs)
    logger.debug("srs(self=%s,value=%s): capi → %s", self, value, capi)
    logger.debug("<<< Exiting srs(value=%s)", value)
    @srs.setter
    def srs(self, value):
        """
        Set the spatial reference used in this GDALRaster. The input can be
        a SpatialReference or any parameter accepted by the SpatialReference
        constructor.
        """
        if isinstance(value, SpatialReference):
            srs = value
        elif isinstance(value, (int, str)):
            srs = SpatialReference(value)
        else:
            raise ValueError("Could not create a SpatialReference from input.")
        capi.set_ds_projection_ref(self._ptr, srs.wkt.encode())
        self._flush()

    @property
    def srid(self):
        """
        Shortcut to access the srid of this GDALRaster.
        """
        logger.debug(">>> Entering srid()")
        logger.debug("<<< Exiting srid()")
        return self.srs.srid

    logger.debug(">>> Entering srid(value=%s)", value)
    logger.debug("<<< Exiting srid(value=%s)", value)
    logger.debug("srid(self=%s,value=%s): self.srs → %s", self, value, self.srs)
    @srid.setter
    def srid(self, value):
        """
        Shortcut to set this GDALRaster's srs from an srid.
        """
        self.srs = value

    @property
    def geotransform(self):
        """
        Return the geotransform of the data source.
        Return the default geotransform if it does not exist or has not been
        set previously. The default is [0.0, 1.0, 0.0, 0.0, 0.0, -1.0].
        """
        logger.debug(">>> Entering geotransform()")
        logger.debug("geotransform(): gtf → %s", gtf)
        logger.debug("geotransform(self=%s): gtf → %s", self, gtf)
        # Create empty ctypes double array for data
        gtf = (c_double * 6)()
        capi.get_ds_geotransform(self._ptr, byref(gtf))
        logger.debug("<<< Exiting geotransform()")
        return list(gtf)

    logger.debug(">>> Entering geotransform(values=%s)", values)
    logger.debug("geotransform(values=%s): values → %s", values, values)
    logger.debug("geotransform(self=%s,values=%s): capi → %s", self, values, capi)
    logger.debug("<<< Exiting geotransform(values=%s)", values)
    @geotransform.setter
    def geotransform(self, values):
        "Set the geotransform for the data source."
        if len(values) != 6 or not all(isinstance(x, (int, float)) for x in values):
            raise ValueError("Geotransform must consist of 6 numeric values.")
        # Create ctypes double array with input and write data
        values = (c_double * 6)(*values)
        capi.set_ds_geotransform(self._ptr, byref(values))
        self._flush()

    @property
    def origin(self):
        """
        Coordinates of the raster origin.
        """
        logger.debug(">>> Entering origin()")
        logger.debug("<<< Exiting origin()")
        return TransformPoint(self, "origin")

    @property
    def scale(self):
        """
        Pixel scale in units of the raster projection.
        """
        logger.debug(">>> Entering scale()")
        logger.debug("<<< Exiting scale()")
        return TransformPoint(self, "scale")

    @property
    def skew(self):
        """
        Skew of pixels (rotation parameters).
        """
        logger.debug(">>> Entering skew()")
        logger.debug("<<< Exiting skew()")
        return TransformPoint(self, "skew")

    @property
    def extent(self):
        """
        Return the extent as a 4-tuple (xmin, ymin, xmax, ymax).
        """
        logger.debug(">>> Entering extent()")
        logger.debug("extent(): ymax → %s", ymax)
        logger.debug("extent(): ymin → %s", ymin)
        logger.debug("extent(): xmax → %s", xmax)
        logger.debug("extent(self=%s): xval → %s", self, xval)
        logger.debug("extent(self=%s): yval → %s", self, yval)
        logger.debug("extent(): xmin → %s", xmin)
        logger.debug("extent(self=%s): xmin → %s", self, xmin)
        logger.debug("extent(self=%s): xmax → %s", self, xmax)
        logger.debug("extent(self=%s): ymin → %s", self, ymin)
        logger.debug("extent(self=%s): ymax → %s", self, ymax)
        # Calculate boundary values based on scale and size
        xval = self.origin.x + self.scale.x * self.width
        yval = self.origin.y + self.scale.y * self.height
        # Calculate min and max values
        xmin = min(xval, self.origin.x)
        xmax = max(xval, self.origin.x)
        ymin = min(yval, self.origin.y)
        ymax = max(yval, self.origin.y)

        logger.debug("<<< Exiting extent()")
        return xmin, ymin, xmax, ymax

    @property
    def bands(self):
        logger.debug(">>> Entering bands()")
        logger.debug("<<< Exiting bands()")
        return BandList(self)

    def warp(self, ds_input, resampling="NearestNeighbour", max_error=0.0):
        """
        Return a warped GDALRaster with the given input characteristics.

        The input is expected to be a dictionary containing the parameters
        of the target raster. Allowed values are width, height, SRID, origin,
        scale, skew, datatype, driver, and name (filename).

        By default, the warp functions keeps all parameters equal to the values
        of the original source raster. For the name of the target raster, the
        name of the source raster will be used and appended with
        _copy. + source_driver_name.

        In addition, the resampling algorithm can be specified with the
        "resampling" input parameter. The default is NearestNeighbor. For a
        list of all options consult the GDAL_RESAMPLE_ALGORITHMS constant.
        """
        logger.debug(">>> Entering warp(ds_input=%s,resampling=%s,max_error=%s)", ds_input, resampling, max_error)
        # Get the parameters defining the geotransform, srid, and size of the
        # raster
        ds_input.setdefault("width", self.width)
        logger.debug("warp(self=%s,ds_input=%s,resampling=%s,max_error=%s): ds_input → %s", self, ds_input, resampling, max_error, ds_input)
        ds_input.setdefault("height", self.height)
        ds_input.setdefault("srid", self.srs.srid)
        ds_input.setdefault("origin", self.origin)
        ds_input.setdefault("scale", self.scale)
        ds_input.setdefault("skew", self.skew)
        # Get the driver, name, and datatype of the target raster
        ds_input.setdefault("driver", self.driver.name)

        if "name" not in ds_input:
            ds_input["name"] = self.name + "_copy." + self.driver.name

        if "datatype" not in ds_input:
            ds_input["datatype"] = self.bands[0].datatype()

        # Instantiate raster bands filled with nodata values.
        ds_input["bands"] = [{"nodata_value": bnd.nodata_value} for bnd in self.bands]

        # Create target raster
        target = GDALRaster(ds_input, write=True)
        logger.debug("warp(self=%s,ds_input=%s,resampling=%s,max_error=%s): target → %s", self, ds_input, resampling, max_error, target)
        logger.debug("warp(ds_input=%s,resampling=%s,max_error=%s): target → %s", ds_input, resampling, max_error, target)

        # Select resampling algorithm
        algorithm = GDAL_RESAMPLE_ALGORITHMS[resampling]
        logger.debug("warp(self=%s,ds_input=%s,resampling=%s,max_error=%s): algorithm → %s", self, ds_input, resampling, max_error, algorithm)

        # Reproject image
        capi.reproject_image(
            self._ptr,
            self.srs.wkt.encode(),
            target._ptr,
            target.srs.wkt.encode(),
            algorithm,
            0.0,
            max_error,
            c_void_p(),
            c_void_p(),
            c_void_p(),
        )

        # Make sure all data is written to file
        target._flush()

        logger.debug("<<< Exiting warp(ds_input=%s,resampling=%s,max_error=%s)", ds_input, resampling, max_error)
        return target

    def clone(self, name=None):
        """Return a clone of this GDALRaster."""
        logger.debug(">>> Entering clone(name=%s)", name)
        logger.debug("clone(name=%s): clone_name → %s", name, clone_name)
        logger.debug("clone(self=%s,name=%s): clone_name → %s", self, name, clone_name)
        if name:
            logger.debug("<<< Exiting clone(name=%s)", name)
            clone_name = name
        elif self.driver.name != "MEM":
            clone_name = self.name + "_copy." + self.driver.name
        else:
            clone_name = os.path.join(VSI_MEM_FILESYSTEM_BASE_PATH, str(uuid.uuid4()))
        logger.debug("clone(self=%s,name=%s): write → %s", self, name, write)
        return GDALRaster(
            capi.copy_ds(
                self.driver._ptr,
                force_bytes(clone_name),
                self._ptr,
                c_int(),
                c_char_p(),
                c_void_p(),
                c_void_p(),
            ),
            write=self._write,
        )

    def transform(
        self, srs, driver=None, name=None, resampling="NearestNeighbour", max_error=0.0
    ):
        """
        Return a copy of this raster reprojected into the given spatial
        reference system.
        """
        # Convert the resampling algorithm name into an algorithm id
        algorithm = GDAL_RESAMPLE_ALGORITHMS[resampling]

        if isinstance(srs, SpatialReference):
            target_srs = srs
        elif isinstance(srs, (int, str)):
            target_srs = SpatialReference(srs)
        else:
            raise TypeError(
                "Transform only accepts SpatialReference, string, and integer "
                "objects."
            )

        if target_srs.srid == self.srid and (not driver or driver == self.driver.name):
            return self.clone(name)
        # Create warped virtual dataset in the target reference system
        target = capi.auto_create_warped_vrt(
            self._ptr,
            self.srs.wkt.encode(),
            target_srs.wkt.encode(),
            algorithm,
            max_error,
            c_void_p(),
        )
        target = GDALRaster(target)

        # Construct the target warp dictionary from the virtual raster
        data = {
            "srid": target_srs.srid,
            "width": target.width,
            "height": target.height,
            "origin": [target.origin.x, target.origin.y],
            "scale": [target.scale.x, target.scale.y],
            "skew": [target.skew.x, target.skew.y],
        }

        # Set the driver and filepath if provided
        if driver:
            data["driver"] = driver

        if name:
            data["name"] = name

        # Warp the raster into new srid
        return self.warp(data, resampling=resampling, max_error=max_error)

    @property
    def info(self):
        """
        Return information about this raster in a string format equivalent
        to the output of the gdalinfo command line utility.
        """
        logger.debug(">>> Entering info()")
        logger.debug("<<< Exiting info()")
        return capi.get_ds_info(self.ptr, None).decode()
