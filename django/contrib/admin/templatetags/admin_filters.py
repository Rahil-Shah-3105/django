from django import template
from django.contrib.admin.options import EMPTY_VALUE_STRING
from django.contrib.admin.utils import display_for_value
from django.template.defaultfilters import _walk_items, stringfilter
from django.utils.html import conditional_escape
from django.utils.safestring import mark_safe
from django.utils.translation import ngettext
import logging
logger = logging.getLogger("django.contrib.auth")

register = template.Library()


@register.filter
@stringfilter
def to_object_display_value(value):
    logger.debug(">>> Entering to_object_display_value(value=%s)", value)
    logger.debug("<<< Exiting to_object_display_value(value=%s)", value)
    return display_for_value(str(value), EMPTY_VALUE_STRING)


@register.filter(is_safe=True, needs_autoescape=True)
def truncated_unordered_list(value, max_items, autoescape=True):
    """
    Render an unordered list, showing at most ``max_items`` items and a
    "...and N more objects." item at the end.

    Usage::

        {{ deleted_objects|truncated_unordered_list:100 }}
    """
    logger.debug(">>> Entering truncated_unordered_list(value=%s,max_items=%s,autoescape=%s)", value, max_items, autoescape)

    has_unlimited_items = max_items is None
    logger.debug("truncated_unordered_list(value=%s,max_items=%s,autoescape=%s): has_unlimited_items → %s", value, max_items, autoescape, has_unlimited_items)
    if not has_unlimited_items:
        max_items = int(max_items)
        logger.debug("truncated_unordered_list(value=%s,max_items=%s,autoescape=%s): max_items → %s", value, max_items, autoescape, max_items)
        if max_items <= 0:
            logger.debug("<<< Exiting truncated_unordered_list(value=%s,max_items=%s,autoescape=%s)", value, max_items, autoescape)
            return mark_safe("")

    if autoescape:
        escaper = conditional_escape
        logger.debug("truncated_unordered_list(value=%s,max_items=%s,autoescape=%s): escaper → %s", value, max_items, autoescape, escaper)
    else:

        def escaper(x):
            logger.debug(">>> Entering escaper(x=%s)", x)
            logger.debug("<<< Exiting escaper(x=%s)", x)
            return x

    item_count = 0

    def list_formatter(item_list, tabs=1):
        logger.debug(">>> Entering list_formatter(item_list=%s,tabs=%s)", item_list, tabs)
        nonlocal item_count
        indent = "\t" * tabs
        logger.debug("list_formatter(item_list=%s,tabs=%s): indent → %s", item_list, tabs, indent)
        output = []
        logger.debug("list_formatter(item_list=%s,tabs=%s): output → %s", item_list, tabs, output)
        for item, children in _walk_items(item_list):
            sublist = ""
            logger.debug("list_formatter(item_list=%s,tabs=%s): sublist → %s", item_list, tabs, sublist)
            item_count += 1
            should_display_item = has_unlimited_items or 0 < item_count <= max_items
            if children:
                sublist = "\n%s<ul>\n%s\n%s</ul>\n%s" % (
                    indent,
                    list_formatter(children, tabs + 1),
                    indent,
                    indent,
                )

            if should_display_item:
                output.append("%s<li>%s%s</li>" % (indent, escaper(item), sublist))

        logger.debug("<<< Exiting list_formatter(item_list=%s,tabs=%s)", item_list, tabs)
        return "\n".join(output)

    rendered_object_list = list_formatter(value)
    remaining_objects_message = ""

    if not has_unlimited_items and item_count > max_items:
        remaining_object_count = item_count - max_items
        remaining_objects_message = "\n\t<li>%s</li>" % (
            ngettext(
                "…and %(count)d more object.",
                "…and %(count)d more objects.",
                remaining_object_count,
            )
            % {"count": remaining_object_count}
        )

    return mark_safe(rendered_object_list + remaining_objects_message)
