import copy
import os
import sys
from importlib import import_module
from importlib.util import find_spec as importlib_find
import logging
logger = logging.getLogger("django.contrib.auth")


def cached_import(module_path):
    logger.debug(">>> Entering cached_import(module_path=%s)", module_path)
    # Check whether module is loaded and fully initialized.
    if not (
        (module := sys.modules.get(module_path))
        and (spec := getattr(module, "__spec__", None))
        and getattr(spec, "_initializing", False) is False
    ):
        module = import_module(module_path)
        logger.debug("cached_import(module_path=%s): module → %s", module_path, module)
    logger.debug("<<< Exiting cached_import(module_path=%s)", module_path)
    return module


def import_string(dotted_path):
    """
    Import a dotted module path and return the module or attribute/class
    designated by the path. Raise ImportError if the import failed.
    """
    logger.debug(">>> Entering import_string(dotted_path=%s)", dotted_path)
    if "." not in dotted_path:
        return cached_import(dotted_path)
    else:
        # Force a consistent state by eagerly importing the entire dotted path.
        try:
            cached_import(dotted_path)
        except ImportError:
            logger.error("Exception in import_string(dotted_path=%s): %s", dotted_path, str(err), exc_info=True)
            pass

        module_path, class_name = dotted_path.rsplit(".", 1)
        module = cached_import(module_path)
        logger.debug("import_string(dotted_path=%s): module → %s", dotted_path, module)

        # Attempt getattr first, which will return any named objects
        # in a loaded module or a previously loaded submodule.
        try:
            import_target = getattr(module, class_name)
            logger.debug("import_string(dotted_path=%s): import_target → %s", dotted_path, import_target)
        except AttributeError:
            try:
                import_target = cached_import(dotted_path)
            except ImportError as err:
                raise ImportError(
                    'Module "%s" does not define a "%s" attribute/class'
                    % (module_path, class_name)
                ) from err
        logger.debug("<<< Exiting import_string(dotted_path=%s)", dotted_path)
        return import_target


def autodiscover_modules(*args, **kwargs):
    """
    Auto-discover INSTALLED_APPS modules and fail silently when
    not present. This forces an import on them to register any admin bits they
    may want.

    You may provide a register_to keyword parameter as a way to access a
    registry. This register_to object must have a _registry instance variable
    to access it.
    """
    logger.debug(">>> Entering autodiscover_modules()")
    from django.apps import apps

    register_to = kwargs.get("register_to")
    logger.debug("autodiscover_modules(): register_to → %s", register_to)
    for app_config in apps.get_app_configs():
        for module_to_search in args:
            # Attempt to import the app's module.
            try:
                if register_to:
                    before_import_registry = copy.copy(register_to._registry)
                    logger.debug("autodiscover_modules(): before_import_registry → %s", before_import_registry)

                import_module("%s.%s" % (app_config.name, module_to_search))
            except Exception:
                logger.error("Exception in autodiscover_modules()", exc_info=True)
                # Reset the registry to the state before the last import
                # as this import will have to reoccur on the next request and
                # this could raise NotRegistered and AlreadyRegistered
                # exceptions (see #8245).
                if register_to:
                    register_to._registry = before_import_registry
                    logger.debug("autodiscover_modules(): register_to._registry → %s", register_to._registry)

                # Decide whether to bubble up this error. If the app just
                # doesn't have the module in question, we can ignore the error
                # attempting to import it, otherwise we want it to bubble up.
                if module_has_submodule(app_config.module, module_to_search):
                    raise
                    logger.debug("<<< Exiting autodiscover_modules()")

                    logger.debug(">>> Entering module_has_submodule(package=%s,module_name=%s)", package, module_name)
                    logger.debug("module_has_submodule(package=%s,module_name=%s): package_name → %s", package, module_name, package_name)
                    logger.debug("module_has_submodule(package=%s,module_name=%s): package_path → %s", package, module_name, package_path)
                    logger.error("Exception in module_has_submodule(package=%s,module_name=%s)", package, module_name, exc_info=True)
                    logger.debug("module_has_submodule(package=%s,module_name=%s): full_module_name → %s", package, module_name, full_module_name)
                    logger.debug("<<< Exiting module_has_submodule(package=%s,module_name=%s)", package, module_name)

def module_has_submodule(package, module_name):
    """See if 'module' is in 'package'."""
    logger.debug(">>> Entering module_has_submodule(package=%s,module_name=%s)", package, module_name)
    try:
        package_name = package.__name__
        package_path = package.__path__
    except AttributeError:
        logger.error("Exception in module_has_submodule(package=%s,module_name=%s)", package, module_name, exc_info=True)
        # package isn't a package.
        return False

    full_module_name = package_name + "." + module_name
    try:
        return importlib_find(full_module_name, package_path) is not None
    except ModuleNotFoundError:
        # When module_name is an invalid dotted path, Python raises
        # ModuleNotFoundError.
        return False


def module_dir(module):
    """
    Find the name of the directory that contains a module, if possible.

    Raise ValueError otherwise, e.g. for namespace packages that are split
    over several directories.
    """
    logger.debug(">>> Entering module_dir(module=%s)", module)
    # Convert to list because __path__ may not support indexing.
    paths = list(getattr(module, "__path__", []))
    logger.debug("module_dir(module=%s): paths → %s", module, paths)
    if len(paths) == 1:
        return paths[0]
    else:
        filename = getattr(module, "__file__", None)
        logger.debug("module_dir(module=%s): filename → %s", module, filename)
        if filename is not None:
            logger.debug("<<< Exiting module_dir(module=%s)", module)
            return os.path.dirname(filename)
    raise ValueError("Cannot determine directory containing %s" % module)
