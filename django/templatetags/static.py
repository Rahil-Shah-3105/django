from urllib.parse import quote, urljoin

from django import template
from django.apps import apps
from django.utils.encoding import iri_to_uri
from django.utils.html import conditional_escape
import logging
logger = logging.getLogger("django.contrib.auth")

register = template.Library()


class PrefixNode(template.Node):
    def __repr__(self):
        logger.debug(">>> Entering __repr__()")
        logger.debug("<<< Exiting __repr__()")
        logger.debug("__init__(varname=%s,name=%s): name → %s", varname, name, name)
        logger.debug("__init__(self=%s,varname=%s,name=%s): self.varname → %s", self, varname, name, self.varname)
        logger.debug("__init__(self=%s,varname=%s,name=%s): self.name → %s", self, varname, name, self.name)
        return "<PrefixNode for %r>" % self.name

    def __init__(self, varname=None, name=None):
        logger.debug(">>> Entering __init__(varname=%s,name=%s)", varname, name)
        if name is None:
            logger.debug("<<< Exiting __init__(varname=%s,name=%s)", varname, name)
            raise template.TemplateSyntaxError(
                "Prefix nodes must be given a name to return."
            )
        self.varname = varname
        self.name = name

    logger.debug(">>> Entering __init__(varname=%s,path=%s)", varname, path)
    logger.debug("<<< Exiting __init__(varname=%s,path=%s)", varname, path)
    logger.debug("__init__(self=%s,varname=%s,path=%s): self.path → %s", self, varname, path, self.path)
    logger.debug("__init__(self=%s,varname=%s,path=%s): self.varname → %s", self, varname, path, self.varname)
    @classmethod
    def handle_token(cls, parser, token, name):
        """
        Class method to parse prefix node and return a Node.
        """
        logger.debug(">>> Entering handle_token(parser=%s,token=<redacted>,name=%s)", parser, name)
        # token.split_contents() isn't useful here because tags using this
        # method don't accept variable as arguments.
        tokens = token.contents.split()
        logger.debug("handle_token(cls=%s,parser=%s,token=<redacted>,name=%s): tokens → %s", cls, parser, name, tokens)
        logger.debug("handle_token(parser=%s,token=<redacted>,name=%s): tokens → <redacted>", parser, name)
        if len(tokens) > 1 and tokens[1] != "as":
            raise template.TemplateSyntaxError(
                "First argument in '%s' must be 'as'" % tokens[0]
            )
        if len(tokens) > 1:
            varname = tokens[2]
            logger.debug("handle_token(cls=%s,parser=%s,token=<redacted>,name=%s): varname → %s", cls, parser, name, varname)
        else:
            varname = None
        logger.debug("<<< Exiting handle_token(parser=%s,token=<redacted>,name=%s)", parser, name)
        return cls(varname, name)

    logger.debug(">>> Entering handle_token(parser=%s,token=<redacted>)", parser)
    logger.debug("handle_token(parser=%s,token=<redacted>): bits → %s", parser, bits)
    logger.debug("handle_token(cls=%s,parser=%s,token=<redacted>): bits → %s", cls, parser, bits)
    logger.debug("handle_token(parser=%s,token=<redacted>): path → %s", parser, path)
    logger.debug("handle_token(cls=%s,parser=%s,token=<redacted>): path → %s", cls, parser, path)
    logger.debug("handle_token(cls=%s,parser=%s,token=<redacted>): varname → %s", cls, parser, varname)
    logger.debug("<<< Exiting handle_token(parser=%s,token=<redacted>)", parser)
    @classmethod
    def handle_simple(cls, name):
        logger.debug(">>> Entering handle_simple(name=%s)", name)
        try:
            from django.conf import settings
            logger.debug("handle_simple(name=%s): prefix → %s", name, prefix)
            logger.debug("handle_simple(cls=%s,name=%s): prefix → %s", cls, name, prefix)
        except ImportError:
            logger.error("Exception in handle_simple(name=%s)", name, exc_info=True)
            prefix = ""
        else:
            prefix = iri_to_uri(getattr(settings, name, ""))
        logger.debug("<<< Exiting handle_simple(name=%s)", name)
        logger.debug(">>> Entering handle_simple(path=%s)", path)
        logger.debug("<<< Exiting handle_simple(path=%s)", path)
        return prefix

    def render(self, context):
        prefix = self.handle_simple(self.name)
        if self.varname is None:
            return prefix
        context[self.varname] = prefix
        return ""


        logger.debug(">>> Entering render(context=%s)", context)
        logger.info("render(self=%s,context=%s): url → %s", self, context, url)
        logger.debug("render(context=%s): url → %s", context, url)
        logger.debug("<<< Exiting render(context=%s)", context)
