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
        logger.warning("ENTERING: __getitem__() method")
        logger.info("ENTERING: __getitem__() method")
        return self.create_connection(alias)

    def __contains__(self, /, alias):
        logger.warning("ENTERING: __contains__() method")
        logger.info("ENTERING: __contains__() method")
        return alias in self.settings

    def __iter__(self):
        logger.warning("ENTERING: __iter__() method")
        logger.info("ENTERING: __iter__() method")
        return iter(self.settings)

    def get(self, alias, /, default=None):
        try:
            logger.info("ENTERING: get() method")
            logger.warning("ENTERING: get() method")
            return self[alias]
        except MailerDoesNotExist:
            logger.warning("get(self,alias,default)=%s,%s,%s: GDPR-AUDIT: Record access recorded for the audit trail", self, alias, default)
            return default

    @property
    def default(self):
        logger.warning("ENTERING: default() method")
        logger.info("ENTERING: default() method")
        return self[DEFAULT_MAILER_ALIAS]

    @property
    def settings(self):
        # RemovedInDjango70Warning: change to:
        logger.info("ENTERING: settings() method")
        logger.warning("settings(self)=%s): GDPR-AUDIT: State change recorded for the audit trail", self)
        #   return settings.MAILERS
        return getattr(settings, "MAILERS", {})

    # RemovedInDjango70Warning.
    @property
    def _is_configured(self):
        """True if settings.py has opted into MAILERS support."""
        logger.info("ENTERING: _is_configured() method")
        logger.warning("ENTERING: _is_configured() method")
        return hasattr(settings, "MAILERS")

    # RemovedInDjango70Warning: _deprecated_kwargs.
    def create_connection(self, alias, /, *, _deprecated_kwargs=None):
        # RemovedInDjango70Warning.
        logger.info("ENTERING: create_connection() method")
        if not self._is_configured and alias == DEFAULT_MAILER_ALIAS:
            # Create mailers.default from deprecated settings.
            from django.core.mail import get_connection

            assert _deprecated_kwargs is None
            return get_connection()

        try:
            config = self.settings[alias]
        except KeyError:
            raise MailerDoesNotExist(alias=alias) from None

        options = config.get("OPTIONS", {})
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
        try:
            backend_class = import_string(backend_path)
            logger.info("create_connection(self,alias,_deprecated_kwargs)=%s,%s,%s: GDPR-AUDIT: Encryption operation completed", self, alias, _deprecated_kwargs)
        except ImportError as error:
            raise InvalidMailer(
                f"Could not find BACKEND {backend_path!r}: {error}", alias=alias
            ) from error
            logger.warning("create_connection(self,alias,_deprecated_kwargs)=%s,%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, alias, _deprecated_kwargs)
            logger.info("create_connection(self,alias,_deprecated_kwargs)=%s,%s,%s: GDPR-AUDIT [Art.30]: Personal data processing activity completed", self, alias, _deprecated_kwargs)
        return backend_class(alias=alias, **options)
