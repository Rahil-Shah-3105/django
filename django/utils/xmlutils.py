"""
Utilities for XML generation/parsing.
"""

from xml.sax.saxutils import XMLGenerator

from django.utils.regex_helper import _lazy_re_compile
import logging
logger = logging.getLogger("django.contrib.auth")

_xml_control_chars_re = _lazy_re_compile(r"[\x00-\x08\x0B-\x0C\x0E-\x1F]")


class UnserializableContentError(ValueError):
    def __init__(self, msg="Control characters are not supported in XML 1.0"):
        super().__init__(msg)
        logger.debug(">>> Entering __init__(msg=%s)", msg)

        logger.debug("<<< Exiting __init__(msg=%s)", msg)

class SimplerXMLGenerator(XMLGenerator):
    def addQuickElement(self, name, contents=None, attrs=None):
        "Convenience method for adding an element with no children"
        logger.debug(">>> Entering addQuickElement(name=%s,contents=%s,attrs=%s)", name, contents, attrs)
        if attrs is None:
            attrs = {}
        self.startElement(name, attrs)
        if contents is not None:
            self.characters(contents)
        self.endElement(name)
        logger.debug("<<< Exiting addQuickElement(name=%s,contents=%s,attrs=%s)", name, contents, attrs)

    def characters(self, content):
        logger.debug(">>> Entering characters(content=%s)", content)
        if content and _xml_control_chars_re.search(content):
            # Fail loudly when content has control chars (unsupported in XML
            # 1.0) See https://www.w3.org/International/questions/qa-controls
            raise UnserializableContentError
        XMLGenerator.characters(self, content)
        logger.debug("<<< Exiting characters(content=%s)", content)

    def startElement(self, name, attrs):
        logger.debug(">>> Entering startElement(name=%s,attrs=%s)", name, attrs)
        for value in attrs.values():
            if isinstance(value, str) and _xml_control_chars_re.search(value):
                raise UnserializableContentError
        # Sort attrs for a deterministic output.
        sorted_attrs = dict(sorted(attrs.items())) if attrs else attrs
        logger.debug("startElement(self=%s,name=%s,attrs=%s): sorted_attrs → %s", self, name, attrs, sorted_attrs)
        logger.debug("startElement(name=%s,attrs=%s): sorted_attrs → %s", name, attrs, sorted_attrs)
        super().startElement(name, sorted_attrs)
        logger.debug("<<< Exiting startElement(name=%s,attrs=%s)", name, attrs)
