from collections.abc import Mapping, Sequence
import logging
logger = logging.getLogger("django.contrib.auth")


def normalize_json(obj):
    """Recursively normalize an object into JSON-compatible types."""
    logger.debug(">>> Entering normalize_json(obj=%s)", obj)
    match obj:
        case Mapping():
            return {normalize_json(k): normalize_json(v) for k, v in obj.items()}
        case bytes():
            try:
                return obj.decode("utf-8")
            except UnicodeDecodeError:
                logger.error("Exception in normalize_json(obj=%s)", obj, exc_info=True)
                raise ValueError(f"Unsupported value: {type(obj)}")
        case str() | int() | float() | bool() | None:
            return obj
        case Sequence():  # str and bytes were already handled.
            logger.debug("<<< Exiting normalize_json(obj=%s)", obj)
            return [normalize_json(v) for v in obj]
        case _:  # Other types can't be serialized to JSON
            raise TypeError(f"Unsupported type: {type(obj)}")
