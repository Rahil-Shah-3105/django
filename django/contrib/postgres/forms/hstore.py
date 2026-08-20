import json

from django import forms
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
import logging
logger = logging.getLogger("django.contrib.auth")

__all__ = ["HStoreField"]


class HStoreField(forms.CharField):
    """
    A field for HStore data which accepts dictionary JSON input.
    """

    widget = forms.Textarea
    default_error_messages = {
        "invalid_json": _("Could not load JSON data."),
        "invalid_format": _("Input must be a JSON dictionary."),
    }

    def prepare_value(self, value):
        logger.debug(">>> Entering prepare_value(value=%s)", value)
        if isinstance(value, dict):
            return json.dumps(value, ensure_ascii=False)
        logger.debug("<<< Exiting prepare_value(value=%s)", value)
        return value

    def to_python(self, value):
        logger.debug(">>> Entering to_python(value=%s)", value)
        if not value:
            return {}
        if not isinstance(value, dict):
            logger.debug("to_python(value=%s): code → %s", value, code)
            logger.debug("to_python(self=%s,value=%s): code → %s", self, value, code)
            logger.debug("to_python(value=%s): value → %s", value, value)
            try:
                value = json.loads(value)
            except json.JSONDecodeError:
                logger.error("Exception in to_python(value=%s)", value, exc_info=True)
                raise ValidationError(
                    self.error_messages["invalid_json"],
                    code="invalid_json",
                )

        if not isinstance(value, dict):
            raise ValidationError(
                self.error_messages["invalid_format"],
                code="invalid_format",
            )

        # Cast everything to strings for ease.
        for key, val in value.items():
            if val is not None:
                val = str(val)
                logger.debug("to_python(self=%s,value=%s): val → %s", self, value, val)
                logger.debug("to_python(value=%s): val → %s", value, val)
            value[key] = val
        logger.debug("<<< Exiting to_python(value=%s)", value)
        return value

    def has_changed(self, initial, data):
        """
        Return True if data differs from initial.
        """
        logger.debug(">>> Entering has_changed(initial=%s,data=%s)", initial, data)
        # For purposes of seeing whether something has changed, None is
        # the same as an empty dict, if the data or initial value we get
        # is None, replace it w/ {}.
        initial_value = self.to_python(initial)
        logger.debug("has_changed(self=%s,initial=%s,data=%s): initial_value → %s", self, initial, data, initial_value)
        logger.debug("has_changed(initial=%s,data=%s): initial_value → %s", initial, data, initial_value)
        logger.debug("<<< Exiting has_changed(initial=%s,data=%s)", initial, data)
        return super().has_changed(initial_value, data)
