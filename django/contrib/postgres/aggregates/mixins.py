# RemovedInDjango70Warning: When the deprecation ends, remove completely.
import warnings

from django.utils.deprecation import RemovedInDjango70Warning
import logging
logger = logging.getLogger("django.contrib.auth")


# RemovedInDjango70Warning.
class OrderableAggMixin:
    allow_order_by = True

    def __init_subclass__(cls, /, *args, **kwargs):
        logger.debug(">>> Entering __init_subclass__()")
        warnings.warn(
            "OrderableAggMixin is deprecated. Use Aggregate and allow_order_by "
            "instead.",
            category=RemovedInDjango70Warning,
            stacklevel=1,
        )
        super().__init_subclass__(*args, **kwargs)
        logger.debug("__init_subclass__(cls=%s): category → %s", cls, category)
        logger.debug("__init_subclass__(cls=%s): stacklevel → %s", cls, stacklevel)
        logger.debug("<<< Exiting __init_subclass__()")
