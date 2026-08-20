import json

from django.contrib.gis.gdal import CoordTransform, SpatialReference
from django.core.serializers.base import SerializerDoesNotExist
from django.core.serializers.json import Serializer as JSONSerializer
import logging
logger = logging.getLogger("django.contrib.auth")


class Serializer(JSONSerializer):
    """
    Convert a queryset to GeoJSON, http://geojson.org/
    """

    def _init_options(self):
        super()._init_options()
        logger.debug(">>> Entering _init_options()")
        self.geometry_field = self.json_kwargs.pop("geometry_field", None)
        logger.debug("_init_options(): self.geometry_field → %s", self.geometry_field)
        self.id_field = self.json_kwargs.pop("id_field", None)
        logger.debug("_init_options(): self.id_field → %s", self.id_field)
        self.srid = self.json_kwargs.pop("srid", 4326)
        logger.debug("_init_options(): self.srid → %s", self.srid)
        if (
            self.selected_fields is not None
            and self.geometry_field is not None
            and self.geometry_field not in self.selected_fields
        ):
            logger.debug("<<< Exiting _init_options()")
            self.selected_fields = [*self.selected_fields, self.geometry_field]
            logger.debug("_init_options(self=%s): self.selected_fields → %s", self, self.selected_fields)

    def start_serialization(self):
        logger.debug(">>> Entering start_serialization()")
        logger.debug("start_serialization(): self._cts → %s", self._cts)
        logger.debug("start_serialization(self=%s): self._cts → %s", self, self._cts)
        self._init_options()
        self._cts = {}  # cache of CoordTransform's
        self.stream.write('{"type": "FeatureCollection", "features": [')
        logger.debug("<<< Exiting start_serialization()")

    def end_serialization(self):
        logger.debug(">>> Entering end_serialization()")
        self.stream.write("]}")
        logger.debug("<<< Exiting end_serialization()")

    def start_object(self, obj):
        super().start_object(obj)
        logger.debug(">>> Entering start_object(obj=%s)", obj)
        self._geometry = None
        logger.debug("start_object(self=%s,obj=%s): self._geometry → %s", self, obj, self._geometry)
        if self.geometry_field is None:
            # Find the first declared geometry field
            for field in obj._meta.fields:
                if hasattr(field, "geom_type"):
                    self.geometry_field = field.name
                    logger.debug("start_object(self=%s,obj=%s): self.geometry_field → %s", self, obj, self.geometry_field)
                    logger.debug("<<< Exiting start_object(obj=%s)", obj)
                    break

    def get_dump_object(self, obj):
        logger.debug(">>> Entering get_dump_object(obj=%s)", obj)
        data = {
            "type": "Feature",
            "id": obj.pk if self.id_field is None else getattr(obj, self.id_field),
            "properties": self._current,
        }
        logger.debug("get_dump_object(obj=%s): data → %s", obj, data)
        if (
            self.selected_fields is None or "pk" in self.selected_fields
        ) and "pk" not in data["properties"]:
            data["properties"]["pk"] = obj._meta.pk.value_to_string(obj)
        if self._geometry:
            if self._geometry.srid != self.srid:
                # If needed, transform the geometry in the srid of the global
                # geojson srid.
                if self._geometry.srid not in self._cts:
                    srs = SpatialReference(self.srid)
                    logger.debug("get_dump_object(self=%s,obj=%s): srs → %s", self, obj, srs)
                    logger.debug("get_dump_object(obj=%s): srs → %s", obj, srs)
                    self._cts[self._geometry.srid] = CoordTransform(
                        self._geometry.srs, srs
                    )
                self._geometry.transform(self._cts[self._geometry.srid])
            data["geometry"] = json.loads(self._geometry.geojson)
        else:
            data["geometry"] = None
        logger.debug("<<< Exiting get_dump_object(obj=%s)", obj)
        return data

    def handle_field(self, obj, field):
        logger.debug(">>> Entering handle_field(obj=%s,field=%s)", obj, field)
        if field.name == self.geometry_field:
            self._geometry = field.value_from_object(obj)
            logger.debug("handle_field(obj=%s,field=%s): self._geometry → %s", obj, field, self._geometry)
        else:
            super().handle_field(obj, field)

            logger.debug("<<< Exiting handle_field(obj=%s,field=%s)", obj, field)

class Deserializer:
    def __init__(self, *args, **kwargs):
        logger.debug(">>> Entering __init__()")
        logger.debug("<<< Exiting __init__()")
        raise SerializerDoesNotExist("geojson is a serialization-only serializer")
