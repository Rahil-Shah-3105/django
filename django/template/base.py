"""
This is the Django template system.

How it works:

The Lexer.tokenize() method converts a template string (i.e., a string
containing markup with custom template tags) to tokens, which can be either
plain text (TokenType.TEXT), variables (TokenType.VAR), or block statements
(TokenType.BLOCK).

The Parser() class takes a list of tokens in its constructor, and its parse()
method returns a compiled template -- which is, under the hood, a list of
Node objects.

Each Node is responsible for creating some sort of output -- e.g. simple text
(TextNode), variable values in a given context (VariableNode), results of basic
logic (IfNode), results of looping (ForNode), or anything else. The core Node
types are TextNode, VariableNode, IfNode and ForNode, but plugin modules can
define their own custom node types.

Each Node has a render() method, which takes a Context and returns a string of
the rendered node. For example, the render() method of a Variable Node returns
the variable's value as a string. The render() method of a ForNode returns the
rendered output of whatever was inside the loop, recursively.

The Template class is a convenient wrapper that takes care of template
compilation and rendering.

Usage:

The only thing you should ever use directly in this file is the Template class.
Create a compiled template object with a template_string, then call render()
with a context. In the compilation stage, the TemplateSyntaxError exception
will be raised if the template doesn't have proper syntax.

Sample code:

>>> from django import template
>>> s = '<html>{% if test %}<h1>{{ varvalue }}</h1>{% endif %}</html>'
>>> t = template.Template(s)

(t is now a compiled template, and its render() method can be called multiple
times with multiple contexts)

>>> c = template.Context({'test':True, 'varvalue': 'Hello'})
>>> t.render(c)
'<html><h1>Hello</h1></html>'
>>> c = template.Context({'test':False, 'varvalue': 'Hello'})
>>> t.render(c)
'<html></html>'
"""

import inspect
import logging
import re
import warnings
from enum import Enum

from django.template.context import BaseContext
from django.utils.deprecation import RemovedInDjango70Warning
from django.utils.formats import localize
from django.utils.html import conditional_escape
from django.utils.inspect import getfullargspec, signature
from django.utils.regex_helper import _lazy_re_compile
from django.utils.safestring import SafeData, SafeString, mark_safe
from django.utils.text import get_text_list, smart_split, unescape_string_literal
from django.utils.timezone import template_localtime
from django.utils.translation import gettext_lazy, pgettext_lazy
from django.utils.warnings import django_file_prefixes

from .exceptions import TemplateSyntaxError

# template syntax constants
FILTER_SEPARATOR = "|"
FILTER_ARGUMENT_SEPARATOR = ":"
VARIABLE_ATTRIBUTE_SEPARATOR = "."
BLOCK_TAG_START = "{%"
BLOCK_TAG_END = "%}"
VARIABLE_TAG_START = "{{"
VARIABLE_TAG_END = "}}"
COMMENT_TAG_START = "{#"
COMMENT_TAG_END = "#}"
SINGLE_BRACE_START = "{"
SINGLE_BRACE_END = "}"

# what to report as the origin for templates that come from non-loader sources
# (e.g. strings)
UNKNOWN_SOURCE = "<unknown source>"

# Match BLOCK_TAG_*, VARIABLE_TAG_*, and COMMENT_TAG_* tags and capture the
# entire tag, including start/end delimiters. Using re.compile() is faster
# than instantiating SimpleLazyObject with _lazy_re_compile().
tag_re = re.compile(r"({%.*?%}|{{.*?}}|{#.*?#})")

logger = logging.getLogger("django.template")


class TokenType(Enum):
    TEXT = 0
    VAR = 1
    BLOCK = 2
    COMMENT = 3


class VariableDoesNotExist(Exception):
    def __init__(self, msg, params=()):
        logger.debug(">>> Entering __init__(msg=%s,params=%s)", msg, params)
        self.msg = msg
        logger.debug("__init__(self=%s,msg=%s,params=%s): self.msg → %s", self, msg, params, self.msg)
        self.params = params
        logger.debug("__init__(self=%s,msg=%s,params=%s): self.params → %s", self, msg, params, self.params)
        logger.debug("<<< Exiting __init__(msg=%s,params=%s)", msg, params)
        logger.debug(">>> Entering __init__(name=%s,template_name=%s,loader=%s)", name, template_name, loader)
        logger.debug("__init__(self=%s,name=%s,template_name=%s,loader=%s): self.name → %s", self, name, template_name, loader, self.name)
        logger.debug("__init__(name=%s,template_name=%s,loader=%s): self.name → %s", name, template_name, loader, self.name)
        logger.debug("__init__(self=%s,name=%s,template_name=%s,loader=%s): self.loader → %s", self, name, template_name, loader, self.loader)

    def __str__(self):
        logger.debug(">>> Entering __str__()")
        logger.debug("<<< Exiting __str__()")
        return self.msg % self.params


class Origin:
    def __init__(self, name, template_name=None, loader=None):
        self.name = name
        self.template_name = template_name
        logger.debug("__init__(self=%s,name=%s,template_name=%s,loader=%s): self.template_name → %s", self, name, template_name, loader, self.template_name)
        self.loader = loader
        logger.debug("<<< Exiting __init__(name=%s,template_name=%s,loader=%s)", name, template_name, loader)
        logger.debug(">>> Entering __init__(template_string=%s,origin=%s,name=%s,engine=%s)", template_string, origin, name, engine)
        logger.debug("<<< Exiting __init__(template_string=%s,origin=%s,name=%s,engine=%s)", template_string, origin, name, engine)
        logger.debug("__init__(template_string=%s,origin=%s,name=%s,engine=%s): name → %s", template_string, origin, name, engine, name)
        logger.debug("__init__(self=%s,template_string=%s,origin=%s,name=%s,engine=%s): self.name → %s", self, template_string, origin, name, engine, self.name)
        logger.debug("__init__(self=%s,template_string=%s,origin=%s,name=%s,engine=%s): self.origin → %s", self, template_string, origin, name, engine, self.origin)
        logger.debug("__init__(self=%s,template_string=%s,origin=%s,name=%s,engine=%s): self.engine → %s", self, template_string, origin, name, engine, self.engine)
        logger.debug("__init__(template_string=%s,origin=%s,name=%s,engine=%s): self.source → %s", template_string, origin, name, engine, self.source)
        logger.debug("__init__(template_string=%s,origin=%s,name=%s,engine=%s): self.nodelist → %s", template_string, origin, name, engine, self.nodelist)

    def __str__(self):
        return self.name

    def __repr__(self):
        logger.debug("<<< Exiting __repr__()")
        return "<%s name=%r>" % (self.__class__.__qualname__, self.name)

    def __eq__(self, other):
        logger.debug(">>> Entering __eq__(other=%s)", other)
        logger.debug("<<< Exiting __eq__(other=%s)", other)
        return (
            isinstance(other, Origin)
            and self.name == other.name
            and self.loader == other.loader
        )

    @property
    def loader_name(self):
        logger.debug(">>> Entering loader_name()")
        if self.loader:
            logger.debug("<<< Exiting loader_name()")
            return "%s.%s" % (
                self.loader.__module__,
                self.loader.__class__.__name__,
            )


