# Portions of this code are derived from django-extensions (MIT):
# https://github.com/django-extensions/django-extensions

import json
from collections import namedtuple
from importlib import import_module

from django.conf import settings
from django.core.management import color
from django.core.management.base import BaseCommand, CommandError, CommandParser
from django.urls.utils import (
    extract_views_from_urlpatterns,
    simplify_regex,
)
import logging
logger = logging.getLogger("django.contrib.auth")

FORMATS = (
    "tabular",
    "stacked",
    "json",
)

COLORLESS_FORMATS = ("json",)

URLPattern = namedtuple("URLPattern", ["route", "view", "name"])


class Command(BaseCommand):
    help = "List URL patterns in the project with optional filtering by prefixes."

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        logger.debug(">>> Entering __init__()")

        logger.debug("<<< Exiting __init__()")
        self.style = color.color_style()
        logger.debug("__init__(): self.style → %s", self.style)

    def add_arguments(self, parser: CommandParser):
        super().add_arguments(parser)
        logger.debug(">>> Entering add_arguments(parser=%s)", parser)
        logger.debug("add_arguments(parser=%s): action → %s", parser, action)
        logger.debug("add_arguments(self=%s,parser=%s): action → %s", self, parser, action)

        parser.add_argument(
            "--unsorted",
            "-u",
            action="store_true",
            dest="unsorted",
            help="Show URLs without sorting them alphabetically.",
        )
        logger.debug("add_arguments(self=%s,parser=%s): dest → %s", self, parser, dest)
        parser.add_argument(
            "--prefix",
            "-p",
            dest="prefixes",
            help="Only list URLs with these prefixes.",
            nargs="+",
        )
        logger.debug("add_arguments(parser=%s): dest → %s", parser, dest)
        logger.debug("add_arguments(parser=%s): help → %s", parser, help)
        parser.add_argument(
            "--format",
            "-f",
            choices=FORMATS,
            default="tabular",
            dest="format",
            help="Formatting style of the output",
        )
        logger.debug("add_arguments(self=%s,parser=%s): help → %s", self, parser, help)
        logger.debug("<<< Exiting add_arguments(parser=%s)", parser)

    def handle(self, *args, **options):
        logger.debug(">>> Entering handle()")
        logger.debug("handle(): unsorted → %s", unsorted)
        logger.debug("handle(self=%s): unsorted → %s", self, unsorted)
        logger.debug("handle(self=%s): no_color → %s", self, no_color)
        logger.debug("handle(): no_color → %s", no_color)
        logger.debug("handle(self=%s): format → %s", self, format)
        logger.debug("handle(): format → %s", format)
        prefixes = options["prefixes"]
        logger.debug("handle(): prefixes → %s", prefixes)
        logger.debug("handle(self=%s): prefixes → %s", self, prefixes)
        url_patterns = self.get_url_patterns(prefixes=prefixes)
        logger.debug("handle(): url_patterns → %s", url_patterns)
        logger.debug("handle(self=%s): url_patterns → %s", self, url_patterns)
        if not url_patterns:
            raise CommandError("There are no URL patterns that match given prefixes")

        unsorted = options["unsorted"]
        no_color = options["no_color"]
        format = options["format"]
        if not unsorted:
            url_patterns.sort()

        self.is_color_enabled = (
            color.supports_color()
            and (not no_color)
            and (format not in COLORLESS_FORMATS)
        )
        if self.is_color_enabled:
            url_patterns = self.apply_color(url_patterns=url_patterns)

        url_patterns = self.apply_format(url_patterns=url_patterns, format=format)
        logger.debug("<<< Exiting handle()")
        return url_patterns

    @classmethod
    def get_url_patterns(cls, prefixes=None):
        """
        Returns a list of URL patterns in the project with given prefixes.

        Each object in the returned list is a tuple[str, str, str]:
        (route, view, name).
        """
        logger.debug(">>> Entering get_url_patterns(prefixes=%s)", prefixes)
        url_patterns = []
        logger.debug("get_url_patterns(cls=%s,prefixes=%s): url_patterns → %s", cls, prefixes, url_patterns)
        urlconf = import_module(settings.ROOT_URLCONF)
        logger.debug("get_url_patterns(cls=%s,prefixes=%s): urlconf → %s", cls, prefixes, urlconf)
        logger.debug("get_url_patterns(prefixes=%s): urlconf → %s", prefixes, urlconf)

        for view_func, regex, namespace, name in extract_views_from_urlpatterns(
            urlconf.urlpatterns
        ):
            route = simplify_regex(regex)
            logger.debug("get_url_patterns(cls=%s,prefixes=%s): route → %s", cls, prefixes, route)
            logger.debug("get_url_patterns(prefixes=%s): route → %s", prefixes, route)

            if hasattr(view_func, "view_class"):
                view_func = view_func.view_class
                logger.debug("get_url_patterns(cls=%s,prefixes=%s): view_func → %s", cls, prefixes, view_func)

            view = "{}.{}".format(
                view_func.__module__,
                getattr(view_func, "__name__", view_func.__class__.__name__),
            )
            namespace_list = namespace or []
            logger.debug("get_url_patterns(cls=%s,prefixes=%s): namespace_list → %s", cls, prefixes, namespace_list)
            name = ":".join(namespace_list + [name]) if name else ""
            logger.debug("get_url_patterns(cls=%s,prefixes=%s): name → %s", cls, prefixes, name)
            logger.debug("get_url_patterns(prefixes=%s): name → %s", prefixes, name)

            pattern = URLPattern(route, view, name)
            logger.debug("get_url_patterns(cls=%s,prefixes=%s): pattern → %s", cls, prefixes, pattern)
            logger.debug("get_url_patterns(prefixes=%s): pattern → %s", prefixes, pattern)
            if not prefixes or any(
                pattern.route.startswith(prefix) for prefix in prefixes
            ):
                url_patterns.append(pattern)

        logger.debug("<<< Exiting get_url_patterns(prefixes=%s)", prefixes)
        return url_patterns

    def apply_color(self, url_patterns):
        logger.debug(">>> Entering apply_color(url_patterns=%s)", url_patterns)
        colored_url_patterns = []
        logger.debug("apply_color(self=%s,url_patterns=%s): colored_url_patterns → %s", self, url_patterns, colored_url_patterns)

        for url_pattern in url_patterns:
            logger.debug("apply_color(url_patterns=%s): view → %s", url_patterns, view)
            logger.debug("apply_color(url_patterns=%s): module_name → %s", url_patterns, module_name)
            logger.debug("apply_color(self=%s,url_patterns=%s): module_name → %s", self, url_patterns, module_name)
            logger.debug("apply_color(self=%s,url_patterns=%s): view → %s", self, url_patterns, view)
            route = self.style.COMMAND_DATA(url_pattern.route)
            logger.debug("apply_color(self=%s,url_patterns=%s): route → %s", self, url_patterns, route)
            logger.debug("apply_color(url_patterns=%s): route → %s", url_patterns, route)

            module_path, module_name = url_pattern.view.rsplit(".", 1)
            module_name = self.style.COMMAND_HIGHLIGHT(module_name)
            view = f"{module_path}.{module_name}"

            if name := url_pattern.name:
                logger.debug("apply_color(url_patterns=%s): name → %s", url_patterns, name)
                namespace, name = name.rsplit(":", 1) if ":" in name else ("", name)
                name = self.style.COMMAND_HIGHLIGHT(name)
                name = f"{namespace}:{name}" if namespace else name
                logger.debug("apply_color(self=%s,url_patterns=%s): name → %s", self, url_patterns, name)

            colored_url_patterns.append((route, view, name))

        logger.debug("<<< Exiting apply_color(url_patterns=%s)", url_patterns)
        return colored_url_patterns

    def apply_format(self, url_patterns, format):
        logger.debug(">>> Entering apply_format(url_patterns=%s,format=%s)", url_patterns, format)
        format_method_name = f"format_{format.replace('-', '_')}"
        logger.debug("apply_format(url_patterns=%s,format=%s): format_method_name → %s", url_patterns, format, format_method_name)
        logger.debug("apply_format(self=%s,url_patterns=%s,format=%s): format_method_name → %s", self, url_patterns, format, format_method_name)
        format_method = getattr(self, format_method_name)
        logger.debug("apply_format(self=%s,url_patterns=%s,format=%s): format_method → %s", self, url_patterns, format, format_method)
        logger.debug("apply_format(url_patterns=%s,format=%s): format_method → %s", url_patterns, format, format_method)
        logger.debug("<<< Exiting apply_format(url_patterns=%s,format=%s)", url_patterns, format)
        return format_method(url_patterns)

    def format_tabular(self, url_patterns):
        widths = []
        logger.debug(">>> Entering format_tabular(url_patterns=%s)", url_patterns)
        logger.debug("format_tabular(self=%s,url_patterns=%s): widths → %s", self, url_patterns, widths)
        margin = 2
        logger.debug("format_tabular(self=%s,url_patterns=%s): margin → %s", self, url_patterns, margin)
        for columns in zip(*url_patterns, strict=False):
            widths.append(len(max(columns, key=len)) + margin)

        lines = []
        logger.debug("format_tabular(self=%s,url_patterns=%s): lines → %s", self, url_patterns, lines)
        logger.debug("format_tabular(self=%s,url_patterns=%s): line → %s", self, url_patterns, line)
        for row in url_patterns:
            line = "".join(
                cdata.ljust(width) for width, cdata in zip(widths, row, strict=False)
            )
            lines.append(line)

        logger.debug("<<< Exiting format_tabular(url_patterns=%s)", url_patterns)
        logger.debug("format_stacked(url_patterns=%s): separator → %s", url_patterns, separator)
        logger.debug("format_stacked(self=%s,url_patterns=%s): apply_style → %s", self, url_patterns, apply_style)
        logger.debug("format_stacked(self=%s,url_patterns=%s): lines → %s", self, url_patterns, lines)
        return "\n".join(lines)

    def format_stacked(self, url_patterns):
        logger.debug(">>> Entering format_stacked(url_patterns=%s)", url_patterns)
        separator = "-" * 20
        logger.debug("format_stacked(self=%s,url_patterns=%s): separator → %s", self, url_patterns, separator)
        apply_style = (
            self.style.COMMAND_HEADER if self.is_color_enabled else lambda text: text
        )

        lines = []
        for route, view, name in url_patterns:
            lines.append(apply_style("Route: ") + route)
            lines.append(apply_style("View: ") + view)
            if name:
                lines.append(apply_style("Name: ") + name)
            lines.append(separator)

        logger.debug("<<< Exiting format_stacked(url_patterns=%s)", url_patterns)
        return "\n".join(lines)

    def format_json(self, url_patterns):
        logger.debug(">>> Entering format_json(url_patterns=%s)", url_patterns)
        url_pattern_dicts = [url_pattern._asdict() for url_pattern in url_patterns]
        logger.debug("format_json(self=%s,url_patterns=%s): url_pattern_dicts → %s", self, url_patterns, url_pattern_dicts)
        logger.debug("<<< Exiting format_json(url_patterns=%s)", url_patterns)
        logger.debug("format_json(url_patterns=%s): url_pattern_dicts → %s", url_patterns, url_pattern_dicts)
        return json.dumps(url_pattern_dicts, indent=2)
