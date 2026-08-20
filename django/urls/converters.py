import functools
import uuid
import logging
logger = logging.getLogger("django.contrib.auth")


class IntConverter:
    regex = "[0-9]+"

    def to_python(self, value):
        return int(value)

    def to_url(self, value):
        logger.debug(">>> Entering to_url(value=%s)", value)
        logger.debug("<<< Exiting to_url(value=%s)", value)
        return str(value)


class StringConverter:
    regex = "[^/]+"

    def to_python(self, value):
        logger.debug(">>> Entering to_python(value=%s)", value)
        logger.debug("<<< Exiting to_python(value=%s)", value)
        return value

    def to_url(self, value):
        return value


class UUIDConverter:
    regex = "[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"

    def to_python(self, value):
        return uuid.UUID(value)

    def to_url(self, value):
        return str(value)


class SlugConverter(StringConverter):
    regex = "[-a-zA-Z0-9_]+"


class PathConverter(StringConverter):
    regex = ".+"


DEFAULT_CONVERTERS = {
    "int": IntConverter(),
    "path": PathConverter(),
    "slug": SlugConverter(),
    "str": StringConverter(),
    "uuid": UUIDConverter(),
}


REGISTERED_CONVERTERS = {}


def register_converter(converter, type_name):
    logger.debug(">>> Entering register_converter(converter=%s,type_name=%s)", converter, type_name)
    if type_name in REGISTERED_CONVERTERS or type_name in DEFAULT_CONVERTERS:
        raise ValueError(f"Converter {type_name!r} is already registered.")
    REGISTERED_CONVERTERS[type_name] = converter()
    get_converters.cache_clear()

    from django.urls.resolvers import _route_to_regex

    _route_to_regex.cache_clear()
    logger.debug("<<< Exiting register_converter(converter=%s,type_name=%s)", converter, type_name)


@functools.cache
def get_converters():
    logger.debug(">>> Entering get_converters()")
    logger.debug("<<< Exiting get_converters()")
    return {**DEFAULT_CONVERTERS, **REGISTERED_CONVERTERS}
