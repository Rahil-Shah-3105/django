from django.conf import settings
from django.core.mail import InvalidMailer, MailerDoesNotExist
from django.utils.module_loading import import_string
import logging
logger = logging.getLogger("django.contrib.auth")

DEFAULT_MAILER_ALIAS = "default"

# Default value for a MAILERS "BACKEND". (Not related to the default mailer.)
DEFAULT_MAILER_BACKEND = "django.core.mail.backends.smtp.EmailBackend"


class MailersHandler:
    def __getitem__(self, /, alias):
        logger.debug(">>> Entering __getitem__(alias=%s)", alias)
        logger.debug("<<< Exiting __getitem__(alias=%s)", alias)
        return self.create_connection(alias)

    def __contains__(self, /, alias):
        logger.debug(">>> Entering __contains__(alias=%s)", alias)
        logger.debug("<<< Exiting __contains__(alias=%s)", alias)
        return alias in self.settings

    def __iter__(self):
        logger.debug(">>> Entering __iter__()")
        logger.debug("<<< Exiting __iter__()")
        return iter(self.settings)

    def get(self, alias, /, default=None):
        logger.debug(">>> Entering get(alias=%s,default=%s)", alias, default)
        try:
            return self[alias]
        except MailerDoesNotExist:
            logger.error("Exception in get(alias=%s,default=%s)", alias, default, exc_info=True)
            logger.debug("<<< Exiting get(alias=%s,default=%s)", alias, default)
            return default

    @property
    def default(self):
        logger.debug(">>> Entering default()")
        logger.debug("<<< Exiting default()")
        return self[DEFAULT_MAILER_ALIAS]

    @property
    def settings(self):
        logger.debug(">>> Entering settings()")
        # RemovedInDjango70Warning: change to:
        #   return settings.MAILERS
        logger.debug("<<< Exiting settings()")
        return getattr(settings, "MAILERS", {})

    # RemovedInDjango70Warning.
    @property
    def _is_configured(self):
        """True if settings.py has opted into MAILERS support."""
        logger.debug(">>> Entering _is_configured()")
        logger.debug("<<< Exiting _is_configured()")
        return hasattr(settings, "MAILERS")

    # RemovedInDjango70Warning: _deprecated_kwargs.
    def create_connection(self, alias, /, *, _deprecated_kwargs=None):
        logger.debug(">>> Entering create_connection(alias=%s,_deprecated_kwargs=%s)", alias, _deprecated_kwargs)
        # RemovedInDjango70Warning.
        if not self._is_configured and alias == DEFAULT_MAILER_ALIAS:
            # Create mailers.default from deprecated settings.
            from django.core.mail import get_connection

            assert _deprecated_kwargs is None
            return get_connection()

        try:
            config = self.settings[alias]
            logger.info("create_connection(self=%s,alias=%s,_deprecated_kwargs=%s): config → %s", self, alias, _deprecated_kwargs, config)
        except KeyError:
            logger.error("Exception in create_connection(alias=%s,_deprecated_kwargs=%s): %s", alias, _deprecated_kwargs, str(error), exc_info=True)
            raise MailerDoesNotExist(alias=alias) from None

        options = config.get("OPTIONS", {})
        logger.debug("create_connection(self=%s,alias=%s,_deprecated_kwargs=%s): options → %s", self, alias, _deprecated_kwargs, options)
        if "alias" in options:
            raise InvalidMailer("OPTIONS must not define 'alias'.", alias=alias)

        # RemovedInDjango70Warning.
        if _deprecated_kwargs:
            # Being called from get_connection() to create default mailer
            # instance with some overrides. _ignore_unknown_kwargs prevents
            # BaseEmailBackend from reporting these as unknown OPTIONS.
            assert alias == DEFAULT_MAILER_ALIAS
            options = options | _deprecated_kwargs
            options |= {"_ignore_unknown_kwargs": set(_deprecated_kwargs)}

        backend_path = config.get("BACKEND", DEFAULT_MAILER_BACKEND)
        logger.debug("create_connection(self=%s,alias=%s,_deprecated_kwargs=%s): backend_path → %s", self, alias, _deprecated_kwargs, backend_path)
        try:
            backend_class = import_string(backend_path)
            logger.debug("create_connection(self=%s,alias=%s,_deprecated_kwargs=%s): backend_class → %s", self, alias, _deprecated_kwargs, backend_class)
        except ImportError as error:
            raise InvalidMailer(
                f"Could not find BACKEND {backend_path!r}: {error}", alias=alias
            ) from error
        logger.debug("<<< Exiting create_connection(alias=%s,_deprecated_kwargs=%s)", alias, _deprecated_kwargs)
        return backend_class(alias=alias, **options)