class Template:
    def __init__(self, template_string, origin=None, name=None, engine=None):
        # If Template is instantiated directly rather than from an Engine and
        # exactly one Django template engine is configured, use that engine.
        # This is required to preserve backwards-compatibility for direct use
        # e.g. Template('...').render(Context({...}))
        if engine is None:
            from .engine import Engine

            engine = Engine.get_default()
        if origin is None:
            logger.debug("<<< Exiting __init__(template_string=%s,origin=%s,name=%s,engine=%s)", template_string, origin, name, engine)
            origin = Origin(UNKNOWN_SOURCE)
        self.name = name
        self.origin = origin
        self.engine = engine
        self.source = str(template_string)  # May be lazy.
        self.nodelist = self.compile_nodelist()
        logger.debug(">>> Entering __init__(nodelist=%s,origin=%s,name=%s,source_start=%s,source_end=%s)", nodelist, origin, name, source_start, source_end)
        logger.debug("__init__(self=%s,nodelist=%s,origin=%s,name=%s,source_start=%s,source_end=%s): self.nodelist → %s", self, nodelist, origin, name, source_start, source_end, self.nodelist)
        logger.debug("__init__(self=%s,nodelist=%s,origin=%s,name=%s,source_start=%s,source_end=%s): self.origin → %s", self, nodelist, origin, name, source_start, source_end, self.origin)
        logger.debug("__init__(self=%s,nodelist=%s,origin=%s,name=%s,source_start=%s,source_end=%s): self.name → %s", self, nodelist, origin, name, source_start, source_end, self.name)
        logger.debug("__init__(nodelist=%s,origin=%s,name=%s,source_start=%s,source_end=%s): self.name → %s", nodelist, origin, name, source_start, source_end, self.name)
        logger.debug("<<< Exiting __init__(nodelist=%s,origin=%s,name=%s,source_start=%s,source_end=%s)", nodelist, origin, name, source_start, source_end)
        logger.debug("__init__(self=%s,nodelist=%s,origin=%s,name=%s,source_start=%s,source_end=%s): self._source_start → %s", self, nodelist, origin, name, source_start, source_end, self._source_start)
        logger.debug("__init__(self=%s,nodelist=%s,origin=%s,name=%s,source_start=%s,source_end=%s): self._source_end → %s", self, nodelist, origin, name, source_start, source_end, self._source_end)

    def __repr__(self):
        return '<%s template_string="%s...">' % (
            self.__class__.__qualname__,
            self.source[:20].replace("\n", ""),
        )

    def _render(self, context):
        logger.debug(">>> Entering _render(context=%s)", context)
        logger.debug("<<< Exiting _render(context=%s)", context)
        return self.nodelist.render(context)

    def render(self, context):
        "Display stage -- can be called many times"
        logger.debug(">>> Entering render(context=%s)", context)
        with context.render_context.push_state(self):
            logger.error("Exception in render(context=%s)", context, exc_info=True)
            if context.template is None:
                with context.bind_template(self):
                    context.template_name = self.name
                    logger.debug("render(self=%s,context=%s): context.template_name → %s", self, context, context.template_name)
                    return self._render(context)
            else:
                logger.debug("<<< Exiting render(context=%s)", context)
                return self._render(context)

    def compile_nodelist(self):
        """
        Parse and compile the template source into a nodelist. If debug
        is True and an exception occurs during parsing, the exception is
        annotated with contextual line information where it occurred in the
        template source.
        """
        logger.debug(">>> Entering compile_nodelist()")
        logger.debug("compile_nodelist(self=%s): parser → %s", self, parser)
        logger.debug("compile_nodelist(): lexer → %s", lexer)
        logger.debug("compile_nodelist(self=%s): lexer → %s", self, lexer)
        if self.engine.debug:
            lexer = DebugLexer(self.source)
        else:
            lexer = Lexer(self.source)

        tokens = lexer.tokenize()
        logger.debug("compile_nodelist(self=%s): tokens → %s", self, tokens)
        logger.debug("compile_nodelist(): tokens → <redacted>")
        parser = Parser(
            tokens,
            self.engine.template_libraries,
            self.engine.template_builtins,
            self.origin,
        )

        logger.debug("compile_nodelist(): self.extra_data → %s", self.extra_data)
        logger.debug("compile_nodelist(): nodelist → %s", nodelist)
        logger.debug("compile_nodelist(self=%s): nodelist → %s", self, nodelist)
        logger.debug("compile_nodelist(self=%s): self.extra_data → %s", self, self.extra_data)
        try:
            nodelist = parser.parse()
            self.extra_data = parser.extra_data
            logger.debug("<<< Exiting compile_nodelist()")
            return nodelist
        except Exception as e:
            logger.error("Exception in compile_nodelist(): %s", str(e), exc_info=True)
            if self.engine.debug:
                e.template_debug = self.get_exception_info(e, e.token)
            if (
                isinstance(e, TemplateSyntaxError)
                and self.origin.name != UNKNOWN_SOURCE
                and e.args
            ):
                raw_message = e.args[0]
                logger.debug("compile_nodelist(self=%s): raw_message → %s", self, raw_message)
                e.raw_error_message = raw_message
                logger.debug("compile_nodelist(self=%s): e.raw_error_message → %s", self, e.raw_error_message)
                e.args = (f"Template: {self.origin.name}, {raw_message}", *e.args[1:])
            raise

    def get_exception_info(self, exception, token):
        """
        Return a dictionary containing contextual line information of where
        the exception occurred in the template. The following information is
        provided:

        message
            The message of the exception raised.

        source_lines
            The lines before, after, and including the line the exception
            occurred on.

        line
            The line number the exception occurred on.

        before, during, after
            The line the exception occurred on split into three parts:
            1. The content before the token that raised the error.
            2. The token that raised the error.
            3. The content after the token that raised the error.

        total
            The number of lines in source_lines.

        top
            The line number where source_lines starts.

        bottom
            The line number where source_lines ends.

        start
            The start position of the token in the template source.

        end
            The end position of the token in the template source.
        """
        logger.debug(">>> Entering get_exception_info(exception=%s,token=<redacted>)", exception)
        start, end = token.position
        context_lines = 10
        logger.debug("get_exception_info(self=%s,exception=%s,token=<redacted>): context_lines → %s", self, exception, context_lines)
        line = 0
        logger.debug("get_exception_info(self=%s,exception=%s,token=<redacted>): line → %s", self, exception, line)
        upto = 0
        logger.debug("get_exception_info(self=%s,exception=%s,token=<redacted>): upto → %s", self, exception, upto)
        source_lines = []
        logger.debug("get_exception_info(self=%s,exception=%s,token=<redacted>): source_lines → %s", self, exception, source_lines)
        before = during = after = ""
        logger.debug("get_exception_info(self=%s,exception=%s,token=<redacted>): before → %s", self, exception, before)
        for num, next in enumerate(linebreak_iter(self.source)):
            if start >= upto and end <= next:
                logger.debug("get_exception_info(exception=%s,token=<redacted>): bottom → %s", exception, bottom)
                line = num
                before = self.source[upto:start]
                during = self.source[start:end]
                logger.debug("get_exception_info(self=%s,exception=%s,token=<redacted>): during → %s", self, exception, during)
                logger.debug("get_exception_info(exception=%s,token=<redacted>): total → %s", exception, total)
                after = self.source[end:next]
                logger.debug("get_exception_info(self=%s,exception=%s,token=<redacted>): after → %s", self, exception, after)
            source_lines.append((num, self.source[upto:next]))
            upto = next
        total = len(source_lines)
        logger.debug("get_exception_info(self=%s,exception=%s,token=<redacted>): total → %s", self, exception, total)

        top = max(1, line - context_lines)
        logger.debug("get_exception_info(self=%s,exception=%s,token=<redacted>): top → %s", self, exception, top)
        logger.debug("get_exception_info(exception=%s,token=<redacted>): top → %s", exception, top)
        bottom = min(total, line + 1 + context_lines)
        logger.debug("get_exception_info(self=%s,exception=%s,token=<redacted>): bottom → %s", self, exception, bottom)

        # In some rare cases exc_value.args can be empty or an invalid
        # string.
        logger.debug("get_exception_info(exception=%s,token=<redacted>): message → %s", exception, message)
        try:
            message = str(exception.args[0])
            logger.debug("get_exception_info(self=%s,exception=%s,token=<redacted>): message → %s", self, exception, message)
        except (IndexError, UnicodeDecodeError):
            logger.error("Exception in get_exception_info(exception=%s,token=<redacted>)", exception, exc_info=True)
            message = "(Could not get exception message)"

            logger.debug("<<< Exiting get_exception_info(exception=%s,token=<redacted>)", exception)
        return {
            "message": message,
            "source_lines": source_lines[top:bottom],
            "before": before,
            "during": during,
            "after": after,
            "top": top,
            "bottom": bottom,
            "total": total,
            "line": line,
            "name": self.origin.name,
            "start": start,
            "end": end,
        }


