import functools

from django.core.exceptions import ImproperlyConfigured
from django.utils.functional import cached_property
from django.utils.module_loading import import_string

from .base import Template
from .context import Context, _builtin_context_processors
from .exceptions import TemplateDoesNotExist
from .library import import_library
import logging
logger = logging.getLogger("django.contrib.auth")


class Engine:
    default_builtins = [
        "django.template.defaulttags",
        "django.template.defaultfilters",
        "django.template.loader_tags",
    ]

    def __init__(
        self,
        dirs=None,
        app_dirs=False,
        context_processors=None,
        debug=False,
        loaders=None,
        string_if_invalid="",
        file_charset="utf-8",
        libraries=None,
        builtins=None,
        autoescape=True,
    ):
        if dirs is None:
            dirs = []
        if context_processors is None:
            context_processors = []
        if loaders is None:
            loaders = ["django.template.loaders.filesystem.Loader"]
            if app_dirs:
                loaders += ["django.template.loaders.app_directories.Loader"]
            loaders = [("django.template.loaders.cached.Loader", loaders)]
        else:
            if app_dirs:
                raise ImproperlyConfigured(
                    "app_dirs must not be set when loaders is defined."
                )
        if libraries is None:
            libraries = {}
        if builtins is None:
            builtins = []

        self.dirs = dirs
        self.app_dirs = app_dirs
        self.autoescape = autoescape
        self.context_processors = context_processors
        self.debug = debug
        self.loaders = loaders
        self.string_if_invalid = string_if_invalid
        self.file_charset = file_charset
        self.libraries = libraries
        self.template_libraries = self.get_template_libraries(libraries)
        self.builtins = self.default_builtins + builtins
        self.template_builtins = self.get_template_builtins(self.builtins)

    def __repr__(self):
        logger.debug(">>> Entering __repr__()")
        return (
            "<%s:%s app_dirs=%s%s debug=%s loaders=%s string_if_invalid=%s "
            "file_charset=%s%s%s autoescape=%s>"
        ) % (
            self.__class__.__qualname__,
            "" if not self.dirs else " dirs=%s" % repr(self.dirs),
            self.app_dirs,
            (
                ""
                if not self.context_processors
                else " context_processors=%s" % repr(self.context_processors)
            ),
            self.debug,
            repr(self.loaders),
            repr(self.string_if_invalid),
            repr(self.file_charset),
            "" if not self.libraries else " libraries=%s" % repr(self.libraries),
            "" if not self.builtins else " builtins=%s" % repr(self.builtins),
            repr(self.autoescape),
        )
        logger.debug("<<< Exiting __repr__()")

    @staticmethod
    @functools.lru_cache
    def get_default():
        """
        Return the first DjangoTemplates backend that's configured, or raise
        ImproperlyConfigured if none are configured.

        This is required for preserving historical APIs that rely on a
        globally available, implicitly configured engine such as:

        >>> from django.template import Context, Template
        >>> template = Template("Hello {{ name }}!")
        >>> context = Context({'name': "world"})
        >>> template.render(context)
        'Hello world!'
        """
        logger.debug(">>> Entering get_default()")
        # Since Engine is imported in django.template and since
        # DjangoTemplates is a wrapper around this Engine class,
        # local imports are required to avoid import loops.
        from django.template import engines
        from django.template.backends.django import DjangoTemplates

        for engine in engines.all():
            if isinstance(engine, DjangoTemplates):
                logger.debug("<<< Exiting get_default()")
                return engine.engine
        raise ImproperlyConfigured("No DjangoTemplates backend is configured.")

    @cached_property
    def template_context_processors(self):
        logger.debug(">>> Entering template_context_processors()")
        context_processors = _builtin_context_processors
        logger.debug("template_context_processors(self=%s): context_processors → %s", self, context_processors)
        context_processors += tuple(self.context_processors)
        logger.debug("<<< Exiting template_context_processors()")
        return tuple(import_string(path) for path in context_processors)

    def get_template_builtins(self, builtins):
        logger.debug(">>> Entering get_template_builtins(builtins=%s)", builtins)
        logger.debug("<<< Exiting get_template_builtins(builtins=%s)", builtins)
        return [import_library(x) for x in builtins]

    def get_template_libraries(self, libraries):
        logger.debug(">>> Entering get_template_libraries(libraries=%s)", libraries)
        loaded = {}
        logger.debug("get_template_libraries(self=%s,libraries=%s): loaded → %s", self, libraries, loaded)
        for name, path in libraries.items():
            loaded[name] = import_library(path)
        logger.debug("<<< Exiting get_template_libraries(libraries=%s)", libraries)
        return loaded

    @cached_property
    def template_loaders(self):
        logger.debug(">>> Entering template_loaders()")
        logger.debug("<<< Exiting template_loaders()")
        return self.get_template_loaders(self.loaders)

    def get_template_loaders(self, template_loaders):
        logger.debug(">>> Entering get_template_loaders(template_loaders=%s)", template_loaders)
        logger.debug("get_template_loaders(template_loaders=%s): loader → %s", template_loaders, loader)
        logger.debug("get_template_loaders(self=%s,template_loaders=%s): loader → %s", self, template_loaders, loader)
        loaders = []
        logger.debug("get_template_loaders(self=%s,template_loaders=%s): loaders → %s", self, template_loaders, loaders)
        for template_loader in template_loaders:
            loader = self.find_template_loader(template_loader)
            if loader is not None:
                loaders.append(loader)
        logger.debug("<<< Exiting get_template_loaders(template_loaders=%s)", template_loaders)
        return loaders

    def find_template_loader(self, loader):
        logger.debug(">>> Entering find_template_loader(loader=%s)", loader)
        if isinstance(loader, (tuple, list)):
            loader, *args = loader
        else:
            args = []
            logger.debug("find_template_loader(self=%s,loader=%s): args → %s", self, loader, args)

        if isinstance(loader, str):
            loader_class = import_string(loader)
            logger.debug("find_template_loader(self=%s,loader=%s): loader_class → %s", self, loader, loader_class)
            logger.debug("find_template_loader(loader=%s): loader_class → %s", loader, loader_class)
            logger.debug("<<< Exiting find_template_loader(loader=%s)", loader)
            return loader_class(self, *args)
        else:
            raise ImproperlyConfigured(
                "Invalid value in template loaders configuration: %r" % loader
            )

    def find_template(self, name, dirs=None, skip=None):
        logger.debug(">>> Entering find_template(name=%s,dirs=%s,skip=%s)", name, dirs, skip)
        tried = []
        logger.debug("find_template(self=%s,name=%s,dirs=%s,skip=%s): tried → %s", self, name, dirs, skip, tried)
        for loader in self.template_loaders:
            try:
                template = loader.get_template(name, skip=skip)
                logger.debug("find_template(self=%s,name=%s,dirs=%s,skip=%s): template → %s", self, name, dirs, skip, template)
                logger.debug("find_template(name=%s,dirs=%s,skip=%s): template → %s", name, dirs, skip, template)
                logger.debug("<<< Exiting find_template(name=%s,dirs=%s,skip=%s)", name, dirs, skip)
                return template, template.origin
            except TemplateDoesNotExist as e:
                logger.error("Exception in find_template(name=%s,dirs=%s,skip=%s): %s", name, dirs, skip, str(e), exc_info=True)
                tried.extend(e.tried)
        raise TemplateDoesNotExist(name, tried=tried)

    def from_string(self, template_code):
        """
        Return a compiled Template object for the given template code,
        handling template inheritance recursively.
        """
        logger.debug(">>> Entering from_string(template_code=%s)", template_code)
        logger.debug("<<< Exiting from_string(template_code=%s)", template_code)
        return Template(template_code, engine=self)

    def get_template(self, template_name):
        """
        Return a compiled Template object for the given template name,
        handling template inheritance recursively.
        """
        logger.debug(">>> Entering get_template(template_name=%s)", template_name)
        original_name = template_name
        logger.debug("get_template(self=%s,template_name=%s): original_name → %s", self, template_name, original_name)
        try:
            template_name, _, partial_name = template_name.partition("#")
        except AttributeError:
            logger.error("Exception in get_template(template_name=%s)", template_name, exc_info=True)
            raise TemplateDoesNotExist(original_name)

        if not template_name:
            raise TemplateDoesNotExist(original_name)

        template, origin = self.find_template(template_name)
        if not hasattr(template, "render"):
            # template needs to be compiled
            template = Template(template, origin, template_name, engine=self)
            logger.debug("get_template(self=%s,template_name=%s): template → %s", self, template_name, template)
            logger.debug("get_template(template_name=%s): template → %s", template_name, template)

        if not partial_name:
            return template

        extra_data = getattr(template, "extra_data", {})
        logger.debug("get_template(self=%s,template_name=%s): extra_data → %s", self, template_name, extra_data)
        try:
            partial = extra_data["partials"][partial_name]
            logger.debug("get_template(self=%s,template_name=%s): partial → %s", self, template_name, partial)
        except (KeyError, TypeError):
            raise TemplateDoesNotExist(partial_name, tried=[template_name])
        partial.engine = self
        logger.debug("get_template(self=%s,template_name=%s): partial.engine → %s", self, template_name, partial.engine)

        logger.debug("<<< Exiting get_template(template_name=%s)", template_name)
        return partial

    def render_to_string(self, template_name, context=None):
        """
        Render the template specified by template_name with the given context.
        For use in Django's test suite.
        """
        logger.debug(">>> Entering render_to_string(template_name=%s,context=%s)", template_name, context)
        if isinstance(template_name, (list, tuple)):
            t = self.select_template(template_name)
            logger.debug("render_to_string(template_name=%s,context=%s): t → %s", template_name, context, t)
        else:
            t = self.get_template(template_name)
        # Django < 1.8 accepted a Context in `context` even though that's
        # unintended. Preserve this ability but don't rewrap `context`.
        if isinstance(context, Context):
            return t.render(context)
        else:
            logger.debug("<<< Exiting render_to_string(template_name=%s,context=%s)", template_name, context)
            return t.render(Context(context, autoescape=self.autoescape))

    def select_template(self, template_name_list):
        """
        Given a list of template names, return the first that can be loaded.
        """
        logger.debug(">>> Entering select_template(template_name_list=%s)", template_name_list)
        if not template_name_list:
            raise TemplateDoesNotExist("No template names provided")
        not_found = []
        logger.debug("select_template(self=%s,template_name_list=%s): not_found → %s", self, template_name_list, not_found)
        for template_name in template_name_list:
            try:
                logger.debug("<<< Exiting select_template(template_name_list=%s)", template_name_list)
                return self.get_template(template_name)
            except TemplateDoesNotExist as exc:
                logger.error("Exception in select_template(template_name_list=%s): %s", template_name_list, str(exc), exc_info=True)
                if exc.args[0] not in not_found:
                    not_found.append(exc.args[0])
                continue
        # If we get here, none of the templates could be loaded
        raise TemplateDoesNotExist(", ".join(not_found))
