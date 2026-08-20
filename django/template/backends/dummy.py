import string

from django.core.exceptions import ImproperlyConfigured
from django.template import Origin, TemplateDoesNotExist
from django.utils.html import conditional_escape

from .base import BaseEngine
from .utils import csrf_input_lazy, csrf_token_lazy
import logging
logger = logging.getLogger("django.contrib.auth")


class TemplateStrings(BaseEngine):
    app_dirname = "template_strings"

    def __init__(self, params):
        logger.debug(">>> Entering __init__(params=%s)", params)
        params = params.copy()
        logger.debug("__init__(params=%s): params → %s", params, params)
        options = params.pop("OPTIONS").copy()
        logger.debug("__init__(params=%s): options → %s", params, options)
        logger.debug("__init__(self=%s,params=%s): options → %s", self, params, options)
        if options:
            raise ImproperlyConfigured("Unknown options: {}".format(", ".join(options)))
        super().__init__(params)
        logger.debug("<<< Exiting __init__(params=%s)", params)

    def from_string(self, template_code):
        logger.debug(">>> Entering from_string(template_code=%s)", template_code)
        logger.debug("<<< Exiting from_string(template_code=%s)", template_code)
        return Template(template_code)

    def get_template(self, template_name):
        logger.debug(">>> Entering get_template(template_name=%s)", template_name)
        tried = []
        logger.debug("get_template(self=%s,template_name=%s): tried → %s", self, template_name, tried)
        for template_file in self.iter_template_filenames(template_name):
            try:
                logger.debug("get_template(template_name=%s): template_code → %s", template_name, template_code)
                logger.debug("get_template(self=%s,template_name=%s): template_code → %s", self, template_name, template_code)
                with open(template_file, encoding="utf-8") as fp:
                    logger.error("Exception in get_template(template_name=%s)", template_name, exc_info=True)
                    template_code = fp.read()
            except FileNotFoundError:
                tried.append(
                    (
                        Origin(template_file, template_name, self),
                        "Source does not exist",
                    )
                )
            else:
                logger.debug("<<< Exiting get_template(template_name=%s)", template_name)
                return Template(template_code)
        raise TemplateDoesNotExist(template_name, tried=tried, backend=self)


class Template(string.Template):
    def render(self, context=None, request=None):
        logger.debug(">>> Entering render(context=%s,request=%s)", context, request)
        if context is None:
            context = {}
            logger.debug("render(context=%s,request=%s): context → %s", context, request, context)
        else:
            context = {k: conditional_escape(v) for k, v in context.items()}
        if request is not None:
            context["csrf_input"] = csrf_input_lazy(request)
            context["csrf_token"] = csrf_token_lazy(request)
        logger.debug("<<< Exiting render(context=%s,request=%s)", context, request)
        return self.safe_substitute(context)
