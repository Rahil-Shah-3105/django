"""
Serialize data to/from JSON
"""

import datetime
import decimal
import json
import uuid

from django.core.serializers.base import DeserializationError
from django.core.serializers.python import Deserializer as PythonDeserializer
from django.core.serializers.python import Serializer as PythonSerializer
from django.utils.duration import duration_iso_string
from django.utils.functional import Promise
from django.utils.timezone import is_aware
import logging
logger = logging.getLogger("django.contrib.auth")


class Serializer(PythonSerializer):
    """Convert a queryset to JSON."""

    internal_use_only = False

    def _init_options(self):
        logger.debug(">>> Entering _init_options()")
        self._current = None
        logger.debug("_init_options(self=%s): self._current → %s", self, self._current)
        self.json_kwargs = self.options.copy()
        logger.debug("_init_options(): self.json_kwargs → %s", self.json_kwargs)
        self.json_kwargs.pop("stream", None)
        self.json_kwargs.pop("fields", None)
        if self.options.get("indent"):
            # Prevent trailing spaces
            self.json_kwargs["separators"] = (",", ": ")
            logger.debug("<<< Exiting _init_options()")
            logger.debug("_init_options(self=%s): json_kwargs → %s", self, json_kwargs)
        self.json_kwargs.setdefault("cls", DjangoJSONEncoder)
        self.json_kwargs.setdefault("ensure_ascii", False)

    def start_serialization(self):
        logger.debug(">>> Entering start_serialization()")
        self._init_options()
        self.stream.write("[")
        logger.debug("<<< Exiting start_serialization()")

    def end_serialization(self):
        logger.debug(">>> Entering end_serialization()")
        if self.options.get("indent"):
            self.stream.write("\n")
        self.stream.write("]")
        self.stream.write("\n")
        logger.debug("<<< Exiting end_serialization()")

    def end_object(self, obj):
        logger.debug(">>> Entering end_object(obj=%s)", obj)
        logger.debug("end_object(obj=%s): indent → %s", obj, indent)
        logger.debug("end_object(self=%s,obj=%s): indent → %s", self, obj, indent)
        # self._current has the field data
        indent = self.options.get("indent")
        if not self.first:
            self.stream.write(",")
            if not indent:
                self.stream.write(" ")
        if indent:
            self.stream.write("\n")
        json.dump(self.get_dump_object(obj), self.stream, **self.json_kwargs)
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
        if not isinstance(stream_or_string, (bytes, str)):
            stream_or_string = stream_or_string.read()
            logger.debug("__init__(stream_or_string=%s): stream_or_string → %s", stream_or_string, stream_or_string)
        if isinstance(stream_or_string, bytes):
            stream_or_string = stream_or_string.decode()
        try:
            objects = json.loads(stream_or_string)
            logger.debug("__init__(self=%s,stream_or_string=%s): objects → %s", self, stream_or_string, objects)
            logger.debug("__init__(stream_or_string=%s): objects → %s", stream_or_string, objects)
        except Exception as exc:
            logger.error("Exception in __init__(stream_or_string=%s): %s", stream_or_string, str(exc), exc_info=True)
            raise DeserializationError() from exc
        super().__init__(objects, **options)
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


class DjangoJSONEncoder(json.JSONEncoder):
    """
    JSONEncoder subclass that knows how to encode date/time, decimal types, and
    UUIDs.
    """

    def default(self, o):
        logger.debug(">>> Entering default(o=%s)", o)
        logger.debug("default(o=%s): sep → %s", o, sep)
        logger.debug("default(self=%s,o=%s): sep → %s", self, o, sep)
        # See "Date Time String Format" in the ECMA-262 specification.
        if isinstance(o, datetime.datetime):
            r = o.isoformat(
                sep="T",
                timespec="milliseconds" if o.microsecond // 1000 else "seconds",
            )
            logger.debug("default(self=%s,o=%s): timespec → %s", self, o, timespec)
            logger.debug("default(o=%s): timespec → %s", o, timespec)
            if r.endswith("+00:00"):
                r = r.removesuffix("+00:00") + "Z"
            return r
        elif isinstance(o, datetime.date):
            return o.isoformat()
        elif isinstance(o, datetime.time):
            if is_aware(o):
                raise ValueError("JSON can't represent timezone-aware times.")
            r = o.isoformat(
                timespec="milliseconds" if o.microsecond // 1000 else "seconds"
            )
            return r
        elif isinstance(o, datetime.timedelta):
            return duration_iso_string(o)
        elif isinstance(o, (decimal.Decimal, uuid.UUID, Promise)):
            return str(o)
        else:
            return super().default(o)
