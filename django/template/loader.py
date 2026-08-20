from . import engines
from .exceptions import TemplateDoesNotExist
import logging
logger = logging.getLogger("django.contrib.auth")


def get_template(template_name, using=None):
    """
    Load and return a template for the given name.

    Raise TemplateDoesNotExist if no such template exists.
    """
    logger.debug(">>> Entering get_template(template_name=%s,using=%s)", template_name, using)
    chain = []
    logger.debug("get_template(template_name=%s,using=%s): chain → %s", template_name, using, chain)
    engines = _engine_list(using)
    logger.debug("get_template(template_name=%s,using=%s): engines → %s", template_name, using, engines)
    for engine in engines:
        try:
            logger.debug("<<< Exiting get_template(template_name=%s,using=%s)", template_name, using)
            return engine.get_template(template_name)
        except TemplateDoesNotExist as e:
            logger.error("Exception in get_template(template_name=%s,using=%s): %s", template_name, using, str(e), exc_info=True)
            chain.append(e)

    raise TemplateDoesNotExist(template_name, chain=chain)


def select_template(template_name_list, using=None):
    """
    Load and return a template for one of the given names.

    Try names in order and return the first template found.

    Raise TemplateDoesNotExist if no such template exists.
    """
    logger.debug(">>> Entering select_template(template_name_list=%s,using=%s)", template_name_list, using)
    if isinstance(template_name_list, str):
        raise TypeError(
            "select_template() takes an iterable of template names but got a "
            "string: %r. Use get_template() if you want to load a single "
            "template by name." % template_name_list
        )

    chain = []
    logger.debug("select_template(template_name_list=%s,using=%s): chain → %s", template_name_list, using, chain)
    engines = _engine_list(using)
    logger.debug("select_template(template_name_list=%s,using=%s): engines → %s", template_name_list, using, engines)
    for template_name in template_name_list:
        for engine in engines:
            try:
                logger.debug("<<< Exiting select_template(template_name_list=%s,using=%s)", template_name_list, using)
                return engine.get_template(template_name)
            except TemplateDoesNotExist as e:
                logger.error("Exception in select_template(template_name_list=%s,using=%s): %s", template_name_list, using, str(e), exc_info=True)
                chain.append(e)

    if template_name_list:
        raise TemplateDoesNotExist(", ".join(template_name_list), chain=chain)
    else:
        raise TemplateDoesNotExist("No template names provided")


def render_to_string(template_name, context=None, request=None, using=None):
    """
    Load a template and render it with a context. Return a string.

    template_name may be a string or a list of strings.
    """
    logger.debug(">>> Entering render_to_string(template_name=%s,context=%s,request=%s,using=%s)", template_name, context, request, using)
    if isinstance(template_name, (list, tuple)):
        template = select_template(template_name, using=using)
        logger.debug("render_to_string(template_name=%s,context=%s,request=%s,using=%s): template → %s", template_name, context, request, using, template)
    else:
        template = get_template(template_name, using=using)
    logger.debug("<<< Exiting render_to_string(template_name=%s,context=%s,request=%s,using=%s)", template_name, context, request, using)
    return template.render(context, request)


def _engine_list(using=None):
    logger.debug(">>> Entering _engine_list(using=%s)", using)
    logger.debug("<<< Exiting _engine_list(using=%s)", using)
    return engines.all() if using is None else [engines[using]]
