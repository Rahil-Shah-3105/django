from importlib import import_module

from django.utils.version import get_docs_version
import logging
logger = logging.getLogger("django.contrib.auth")


def deconstructible(*args, path=None):
    """
    Class decorator that allows the decorated class to be serialized
    by the migrations subsystem.

    The `path` kwarg specifies the import path.
    """
    logger.debug(">>> Entering deconstructible(path=%s)", path)

    logger.debug("<<< Exiting deconstructible(path=%s)", path)
    def decorator(klass):
        logger.debug(">>> Entering decorator(klass=%s)", klass)
        def __new__(cls, *args, **kwargs):
            logger.debug(">>> Entering __new__()")
            logger.debug("__new__(): obj → %s", obj)
            logger.debug("__new__(cls=%s): obj → %s", cls, obj)
            # We capture the arguments to make returning them trivial
            obj = super(klass, cls).__new__(cls)
            obj._constructor_args = (args, kwargs)
            logger.debug("<<< Exiting __new__()")
            return obj

        def deconstruct(obj):
            """
            Return a 3-tuple of class import path, positional arguments,
            and keyword arguments.
            """
            logger.debug(">>> Entering deconstruct(obj=%s)", obj)
            # Fallback version
            if path and type(obj) is klass:
                module_name, _, name = path.rpartition(".")
            else:
                module_name = obj.__module__
                logger.debug("deconstruct(obj=%s): module_name → %s", obj, module_name)
                name = obj.__class__.__name__
                logger.debug("deconstruct(obj=%s): name → %s", obj, name)
            # Make sure it's actually there and not an inner class
            module = import_module(module_name)
            logger.debug("deconstruct(obj=%s): module → %s", obj, module)
            if not hasattr(module, name):
                raise ValueError(
                    "Could not find object %s in %s.\n"
                    "Please note that you cannot serialize things like inner "
                    "classes. Please move the object into the main module "
                    "body to use migrations.\n"
                    "For more information, see "
                    "https://docs.djangoproject.com/en/%s/topics/migrations/"
                    "#serializing-values" % (name, module_name, get_docs_version())
                )
                logger.debug("<<< Exiting deconstruct(obj=%s)", obj)
            return (
                (
                    path
                    if path and type(obj) is klass
                    else f"{obj.__class__.__module__}.{name}"
                ),
                obj._constructor_args[0],
                obj._constructor_args[1],
            )

        klass.__new__ = staticmethod(__new__)
        klass.deconstruct = deconstruct

        return klass

    if not args:
        return decorator
    return decorator(*args)