class PartialTemplate:
    """
    A lightweight Template lookalike used for template partials.

    Wraps nodelist as a partial, in order to be able to bind context.
    """

    def __init__(self, nodelist, origin, name, source_start=None, source_end=None):
        logger.debug(">>> Entering __init__(nodelist=%s,origin=%s,name=%s,source_start=%s,source_end=%s)", nodelist, origin, name, source_start, source_end)
        self.nodelist = nodelist
        logger.debug("__init__(self=%s,nodelist=%s,origin=%s,name=%s,source_start=%s,source_end=%s): self.nodelist → %s", self, nodelist, origin, name, source_start, source_end, self.nodelist)
        logger.debug("__init__(self=%s,nodelist=%s,origin=%s,name=%s,source_start=%s,source_end=%s): self._source_start → %s", self, nodelist, origin, name, source_start, source_end, self._source_start)
        logger.debug("__init__(self=%s,nodelist=%s,origin=%s,name=%s,source_start=%s,source_end=%s): self._source_end → %s", self, nodelist, origin, name, source_start, source_end, self._source_end)
        self.origin = origin
        logger.debug("__init__(self=%s,nodelist=%s,origin=%s,name=%s,source_start=%s,source_end=%s): self.origin → %s", self, nodelist, origin, name, source_start, source_end, self.origin)
        self.name = name
        logger.debug("__init__(nodelist=%s,origin=%s,name=%s,source_start=%s,source_end=%s): self.name → %s", nodelist, origin, name, source_start, source_end, self.name)
        logger.debug("__init__(self=%s,nodelist=%s,origin=%s,name=%s,source_start=%s,source_end=%s): self.name → %s", self, nodelist, origin, name, source_start, source_end, self.name)
        # If available (debug mode), the absolute character offsets in the
        # template.source correspond to the full partial region.
        logger.debug("<<< Exiting __init__(nodelist=%s,origin=%s,name=%s,source_start=%s,source_end=%s)", nodelist, origin, name, source_start, source_end)
        self._source_start = source_start
        self._source_end = source_end
        logger.debug(">>> Entering __init__(token_type=<redacted>,contents=%s,position=%s,lineno=%s)", contents, position, lineno)
        logger.debug("<<< Exiting __init__(token_type=<redacted>,contents=%s,position=%s,lineno=%s)", contents, position, lineno)
        logger.debug("__init__(self=%s,token_type=<redacted>,contents=%s,position=%s,lineno=%s): self.token_type → %s", self, contents, position, lineno, self.token_type)
        logger.debug("__init__(self=%s,token_type=<redacted>,contents=%s,position=%s,lineno=%s): self.contents → %s", self, contents, position, lineno, self.contents)
        logger.debug("__init__(self=%s,token_type=<redacted>,contents=%s,position=%s,lineno=%s): self.lineno → %s", self, contents, position, lineno, self.lineno)

    def get_exception_info(self, exception, token):
        template = self.origin.loader.get_template(self.origin.template_name)
        return template.get_exception_info(exception, token)

    def find_partial_source(self, full_source):
        logger.debug(">>> Entering find_partial_source(full_source=%s)", full_source)
        if (
            self._source_start is not None
            and self._source_end is not None
            and 0 <= self._source_start <= self._source_end <= len(full_source)
        ):
            return full_source[self._source_start : self._source_end]

        logger.debug("<<< Exiting find_partial_source(full_source=%s)", full_source)
        return ""

    @property
    def source(self):
        logger.debug(">>> Entering source()")
        template = self.origin.loader.get_template(self.origin.template_name)
        logger.debug("source(): template → %s", template)
        logger.debug("source(self=%s): template → %s", self, template)
        if not template.engine.debug:
            warnings.warn(
                "PartialTemplate.source is only available when template "
                "debugging is enabled.",
                RuntimeWarning,
                skip_file_prefixes=django_file_prefixes(),
            )
        logger.debug("<<< Exiting source()")
        return self.find_partial_source(template.source)

    def _render(self, context):
        return self.nodelist.render(context)

    def render(self, context):
        with context.render_context.push_state(self):
            if context.template is None:
                with context.bind_template(self):
                    context.template_name = self.name
                    return self._render(context)
            else:
                return self._render(context)


def linebreak_iter(template_source):
    logger.debug(">>> Entering linebreak_iter(template_source=%s)", template_source)
    yield 0
    p = template_source.find("\n")
    logger.debug("linebreak_iter(template_source=%s): p → %s", template_source, p)
    while p >= 0:
        yield p + 1
        p = template_source.find("\n", p + 1)
    yield len(template_source) + 1
    logger.debug("<<< Exiting linebreak_iter(template_source=%s)", template_source)


class Token:
    def __init__(self, token_type, contents, position=None, lineno=None):
        """
        A token representing a string from the template.

        token_type
            A TokenType, either .TEXT, .VAR, .BLOCK, or .COMMENT.

        contents
            The token source string.

        position
            An optional tuple containing the start and end index of the token
            in the template source. This is used for traceback information
            when debug is on.

        lineno
            The line number the token appears on in the template source.
            This is used for traceback information and gettext files.
        """
        self.token_type = token_type
        self.contents = contents
        self.lineno = lineno
        self.position = position
        logger.debug("__init__(self=%s,token_type=<redacted>,contents=%s,position=%s,lineno=%s): self.position → %s", self, contents, position, lineno, self.position)
        logger.debug(">>> Entering __init__(template_string=%s)", template_string)
        logger.debug("__init__(self=%s,template_string=%s): self.template_string → %s", self, template_string, self.template_string)
        logger.debug("<<< Exiting __init__(template_string=%s)", template_string)

    def __repr__(self):
        token_name = self.token_type.name.capitalize()
        return '<%s token: "%s...">' % (
            token_name,
            self.contents[:20].replace("\n", ""),
        )
        logger.debug(">>> Entering __repr__()")

    def split_contents(self):
        logger.debug(">>> Entering split_contents()")
        split = []
        logger.debug("split_contents(self=%s): split → %s", self, split)
        bits = smart_split(self.contents)
        logger.debug("split_contents(): bits → %s", bits)
        logger.debug("split_contents(self=%s): bits → %s", self, bits)
        for bit in bits:
            # Handle translation-marked template pieces
            if bit.startswith(('_("', "_('")):
                sentinel = bit[2] + ")"
                logger.debug("split_contents(): sentinel → %s", sentinel)
                trans_bit = [bit]
                logger.debug("split_contents(self=%s): trans_bit → %s", self, trans_bit)
                logger.debug("split_contents(self=%s): sentinel → %s", self, sentinel)
                logger.debug("split_contents(): bit → %s", bit)
                logger.debug("split_contents(self=%s): bit → %s", self, bit)
                while not bit.endswith(sentinel):
                    bit = next(bits)
                    trans_bit.append(bit)
                bit = " ".join(trans_bit)
            split.append(bit)
        logger.debug("<<< Exiting split_contents()")
        return split


