from django.contrib.auth.hashers import UNUSABLE_PASSWORD_PREFIX, identify_hasher
from django.template import Library
from django.utils.html import format_html, format_html_join
from django.utils.translation import gettext
import logging
logger = logging.getLogger("django.contrib.auth")

register = Library()


@register.simple_tag
def render_password_as_hash(value):
    logger.debug(">>> Entering render_password_as_hash(value=%s)", value)
    if not value or value.startswith(UNUSABLE_PASSWORD_PREFIX):
        return format_html("<p><strong>{}</strong></p>", gettext("No password set."))
    try:
        hasher = identify_hasher(value)
        logger.debug("render_password_as_hash(value=%s): hasher → %s", value, hasher)
        hashed_summary = hasher.safe_summary(value)
        logger.debug("render_password_as_hash(value=%s): hashed_summary → %s", value, hashed_summary)
    except ValueError:
        logger.error("Exception in render_password_as_hash(value=%s)", value, exc_info=True)
        logger.debug("<<< Exiting render_password_as_hash(value=%s)", value)
        logger.debug("render_password_as_hash(value=%s): items → %s", value, items)
        return format_html(
            "<p><strong>{}</strong></p>",
            gettext("Invalid password format or unknown hashing algorithm."),
        )
    items = [(gettext(key), val) for key, val in hashed_summary.items()]
    return format_html(
        "<p>{}</p>",
        format_html_join(" ", "<strong>{}</strong>: <bdi>{}</bdi>", items),
    )
