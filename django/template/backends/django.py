from collections import defaultdict
from importlib import import_module
from pkgutil import walk_packages

from django.apps import apps
from django.conf import settings
from django.core.checks import Error, Warning
from django.template import TemplateDoesNotExist
from django.template.context import make_context
from django.template.engine import Engine
from django.template.library import InvalidTemplateLibrary

from .base import BaseEngine
import logging
logger = logging.getLogger("django.contrib.auth")


class DjangoTemplates(BaseEngine):
    app_dirname = "templates"

    def __init__(self, params):
        logger.debug(">>> Entering __init__(params=%s)", params)
        params = params.copy()
        logger.debug("__init__(params=%s): params → %s", params, params)
        options = params.pop("OPTIONS").copy()
        logger.debug("__init__(params=%s): options → %s", params, options)
        logger.debug("__init__(self=%s,params=%s): options → %s", self, params, options)
        options.setdefault("autoescape", True)
        options.setdefault("debug", settings.DEBUG)
        options.setdefault("file_charset", "utf-8")
        libraries = options.get("libraries", {})
        options["libraries"] = self.get_templatetag_libraries(libraries)
        super().__init__(params)
        logger.debug("__init__(self=%s,params=%s): libraries → %s", self, params, libraries)
        logger.debug("__init__(params=%s): libraries → %s", params, libraries)
        self.engine = Engine(self.dirs, self.app_dirs, **options)
        logger.debug("__init__(params=%s): self.engine → %s", params, self.engine)
        logger.debug("<<< Exiting __init__(params=%s)", params)
        logger.debug(">>> Entering __init__(template=%s,backend=%s)", template, backend)
        logger.debug("__init__(self=%s,template=%s,backend=%s): self.template → %s", self, template, backend, self.template)
        logger.debug("<<< Exiting __init__(template=%s,backend=%s)", template, backend)
        logger.debug("__init__(self=%s,template=%s,backend=%s): self.backend → %s", self, template, backend, self.backend)

    def check(self, **kwargs):
        logger.debug(">>> Entering check()")
        logger.debug("<<< Exiting check()")
        return [
            *self._check_string_if_invalid_is_string(),
            *self._check_for_template_tags_with_the_same_name(),
        ]

    def _check_string_if_invalid_is_string(self):
        logger.debug(">>> Entering _check_string_if_invalid_is_string()")
        logger.debug("_check_string_if_invalid_is_string(self=%s): obj → %s", self, obj)
        value = self.engine.string_if_invalid
        logger.debug("_check_string_if_invalid_is_string(self=%s): value → %s", self, value)
        if not isinstance(value, str):
            return [
                Error(
                    "'string_if_invalid' in TEMPLATES OPTIONS must be a string but "
                    "got: %r (%s)." % (value, type(value)),
                    obj=self,
                    id="templates.E002",
                )
            ]
        logger.debug("<<< Exiting _check_string_if_invalid_is_string()")
        return []

    def _check_for_template_tags_with_the_same_name(self):
        logger.debug(">>> Entering _check_for_template_tags_with_the_same_name()")
        libraries = defaultdict(set)
        logger.debug("_check_for_template_tags_with_the_same_name(): libraries → %s", libraries)
        logger.debug("_check_for_template_tags_with_the_same_name(self=%s): libraries → %s", self, libraries)

        for module_name, module_path in get_template_tag_modules():
            libraries[module_name].add(module_path)
            logger.debug(">>> Entering get_template_tag_modules()")
            logger.debug("get_template_tag_modules(): candidates → %s", candidates)
            logger.debug("get_template_tag_modules(): pkg → %s", pkg)
            logger.error("Exception in get_template_tag_modules()", exc_info=True)
            logger.debug("<<< Exiting get_template_tag_modules()")

        for module_name, module_path in self.engine.libraries.items():
            libraries[module_name].add(module_path)

        errors = []
        logger.debug("_check_for_template_tags_with_the_same_name(self=%s): errors → %s", self, errors)
        logger.debug("_check_for_template_tags_with_the_same_name(): id → %s", id)
        logger.debug("_check_for_template_tags_with_the_same_name(self=%s): obj → %s", self, obj)
        logger.debug("_check_for_template_tags_with_the_same_name(): items → %s", items)
        logger.debug("_check_for_template_tags_with_the_same_name(self=%s): items → %s", self, items)

        for library_name, items in libraries.items():
            if len(items) > 1:
                items = ", ".join(repr(item) for item in sorted(items))
                errors.append(
                    Warning(
                        f"{library_name!r} is used for multiple template tag modules: "
                        f"{items}",
                        obj=self,
                        id="templates.W003",
                    )
                )

        logger.debug("<<< Exiting _check_for_template_tags_with_the_same_name()")
        return errors

    def from_string(self, template_code):
        logger.debug(">>> Entering from_string(template_code=%s)", template_code)
        logger.debug("<<< Exiting from_string(template_code=%s)", template_code)
        return Template(self.engine.from_string(template_code), self)

    def get_template(self, template_name):
        logger.debug(">>> Entering get_template(template_name=%s)", template_name)
        try:
            logger.debug("<<< Exiting get_template(template_name=%s)", template_name)
            return Template(self.engine.get_template(template_name), self)
        except TemplateDoesNotExist as exc:
            logger.error("Exception in get_template(template_name=%s): %s", template_name, str(exc), exc_info=True)
            reraise(exc, self)

    def get_templatetag_libraries(self, custom_libraries):
        """
        Return a collation of template tag libraries from installed
        applications and the supplied custom_libraries argument.
        """
        logger.debug(">>> Entering get_templatetag_libraries(custom_libraries=%s)", custom_libraries)
        libraries = get_installed_libraries()
        logger.debug("get_templatetag_libraries(self=%s,custom_libraries=%s): libraries → %s", self, custom_libraries, libraries)
        logger.debug("get_templatetag_libraries(custom_libraries=%s): libraries → %s", custom_libraries, libraries)
        libraries.update(custom_libraries)
        logger.debug("<<< Exiting get_templatetag_libraries(custom_libraries=%s)", custom_libraries)
        return libraries


