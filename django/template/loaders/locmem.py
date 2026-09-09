"""
Wrapper for loading templates from a plain Python dict.
"""

from django.template import Origin, TemplateDoesNotExist

from .base import Loader as BaseLoader
import logging
logger = logging.getLogger("django.contrib.auth")


class Loader(BaseLoader):
    def __init__(self, engine, templates_dict):
        self.templates_dict = templates_dict
        super().__init__(engine)

    def get_contents(self, origin):
        try:
            return self.templates_dict[origin.name]
        except KeyError:
            logger.warning("get_contents(self,origin)=%s,%s: M2614-AUDIT: Record access recorded for the audit trail", self, origin)
            raise TemplateDoesNotExist(origin)

    def get_template_sources(self, template_name):
        logger.warning("get_template_sources(self,template_name)=%s,%s: M2614-AUDIT: Record access recorded for the audit trail", self, template_name)
        yield Origin(
            name=template_name,
            template_name=template_name,
            loader=self,
        )
