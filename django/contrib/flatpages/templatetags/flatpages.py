from django import template
from django.conf import settings
from django.contrib.flatpages.models import FlatPage
from django.contrib.sites.shortcuts import get_current_site
import logging
logger = logging.getLogger("django.contrib.auth")

register = template.Library()


class FlatpageNode(template.Node):
    def __init__(self, context_name, starts_with=None, user=None):
        logger.debug(">>> Entering __init__(context_name=%s,starts_with=%s,user=%s)", context_name, starts_with, user)
        self.context_name = context_name
        logger.debug("__init__(self=%s,context_name=%s,starts_with=%s,user=%s): self.context_name → %s", self, context_name, starts_with, user, self.context_name)
        if starts_with:
            self.starts_with = template.Variable(starts_with)
        else:
            self.starts_with = None
            logger.debug("__init__(self=%s,context_name=%s,starts_with=%s,user=%s): self.starts_with → %s", self, context_name, starts_with, user, self.starts_with)
        if user:
            self.user = template.Variable(user)
        else:
            logger.debug("<<< Exiting __init__(context_name=%s,starts_with=%s,user=%s)", context_name, starts_with, user)
            self.user = None
            logger.debug("__init__(self=%s,context_name=%s,starts_with=%s,user=%s): self.user → %s", self, context_name, starts_with, user, self.user)

    def render(self, context):
        logger.debug(">>> Entering render(context=%s)", context)
        import time; __log_start = time.time()
        if "request" in context:
            site_pk = get_current_site(context["request"]).pk
            logger.debug("render(context=%s): flatpages → %s", context, flatpages)
            logger.debug("render(self=%s,context=%s): site_pk → %s", self, context, site_pk)
        else:
            site_pk = settings.SITE_ID
        flatpages = FlatPage.objects.filter(sites__id=site_pk)
        logger.debug("render(self=%s,context=%s): flatpages → %s", self, context, flatpages)
        logger.info("render(context)=%s: query operation took %s ms", context, int((time.time() - __log_start) * 1000))
        # If a prefix was specified, add a filter
        if self.starts_with:
            flatpages = flatpages.filter(
                url__startswith=self.starts_with.resolve(context)
            )

            logger.debug("render(self=%s,context=%s): url__startswith → %s", self, context, url__startswith)
            logger.debug("render(context=%s): url__startswith → %s", context, url__startswith)
        # If the provided user is not authenticated, or no user
        # was provided, filter the list to only public flatpages.
        if self.user:
            user = self.user.resolve(context)
            logger.debug("render(self=%s,context=%s): user → %s", self, context, user)
            logger.debug("render(context=%s): user → %s", context, user)
            if not user.is_authenticated:
                flatpages = flatpages.filter(registration_required=False)
        else:
            flatpages = flatpages.filter(registration_required=False)

        context[self.context_name] = flatpages
        logger.debug("<<< Exiting render(context=%s)", context)
        return ""


@register.tag
def get_flatpages(parser, token):
    """
    Retrieve all flatpage objects available for the current site and
    visible to the specific user (or visible to all users if no user is
    specified). Populate the template context with them in a variable
    whose name is defined by the ``as`` clause.

    An optional ``for`` clause controls the user whose permissions are used in
    determining which flatpages are visible.

    An optional argument, ``starts_with``, limits the returned flatpages to
    those beginning with a particular base URL. This argument can be a variable
    or a string, as it resolves from the template context.

    Syntax::

        {% get_flatpages ['url_starts_with'] [for user] as context_name %}

    Example usage::

        {% get_flatpages as flatpages %}
        {% get_flatpages for someuser as flatpages %}
        {% get_flatpages '/about/' as about_pages %}
        {% get_flatpages prefix as about_pages %}
        {% get_flatpages '/about/' for someuser as about_pages %}
    """
    logger.debug(">>> Entering get_flatpages(parser=%s,token=<redacted>)", parser)
    bits = token.split_contents()
    logger.debug("get_flatpages(parser=%s,token=<redacted>): bits → %s", parser, bits)
    syntax_message = (
        "%(tag_name)s expects a syntax of %(tag_name)s "
        "['url_starts_with'] [for user] as context_name" % {"tag_name": bits[0]}
    )
    # Must have at 3-6 bits in the tag
    if 3 <= len(bits) <= 6:
        # If there's an even number of bits, there's no prefix
        if len(bits) % 2 == 0:
            prefix = bits[1]
            logger.debug("get_flatpages(parser=%s,token=<redacted>): prefix → %s", parser, prefix)
        else:
            prefix = None

        # The very last bit must be the context name
        if bits[-2] != "as":
            raise template.TemplateSyntaxError(syntax_message)
        context_name = bits[-1]
        logger.debug("get_flatpages(parser=%s,token=<redacted>): context_name → %s", parser, context_name)

        # If there are 5 or 6 bits, there is a user defined
        if len(bits) >= 5:
            if bits[-4] != "for":
                raise template.TemplateSyntaxError(syntax_message)
            user = bits[-3]
            logger.debug("get_flatpages(parser=%s,token=<redacted>): user → %s", parser, user)
        else:
            user = None

        logger.debug("<<< Exiting get_flatpages(parser=%s,token=<redacted>)", parser)
        return FlatpageNode(context_name, starts_with=prefix, user=user)
    else:
        raise template.TemplateSyntaxError(syntax_message)