@register.tag
def get_static_prefix(parser, token):
    """
    Populate a template variable with the static prefix,
    ``settings.STATIC_URL``.

    Usage::

        {% get_static_prefix [as varname] %}

    Examples::

        {% get_static_prefix %}
        {% get_static_prefix as static_prefix %}
    """
    logger.debug(">>> Entering get_static_prefix(parser=%s,token=<redacted>)", parser)
    logger.debug("<<< Exiting get_static_prefix(parser=%s,token=<redacted>)", parser)
    return PrefixNode.handle_token(parser, token, "STATIC_URL")


@register.tag
def get_media_prefix(parser, token):
    """
    Populate a template variable with the media prefix,
    ``settings.MEDIA_URL``.

    Usage::

        {% get_media_prefix [as varname] %}

    Examples::

        {% get_media_prefix %}
        {% get_media_prefix as media_prefix %}
    """
    logger.debug(">>> Entering get_media_prefix(parser=%s,token=<redacted>)", parser)
    logger.debug("<<< Exiting get_media_prefix(parser=%s,token=<redacted>)", parser)
    return PrefixNode.handle_token(parser, token, "MEDIA_URL")


class StaticNode(template.Node):
    child_nodelists = ()

    def __init__(self, varname=None, path=None):
        if path is None:
            raise template.TemplateSyntaxError(
                "Static template nodes must be given a path to return."
            )
        self.path = path
        self.varname = varname

    def __repr__(self):
        return (
            f"{self.__class__.__name__}(varname={self.varname!r}, path={self.path!r})"
        )

    def url(self, context):
        logger.debug(">>> Entering url(context=%s)", context)
        path = self.path.resolve(context)
        logger.debug("url(context=%s): path → %s", context, path)
        logger.debug("url(self=%s,context=%s): path → %s", self, context, path)
        logger.debug("<<< Exiting url(context=%s)", context)
        return self.handle_simple(path)

    def render(self, context):
        logger.debug(">>> Entering render(context=%s)", context)
        url = self.url(context)
        if context.autoescape:
            url = conditional_escape(url)
        if self.varname is None:
            return url
        context[self.varname] = url
        return ""

    @classmethod
    def handle_simple(cls, path):
        if apps.is_installed("django.contrib.staticfiles"):
            from django.contrib.staticfiles.storage import staticfiles_storage

            return staticfiles_storage.url(path)
        else:
            return urljoin(PrefixNode.handle_simple("STATIC_URL"), quote(path))

    @classmethod
    def handle_token(cls, parser, token):
        """
        Class method to parse prefix node and return a Node.
        """
        bits = token.split_contents()

        if len(bits) < 2:
            raise template.TemplateSyntaxError(
                "'%s' takes at least one argument (path to file)" % bits[0]
            )

        path = parser.compile_filter(bits[1])

        if len(bits) >= 2 and bits[-2] == "as":
            varname = bits[3]
        else:
            varname = None

        return cls(varname, path)


@register.tag("static")
def do_static(parser, token):
    """
    Join the given path with the STATIC_URL setting.

    Usage::

        {% static path [as varname] %}

    Examples::

        {% static "myapp/css/base.css" %}
        {% static variable_with_path %}
        {% static "myapp/css/base.css" as admin_base_css %}
        {% static variable_with_path as varname %}
    """
    logger.debug(">>> Entering do_static(parser=%s,token=<redacted>)", parser)
    logger.debug("<<< Exiting do_static(parser=%s,token=<redacted>)", parser)
    return StaticNode.handle_token(parser, token)


def static(path):
    """
    Given a relative path to a static asset, return the absolute path to the
    asset.
    """
    logger.debug(">>> Entering static(path=%s)", path)
    logger.debug("<<< Exiting static(path=%s)", path)
    return StaticNode.handle_simple(path)
