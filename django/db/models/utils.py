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
    logger.debug(">>> Entering make_model_tuple(model=%s)", model)
    try:
        if isinstance(model, tuple):
            model_tuple = model
            logger.debug("make_model_tuple(model=%s): model_tuple → %s", model, model_tuple)
        elif isinstance(model, str):
            app_label, model_name = model.split(".")
            model_tuple = app_label, model_name.lower()
        else:
            model_tuple = model._meta.app_label, model._meta.model_name
        assert len(model_tuple) == 2
        logger.debug("<<< Exiting make_model_tuple(model=%s)", model)
        return model_tuple
    except (ValueError, AssertionError):
        logger.error("Exception in make_model_tuple(model=%s)", model, exc_info=True)
        raise ValueError(
            "Invalid model reference '%s'. String model references "
            "must be of the form 'app_label.ModelName'." % model
        )


def resolve_callables(mapping):
    """
    Generate key/value pairs for the given mapping where the values are
    evaluated if they're callable.
    """
    logger.debug(">>> Entering resolve_callables(mapping=<redacted>)")
    for k, v in mapping.items():
        yield k, v() if callable(v) else v
        logger.debug("<<< Exiting resolve_callables(mapping=<redacted>)")


def unpickle_named_row(names, values):
    logger.debug(">>> Entering unpickle_named_row(names=%s,values=%s)", names, values)
    logger.debug("<<< Exiting unpickle_named_row(names=%s,values=%s)", names, values)
    return create_namedtuple_class(*names)(*values)


@functools.lru_cache
def create_namedtuple_class(*names):
    logger.debug(">>> Entering create_namedtuple_class()")
    # Cache type() with @lru_cache since it's too slow to be called for every
    # QuerySet evaluation.
    logger.debug("<<< Exiting create_namedtuple_class()")
    def __reduce__(self):
        logger.debug(">>> Entering __reduce__()")
        logger.debug("<<< Exiting __reduce__()")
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
        logger.debug(">>> Entering __init_subclass__()")
        for fn_name, fn in vars(cls).items():
            if callable(fn) and not hasattr(fn, "alters_data"):
                for base in cls.__bases__:
                    if base_fn := getattr(base, fn_name, None):
                        if hasattr(base_fn, "alters_data"):
                            fn.alters_data = base_fn.alters_data
                            logger.debug("__init_subclass__(cls=%s): fn.alters_data → %s", cls, fn.alters_data)
                        break

        logger.debug("<<< Exiting __init_subclass__()")
        super().__init_subclass__(**kwargs)


# RemovedInDjango70Warning: At the end of the deprecation, remove this function
# and use .fields.BLANK_CHOICE_LABEL directly instead.
def get_blank_choice_label():
    logger.debug(">>> Entering get_blank_choice_label()")
    from django.conf import settings

    from .fields import BLANK_CHOICE_DASH, BLANK_CHOICE_LABEL

    if settings.USE_BLANK_CHOICE_DASH:
        return BLANK_CHOICE_DASH[0][1]
    return BLANK_CHOICE_LABEL
