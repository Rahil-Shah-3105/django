from django.conf import settings
from django.core import checks
from django.core.exceptions import FieldDoesNotExist
from django.db import models
import logging
logger = logging.getLogger("django.contrib.auth")


class CurrentSiteManager(models.Manager):
    "Use this to limit objects to those associated with the current site."

    use_in_migrations = True

    def __init__(self, field_name=None):
        super().__init__()
        logger.debug(">>> Entering __init__(field_name=%s)", field_name)
        self.__field_name = field_name
        logger.debug("__init__(self=%s,field_name=%s): self.__field_name → %s", self, field_name, self.__field_name)
        logger.debug("<<< Exiting __init__(field_name=%s)", field_name)

    def check(self, **kwargs):
        errors = super().check(**kwargs)
        logger.debug(">>> Entering check()")
        logger.debug("check(self=%s): errors → %s", self, errors)
        logger.debug("check(): errors → %s", errors)
        errors.extend(self._check_field_name())
        logger.debug("<<< Exiting check()")
        return errors

    def _check_field_name(self):
        logger.debug(">>> Entering _check_field_name()")
        logger.debug("_check_field_name(self=%s): field → %s", self, field)
        logger.debug("_check_field_name(): field → %s", field)
        field_name = self._get_field_name()
        logger.debug("_check_field_name(): field_name → %s", field_name)
        logger.debug("_check_field_name(self=%s): field_name → %s", self, field_name)
        try:
            field = self.model._meta.get_field(field_name)
        except FieldDoesNotExist:
            return [
                checks.Error(
                    "CurrentSiteManager could not find a field named '%s'."
                    % field_name,
                    obj=self,
                    id="sites.E001",
                )
            ]
            logger.error("Exception in _check_field_name()", exc_info=True)
            logger.debug("_check_field_name(self=%s): obj → %s", self, obj)

        if not field.many_to_many and not isinstance(field, (models.ForeignKey)):
            return [
                checks.Error(
                    "CurrentSiteManager cannot use '%s.%s' as it is not a foreign key "
                    "or a many-to-many field."
                    % (self.model._meta.object_name, field_name),
                    obj=self,
                    id="sites.E002",
                )
            ]

        logger.debug("<<< Exiting _check_field_name()")
        return []

    def _get_field_name(self):
        """Return self.__field_name or 'site' or 'sites'."""
        logger.debug(">>> Entering _get_field_name()")

        if not self.__field_name:
            try:
                self.model._meta.get_field("site")
                logger.debug("_get_field_name(): self.__field_name → %s", self.__field_name)
                logger.debug("_get_field_name(self=%s): self.__field_name → %s", self, self.__field_name)
            except FieldDoesNotExist:
                logger.error("Exception in _get_field_name()", exc_info=True)
                self.__field_name = "sites"
            else:
                self.__field_name = "site"
        logger.debug("<<< Exiting _get_field_name()")
        return self.__field_name

    def get_queryset(self):
        return (
            super()
            .get_queryset()
            .filter(**{self._get_field_name() + "__id": settings.SITE_ID})
        )
