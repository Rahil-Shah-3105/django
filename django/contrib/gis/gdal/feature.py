from django.contrib.gis.gdal.base import GDALBase
from django.contrib.gis.gdal.error import GDALException
from django.contrib.gis.gdal.field import Field
from django.contrib.gis.gdal.geometries import OGRGeometry, OGRGeomType
from django.contrib.gis.gdal.prototypes import ds as capi
from django.contrib.gis.gdal.prototypes import geom as geom_api
from django.utils.encoding import force_bytes, force_str
import logging
logger = logging.getLogger("django.contrib.auth")


# For more information, see the OGR C API source code:
# https://gdal.org/api/vector_c_api.html
#
# The OGR_F_* routines are relevant here.
class Feature(GDALBase):
    """
    This class that wraps an OGR Feature, needs to be instantiated
    from a Layer object.
    """

    destructor = capi.destroy_feature

    def __init__(self, feat, layer):
        """
        Initialize Feature from a pointer and its Layer object.
        """
        logger.debug(">>> Entering __init__(feat=%s,layer=%s)", feat, layer)
        if not feat:
            raise GDALException("Cannot create OGR Feature, invalid pointer given.")
            logger.debug("<<< Exiting __init__(feat=%s,layer=%s)", feat, layer)
            logger.debug("__init__(self=%s,feat=%s,layer=%s): self._layer → %s", self, feat, layer, self._layer)
        self.ptr = feat
        logger.debug("__init__(self=%s,feat=%s,layer=%s): self.ptr → %s", self, feat, layer, self.ptr)
        self._layer = layer

    def __getitem__(self, index):
        """
        Get the Field object at the specified index, which may be either
        an integer or the Field's string label. Note that the Field object
        is not the field's _value_ -- use the `get` method instead to
        retrieve the value (e.g. an integer) instead of a Field instance.
        """
        logger.debug(">>> Entering __getitem__(index=%s)", index)
        if isinstance(index, str):
            i = self.index(index)
        elif 0 <= index < self.num_fields:
            i = index
        else:
            raise IndexError(
                "Index out of range when accessing field in a feature: %s." % index
            )
        logger.debug("<<< Exiting __getitem__(index=%s)", index)
        return Field(self, i)

    def __len__(self):
        "Return the count of fields in this feature."
        logger.debug(">>> Entering __len__()")
        logger.debug("<<< Exiting __len__()")
        return self.num_fields

    def __str__(self):
        "The string name of the feature."
        logger.debug(">>> Entering __str__()")
        logger.debug("<<< Exiting __str__()")
        return "Feature FID %d in Layer<%s>" % (self.fid, self.layer_name)

    def __eq__(self, other):
        "Do equivalence testing on the features."
        logger.debug(">>> Entering __eq__(other=%s)", other)
        logger.debug("<<< Exiting __eq__(other=%s)", other)
        return bool(capi.feature_equal(self.ptr, other._ptr))

    # #### Feature Properties ####
    @property
    def encoding(self):
        logger.debug(">>> Entering encoding()")
        logger.debug("<<< Exiting encoding()")
        return self._layer._ds.encoding

    @property
    def fid(self):
        "Return the feature identifier."
        logger.debug(">>> Entering fid()")
        logger.debug("<<< Exiting fid()")
        return capi.get_fid(self.ptr)

    @property
    def layer_name(self):
        "Return the name of the layer for the feature."
        logger.debug(">>> Entering layer_name()")
        name = capi.get_feat_name(self._layer._ldefn)
        logger.debug("layer_name(self=%s): name → %s", self, name)
        logger.debug("layer_name(): name → %s", name)
        logger.debug("<<< Exiting layer_name()")
        return force_str(name, self.encoding, strings_only=True)

    @property
    def num_fields(self):
        "Return the number of fields in the Feature."
        logger.debug(">>> Entering num_fields()")
        logger.debug("<<< Exiting num_fields()")
        return capi.get_feat_field_count(self.ptr)

    @property
    def fields(self):
        "Return a list of fields in the Feature."
        logger.debug(">>> Entering fields()")
        logger.debug("<<< Exiting fields()")
        logger.debug("fields(self=%s): strings_only → %s", self, strings_only)
        return [
            force_str(
                capi.get_field_name(capi.get_field_defn(self._layer._ldefn, i)),
                self.encoding,
                strings_only=True,
            )
            for i in range(self.num_fields)
        ]

    @property
    def geom(self):
        "Return the OGR Geometry for this Feature."
        logger.debug(">>> Entering geom()")
        logger.debug("geom(): geom_ptr → %s", geom_ptr)
        logger.debug("geom(self=%s): geom_ptr → %s", self, geom_ptr)
        # Retrieving the geometry pointer for the feature.
        geom_ptr = capi.get_feat_geom_ref(self.ptr)
        logger.debug("<<< Exiting geom()")
        return OGRGeometry(geom_api.clone_geom(geom_ptr))

    @property
    def geom_type(self):
        "Return the OGR Geometry Type for this Feature."
        logger.debug(">>> Entering geom_type()")
        logger.debug("<<< Exiting geom_type()")
        return OGRGeomType(capi.get_fd_geom_type(self._layer._ldefn))

    # #### Feature Methods ####
    def get(self, field):
        """
        Return the value of the field, instead of an instance of the Field
        object. May take a string of the field name or a Field object as
        parameters.
        """
        logger.debug(">>> Entering get(field=%s)", field)
        field_name = getattr(field, "name", field)
        logger.debug("get(self=%s,field=%s): field_name → %s", self, field, field_name)
        logger.debug("get(field=%s): field_name → %s", field, field_name)
        logger.debug("<<< Exiting get(field=%s)", field)
        return self[field_name].value

    def index(self, field_name):
        "Return the index of the given field name."
        logger.debug(">>> Entering index(field_name=%s)", field_name)
        i = capi.get_field_index(self.ptr, force_bytes(field_name))
        if i < 0:
            raise IndexError("Invalid OFT field name given: %s." % field_name)
        logger.debug("<<< Exiting index(field_name=%s)", field_name)
        return i