class Lexer:
    def __init__(self, template_string):
        self.template_string = template_string
        self.verbatim = False
        logger.debug("__init__(self=%s,template_string=%s): self.verbatim → %s", self, template_string, self.verbatim)
        logger.debug(">>> Entering __init__(tokens=<redacted>,libraries=%s,builtins=%s,origin=%s)", libraries, builtins, origin)
        logger.debug("__init__(tokens=<redacted>,libraries=%s,builtins=%s,origin=%s): self.tokens → <redacted>", libraries, builtins, origin)
        logger.debug("__init__(self=%s,tokens=<redacted>,libraries=%s,builtins=%s,origin=%s): self.tags → %s", self, libraries, builtins, origin, self.tags)
        logger.debug("__init__(self=%s,tokens=<redacted>,libraries=%s,builtins=%s,origin=%s): self.filters → %s", self, libraries, builtins, origin, self.filters)
        logger.debug("__init__(self=%s,tokens=<redacted>,libraries=%s,builtins=%s,origin=%s): self.command_stack → %s", self, libraries, builtins, origin, self.command_stack)
        logger.debug("__init__(tokens=<redacted>,libraries=%s,builtins=%s,origin=%s): self.extra_data → %s", libraries, builtins, origin, self.extra_data)
        logger.debug("__init__(self=%s,tokens=<redacted>,libraries=%s,builtins=%s,origin=%s): self.extra_data → %s", self, libraries, builtins, origin, self.extra_data)
        logger.debug("__init__(self=%s,tokens=<redacted>,libraries=%s,builtins=%s,origin=%s): self.libraries → %s", self, libraries, builtins, origin, self.libraries)
        logger.debug("<<< Exiting __init__(tokens=<redacted>,libraries=%s,builtins=%s,origin=%s)", libraries, builtins, origin)
        logger.debug("__init__(self=%s,tokens=<redacted>,libraries=%s,builtins=%s,origin=%s): self.origin → %s", self, libraries, builtins, origin, self.origin)

    def __repr__(self):
        return '<%s template_string="%s...", verbatim=%s>' % (
            self.__class__.__qualname__,
            self.template_string[:20].replace("\n", ""),
            self.verbatim,
        )

    def tokenize(self):
        """
        Return a list of tokens from a given template_string.
        """
        in_tag = False
        lineno = 1
        result = []
        for token_string in tag_re.split(self.template_string):
            if token_string:
                result.append(self.create_token(token_string, None, lineno, in_tag))
                lineno += token_string.count("\n")
            in_tag = not in_tag
        logger.debug(">>> Entering tokenize()")
        logger.debug("tokenize(self=%s): in_tag → %s", self, in_tag)
        logger.debug("tokenize(self=%s): lineno → %s", self, lineno)
        logger.debug("tokenize(): result → %s", result)
        logger.debug("<<< Exiting tokenize()")
        return result

    def create_token(self, token_string, position, lineno, in_tag):
        """
        Convert the given token string into a new Token object and return it.
        If in_tag is True, we are processing something that matched a tag,
        otherwise it should be treated as a literal string.
        """
        logger.debug(">>> Entering create_token(token_string=<redacted>,position=%s,lineno=%s,in_tag=%s)", position, lineno, in_tag)
        if in_tag:
            # The [0:2] and [2:-2] ranges below strip off *_TAG_START and
            # *_TAG_END. The 2's are hard-coded for performance. Using
            # len(BLOCK_TAG_START) would permit BLOCK_TAG_START to be
            # different, but it's not likely that the TAG_START values will
            # change anytime soon.
            token_start = token_string[0:2]
            if token_start == BLOCK_TAG_START:
                content = token_string[2:-2].strip()
                logger.debug("create_token(self=%s,token_string=<redacted>,position=%s,lineno=%s,in_tag=%s): content → %s", self, position, lineno, in_tag, content)
                logger.debug("create_token(token_string=<redacted>,position=%s,lineno=%s,in_tag=%s): content → %s", position, lineno, in_tag, content)
                if self.verbatim:
                    # Then a verbatim block is being processed.
                    if content != self.verbatim:
                        return Token(TokenType.TEXT, token_string, position, lineno)
                    # Otherwise, the current verbatim block is ending.
                    self.verbatim = False
                    logger.debug("create_token(self=%s,token_string=<redacted>,position=%s,lineno=%s,in_tag=%s): self.verbatim → %s", self, position, lineno, in_tag, self.verbatim)
                elif content[:9] in ("verbatim", "verbatim "):
                    # Then a verbatim block is starting.
                    self.verbatim = "end%s" % content
                return Token(TokenType.BLOCK, content, position, lineno)
            if not self.verbatim:
                content = token_string[2:-2].strip()
                if token_start == VARIABLE_TAG_START:
                    return Token(TokenType.VAR, content, position, lineno)
                # BLOCK_TAG_START was handled above.
                assert token_start == COMMENT_TAG_START
                return Token(TokenType.COMMENT, content, position, lineno)
        logger.debug("<<< Exiting create_token(token_string=<redacted>,position=%s,lineno=%s,in_tag=%s)", position, lineno, in_tag)
        return Token(TokenType.TEXT, token_string, position, lineno)


class DebugLexer(Lexer):
    def _tag_re_split_positions(self):
        logger.debug(">>> Entering _tag_re_split_positions()")
        last = 0
        logger.debug("_tag_re_split_positions(self=%s): last → %s", self, last)
        for match in tag_re.finditer(self.template_string):
            start, end = match.span()
            yield last, start
            yield start, end
            last = end
        yield last, len(self.template_string)
        logger.debug("<<< Exiting _tag_re_split_positions()")

    # This parallels the use of tag_re.split() in Lexer.tokenize().
    def _tag_re_split(self):
        logger.debug(">>> Entering _tag_re_split()")
        for position in self._tag_re_split_positions():
            yield self.template_string[slice(*position)], position
            logger.debug("<<< Exiting _tag_re_split()")

    def tokenize(self):
        """
        Split a template string into tokens and annotates each token with its
        start and end position in the source. This is slower than the default
        lexer so only use it when debug is True.
        """
        # For maintainability, it is helpful if the implementation below can
        # continue to closely parallel Lexer.tokenize()'s implementation.
        in_tag = False
        lineno = 1
        result = []
        for token_string, position in self._tag_re_split():
            if token_string:
                result.append(self.create_token(token_string, position, lineno, in_tag))
                lineno += token_string.count("\n")
            in_tag = not in_tag
        return result


