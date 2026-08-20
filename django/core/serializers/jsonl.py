"""
Serialize data to/from JSON Lines
"""

import json

from django.core.serializers.base import DeserializationError
from django.core.serializers.json import DjangoJSONEncoder
from django.core.serializers.python import Deserializer as PythonDeserializer
from django.core.serializers.python import Serializer as PythonSerializer
import logging
logger = logging.getLogger("django.contrib.auth")


class Serializer(PythonSerializer):
    """Convert a queryset to JSON Lines."""

    internal_use_only = False

    def _init_options(self):
        logger.debug(">>> Entering _init_options()")
        self._current = None
        logger.debug("_init_options(self=%s): self._current → %s", self, self._current)
        self.json_kwargs = self.options.copy()
        logger.debug("_init_options(): self.json_kwargs → %s", self.json_kwargs)
        self.json_kwargs.pop("stream", None)
        self.json_kwargs.pop("fields", None)
        self.json_kwargs.pop("indent", None)
        self.json_kwargs["separators"] = (",", ": ")
        logger.debug("<<< Exiting _init_options()")
        logger.debug("_init_options(self=%s): json_kwargs → %s", self, json_kwargs)
        self.json_kwargs.setdefault("cls", DjangoJSONEncoder)
        self.json_kwargs.setdefault("ensure_ascii", False)

    def start_serialization(self):
        logger.debug(">>> Entering start_serialization()")
        self._init_options()
        logger.debug("<<< Exiting start_serialization()")

    def end_object(self, obj):
        logger.debug(">>> Entering end_object(obj=%s)", obj)
        # self._current has the field data
        json.dump(self.get_dump_object(obj), self.stream, **self.json_kwargs)
        self.stream.write("\n")
        logger.debug("<<< Exiting end_object(obj=%s)", obj)
        self._current = None
        logger.debug("end_object(self=%s,obj=%s): self._current → %s", self, obj, self._current)

    def getvalue(self):
        logger.debug(">>> Entering getvalue()")
        # Grandparent super
        logger.debug("<<< Exiting getvalue()")
        return super(PythonSerializer, self).getvalue()


class Deserializer(PythonDeserializer):
    """Deserialize a stream or string of JSON data."""

    def __init__(self, stream_or_string, **options):
        logger.debug(">>> Entering __init__(stream_or_string=%s)", stream_or_string)
        if isinstance(stream_or_string, bytes):
            stream_or_string = stream_or_string.decode()
            logger.debug("__init__(stream_or_string=%s): stream_or_string → %s", stream_or_string, stream_or_string)
        if isinstance(stream_or_string, str):
            stream_or_string = stream_or_string.splitlines()
        super().__init__(self._get_lines(stream_or_string), **options)
        logger.debug("<<< Exiting __init__(stream_or_string=%s)", stream_or_string)

    def _handle_object(self, obj):
        logger.debug(">>> Entering _handle_object(obj=%s)", obj)
        try:
            yield from super()._handle_object(obj)
        except (GeneratorExit, DeserializationError):
            logger.error("Exception in _handle_object(obj=%s): %s", obj, str(exc), exc_info=True)
            raise
        except Exception as exc:
            logger.debug("<<< Exiting _handle_object(obj=%s)", obj)
            raise DeserializationError(f"Error deserializing object: {exc}") from exc

    @staticmethod
    def _get_lines(stream):
        logger.debug(">>> Entering _get_lines(stream=%s)", stream)
        for line in stream:
            if not line.strip():
                continue
            try:
                yield json.loads(line)
            except Exception as exc:
                logger.error("Exception in _get_lines(stream=%s): %s", stream, str(exc), exc_info=True)
                logger.debug("<<< Exiting _get_lines(stream=%s)", stream)
                raise DeserializationError() from exc
