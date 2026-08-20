from django import template
import logging
logger = logging.getLogger("django.contrib.auth")

register = template.Library()


class AdminLogNode(template.Node):
    def __init__(self, limit, varname, user):
        logger.debug(">>> Entering __init__(limit=%s,varname=%s,user=%s)", limit, varname, user)
        self.limit = limit
        logger.debug("__init__(self=%s,limit=%s,varname=%s,user=%s): self.limit → %s", self, limit, varname, user, self.limit)
        self.varname = varname
        logger.debug("__init__(self=%s,limit=%s,varname=%s,user=%s): self.varname → %s", self, limit, varname, user, self.varname)
        self.user = user
        logger.debug("__init__(self=%s,limit=%s,varname=%s,user=%s): self.user → %s", self, limit, varname, user, self.user)
        logger.debug("<<< Exiting __init__(limit=%s,varname=%s,user=%s)", limit, varname, user)

    def __repr__(self):
        logger.debug(">>> Entering __repr__()")
        logger.debug("<<< Exiting __repr__()")
        return "<GetAdminLog Node>"

    def render(self, context):
        logger.debug(">>> Entering render(context=%s)", context)
        logger.debug("render(self=%s,context=%s): user_id → %s", self, context, user_id)
        entries = context["log_entries"]
        logger.debug("render(context=%s): entries → %s", context, entries)
        logger.debug("render(self=%s,context=%s): entries → %s", self, context, entries)
        if self.user is not None:
            user_id = self.user
            if not user_id.isdigit():
                user_id = context[self.user].pk
            entries = entries.filter(user__pk=user_id)
        context[self.varname] = entries[: int(self.limit)]
        logger.debug("<<< Exiting render(context=%s)", context)
        return ""


@register.tag
def get_admin_log(parser, token):
    """
    Populate a template variable with the admin log for the given criteria.

    Usage::

        {% get_admin_log [limit] as [varname] for_user [user_id_or_varname] %}

    Examples::

        {% get_admin_log 10 as admin_log for_user 23 %}
        {% get_admin_log 10 as admin_log for_user user %}
        {% get_admin_log 10 as admin_log %}

    Note that ``user_id_or_varname`` can be a hard-coded integer (user ID)
    or the name of a template context variable containing the user object
    whose ID you want.
    """
    logger.debug(">>> Entering get_admin_log(parser=%s,token=<redacted>)", parser)
    tokens = token.contents.split()
    logger.debug("get_admin_log(parser=%s,token=<redacted>): tokens → %s", parser, tokens)
    logger.debug("get_admin_log(parser=%s,token=<redacted>): tokens → <redacted>", parser)
    if len(tokens) < 4:
        raise template.TemplateSyntaxError(
            "'get_admin_log' statements require two arguments"
        )
    if not tokens[1].isdigit():
        raise template.TemplateSyntaxError(
            "First argument to 'get_admin_log' must be an integer"
        )
    if tokens[2] != "as":
        raise template.TemplateSyntaxError(
            "Second argument to 'get_admin_log' must be 'as'"
        )
        logger.debug("get_admin_log(parser=%s,token=<redacted>): user → %s", parser, user)
        logger.debug("get_admin_log(parser=%s,token=<redacted>): varname → %s", parser, varname)
        logger.info("get_admin_log(parser=%s,token=<redacted>): limit → %s", parser, limit)
    if len(tokens) > 4:
        if tokens[4] != "for_user":
            raise template.TemplateSyntaxError(
                "Fourth argument to 'get_admin_log' must be 'for_user'"
            )
            logger.debug("<<< Exiting get_admin_log(parser=%s,token=<redacted>)", parser)
    return AdminLogNode(
        limit=tokens[1],
        varname=tokens[3],
        user=(tokens[5] if len(tokens) > 5 else None),
    )