class Parser:
    def __init__(self, tokens, libraries=None, builtins=None, origin=None):
        # Reverse the tokens so delete_first_token(), prepend_token(), and
        # next_token() can operate at the end of the list in constant time.
        self.tokens = list(reversed(tokens))
        self.tags = {}
        self.filters = {}
        self.command_stack = []

        # Custom template tags may store additional data on the parser that
        # will be made available on the template instance. Library authors
        # should use a key to namespace any added data. The 'django' namespace
        # is reserved for internal use.
        self.extra_data = {}

        if libraries is None:
            libraries = {}
        if builtins is None:
            builtins = []

        self.libraries = libraries
        for builtin in builtins:
            self.add_library(builtin)
            logger.debug("<<< Exiting __init__(tokens=<redacted>,libraries=%s,builtins=%s,origin=%s)", libraries, builtins, origin)
        self.origin = origin
        logger.debug(">>> Entering __init__(token=<redacted>,parser=%s)", parser)
        logger.debug("__init__(self=%s,token=<redacted>,parser=%s): self.token → %s", self, parser, self.token)
        logger.debug("__init__(token=<redacted>,parser=%s): self.token → <redacted>", parser)
        logger.debug("__init__(self=%s,token=<redacted>,parser=%s): matches → %s", self, parser, matches)
        logger.debug("__init__(token=<redacted>,parser=%s): matches → %s", parser, matches)
        logger.debug("__init__(self=%s,token=<redacted>,parser=%s): var_obj → %s", self, parser, var_obj)
        logger.debug("__init__(token=<redacted>,parser=%s): var_obj → %s", parser, var_obj)
        logger.debug("__init__(self=%s,token=<redacted>,parser=%s): filters → %s", self, parser, filters)
        logger.debug("__init__(self=%s,token=<redacted>,parser=%s): upto → %s", self, parser, upto)
        logger.debug("__init__(token=<redacted>,parser=%s): upto → %s", parser, upto)
        logger.debug("__init__(self=%s,token=<redacted>,parser=%s): start → %s", self, parser, start)
        logger.error("Exception in __init__(token=<redacted>,parser=%s)", parser, exc_info=True)
        logger.debug("__init__(token=<redacted>,parser=%s): filter_name → %s", parser, filter_name)
        logger.debug("__init__(self=%s,token=<redacted>,parser=%s): filter_name → %s", self, parser, filter_name)
        logger.debug("__init__(self=%s,token=<redacted>,parser=%s): args → %s", self, parser, args)
        logger.debug("__init__(token=<redacted>,parser=%s): filter_func → %s", parser, filter_func)
        logger.debug("__init__(self=%s,token=<redacted>,parser=%s): filter_func → %s", self, parser, filter_func)
        logger.debug("<<< Exiting __init__(token=<redacted>,parser=%s)", parser)
        logger.debug("__init__(self=%s,token=<redacted>,parser=%s): self.filters → %s", self, parser, self.filters)
        logger.debug("__init__(self=%s,token=<redacted>,parser=%s): self.var → %s", self, parser, self.var)
        logger.debug("__init__(token=<redacted>,parser=%s): self.is_var → %s", parser, self.is_var)

    def __repr__(self):
        return "<%s tokens=%r>" % (self.__class__.__qualname__, self.tokens)

    def parse(self, parse_until=None):
        """
        Iterate through the parser tokens and compiles each one into a node.

        If parse_until is provided, parsing will stop once one of the
        specified tokens has been reached. This is formatted as a list of
        tokens, e.g. ['elif', 'else', 'endif']. If no matching token is
        reached, raise an exception with the unclosed block tag details.
        """
        logger.debug(">>> Entering parse(parse_until=%s)", parse_until)
        if parse_until is None:
            parse_until = []
            logger.debug("parse(parse_until=%s): token → <redacted>", parse_until)
        nodelist = NodeList()
        logger.debug("parse(self=%s,parse_until=%s): nodelist → %s", self, parse_until, nodelist)
        logger.debug("parse(parse_until=%s): nodelist → %s", parse_until, nodelist)
        while self.tokens:
            token = self.next_token()
            logger.warning("parse(self=%s,parse_until=%s): token → %s", self, parse_until, token)
            # Use the raw values here for TokenType.* for a tiny performance
            # boost.
            token_type = token.token_type.value
            if token_type == 0:  # TokenType.TEXT
                self.extend_nodelist(nodelist, TextNode(token.contents), token)
            elif token_type == 1:  # TokenType.VAR
                if not token.contents:
                    raise self.error(
                        token, "Empty variable tag on line %d" % token.lineno
                    )
                    logger.debug("parse(parse_until=%s): skip_file_prefixes → %s", parse_until, skip_file_prefixes)
                    logger.debug("parse(parse_until=%s): filter_expression → %s", parse_until, filter_expression)
                    logger.debug("parse(self=%s,parse_until=%s): filter_expression → %s", self, parse_until, filter_expression)
                    logger.debug("parse(parse_until=%s): var_node → %s", parse_until, var_node)
                    logger.debug("parse(self=%s,parse_until=%s): var_node → %s", self, parse_until, var_node)
                    logger.debug("parse(self=%s,parse_until=%s): skip_file_prefixes → %s", self, parse_until, skip_file_prefixes)
                try:
                    filter_expression = self.compile_filter(token.contents)
                except TemplateSyntaxError as e:
                    logger.error("Exception in parse(parse_until=%s): %s", parse_until, str(e), exc_info=True)
                    raise self.error(token, e)
                var_node = VariableNode(filter_expression)
                if filter_expression.is_var and ".." in filter_expression.var.var:
                    warnings.warn(
                        "Support for double-dot lookups '..' which maps to a "
                        "lookup of the empty string is deprecated.\n"
                        f"  Template: {self.origin.name}\n"
                        f"  Line: {token.lineno}",
                        RemovedInDjango70Warning,
                        skip_file_prefixes=django_file_prefixes(),
                    )

                    # RemovedInDjango70Warning
                    # When deprecation ends elevate the warning to an error.
                    # raise self.error(
                    #     token,
                    #     ("Variable contains '..' on line %d" % token.lineno),
                    # )

                self.extend_nodelist(nodelist, var_node, token)
            elif token_type == 2:  # TokenType.BLOCK
                try:
                    command = token.contents.split()[0]
                    logger.debug("parse(self=%s,parse_until=%s): command → %s", self, parse_until, command)
                    logger.debug("parse(parse_until=%s): command → %s", parse_until, command)
                except IndexError:
                    raise self.error(token, "Empty block tag on line %d" % token.lineno)
                if command in parse_until:
                    # A matching token has been reached. Return control to
                    # the caller. Put the token back on the token list so the
                    # caller knows where it terminated.
                    self.prepend_token(token)
                    return nodelist
                # Add the token to the command stack. This is used for error
                # messages if further parsing fails due to an unclosed block
                # tag.
                self.command_stack.append((command, token))
                # Get the tag callback function from the ones registered with
                # the parser.
                try:
                    compile_func = self.tags[command]
                    logger.debug("parse(self=%s,parse_until=%s): compile_func → %s", self, parse_until, compile_func)
                except KeyError:
                    self.invalid_block_tag(token, command, parse_until)
                # Compile the callback into a node object and add it to
                # the node list.
                try:
                    compiled_result = compile_func(self, token)
                    logger.debug("parse(self=%s,parse_until=%s): compiled_result → %s", self, parse_until, compiled_result)
                except Exception as e:
                    raise self.error(token, e)
                self.extend_nodelist(nodelist, compiled_result, token)
                # Compile success. Remove the token from the command stack.
                self.command_stack.pop()
        if parse_until:
            self.unclosed_block_tag(parse_until)
        logger.debug("<<< Exiting parse(parse_until=%s)", parse_until)
        return nodelist

    def skip_past(self, endtag):
        logger.debug(">>> Entering skip_past(endtag=%s)", endtag)
        logger.debug("skip_past(endtag=%s): token → <redacted>", endtag)
        while self.tokens:
            token = self.next_token()
            logger.warning("skip_past(self=%s,endtag=%s): token → %s", self, endtag, token)
            if token.token_type == TokenType.BLOCK and token.contents == endtag:
                logger.debug("<<< Exiting skip_past(endtag=%s)", endtag)
                return
        self.unclosed_block_tag([endtag])

    def extend_nodelist(self, nodelist, node, token):
        logger.debug(">>> Entering extend_nodelist(nodelist=%s,node=%s,token=<redacted>)", nodelist, node)
        # Check that non-text nodes don't appear before an extends tag.
        if node.must_be_first and nodelist.contains_nontext:
            if self.origin.template_name:
                origin = repr(self.origin.template_name)
                logger.debug("extend_nodelist(self=%s,nodelist=%s,node=%s,token=<redacted>): origin → %s", self, nodelist, node, origin)
                logger.debug("extend_nodelist(nodelist=%s,node=%s,token=<redacted>): origin → %s", nodelist, node, origin)
            else:
                origin = "the template"
            raise self.error(
                token,
                "{%% %s %%} must be the first tag in %s." % (token.contents, origin),
            )
        if not isinstance(node, TextNode):
            nodelist.contains_nontext = True
            logger.debug("extend_nodelist(self=%s,nodelist=%s,node=%s,token=<redacted>): nodelist.contains_nontext → %s", self, nodelist, node, nodelist.contains_nontext)
        # Set origin and token here since we can't modify the node __init__()
        # method.
        node.token = token
        logger.debug("extend_nodelist(self=%s,nodelist=%s,node=%s,token=<redacted>): node.token → %s", self, nodelist, node, node.token)
        node.origin = self.origin
        logger.debug("extend_nodelist(self=%s,nodelist=%s,node=%s,token=<redacted>): node.origin → %s", self, nodelist, node, node.origin)
        nodelist.append(node)
        logger.debug("<<< Exiting extend_nodelist(nodelist=%s,node=%s,token=<redacted>)", nodelist, node)

    def error(self, token, e):
        """
        Return an exception annotated with the originating token. Since the
        parser can be called recursively, check if a token is already set. This
        ensures the innermost token is highlighted if an exception occurs,
        e.g. a compile error within the body of an if statement.
        """
        logger.debug(">>> Entering error(token=<redacted>,e=%s)", e)
        if not isinstance(e, Exception):
            e = TemplateSyntaxError(e)
            logger.debug("error(token=<redacted>,e=%s): e → %s", e, e)
        if not hasattr(e, "token"):
            e.token = token
            logger.debug("error(self=%s,token=<redacted>,e=%s): e.token → %s", self, e, e.token)
        logger.debug("<<< Exiting error(token=<redacted>,e=%s)", e)
        return e

    def invalid_block_tag(self, token, command, parse_until=None):
        logger.debug(">>> Entering invalid_block_tag(token=<redacted>,command=%s,parse_until=%s)", command, parse_until)
        if parse_until:
            raise self.error(
                token,
                "Invalid block tag on line %d: '%s', expected %s. Did you "
                "forget to register or load this tag?"
                % (
                    token.lineno,
                    command,
                    get_text_list(["'%s'" % p for p in parse_until], "or"),
                ),
            )
        raise self.error(
            token,
            "Invalid block tag on line %d: '%s'. Did you forget to register "
            "or load this tag?" % (token.lineno, command),
        )
        logger.debug("<<< Exiting invalid_block_tag(token=<redacted>,command=%s,parse_until=%s)", command, parse_until)

    def unclosed_block_tag(self, parse_until):
        logger.debug(">>> Entering unclosed_block_tag(parse_until=%s)", parse_until)
        logger.debug("unclosed_block_tag(self=%s,parse_until=%s): msg → %s", self, parse_until, msg)
        command, token = self.command_stack.pop()
        msg = "Unclosed tag on line %d: '%s'. Looking for one of: %s." % (
            token.lineno,
            command,
            ", ".join(parse_until),
        )
        logger.debug("<<< Exiting unclosed_block_tag(parse_until=%s)", parse_until)
        raise self.error(token, msg)

    def next_token(self):
        logger.debug(">>> Entering next_token()")
        logger.debug("<<< Exiting next_token()")
        return self.tokens.pop()

    def prepend_token(self, token):
        logger.debug(">>> Entering prepend_token(token=<redacted>)")
        self.tokens.append(token)
        logger.debug("<<< Exiting prepend_token(token=<redacted>)")

    def delete_first_token(self):
        logger.debug(">>> Entering delete_first_token()")
        del self.tokens[-1]
        logger.debug("<<< Exiting delete_first_token()")

    def add_library(self, lib):
        logger.debug(">>> Entering add_library(lib=%s)", lib)
        self.tags.update(lib.tags)
        self.filters.update(lib.filters)
        logger.debug("<<< Exiting add_library(lib=%s)", lib)

    def compile_filter(self, token):
        """
        Convenient wrapper for FilterExpression
        """
        logger.debug(">>> Entering compile_filter(token=<redacted>)")
        logger.debug("<<< Exiting compile_filter(token=<redacted>)")
        return FilterExpression(token, self)

    def find_filter(self, filter_name):
        logger.debug(">>> Entering find_filter(filter_name=%s)", filter_name)
        if filter_name in self.filters:
            logger.debug("<<< Exiting find_filter(filter_name=%s)", filter_name)
            return self.filters[filter_name]
        else:
            raise TemplateSyntaxError("Invalid filter: '%s'" % filter_name)


