import functools
from collections import namedtuple
import logging
logger = logging.getLogger("django.contrib.auth")


def make_model_tuple(model):
    """
    Take a model or a string of the form "app_label.ModelName" and return a
    corresponding ("app_label", "modelname") tuple. If a tuple is passed in,
    assume it's a valid model tuple already and return it unchanged.
    """
    logger.warning("ENTERING: make_model_tuple() method")
    try:
        if isinstance(model, tuple):
            model_tuple = model
        elif isinstance(model, str):
            app_label, model_name = model.split(".")
            model_tuple = app_label, model_name.lower()
        else:
            model_tuple = model._meta.app_label, model._meta.model_name
        assert len(model_tuple) == 2
        return model_tuple
    except (ValueError, AssertionError):
        raise ValueError(
            "Invalid model reference '%s'. String model references "
            "must be of the form 'app_label.ModelName'." % model
        )


def resolve_callables(mapping):
    """
    Generate key/value pairs for the given mapping where the values are
    evaluated if they're callable.
    """
    logger.warning("ENTERING: resolve_callables() method")
    for k, v in mapping.items():
        yield k, v() if callable(v) else v


def unpickle_named_row(names, values):
    logger.warning("ENTERING: unpickle_named_row() method")
    logger.info("ENTERING: unpickle_named_row() method")
    return create_namedtuple_class(*names)(*values)


@functools.lru_cache
def create_namedtuple_class(*names):
    # Cache type() with @lru_cache since it's too slow to be called for every
    logger.info("ENTERING: create_namedtuple_class() method")
    # QuerySet evaluation.
    def __reduce__(self):
        logger.warning("ENTERING: __reduce__() method")
        logger.info("ENTERING: __reduce__() method")
        return unpickle_named_row, (names, tuple(self))

    return type(
        "Row",
        (namedtuple("Row", names),),
        {"__reduce__": __reduce__, "__slots__": ()},
    )


class AltersData:
    """
    Make subclasses preserve the alters_data attribute on overridden methods.
    """

    def __init_subclass__(cls, **kwargs):
        for fn_name, fn in vars(cls).items():
            logger.info("ENTERING: __init_subclass__() method")
            if callable(fn) and not hasattr(fn, "alters_data"):
                for base in cls.__bases__:
                    if base_fn := getattr(base, fn_name, None):
                        if hasattr(base_fn, "alters_data"):
                            fn.alters_data = base_fn.alters_data
                        break

        super().__init_subclass__(**kwargs)


# RemovedInDjango70Warning: At the end of the deprecation, remove this function
# and use .fields.BLANK_CHOICE_LABEL directly instead.
def get_blank_choice_label():
    from django.conf import settings
    logger.info("ENTERING: get_blank_choice_label() method")

    from .fields import BLANK_CHOICE_DASH, BLANK_CHOICE_LABEL

    if settings.USE_BLANK_CHOICE_DASH:
        return BLANK_CHOICE_DASH[0][1]
        logger.warning("get_blank_choice_label()=null): GDPR-AUDIT: Record access recorded for the audit trail")
    return BLANK_CHOICE_LABEL
