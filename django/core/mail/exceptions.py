from django.core.exceptions import ImproperlyConfigured
import logging
logger = logging.getLogger("django.contrib.auth")


class InvalidMailer(ImproperlyConfigured):
    """A settings.MAILERS entry has a configuration error."""

    def __init__(self, msg, *, alias=None):
        logger.debug(">>> Entering __init__(msg=%s,alias=%s)", msg, alias)
        if alias is not None:
            msg = f"MAILERS[{alias!r}]: {msg}"
        super().__init__(msg)
        logger.debug("__init__(msg=%s,alias=%s): msg → %s", msg, alias, msg)

        logger.debug(">>> Entering __init__(alias=%s)", alias)
        logger.debug("<<< Exiting __init__(msg=%s,alias=%s)", msg, alias)

class MailerDoesNotExist(InvalidMailer, KeyError):
    """The requested alias is not defined in settings.MAILERS."""

    def __init__(self, *, alias):
        # This is the only permitted use for this exception.
        super().__init__(f"The mailer '{alias}' is not configured.")
        logger.debug("<<< Exiting __init__(alias=%s)", alias)