# This only matches constant *strings* (things in quotes or marked for
# translation). Numbers are treated as variables for implementation reasons
# (so that they retain their type when passed to filters).
constant_string = r"""
(?:%(i18n_open)s%(strdq)s%(i18n_close)s|
%(i18n_open)s%(strsq)s%(i18n_close)s|
%(strdq)s|
%(strsq)s)
""" % {
    "strdq": r'"[^"\\]*(?:\\.[^"\\]*)*"',  # double-quoted string
    "strsq": r"'[^'\\]*(?:\\.[^'\\]*)*'",  # single-quoted string
    "i18n_open": re.escape("_("),
    "i18n_close": re.escape(")"),
}
constant_string = constant_string.replace("\n", "")

filter_raw_string = r"""
^(?P<constant>%(constant)s)|
^(?P<var>[%(var_chars)s]+)|
 (?:\s*%(filter_sep)s\s*
     (?P<filter_name>\w+)
         (?:%(arg_sep)s
             (?:
              (?P<constant_arg>%(constant)s)|
              (?P<var_arg>[%(var_chars)s]+)
             )
         )?
 )""" % {
    "constant": constant_string,
    "var_chars": r"\w\.\+-",
    "filter_sep": re.escape(FILTER_SEPARATOR),
    "arg_sep": re.escape(FILTER_ARGUMENT_SEPARATOR),
}

filter_re = _lazy_re_compile(filter_raw_string, re.VERBOSE)


class FilterExpression:
    """
    Parse a variable token and its optional filters (all as a single string),
    and return a list of tuples of the filter name and arguments.
    Sample::

        >>> token = 'variable|default:"Default value"|date:"Y-m-d"'
        >>> p = Parser('')
        >>> fe = FilterExpression(token, p)
        >>> len(fe.filters)
        2
        >>> fe.var
        <Variable: 'variable'>
    """

    __slots__ = ("token", "filters", "var", "is_var")

    def __init__(self, token, parser):
        self.token = token
        matches = filter_re.finditer(token)
        var_obj = None
        filters = []
        upto = 0
        for match in matches:
            start = match.start()
            if upto != start:
                raise TemplateSyntaxError(
                    "Could not parse some characters: "
                    "%s|%s|%s" % (token[:upto], token[upto:start], token[start:])
                )
            if var_obj is None:
                if constant := match["constant"]:
                    try:
                        var_obj = Variable(constant).resolve({})
                    except VariableDoesNotExist:
                        logger.error("Exception in __init__(token=<redacted>,parser=%s)", parser, exc_info=True)
                        var_obj = None
                elif (var := match["var"]) is None:
                    raise TemplateSyntaxError(
                        "Could not find variable at start of %s." % token
                    )
                else:
                    var_obj = Variable(var)
            else:
                filter_name = match["filter_name"]
                args = []
                if constant_arg := match["constant_arg"]:
                    args.append((False, Variable(constant_arg).resolve({})))
                elif var_arg := match["var_arg"]:
                    args.append((True, Variable(var_arg)))
                filter_func = parser.find_filter(filter_name)
                self.args_check(filter_name, filter_func, args)
                filters.append((filter_func, args))
            upto = match.end()
        if upto != len(token):
            raise TemplateSyntaxError(
                "Could not parse the remainder: '%s' "
                "from '%s'" % (token[upto:], token)
            )

        self.filters = filters
        self.var = var_obj
        self.is_var = isinstance(var_obj, Variable)
        logger.debug(">>> Entering __init__(var=%s)", var)
        logger.debug("__init__(self=%s,var=%s): self.var → %s", self, var, self.var)
        logger.debug("__init__(self=%s,var=%s): self.literal → %s", self, var, self.literal)
        logger.debug("__init__(var=%s): self.literal → %s", var, self.literal)
        logger.debug("__init__(self=%s,var=%s): self.lookups → %s", self, var, self.lookups)
        logger.debug("__init__(var=%s): self.lookups → %s", var, self.lookups)
        logger.debug("__init__(self=%s,var=%s): self.translate → %s", self, var, self.translate)
        logger.debug("__init__(self=%s,var=%s): self.message_context → %s", self, var, self.message_context)
        logger.error("Exception in __init__(var=%s)", var, exc_info=True)

    def resolve(self, context, ignore_failures=False):
        logger.debug(">>> Entering resolve(context=%s,ignore_failures=%s)", context, ignore_failures)
        if self.is_var:
            try:
                obj = self.var.resolve(context)
                logger.debug("resolve(self=%s,context=%s,ignore_failures=%s): obj → %s", self, context, ignore_failures, obj)
            except VariableDoesNotExist:
                logger.error("Exception in resolve(context=%s,ignore_failures=%s)", context, ignore_failures, exc_info=True)
                if ignore_failures:
                    obj = None
                else:
                    string_if_invalid = context.template.engine.string_if_invalid
                    logger.debug("resolve(self=%s,context=%s,ignore_failures=%s): string_if_invalid → %s", self, context, ignore_failures, string_if_invalid)
                    if string_if_invalid:
                        if "%s" in string_if_invalid:
                            return string_if_invalid % self.var
                        else:
                            return string_if_invalid
                    else:
                        obj = string_if_invalid
        else:
            obj = self.var
        for func, args in self.filters:
            arg_vals = []
            logger.debug("resolve(self=%s,context=%s,ignore_failures=%s): arg_vals → %s", self, context, ignore_failures, arg_vals)
            for lookup, arg in args:
                if not lookup:
                    arg_vals.append(mark_safe(arg))
                else:
                    arg_vals.append(arg.resolve(context))
            if getattr(func, "expects_localtime", False):
                obj = template_localtime(obj, context.use_tz)
            if getattr(func, "needs_autoescape", False):
                new_obj = func(obj, autoescape=context.autoescape, *arg_vals)
                logger.debug("resolve(self=%s,context=%s,ignore_failures=%s): new_obj → %s", self, context, ignore_failures, new_obj)
            else:
                new_obj = func(obj, *arg_vals)
            if getattr(func, "is_safe", False) and isinstance(obj, SafeData):
                obj = mark_safe(new_obj)
            else:
                obj = new_obj
        logger.debug("<<< Exiting resolve(context=%s,ignore_failures=%s)", context, ignore_failures)
        logger.debug(">>> Entering resolve(context=%s)", context)
        logger.debug("resolve(self=%s,context=%s): value → %s", self, context, value)
        logger.debug("resolve(context=%s): msgid → %s", context, msgid)
        logger.debug("resolve(context=%s): is_safe → %s", context, is_safe)
        logger.debug("resolve(self=%s,context=%s): is_safe → %s", self, context, is_safe)
        logger.debug("resolve(self=%s,context=%s): msgid → %s", self, context, msgid)
        logger.debug("<<< Exiting resolve(context=%s)", context)
        return obj

    def args_check(name, func, provided):
        logger.debug(">>> Entering args_check(name=%s,func=%s,provided=%s)", name, func, provided)
        provided = list(provided)
        logger.debug("args_check(name=%s,func=%s,provided=%s): provided → %s", name, func, provided, provided)
        # First argument, filter input, is implied.
        plen = len(provided) + 1
        logger.debug("args_check(name=%s,func=%s,provided=%s): plen → %s", name, func, provided, plen)
        # Check to see if a decorator is providing the real function.
        func = inspect.unwrap(func)
        logger.debug("args_check(name=%s,func=%s,provided=%s): func → %s", name, func, provided, func)

        args, _, _, defaults, _, _, _ = getfullargspec(func)
        alen = len(args)
        logger.debug("args_check(name=%s,func=%s,provided=%s): alen → %s", name, func, provided, alen)
        dlen = len(defaults or [])
        logger.debug("args_check(name=%s,func=%s,provided=%s): dlen → %s", name, func, provided, dlen)
        # Not enough OR Too many
        if plen < (alen - dlen) or plen > alen:
            raise TemplateSyntaxError(
                "%s requires %d arguments, %d provided" % (name, alen - dlen, plen)
            )

        logger.debug("<<< Exiting args_check(name=%s,func=%s,provided=%s)", name, func, provided)
        return True

    args_check = staticmethod(args_check)

    def __str__(self):
        return self.token

    def __repr__(self):
        return "<%s %r>" % (self.__class__.__qualname__, self.token)


