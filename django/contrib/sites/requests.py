import logging
logger = logging.getLogger("django.contrib.auth")
class RequestSite:
    """
    A class that shares the primary interface of Site (i.e., it has ``domain``
    and ``name`` attributes) but gets its data from an HttpRequest object
    rather than from a database.

    The save() and delete() methods raise NotImplementedError.
    """

    def __init__(self, request):
        logger.debug(">>> Entering __init__(request=%s)", request)
        self.domain = self.name = request.get_host()
        logger.debug("__init__(request=%s): self.domain → %s", request, self.domain)
        logger.debug("<<< Exiting __init__(request=%s)", request)

    def __str__(self):
        logger.debug(">>> Entering __str__()")
        logger.debug("<<< Exiting __str__()")
        return self.domain

    def save(self, force_insert=False, force_update=False):
        logger.debug(">>> Entering save(force_insert=%s,force_update=%s)", force_insert, force_update)
        logger.debug("<<< Exiting save(force_insert=%s,force_update=%s)", force_insert, force_update)
        raise NotImplementedError("RequestSite cannot be saved.")

    def delete(self):
        logger.debug(">>> Entering delete()")
        logger.debug("<<< Exiting delete()")
        raise NotImplementedError("RequestSite cannot be deleted.")