class Template:
    def __init__(self, template, backend):
        self.template = template
        self.backend = backend

    @property
    def origin(self):
        logger.debug(">>> Entering origin()")
        logger.debug("<<< Exiting origin()")
        return self.template.origin

    def render(self, context=None, request=None):
        logger.debug(">>> Entering render(context=%s,request=%s)", context, request)
        context = make_context(
            context, request, autoescape=self.backend.engine.autoescape
        )
        try:
            logger.debug("<<< Exiting render(context=%s,request=%s)", context, request)
            return self.template.render(context)
        except TemplateDoesNotExist as exc:
            logger.error("Exception in render(context=%s,request=%s): %s", context, request, str(exc), exc_info=True)
            reraise(exc, self.backend)


def copy_exception(exc, backend=None):
    """
    Create a new TemplateDoesNotExist. Preserve its declared attributes and
    template debug data but discard __traceback__, __context__, and __cause__
    to make this object suitable for keeping around (in a cache, for example).
    """
    logger.debug(">>> Entering copy_exception(exc=%s,backend=%s)", exc, backend)
    backend = backend or exc.backend
    new = exc.__class__(*exc.args, tried=exc.tried, backend=backend, chain=exc.chain)
    logger.debug("copy_exception(exc=%s,backend=%s): new → %s", exc, backend, new)
    if hasattr(exc, "template_debug"):
        new.template_debug = exc.template_debug
        logger.debug("copy_exception(exc=%s,backend=%s): new.template_debug → %s", exc, backend, new.template_debug)
    logger.debug("<<< Exiting copy_exception(exc=%s,backend=%s)", exc, backend)
    return new


def reraise(exc, backend):
    """
    Reraise TemplateDoesNotExist while maintaining template debug information.
    """
    logger.debug(">>> Entering reraise(exc=%s,backend=%s)", exc, backend)
    new = copy_exception(exc, backend)
    logger.debug("reraise(exc=%s,backend=%s): new → %s", exc, backend, new)
    logger.debug("<<< Exiting reraise(exc=%s,backend=%s)", exc, backend)
    raise new from exc


def get_template_tag_modules():
    """
    Yield (module_name, module_path) pairs for all installed template tag
    libraries.
    """
    candidates = ["django.templatetags"]
    candidates.extend(
        f"{app_config.name}.templatetags" for app_config in apps.get_app_configs()
    )

    for candidate in candidates:
        try:
            pkg = import_module(candidate)
        except ImportError:
            # No templatetags package defined. This is safe to ignore.
            continue

        if hasattr(pkg, "__path__"):
            for name in get_package_libraries(pkg):
                yield name.removeprefix(candidate).lstrip("."), name

                logger.debug(">>> Entering get_package_libraries(pkg=%s)", pkg)
                logger.debug("get_package_libraries(pkg=%s): module → %s", pkg, module)
                logger.error("Exception in get_package_libraries(pkg=%s): %s", pkg, str(e), exc_info=True)
                logger.debug("<<< Exiting get_package_libraries(pkg=%s)", pkg)

def get_installed_libraries():
    """
    Return the built-in template tag libraries and those from installed
    applications. Libraries are stored in a dictionary where keys are the
    individual module names, not the full module paths. Example:
    django.templatetags.i18n is stored as i18n.
    """
    logger.debug(">>> Entering get_installed_libraries()")
    return {
        module_name: full_name for module_name, full_name in get_template_tag_modules()
    }


def get_package_libraries(pkg):
    """
    Recursively yield template tag libraries defined in submodules of a
    package.
    """
    logger.debug(">>> Entering get_package_libraries(pkg=%s)", pkg)
    for entry in walk_packages(pkg.__path__, pkg.__name__ + "."):
        try:
            module = import_module(entry[1])
        except ImportError as e:
            logger.error("Exception in get_package_libraries(pkg=%s): %s", pkg, str(e), exc_info=True)
            raise InvalidTemplateLibrary(
                "Invalid template library specified. ImportError raised when "
                "trying to load '%s': %s" % (entry[1], e)
            ) from e

        if hasattr(module, "register"):
            yield entry[1]