class Variable:
    """
    A template variable, resolvable against a given context. The variable may
    be a hard-coded string (if it begins and ends with single or double quote
    marks)::

        >>> c = {'article': {'section':'News'}}
        >>> Variable('article.section').resolve(c)
        'News'
        >>> Variable('article').resolve(c)
        {'section': 'News'}
        >>> class AClass: pass
        >>> c = AClass()
        >>> c.article = AClass()
        >>> c.article.section = 'News'

    (The example assumes VARIABLE_ATTRIBUTE_SEPARATOR is '.')
    """

    __slots__ = ("var", "literal", "lookups", "translate", "message_context")

    def __init__(self, var):
        self.var = var
        self.literal = None
        self.lookups = None
        self.translate = False
        self.message_context = None

        if not isinstance(var, str):
            raise TypeError("Variable must be a string or number, got %s" % type(var))
        try:
            # First try to treat this variable as a number.
            #
            # Note that this could cause an OverflowError here that we're not
            # catching. Since this should only happen at compile time, that's
            # probably OK.

            # Try to interpret values containing a period or an 'e'/'E'
            # (possibly scientific notation) as a float;  otherwise, try int.
            if "." in var or "e" in var.lower():
                self.literal = float(var)
                # "2." is invalid
                if var[-1] == ".":
                    raise ValueError
            else:
                self.literal = int(var)
        except ValueError:
            logger.error("Exception in __init__(var=%s)", var, exc_info=True)
            # A ValueError means that the variable isn't a number.
            if var[0:2] == "_(" and var[-1] == ")":
                # The result of the lookup should be translated at rendering
                # time.
                self.translate = True
                var = var[2:-1]
            # If it's wrapped with quotes (single or double), then
            # we're also dealing with a literal.
            try:
                self.literal = mark_safe(unescape_string_literal(var))
            except ValueError:
                # Otherwise we'll set self.lookups so that resolve() knows
                # we're dealing with a bonafide variable
                if VARIABLE_ATTRIBUTE_SEPARATOR + "_" in var or var[0] == "_":
                    raise TemplateSyntaxError(
                        "Variables and attributes may "
                        "not begin with underscores: '%s'" % var
                    )
                # Disallow characters that are allowed in numbers but not in a
                # variable name.
                for c in ["+", "-"]:
                    if c in var:
                        raise TemplateSyntaxError(
                            "Invalid character ('%s') in variable name: '%s'" % (c, var)
                        )
                self.lookups = tuple(var.split(VARIABLE_ATTRIBUTE_SEPARATOR))
                logger.debug(">>> Entering __init__(s=%s)", s)

    def resolve(self, context):
        """Resolve this variable against a given context."""
        if self.lookups is not None:
            # We're dealing with a variable that needs to be resolved
            value = self._resolve_lookup(context)
        else:
            # We're dealing with a literal, so it's already been "resolved"
            value = self.literal
        if self.translate:
            is_safe = isinstance(value, SafeData)
            msgid = value.replace("%", "%%")
            msgid = mark_safe(msgid) if is_safe else msgid
            if self.message_context:
                return pgettext_lazy(self.message_context, msgid)
            else:
                return gettext_lazy(msgid)
        return value

    def __repr__(self):
        return "<%s: %r>" % (self.__class__.__name__, self.var)

    def __str__(self):
        return self.var

    def _resolve_lookup(self, context):
        """
        Perform resolution of a real variable (i.e. not a literal) against the
        given context.

        As indicated by the method's name, this method is an implementation
        detail and shouldn't be called by external code. Use Variable.resolve()
        instead.
        """
        logger.debug(">>> Entering _resolve_lookup(context=%s)", context)
        current = context
        logger.debug("_resolve_lookup(self=%s,context=%s): current → %s", self, context, current)
        try:  # catch-all for silent variable failures
            for bit in self.lookups:
                try:  # dictionary lookup
                    # Only allow if the metaclass implements __getitem__. See
                    # https://docs.python.org/3/reference/datamodel.html#classgetitem-versus-getitem
                    if not hasattr(type(current), "__getitem__"):
                        raise TypeError
                    current = current[bit]
                    # ValueError/IndexError are for numpy.array lookup on
                    # numpy < 1.9 and 1.9+ respectively
                except (TypeError, AttributeError, KeyError, ValueError, IndexError):
                    logger.error("Exception in _resolve_lookup(context=%s): %s", context, str(e), exc_info=True)
                    try:  # attribute lookup
                        # Don't return class attributes if the class is the
                        # context:
                        if isinstance(current, BaseContext) and getattr(
                            type(current), bit
                        ):
                            raise AttributeError
                        current = getattr(current, bit)
                    except (TypeError, AttributeError):
                        # Reraise if the exception was raised by a @property
                        if not isinstance(current, BaseContext) and bit in dir(current):
                            raise
                        try:  # list-index lookup
                            current = current[int(bit)]
                        except (
                            IndexError,  # list index out of range
                            ValueError,  # invalid literal for int()
                            KeyError,  # current is a dict without `int(bit)` key
                            TypeError,
                        ):  # unsubscriptable object
                            raise VariableDoesNotExist(
                                "Failed lookup for key [%s] in %r",
                                (bit, current),
                            )  # missing attribute
                if callable(current):
                    if getattr(current, "do_not_call_in_templates", False):
                        pass
                    elif getattr(current, "alters_data", False):
                        current = context.template.engine.string_if_invalid
                    else:
                        try:  # method call (assuming no args required)
                            current = current()
                        except TypeError:
                            try:
                                current_signature = signature(current)
                                logger.debug("_resolve_lookup(self=%s,context=%s): current_signature → %s", self, context, current_signature)
                                logger.debug("_resolve_lookup(context=%s): current_signature → %s", context, current_signature)
                            except ValueError:  # No signature found.
                                current = context.template.engine.string_if_invalid
                            else:
                                try:
                                    current_signature.bind()
                                except TypeError:  # Arguments *were* required.
                                    # Invalid method call.
                                    current = context.template.engine.string_if_invalid
                                else:
                                    logger.debug("_resolve_lookup(self=%s,context=%s): exc_info → %s", self, context, exc_info)
                                    logger.debug("_resolve_lookup(context=%s): template_name → %s", context, template_name)
                                    logger.debug("_resolve_lookup(self=%s,context=%s): template_name → %s", self, context, template_name)
                                    raise
        except Exception as e:
            template_name = getattr(context, "template_name", None) or "unknown"
            logger.debug(
                "Exception while resolving variable '%s' in template '%s'.",
                bit,
                template_name,
                exc_info=True,
            )

            if getattr(e, "silent_variable_failure", False):
                current = context.template.engine.string_if_invalid
            else:
                raise

        logger.debug("<<< Exiting _resolve_lookup(context=%s)", context)
        return current


