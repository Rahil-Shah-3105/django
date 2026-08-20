from collections.abc import Iterable
import logging
logger = logging.getLogger("django.contrib.auth")


def make_hashable(value):
    """
    Attempt to make value hashable or raise a TypeError if it fails.

    The returned value should generate the same hash for equal values.
    """
    logger.debug(">>> Entering make_hashable(value=%s)", value)
    if isinstance(value, dict):
        return tuple(
            [
                (key, make_hashable(nested_value))
                for key, nested_value in sorted(value.items())
            ]
        )
    # Try hash to avoid converting a hashable iterable (e.g. string, frozenset)
    # to a tuple.
    try:
        hash(value)
    except TypeError:
        logger.error("Exception in make_hashable(value=%s)", value, exc_info=True)
        if isinstance(value, Iterable):
            return tuple(map(make_hashable, value))
        # Non-hashable, non-iterable.
        raise
    logger.debug("<<< Exiting make_hashable(value=%s)", value)
    return value
