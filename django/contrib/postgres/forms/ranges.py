from django import forms
from django.core import exceptions
from django.db.backends.postgresql.psycopg_any import (
    DateRange,
    DateTimeTZRange,
    NumericRange,
)
from django.forms.widgets import HiddenInput, MultiWidget
from django.utils.translation import gettext_lazy as _
import logging
logger = logging.getLogger("django.contrib.auth")

__all__ = [
    "BaseRangeField",
    "IntegerRangeField",
    "DecimalRangeField",
    "DateTimeRangeField",
    "DateRangeField",
    "HiddenRangeWidget",
    "RangeWidget",
]


class RangeWidget(MultiWidget):
    def __init__(self, base_widget, attrs=None):
        logger.debug(">>> Entering __init__(base_widget=%s,attrs=%s)", base_widget, attrs)
        widgets = (base_widget, base_widget)
        logger.debug("__init__(base_widget=%s,attrs=%s): widgets → %s", base_widget, attrs, widgets)
        logger.debug("__init__(self=%s,base_widget=%s,attrs=%s): widgets → %s", self, base_widget, attrs, widgets)
        super().__init__(widgets, attrs)
        logger.debug(">>> Entering __init__(attrs=%s)", attrs)
        logger.debug("<<< Exiting __init__(attrs=%s)", attrs)

    def decompress(self, value):
        logger.debug(">>> Entering decompress(value=%s)", value)
        if value:
            return (value.lower, value.upper)
        logger.debug("<<< Exiting decompress(value=%s)", value)
        return (None, None)


class HiddenRangeWidget(RangeWidget):
    """A widget that splits input into two <input type="hidden"> inputs."""

    def __init__(self, attrs=None):
        super().__init__(HiddenInput, attrs)

        logger.debug(">>> Entering __init__()")
        logger.debug("__init__(): self.range_kwargs → %s", self.range_kwargs)
        logger.debug("__init__(self=%s): kwargs → %s", self, kwargs)
        logger.debug("__init__(self=%s): self.range_kwargs → %s", self, self.range_kwargs)
        logger.debug("<<< Exiting __init__()")

class BaseRangeField(forms.MultiValueField):
    default_error_messages = {
        "invalid": _("Enter two valid values."),
        "bound_ordering": _(
            "The start of the range must not exceed the end of the range."
        ),
    }
    hidden_widget = HiddenRangeWidget

    def __init__(self, **kwargs):
        if "widget" not in kwargs:
            kwargs["widget"] = RangeWidget(self.base_field.widget)
        if "fields" not in kwargs:
            kwargs["fields"] = [
                self.base_field(required=False),
                self.base_field(required=False),
            ]
        kwargs.setdefault("required", False)
        kwargs.setdefault("require_all_fields", False)
        self.range_kwargs = {}
        if default_bounds := kwargs.pop("default_bounds", None):
            self.range_kwargs = {"bounds": default_bounds}
        super().__init__(**kwargs)

    def prepare_value(self, value):
        logger.debug(">>> Entering prepare_value(value=%s)", value)
        lower_base, upper_base = self.fields
        if isinstance(value, self.range_type):
            return [
                lower_base.prepare_value(value.lower),
                upper_base.prepare_value(value.upper),
            ]
        if value is None:
            return [
                lower_base.prepare_value(None),
                upper_base.prepare_value(None),
            ]
        logger.debug("<<< Exiting prepare_value(value=%s)", value)
        return value

    def compress(self, values):
        logger.debug(">>> Entering compress(values=%s)", values)
        if not values:
            return None
        lower, upper = values
        if lower is not None and upper is not None and lower > upper:
            logger.debug("compress(self=%s,values=%s): code → %s", self, values, code)
            raise exceptions.ValidationError(
                self.error_messages["bound_ordering"],
                code="bound_ordering",
            )
        try:
            range_value = self.range_type(lower, upper, **self.range_kwargs)
            logger.debug("compress(self=%s,values=%s): range_value → %s", self, values, range_value)
        except TypeError:
            logger.error("Exception in compress(values=%s)", values, exc_info=True)
            raise exceptions.ValidationError(
                self.error_messages["invalid"],
                code="invalid",
            )
        else:
            logger.debug("<<< Exiting compress(values=%s)", values)
            return range_value


class IntegerRangeField(BaseRangeField):
    default_error_messages = {"invalid": _("Enter two whole numbers.")}
    base_field = forms.IntegerField
    range_type = NumericRange


class DecimalRangeField(BaseRangeField):
    default_error_messages = {"invalid": _("Enter two numbers.")}
    base_field = forms.DecimalField
    range_type = NumericRange


class DateTimeRangeField(BaseRangeField):
    default_error_messages = {"invalid": _("Enter two valid date/times.")}
    base_field = forms.DateTimeField
    range_type = DateTimeTZRange


class DateRangeField(BaseRangeField):
    default_error_messages = {"invalid": _("Enter two valid dates.")}
    base_field = forms.DateField
    range_type = DateRange