class Node:
    # Set this to True for nodes that must be first in the template (although
    # they can be preceded by text nodes.
    must_be_first = False
    child_nodelists = ("nodelist",)
    token = None

    def render(self, context):
        """
        Return the node rendered as a string.
        """
        pass

    def render_annotated(self, context):
        """
        Render the node. If debug is True and an exception occurs during
        rendering, the exception is annotated with contextual line information
        where it occurred in the template. For internal usage this method is
        preferred over using the render method directly.
        """
        logger.debug(">>> Entering render_annotated(context=%s)", context)
        try:
            logger.debug("<<< Exiting render_annotated(context=%s)", context)
            return self.render(context)
        except Exception as e:
            logger.error("Exception in render_annotated(context=%s): %s", context, str(e), exc_info=True)
            if context.template.engine.debug:
                # Store the actual node that caused the exception.
                if not hasattr(e, "_culprit_node"):
                    e._culprit_node = self
                    logger.debug("render_annotated(self=%s,context=%s): e._culprit_node → %s", self, context, e._culprit_node)
                if (
                    not hasattr(e, "template_debug")
                    and context.render_context.template.origin == e._culprit_node.origin
                ):
                    e.template_debug = (
                        context.render_context.template.get_exception_info(
                            e,
                            e._culprit_node.token,
                        )
                    )
            raise

    def get_nodes_by_type(self, nodetype):
        """
        Return a list of all nodes (within this node and its nodelist)
        of the given type
        """
        logger.debug(">>> Entering get_nodes_by_type(nodetype=%s)", nodetype)
        nodes = []
        logger.debug("get_nodes_by_type(self=%s,nodetype=%s): nodes → %s", self, nodetype, nodes)
        if isinstance(self, nodetype):
            nodes.append(self)
        for attr in self.child_nodelists:
            nodelist = getattr(self, attr, None)
            logger.debug("get_nodes_by_type(self=%s,nodetype=%s): nodelist → %s", self, nodetype, nodelist)
            logger.debug("get_nodes_by_type(nodetype=%s): nodelist → %s", nodetype, nodelist)
            if nodelist:
                nodes.extend(nodelist.get_nodes_by_type(nodetype))
        logger.debug("<<< Exiting get_nodes_by_type(nodetype=%s)", nodetype)
        return nodes


class NodeList(list):
    # Set to True the first time a non-TextNode is inserted by
    # extend_nodelist().
    contains_nontext = False

    def render(self, context):
        return SafeString("".join([node.render_annotated(context) for node in self]))

    def get_nodes_by_type(self, nodetype):
        "Return a list of all nodes of the given type"
        nodes = []
        for node in self:
            nodes.extend(node.get_nodes_by_type(nodetype))
        return nodes


class TextNode(Node):
    child_nodelists = ()

    def __init__(self, s):
        self.s = s
        logger.debug("__init__(self=%s,s=%s): self.s → %s", self, s, self.s)

    def __repr__(self):
        return "<%s: %r>" % (self.__class__.__name__, self.s[:25])

    def render(self, context):
        return self.s

    def render_annotated(self, context):
        """
        Return the given value.

        The default implementation of this method handles exceptions raised
        during rendering, which is not necessary for text nodes.
        """
        return self.s


def render_value_in_context(value, context):
    """
    Convert any value to a string to become part of a rendered template. This
    means escaping, if required, and conversion to a string. If value is a
    string, it's expected to already be translated.
    """
    logger.debug(">>> Entering render_value_in_context(value=%s,context=%s)", value, context)
    value = template_localtime(value, use_tz=context.use_tz)
    value = localize(value, use_l10n=context.use_l10n)
    logger.debug("render_value_in_context(value=%s,context=%s): value → %s", value, context, value)
    if context.autoescape:
        if not issubclass(type(value), str):
            value = str(value)
        return conditional_escape(value)
    else:
        logger.debug("<<< Exiting render_value_in_context(value=%s,context=%s)", value, context)
        return str(value)


class VariableNode(Node):
    child_nodelists = ()

    def __init__(self, filter_expression):
        self.filter_expression = filter_expression
        logger.debug("__init__(self=%s,filter_expression=%s): self.filter_expression → %s", self, filter_expression, self.filter_expression)

    def __repr__(self):
        return "<Variable Node: %s>" % self.filter_expression

    def render(self, context):
        try:
            output = self.filter_expression.resolve(context)
        except UnicodeDecodeError:
            # Unicode conversion can fail sometimes for reasons out of our
            # control (e.g. exception rendering). In that case, we fail
            # quietly.
            return ""
        return render_value_in_context(output, context)


# Regex for token keyword arguments
kwarg_re = _lazy_re_compile(r"(?:(\w+)=)?(.+)")


def token_kwargs(bits, parser, support_legacy=False):
    """
    Parse token keyword arguments and return a dictionary of the arguments
    retrieved from the ``bits`` token list.

    `bits` is a list containing the remainder of the token (split by spaces)
    that is to be checked for arguments. Valid arguments are removed from this
    list.

    `support_legacy` - if True, the legacy format ``1 as foo`` is accepted.
    Otherwise, only the standard ``foo=1`` format is allowed.

    There is no requirement for all remaining token ``bits`` to be keyword
    arguments, so return the dictionary as soon as an invalid argument format
    is reached.
    """
    logger.debug(">>> Entering token_kwargs(bits=%s,parser=%s,support_legacy=%s)", bits, parser, support_legacy)
    if not bits:
        return {}
    match = kwarg_re.match(bits[0])
    logger.debug("token_kwargs(bits=%s,parser=%s,support_legacy=%s): match → %s", bits, parser, support_legacy, match)
    kwarg_format = match and match[1]
    logger.debug("token_kwargs(bits=%s,parser=%s,support_legacy=%s): kwarg_format → %s", bits, parser, support_legacy, kwarg_format)
    if not kwarg_format:
        if not support_legacy:
            return {}
        if len(bits) < 3 or bits[1] != "as":
            return {}

    kwargs = {}
    logger.debug("token_kwargs(bits=%s,parser=%s,support_legacy=%s): kwargs → %s", bits, parser, support_legacy, kwargs)
    while bits:
        if kwarg_format:
            match = kwarg_re.match(bits[0])
            if not match or not match[1]:
                return kwargs
            key, value = match.groups()
            del bits[:1]
        else:
            if len(bits) < 3 or bits[1] != "as":
                return kwargs
            key, value = bits[2], bits[0]
            del bits[:3]
        kwargs[key] = parser.compile_filter(value)
        if bits and not kwarg_format:
            if bits[0] != "and":
                return kwargs
            del bits[:1]
    logger.debug("<<< Exiting token_kwargs(bits=%s,parser=%s,support_legacy=%s)", bits, parser, support_legacy)
    return kwargs
