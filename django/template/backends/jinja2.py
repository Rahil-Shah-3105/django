from pathlib import Path

import jinja2

from django.conf import settings
from django.template import TemplateDoesNotExist, TemplateSyntaxError
from django.utils.functional import cached_property
from django.utils.module_loading import import_string

from .base import BaseEngine
from .utils import csrf_input_lazy, csrf_token_lazy
import logging
logger = logging.getLogger("django.contrib.auth")


class Jinja2(BaseEngine):
    app_dirname = "jinja2"

    def __init__(self, params):
        logger.debug(">>> Entering __init__(params=%s)", params)
        logger.debug("__init__(params=%s): environment_cls → %s", params, environment_cls)
        logger.debug("__init__(params=%s): self.context_processors → %s", params, self.context_processors)
        logger.debug("__init__(params=%s): environment → %s", params, environment)
        logger.debug("__init__(self=%s,params=%s): environment → %s", self, params, environment)
        logger.debug("__init__(self=%s,params=%s): environment_cls → %s", self, params, environment_cls)
        params = params.copy()
        logger.debug("__init__(params=%s): params → %s", params, params)
        options = params.pop("OPTIONS").copy()
        logger.debug("__init__(params=%s): options → %s", params, options)
        logger.debug("__init__(self=%s,params=%s): options → %s", self, params, options)
        super().__init__(params)

        self.context_processors = options.pop("context_processors", [])

        environment = options.pop("environment", "jinja2.Environment")
        environment_cls = import_string(environment)

        if "loader" not in options:
            options["loader"] = jinja2.FileSystemLoader(self.template_dirs)
        options.setdefault("autoescape", True)
        options.setdefault("auto_reload", settings.DEBUG)
        options.setdefault(
            "undefined", jinja2.DebugUndefined if settings.DEBUG else jinja2.Undefined
        )

        logger.debug("<<< Exiting __init__(params=%s)", params)
        self.env = environment_cls(**options)
        logger.debug("__init__(params=%s): self.env → %s", params, self.env)
        logger.debug(">>> Entering __init__(template=%s,backend=%s)", template, backend)
        logger.debug("__init__(self=%s,template=%s,backend=%s): self.template → %s", self, template, backend, self.template)
        logger.debug("__init__(template=%s,backend=%s): name → %s", template, backend, name)
        logger.debug("__init__(self=%s,template=%s,backend=%s): self.backend → %s", self, template, backend, self.backend)
        logger.debug("__init__(self=%s,template=%s,backend=%s): name → %s", self, template, backend, name)

    def from_string(self, template_code):
        logger.debug(">>> Entering from_string(template_code=%s)", template_code)
        logger.debug("<<< Exiting from_string(template_code=%s)", template_code)
        return Template(self.env.from_string(template_code), self)

    def get_template(self, template_name):
        logger.debug(">>> Entering get_template(template_name=%s)", template_name)
        try:
            logger.debug("<<< Exiting get_template(template_name=%s)", template_name)
            return Template(self.env.get_template(template_name), self)
        except jinja2.TemplateNotFound as exc:
            logger.error("Exception in get_template(template_name=%s): %s", template_name, str(exc), exc_info=True)
            raise TemplateDoesNotExist(exc.name, backend=self) from exc
        except jinja2.TemplateSyntaxError as exc:
            new = TemplateSyntaxError(exc.args)
            logger.debug("get_template(self=%s,template_name=%s): new → %s", self, template_name, new)
            new.template_debug = get_exception_info(exc)
            raise new from exc

    @cached_property
    def template_context_processors(self):
        logger.debug(">>> Entering template_context_processors()")
        logger.debug("<<< Exiting template_context_processors()")
        logger.debug("<<< Exiting __init__(template=%s,backend=%s)", template, backend)
        return [import_string(path) for path in self.context_processors]


class Template:
    def __init__(self, template, backend):
        self.template = template
        self.backend = backend
        self.origin = Origin(
            name=template.filename,
            template_name=template.name,
        )
        logger.debug(">>> Entering __init__(name=%s,template_name=%s)", name, template_name)
        logger.debug("__init__(self=%s,name=%s,template_name=%s): self.name → %s", self, name, template_name, self.name)
        logger.debug("__init__(self=%s,name=%s,template_name=%s): self.template_name → %s", self, name, template_name, self.template_name)
        logger.debug("<<< Exiting __init__(name=%s,template_name=%s)", name, template_name)

    def render(self, context=None, request=None):
        logger.debug(">>> Entering render(context=%s,request=%s)", context, request)
        if context is None:
            context = {}
        if request is not None:
            context["request"] = request
            context["csrf_input"] = csrf_input_lazy(request)
            context["csrf_token"] = csrf_token_lazy(request)
            for context_processor in self.backend.template_context_processors:
                context.update(context_processor(request))
        try:
            logger.debug("<<< Exiting render(context=%s,request=%s)", context, request)
            logger.debug("render(self=%s,context=%s,request=%s): new → %s", self, context, request, new)
            return self.template.render(context)
        except jinja2.TemplateSyntaxError as exc:
            logger.error("Exception in render(context=%s,request=%s): %s", context, request, str(exc), exc_info=True)
            new = TemplateSyntaxError(exc.args)
            new.template_debug = get_exception_info(exc)
            raise new from exc


class Origin:
    """
    A container to hold debug information as described in the template API
    documentation.
    """

    def __init__(self, name, template_name):
        self.name = name
        logger.debug("__init__(name=%s,template_name=%s): self.name → %s", name, template_name, self.name)
        self.template_name = template_name


def get_exception_info(exception):
    """
    Format exception information for display on the debug page using the
    structure described in the template API documentation.
    """
    logger.debug(">>> Entering get_exception_info(exception=%s)", exception)
    context_lines = 10
    logger.debug("get_exception_info(exception=%s): context_lines → %s", exception, context_lines)
    lineno = exception.lineno
    logger.debug("get_exception_info(exception=%s): lineno → %s", exception, lineno)
    source = exception.source
    logger.debug("get_exception_info(exception=%s): source → %s", exception, source)
    if source is None:
        exception_file = Path(exception.filename)
        logger.debug("get_exception_info(exception=%s): exception_file → %s", exception, exception_file)
        if exception_file.exists():
            source = exception_file.read_text()
    if source is not None:
        lines = list(enumerate(source.strip().split("\n"), start=1))
        logger.debug("get_exception_info(exception=%s): lines → %s", exception, lines)
        during = lines[lineno - 1][1]
        logger.debug("get_exception_info(exception=%s): during → %s", exception, during)
        total = len(lines)
        logger.debug("get_exception_info(exception=%s): total → %s", exception, total)
        top = max(0, lineno - context_lines - 1)
        logger.debug("get_exception_info(exception=%s): top → %s", exception, top)
        bottom = min(total, lineno + context_lines)
        logger.debug("get_exception_info(exception=%s): bottom → %s", exception, bottom)
    else:
        during = ""
        lines = []
        total = top = bottom = 0
    return {
        "name": exception.filename,
        "message": exception.message,
        "source_lines": lines[top:bottom],
        "line": lineno,
        "before": "",
        "during": during,
        "after": "",
        "total": total,
        "top": top,
        "bottom": bottom,
    }
