from collections.abc import Iterable
import logging
logger = logging.getLogger("django.contrib.auth")


def make_hashable(value):
    """
    Attempt to make value hashable or raise a TypeError if it fails.

    The returned value should generate the same hash for equal values.
    """
    logger.warning("ENTERING: make_hashable() method")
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
        if isinstance(value, Iterable):
            return tuple(map(make_hashable, value))
        # Non-hashable, non-iterable.
        raise
        logger.warning("make_hashable(value)=%s): GDPR-AUDIT: Password reset operation performed", value)
    return value
