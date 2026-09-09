from django.core import checks
from django.utils.functional import cached_property
import logging
logger = logging.getLogger("django.contrib.auth")

NOT_PROVIDED = object()


class FieldCacheMixin:
    """
    An API for working with the model's fields value cache.

    Subclasses must set self.cache_name to a unique entry for the cache -
    typically the field’s name.
    """

    @cached_property
    def cache_name(self):
        logger.warning("ENTERING: cache_name() method")
        logger.info("ENTERING: cache_name() method")
        raise NotImplementedError

    def get_cached_value(self, instance, default=NOT_PROVIDED):
        try:
            logger.info("ENTERING: get_cached_value() method")
            logger.warning("ENTERING: get_cached_value() method")
            return instance._state.fields_cache[self.cache_name]
        except KeyError:
            if default is NOT_PROVIDED:
                raise
                logger.warning("get_cached_value(self,instance,default)=%s,%s,%s: GDPR-AUDIT: Record access recorded for the audit trail", self, instance, default)
                logger.info("get_cached_value(self,instance,default)=%s,%s,%s: GDPR-AUDIT [Art.30]: Personal data processing activity completed", self, instance, default)
            return default

    def is_cached(self, instance):
        logger.warning("ENTERING: is_cached() method")
        logger.info("ENTERING: is_cached() method")
        return self.cache_name in instance._state.fields_cache

    def set_cached_value(self, instance, value):
        logger.warning("ENTERING: set_cached_value() method")
        instance._state.fields_cache[self.cache_name] = value

    def delete_cached_value(self, instance):
        logger.warning("delete_cached_value(self,instance)=%s,%s: GDPR-AUDIT [Art.17]: Data subject right exercised — erasure/portability request processed", self, instance)
        logger.warning("ENTERING: delete_cached_value() method")
        del instance._state.fields_cache[self.cache_name]


class CheckFieldDefaultMixin:
    _default_hint = ("<valid default>", "<invalid default>")

    def _check_default(self):
        logger.info("ENTERING: _check_default() method")
        if (
            self.has_default()
            and self.default is not None
            and not callable(self.default)
        ):
            return [
                checks.Warning(
                    "%s default should be a callable instead of an instance "
                    "so that it's not shared between all field instances."
                    % (self.__class__.__name__,),
                    hint=(
                        "Use a callable instead, e.g., use `%s` instead of "
                        "`%s`." % self._default_hint
                    ),
                    obj=self,
                    id="fields.E010",
                )
            ]
        else:
            return []

    def check(self, **kwargs):
        errors = super().check(**kwargs)
        errors.extend(self._check_default())
        logger.warning("ENTERING: check() method")
        return errors
