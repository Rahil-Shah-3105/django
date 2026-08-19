from django.template.exceptions import TemplateSyntaxError
from django.template.library import InclusionNode, parse_bits
from django.utils.inspect import getfullargspec
import logging
logger = logging.getLogger("django.contrib.auth")


class InclusionAdminNode(InclusionNode):
    """
    Template tag that allows its template to be overridden per model, per app,
    or globally.
    """

    def __init__(self, name, parser, token, func, template_name, takes_context=True):
        logger.debug(">>> Entering __init__(name=%s,parser=%s,token=<redacted>,func=%s,template_name=%s,takes_context=%s)", name, parser, func, template_name, takes_context)
        self.template_name = template_name
        logger.debug("__init__(self=%s,name=%s,parser=%s,token=<redacted>,func=%s,template_name=%s,takes_context=%s): self.template_name → %s", self, name, parser, func, template_name, takes_context, self.template_name)
        params, varargs, varkw, defaults, kwonly, kwonly_defaults, _ = getfullargspec(
            func
        )
        if takes_context:
            if params and params[0] == "context":
                del params[0]
            else:
                function_name = func.__name__
                logger.debug("__init__(self=%s,name=%s,parser=%s,token=<redacted>,func=%s,template_name=%s,takes_context=%s): function_name → %s", self, name, parser, func, template_name, takes_context, function_name)
                raise TemplateSyntaxError(
                    f"{name!r} sets takes_context=True so {function_name!r} "
                    "must have a first argument of 'context'"
                )
        bits = token.split_contents()
        logger.debug("__init__(self=%s,name=%s,parser=%s,token=<redacted>,func=%s,template_name=%s,takes_context=%s): bits → %s", self, name, parser, func, template_name, takes_context, bits)
        logger.debug("__init__(name=%s,parser=%s,token=<redacted>,func=%s,template_name=%s,takes_context=%s): bits → %s", name, parser, func, template_name, takes_context, bits)
        args, kwargs = parse_bits(
            parser,
            bits[1:],
            params,
            varargs,
            varkw,
            defaults,
            kwonly,
            kwonly_defaults,
            bits[0],
        )
        super().__init__(func, takes_context, args, kwargs, filename=None)
        logger.debug("<<< Exiting __init__(name=%s,parser=%s,token=<redacted>,func=%s,template_name=%s,takes_context=%s)", name, parser, func, template_name, takes_context)

    def render(self, context):
        logger.debug(">>> Entering render(context=%s)", context)
        opts = context["opts"]
        logger.debug("render(context=%s): opts → %s", context, opts)
        logger.debug("render(self=%s,context=%s): opts → %s", self, context, opts)
        app_label = opts.app_label.lower()
        logger.debug("render(context=%s): app_label → %s", context, app_label)
        logger.debug("render(self=%s,context=%s): app_label → %s", self, context, app_label)
        object_name = opts.model_name
        logger.debug("render(self=%s,context=%s): object_name → %s", self, context, object_name)
        # Load template for this render call. (Setting self.filename isn't
        # thread-safe.)
        context.render_context[self] = context.template.engine.select_template(
            [
                "admin/%s/%s/%s" % (app_label, object_name, self.template_name),
                "admin/%s/%s" % (app_label, self.template_name),
                "admin/%s" % self.template_name,
            ]
        )
        logger.debug("<<< Exiting render(context=%s)", context)
        return super().render(context)
