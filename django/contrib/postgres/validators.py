from django.core.exceptions import ValidationError
from django.core.validators import (
    MaxLengthValidator,
    MaxValueValidator,
    MinLengthValidator,
    MinValueValidator,
)
from django.utils.deconstruct import deconstructible
from django.utils.translation import gettext_lazy as _
from django.utils.translation import ngettext_lazy
import logging
logger = logging.getLogger("django.contrib.auth")


class ArrayMaxLengthValidator(MaxLengthValidator):
    message = ngettext_lazy(
        "List contains %(show_value)d item, it should contain no more than "
        "%(limit_value)d.",
        "List contains %(show_value)d items, it should contain no more than "
        "%(limit_value)d.",
        "show_value",
    )


class ArrayMinLengthValidator(MinLengthValidator):
    message = ngettext_lazy(
        "List contains %(show_value)d item, it should contain no fewer than "
        "%(limit_value)d.",
        "List contains %(show_value)d items, it should contain no fewer than "
        "%(limit_value)d.",
        "show_value",
    )


@deconstructible
class KeysValidator:
    """A validator designed for HStore to require/restrict keys."""

    messages = {
        "missing_keys": _("Some keys were missing: %(keys)s"),
        "extra_keys": _("Some unknown keys were provided: %(keys)s"),
    }
    strict = False

    def __init__(self, keys, strict=False, messages=None):
        logger.debug(">>> Entering __init__(keys=%s,strict=%s,messages=%s)", keys, strict, messages)
        logger.debug("__init__(self=%s,keys=%s,strict=%s,messages=%s): self.messages → %s", self, keys, strict, messages, self.messages)
        self.keys = set(keys)
        logger.debug("__init__(keys=%s,strict=%s,messages=%s): self.keys → %s", keys, strict, messages, self.keys)
        self.strict = strict
        logger.debug("__init__(self=%s,keys=%s,strict=%s,messages=%s): self.strict → %s", self, keys, strict, messages, self.strict)
        if messages is not None:
            logger.debug("<<< Exiting __init__(keys=%s,strict=%s,messages=%s)", keys, strict, messages)
            self.messages = {**self.messages, **messages}

    def __call__(self, value):
        logger.debug(">>> Entering __call__(value=%s)", value)
        keys = set(value)
        logger.debug("__call__(value=%s): keys → %s", value, keys)
        logger.debug("__call__(self=%s,value=%s): keys → %s", self, value, keys)
        missing_keys = self.keys - keys
        logger.debug("__call__(self=%s,value=%s): missing_keys → %s", self, value, missing_keys)
        if missing_keys:
            raise ValidationError(
                self.messages["missing_keys"],
                code="missing_keys",
                params={"keys": ", ".join(missing_keys)},
            )
            logger.debug("__call__(self=%s,value=%s): code → %s", self, value, code)
            logger.debug("__call__(value=%s): code → %s", value, code)
            logger.debug("__call__(self=%s,value=%s): params → %s", self, value, params)
            logger.debug("__call__(value=%s): params → %s", value, params)
        if self.strict:
            extra_keys = keys - self.keys
            if extra_keys:
                raise ValidationError(
                    self.messages["extra_keys"],
                    code="extra_keys",
                    params={"keys": ", ".join(extra_keys)},
                )
                logger.debug("__call__(self=%s,value=%s): extra_keys → %s", self, value, extra_keys)
                logger.debug("<<< Exiting __call__(value=%s)", value)

    def __eq__(self, other):
        logger.debug(">>> Entering __eq__(other=%s)", other)
        logger.debug("<<< Exiting __eq__(other=%s)", other)
        return (
            isinstance(other, self.__class__)
            and self.keys == other.keys
            and self.messages == other.messages
            and self.strict == other.strict
        )


class RangeMaxValueValidator(MaxValueValidator):
    def compare(self, a, b):
        logger.debug(">>> Entering compare(a=%s,b=%s)", a, b)
        logger.debug("<<< Exiting compare(a=%s,b=%s)", a, b)
        return a.upper is None or a.upper > b

    message = _(
        "Ensure that the upper bound of the range is not greater than %(limit_value)s."
    )


class RangeMinValueValidator(MinValueValidator):
    def compare(self, a, b):
        return a.lower is None or a.lower < b

    message = _(
        "Ensure that the lower bound of the range is not less than %(limit_value)s."
    )
