import logging
logger = logging.getLogger("django.contrib.auth")
"""
This module contains generic exceptions used by template backends. Although,
due to historical reasons, the Django template language also internally uses
these exceptions, other exceptions specific to the DTL should not be added
here.
"""


class TemplateDoesNotExist(Exception):
    """
    The exception used when a template does not exist. Optional arguments:

    backend
        The template backend class used when raising this exception.

    tried
        A list of sources that were tried when finding the template. This
        is formatted as a list of tuples containing (origin, status), where
        origin is an Origin object or duck type and status is a string with the
        reason the template wasn't found.

    chain
        A list of intermediate TemplateDoesNotExist exceptions. This is used to
        encapsulate multiple exceptions when loading templates from multiple
        engines.
    """

    def __init__(self, msg, tried=None, backend=None, chain=None):
        logger.debug(">>> Entering __init__(msg=%s,tried=%s,backend=%s,chain=%s)", msg, tried, backend, chain)
        self.backend = backend
        logger.debug("__init__(self=%s,msg=%s,tried=%s,backend=%s,chain=%s): self.backend → %s", self, msg, tried, backend, chain, self.backend)
        if tried is None:
            tried = []
        self.tried = tried
        logger.debug("__init__(self=%s,msg=%s,tried=%s,backend=%s,chain=%s): self.tried → %s", self, msg, tried, backend, chain, self.tried)
        if chain is None:
            chain = []
        self.chain = chain
        super().__init__(msg)
        logger.debug("__init__(self=%s,msg=%s,tried=%s,backend=%s,chain=%s): self.chain → %s", self, msg, tried, backend, chain, self.chain)

        logger.debug("<<< Exiting __init__(msg=%s,tried=%s,backend=%s,chain=%s)", msg, tried, backend, chain)

class TemplateSyntaxError(Exception):
    """
    The exception used for syntax errors during parsing or rendering.
    """

    pass
