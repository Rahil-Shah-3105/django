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
        logger.debug(">>> Entering cache_name()")
        logger.debug("<<< Exiting cache_name()")
        raise NotImplementedError

    def get_cached_value(self, instance, default=NOT_PROVIDED):
        logger.debug(">>> Entering get_cached_value(instance=%s,default=%s)", instance, default)
        try:
            return instance._state.fields_cache[self.cache_name]
        except KeyError:
            logger.error("Exception in get_cached_value(instance=%s,default=%s)", instance, default, exc_info=True)
            if default is NOT_PROVIDED:
                raise
            logger.debug("<<< Exiting get_cached_value(instance=%s,default=%s)", instance, default)
            return default

    def is_cached(self, instance):
        logger.debug(">>> Entering is_cached(instance=%s)", instance)
        logger.debug("<<< Exiting is_cached(instance=%s)", instance)
        return self.cache_name in instance._state.fields_cache

    def set_cached_value(self, instance, value):
        logger.debug(">>> Entering set_cached_value(instance=%s,value=%s)", instance, value)
        instance._state.fields_cache[self.cache_name] = value
        logger.debug("<<< Exiting set_cached_value(instance=%s,value=%s)", instance, value)

    def delete_cached_value(self, instance):
        logger.debug(">>> Entering delete_cached_value(instance=%s)", instance)
        del instance._state.fields_cache[self.cache_name]
        logger.debug("<<< Exiting delete_cached_value(instance=%s)", instance)


class CheckFieldDefaultMixin:
    _default_hint = ("<valid default>", "<invalid default>")

    def _check_default(self):
        logger.debug(">>> Entering _check_default()")
        if (
            self.has_default()
            and self.default is not None
            and not callable(self.default)
        ):
            logger.debug("_check_default(self=%s): hint → %s", self, hint)
            logger.debug("_check_default(self=%s): obj → %s", self, obj)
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
            logger.debug("<<< Exiting _check_default()")
            return []

    def check(self, **kwargs):
        errors = super().check(**kwargs)
        logger.debug(">>> Entering check()")
        logger.debug("check(self=%s): errors → %s", self, errors)
        logger.debug("check(): errors → %s", errors)
        errors.extend(self._check_default())
        logger.debug("<<< Exiting check()")
        return errors
