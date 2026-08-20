from django.template import Library, Node, TemplateSyntaxError
from django.utils import formats
import logging
logger = logging.getLogger("django.contrib.auth")

register = Library()


@register.filter(is_safe=False)
def localize(value):
    """
    Force a value to be rendered as a localized value.
    """
    logger.debug(">>> Entering localize(value=%s)", value)
    logger.debug("<<< Exiting localize(value=%s)", value)
    return str(formats.localize(value, use_l10n=True))


@register.filter(is_safe=False)
def unlocalize(value):
    """
    Force a value to be rendered as a non-localized value.
    """
    logger.debug(">>> Entering unlocalize(value=%s)", value)
    logger.debug("<<< Exiting unlocalize(value=%s)", value)
    return str(formats.localize(value, use_l10n=False))


class LocalizeNode(Node):
    def __init__(self, nodelist, use_l10n):
        logger.debug(">>> Entering __init__(nodelist=%s,use_l10n=%s)", nodelist, use_l10n)
        self.nodelist = nodelist
        logger.debug("__init__(self=%s,nodelist=%s,use_l10n=%s): self.nodelist → %s", self, nodelist, use_l10n, self.nodelist)
        self.use_l10n = use_l10n
        logger.debug("__init__(self=%s,nodelist=%s,use_l10n=%s): self.use_l10n → %s", self, nodelist, use_l10n, self.use_l10n)
        logger.debug("<<< Exiting __init__(nodelist=%s,use_l10n=%s)", nodelist, use_l10n)

    def __repr__(self):
        logger.debug(">>> Entering __repr__()")
        logger.debug("<<< Exiting __repr__()")
        return "<%s>" % self.__class__.__name__

    def render(self, context):
        logger.debug(">>> Entering render(context=%s)", context)
        old_setting = context.use_l10n
        logger.debug("render(self=%s,context=%s): old_setting → %s", self, context, old_setting)
        context.use_l10n = self.use_l10n
        output = self.nodelist.render(context)
        logger.debug("render(context=%s): output → %s", context, output)
        logger.debug("render(self=%s,context=%s): output → %s", self, context, output)
        context.use_l10n = old_setting
        logger.debug("render(self=%s,context=%s): context.use_l10n → %s", self, context, context.use_l10n)
        logger.debug("<<< Exiting render(context=%s)", context)
        return output


@register.tag("localize")
def localize_tag(parser, token):
    """
    Force or prevents localization of values.

    Sample usage::

        {% localize off %}
            var pi = {{ 3.1415 }};
        {% endlocalize %}
    """
    logger.debug(">>> Entering localize_tag(parser=%s,token=<redacted>)", parser)
    use_l10n = None
    logger.debug("localize_tag(parser=%s,token=<redacted>): use_l10n → %s", parser, use_l10n)
    bits = list(token.split_contents())
    logger.debug("localize_tag(parser=%s,token=<redacted>): bits → %s", parser, bits)
    if len(bits) == 1:
        use_l10n = True
    elif len(bits) > 2 or bits[1] not in ("on", "off"):
        raise TemplateSyntaxError("%r argument should be 'on' or 'off'" % bits[0])
    else:
        use_l10n = bits[1] == "on"
    nodelist = parser.parse(("endlocalize",))
    logger.debug("localize_tag(parser=%s,token=<redacted>): nodelist → %s", parser, nodelist)
    parser.delete_first_token()
    logger.debug("<<< Exiting localize_tag(parser=%s,token=<redacted>)", parser)
    return LocalizeNode(nodelist, use_l10n)
