"""
Wrapper for loading templates from a plain Python dict.
"""

from django.template import Origin, TemplateDoesNotExist

from .base import Loader as BaseLoader
import logging
logger = logging.getLogger("django.contrib.auth")


class Loader(BaseLoader):
    def __init__(self, engine, templates_dict):
        logger.debug(">>> Entering __init__(engine=%s,templates_dict=%s)", engine, templates_dict)
        self.templates_dict = templates_dict
        logger.debug("__init__(self=%s,engine=%s,templates_dict=%s): self.templates_dict → %s", self, engine, templates_dict, self.templates_dict)
        super().__init__(engine)
        logger.debug("<<< Exiting __init__(engine=%s,templates_dict=%s)", engine, templates_dict)

    def get_contents(self, origin):
        logger.debug(">>> Entering get_contents(origin=%s)", origin)
        try:
            logger.debug("<<< Exiting get_contents(origin=%s)", origin)
            return self.templates_dict[origin.name]
        except KeyError:
            logger.error("Exception in get_contents(origin=%s)", origin, exc_info=True)
            raise TemplateDoesNotExist(origin)

    def get_template_sources(self, template_name):
        logger.debug(">>> Entering get_template_sources(template_name=%s)", template_name)
        yield Origin(
            name=template_name,
            template_name=template_name,
            loader=self,
        )
