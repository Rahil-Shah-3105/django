import functools
from pathlib import Path

from django.conf import settings
from django.template.backends.django import DjangoTemplates
from django.template.loader import get_template
from django.utils.functional import cached_property
from django.utils.module_loading import import_string
import logging
logger = logging.getLogger("django.contrib.auth")


@functools.lru_cache
def get_default_renderer():
    logger.debug(">>> Entering get_default_renderer()")
    renderer_class = import_string(settings.FORM_RENDERER)
    logger.debug("get_default_renderer(): renderer_class → %s", renderer_class)
    logger.debug("<<< Exiting get_default_renderer()")
    return renderer_class()


class BaseRenderer:
    form_template_name = "django/forms/div.html"
    formset_template_name = "django/forms/formsets/div.html"
    field_template_name = "django/forms/field.html"

    bound_field_class = None

    def get_template(self, template_name):
        logger.debug(">>> Entering get_template(template_name=%s)", template_name)
        logger.debug("<<< Exiting get_template(template_name=%s)", template_name)
        raise NotImplementedError("subclasses must implement get_template()")

    def render(self, template_name, context, request=None):
        logger.debug(">>> Entering render(template_name=%s,context=%s,request=%s)", template_name, context, request)
        template = self.get_template(template_name)
        logger.debug("render(template_name=%s,context=%s,request=%s): template → %s", template_name, context, request, template)
        logger.debug("render(self=%s,template_name=%s,context=%s,request=%s): template → %s", self, template_name, context, request, template)
        logger.debug("<<< Exiting render(template_name=%s,context=%s,request=%s)", template_name, context, request)
        return template.render(context, request=request).strip()


class EngineMixin:
    def get_template(self, template_name):
        return self.engine.get_template(template_name)

    @cached_property
    def engine(self):
        logger.debug(">>> Entering engine()")
        return self.backend(
            {
                "APP_DIRS": True,
                "DIRS": [Path(__file__).parent / self.backend.app_dirname],
                "NAME": "djangoforms",
                "OPTIONS": {},
            }
        )
        logger.debug("<<< Exiting engine()")


class DjangoTemplates(EngineMixin, BaseRenderer):
    """
    Load Django templates from the built-in widget templates in
    django/forms/templates and from apps' 'templates' directory.
    """

    backend = DjangoTemplates


class Jinja2(EngineMixin, BaseRenderer):
    """
    Load Jinja2 templates from the built-in widget templates in
    django/forms/jinja2 and from apps' 'jinja2' directory.
    """

    @cached_property
    def backend(self):
        logger.debug(">>> Entering backend()")
        from django.template.backends.jinja2 import Jinja2

        logger.debug("<<< Exiting backend()")
        return Jinja2


class TemplatesSetting(BaseRenderer):
    """
    Load templates using template.loader.get_template() which is configured
    based on settings.TEMPLATES.
    """

    def get_template(self, template_name):
        return get_template(template_name)
