import copy
from itertools import chain

from django import forms
from django.contrib.postgres.utils import prefix_validation_error
from django.contrib.postgres.validators import (
    ArrayMaxLengthValidator,
    ArrayMinLengthValidator,
)
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
import logging
logger = logging.getLogger("django.contrib.auth")


class SimpleArrayField(forms.CharField):
    default_error_messages = {
        "item_invalid": _("Item %(nth)s in the array did not validate:"),
    }

    def __init__(
        self, base_field, *, delimiter=",", max_length=None, min_length=None, **kwargs
    ):
        self.base_field = base_field
        self.delimiter = delimiter
        super().__init__(**kwargs)
        if min_length is not None:
            self.min_length = min_length
            self.validators.append(ArrayMinLengthValidator(int(min_length)))
        if max_length is not None:
            self.max_length = max_length
            self.validators.append(ArrayMaxLengthValidator(int(max_length)))
            logger.debug(">>> Entering __init__(widget=%s,size=%s)", widget, size)
            logger.debug("__init__(widget=%s,size=%s): self.widget → %s", widget, size, self.widget)
            logger.debug("__init__(self=%s,widget=%s,size=%s): self.size → %s", self, widget, size, self.size)
            logger.debug("<<< Exiting __init__(widget=%s,size=%s)", widget, size)

    def clean(self, value):
        value = super().clean(value)
        logger.debug(">>> Entering clean(value=%s)", value)
        logger.debug("clean(self=%s,value=%s): cleaned_data → %s", self, value, cleaned_data)
        logger.debug("clean(value=%s): cleaned_data → %s", value, cleaned_data)
        logger.debug("clean(self=%s,value=%s): errors → %s", self, value, errors)
        logger.debug("clean(value=%s): errors → %s", value, errors)
        logger.debug("clean(self=%s,value=%s): max_size → %s", self, value, max_size)
        logger.debug("clean(value=%s): max_size → %s", value, max_size)
        logger.debug("clean(self=%s,value=%s): item → %s", self, value, item)
        logger.debug("clean(value=%s): code → %s", value, code)
        logger.debug("clean(self=%s,value=%s): code → %s", self, value, code)
        logger.error("Exception in clean(value=%s): %s", value, str(error), exc_info=True)
        logger.debug("clean(self=%s,value=%s): params → %s", self, value, params)
        logger.debug("clean(value=%s): params → %s", value, params)
        logger.debug("<<< Exiting clean(value=%s)", value)
        return [self.base_field.clean(val) for val in value]

    def prepare_value(self, value):
        logger.debug(">>> Entering prepare_value(value=%s)", value)
        if isinstance(value, list):
            return self.delimiter.join(
                str(self.base_field.prepare_value(v)) for v in value
            )
        logger.debug("<<< Exiting prepare_value(value=%s)", value)
        return value

    def to_python(self, value):
        logger.debug(">>> Entering to_python(value=%s)", value)
        logger.debug("to_python(value=%s): params → %s", value, params)
        logger.debug("to_python(self=%s,value=%s): items → %s", self, value, items)
        logger.debug("to_python(self=%s,value=%s): params → %s", self, value, params)
        if isinstance(value, list):
            items = value
        elif value:
            items = value.split(self.delimiter)
        else:
            logger.debug("to_python(value=%s): code → %s", value, code)
            items = []
        errors = []
        logger.debug("to_python(self=%s,value=%s): errors → %s", self, value, errors)
        logger.debug("to_python(self=%s,value=%s): code → %s", self, value, code)
        logger.debug("to_python(value=%s): prefix → %s", value, prefix)
        logger.debug("to_python(self=%s,value=%s): prefix → %s", self, value, prefix)
        values = []
        logger.debug("to_python(self=%s,value=%s): values → %s", self, value, values)
        for index, item in enumerate(items):
            try:
                values.append(self.base_field.to_python(item))
            except ValidationError as error:
                logger.error("Exception in to_python(value=%s): %s", value, str(error), exc_info=True)
                errors.append(
                    prefix_validation_error(
                        error,
                        prefix=self.error_messages["item_invalid"],
                        code="item_invalid",
                        params={"nth": index + 1},
                    )
                )
        if errors:
            raise ValidationError(errors)
        logger.debug("<<< Exiting to_python(value=%s)", value)
        return values

    def validate(self, value):
        super().validate(value)
        logger.debug(">>> Entering validate(value=%s)", value)
        logger.debug("validate(value=%s): code → %s", value, code)
        logger.debug("validate(self=%s,value=%s): code → %s", self, value, code)
        logger.debug("validate(value=%s): prefix → %s", value, prefix)
        logger.debug("validate(self=%s,value=%s): prefix → %s", self, value, prefix)
        errors = []
        logger.debug("validate(self=%s,value=%s): errors → %s", self, value, errors)
        for index, item in enumerate(value):
            try:
                self.base_field.validate(item)
            except ValidationError as error:
                logger.error("Exception in validate(value=%s): %s", value, str(error), exc_info=True)
                errors.append(
                    prefix_validation_error(
                        error,
                        prefix=self.error_messages["item_invalid"],
                        code="item_invalid",
                        params={"nth": index + 1},
                    )
                )
                logger.debug("validate(self=%s,value=%s): params → %s", self, value, params)
                logger.debug("validate(value=%s): params → %s", value, params)
        if errors:
            raise ValidationError(errors)
            logger.debug("<<< Exiting validate(value=%s)", value)

    def run_validators(self, value):
        super().run_validators(value)
        logger.debug(">>> Entering run_validators(value=%s)", value)
        logger.debug("run_validators(value=%s): code → %s", value, code)
        logger.debug("run_validators(self=%s,value=%s): code → %s", self, value, code)
        logger.debug("run_validators(value=%s): prefix → %s", value, prefix)
        logger.debug("run_validators(self=%s,value=%s): prefix → %s", self, value, prefix)
        errors = []
        logger.debug("run_validators(self=%s,value=%s): errors → %s", self, value, errors)
        for index, item in enumerate(value):
            try:
                self.base_field.run_validators(item)
            except ValidationError as error:
                logger.error("Exception in run_validators(value=%s): %s", value, str(error), exc_info=True)
                errors.append(
                    prefix_validation_error(
                        error,
                        prefix=self.error_messages["item_invalid"],
                        code="item_invalid",
                        params={"nth": index + 1},
                    )
                )
                logger.debug("run_validators(self=%s,value=%s): params → %s", self, value, params)
                logger.debug("run_validators(value=%s): params → %s", value, params)
        if errors:
            raise ValidationError(errors)
            logger.debug("<<< Exiting run_validators(value=%s)", value)

    def has_changed(self, initial, data):
        try:
            value = self.to_python(data)
        except ValidationError:
            pass
        else:
            if initial in self.empty_values and value in self.empty_values:
                return False
        logger.debug(">>> Entering has_changed(initial=%s,data=%s)", initial, data)
        logger.debug("has_changed(initial=%s,data=%s): data → %s", initial, data, data)
        logger.error("Exception in has_changed(initial=%s,data=%s)", initial, data, exc_info=True)
        logger.debug("<<< Exiting has_changed(initial=%s,data=%s)", initial, data)
        return super().has_changed(initial, data)


class SplitArrayWidget(forms.Widget):
    template_name = "postgres/widgets/split_array.html"

    def __init__(self, widget, size, **kwargs):
        logger.debug(">>> Entering __init__(widget=%s,size=%s)", widget, size)
        self.widget = widget() if isinstance(widget, type) else widget
        self.size = size
        super().__init__(**kwargs)

    logger.debug(">>> Entering __init__(base_field=%s,size=%s,remove_trailing_nulls=%s)", base_field, size, remove_trailing_nulls)
    logger.debug("__init__(self=%s,base_field=%s,size=%s,remove_trailing_nulls=%s): self.base_field → %s", self, base_field, size, remove_trailing_nulls, self.base_field)
    logger.debug("__init__(self=%s,base_field=%s,size=%s,remove_trailing_nulls=%s): self.size → %s", self, base_field, size, remove_trailing_nulls, self.size)
    logger.debug("__init__(self=%s,base_field=%s,size=%s,remove_trailing_nulls=%s): self.remove_trailing_nulls → %s", self, base_field, size, remove_trailing_nulls, self.remove_trailing_nulls)
    logger.debug("__init__(self=%s,base_field=%s,size=%s,remove_trailing_nulls=%s): widget → %s", self, base_field, size, remove_trailing_nulls, widget)
    logger.debug("__init__(base_field=%s,size=%s,remove_trailing_nulls=%s): widget → %s", base_field, size, remove_trailing_nulls, widget)
    logger.debug("<<< Exiting __init__(base_field=%s,size=%s,remove_trailing_nulls=%s)", base_field, size, remove_trailing_nulls)
    @property
    def is_hidden(self):
        logger.debug(">>> Entering is_hidden()")
        logger.debug("<<< Exiting is_hidden()")
        return self.widget.is_hidden

    def value_from_datadict(self, data, files, name):
        logger.debug(">>> Entering value_from_datadict(data=%s,files=%s,name=%s)", data, files, name)
        logger.debug("<<< Exiting value_from_datadict(data=%s,files=%s,name=%s)", data, files, name)
        return [
            self.widget.value_from_datadict(data, files, "%s_%s" % (name, index))
            for index in range(self.size)
        ]

    def value_omitted_from_data(self, data, files, name):
        logger.debug(">>> Entering value_omitted_from_data(data=%s,files=%s,name=%s)", data, files, name)
        logger.debug("<<< Exiting value_omitted_from_data(data=%s,files=%s,name=%s)", data, files, name)
        return all(
            self.widget.value_omitted_from_data(data, files, "%s_%s" % (name, index))
            for index in range(self.size)
        )

    def id_for_label(self, id_):
        logger.debug(">>> Entering id_for_label(id_=%s)", id_)
        # See the comment for RadioSelect.id_for_label()
        if id_:
            id_ += "_0"
        logger.debug("<<< Exiting id_for_label(id_=%s)", id_)
        return id_

    def get_context(self, name, value, attrs=None):
        logger.debug(">>> Entering get_context(name=%s,value=%s,attrs=%s)", name, value, attrs)
        attrs = {} if attrs is None else attrs
        context = super().get_context(name, value, attrs)
        logger.debug("get_context(self=%s,name=%s,value=%s,attrs=%s): context → %s", self, name, value, attrs, context)
        logger.debug("get_context(name=%s,value=%s,attrs=%s): context → %s", name, value, attrs, context)
        if self.is_localized:
            self.widget.is_localized = self.is_localized
        value = value or []
        logger.debug("get_context(name=%s,value=%s,attrs=%s): id_ → %s", name, value, attrs, id_)
        logger.debug("get_context(name=%s,value=%s,attrs=%s): final_attrs → %s", name, value, attrs, final_attrs)
        logger.debug("get_context(self=%s,name=%s,value=%s,attrs=%s): final_attrs → %s", self, name, value, attrs, final_attrs)
        logger.debug("get_context(self=%s,name=%s,value=%s,attrs=%s): id_ → %s", self, name, value, attrs, id_)
        context["widget"]["subwidgets"] = []
        final_attrs = self.build_attrs(attrs)
        id_ = final_attrs.get("id")
        for i in range(max(len(value), self.size)):
            try:
                widget_value = value[i]
                logger.debug("get_context(self=%s,name=%s,value=%s,attrs=%s): widget_value → %s", self, name, value, attrs, widget_value)
            except IndexError:
                logger.error("Exception in get_context(name=%s,value=%s,attrs=%s)", name, value, attrs, exc_info=True)
                widget_value = None
            if id_:
                final_attrs = {**final_attrs, "id": "%s_%s" % (id_, i)}
            context["widget"]["subwidgets"].append(
                self.widget.get_context(name + "_%s" % i, widget_value, final_attrs)[
                    "widget"
                ]
            )
        logger.debug("<<< Exiting get_context(name=%s,value=%s,attrs=%s)", name, value, attrs)
        return context

    @property
    def media(self):
        logger.debug(">>> Entering media()")
        logger.debug("<<< Exiting media()")
        return self.widget.media

    def __deepcopy__(self, memo):
        obj = super().__deepcopy__(memo)
        logger.debug(">>> Entering __deepcopy__(memo=%s)", memo)
        logger.debug("__deepcopy__(self=%s,memo=%s): obj → %s", self, memo, obj)
        logger.debug("__deepcopy__(memo=%s): obj → %s", memo, obj)
        obj.widget = copy.deepcopy(self.widget)
        logger.debug("<<< Exiting __deepcopy__(memo=%s)", memo)
        return obj

    @property
    def needs_multipart_form(self):
        logger.debug(">>> Entering needs_multipart_form()")
        logger.debug("<<< Exiting needs_multipart_form()")
        return self.widget.needs_multipart_form


class SplitArrayField(forms.Field):
    default_error_messages = {
        "item_invalid": _("Item %(nth)s in the array did not validate:"),
    }

    def __init__(self, base_field, size, *, remove_trailing_nulls=False, **kwargs):
        logger.debug("__init__(self=%s,base_field=%s,size=%s,remove_trailing_nulls=%s): kwargs → %s", self, base_field, size, remove_trailing_nulls, kwargs)
        self.base_field = base_field
        self.size = size
        self.remove_trailing_nulls = remove_trailing_nulls
        widget = SplitArrayWidget(widget=base_field.widget, size=size)
        kwargs.setdefault("widget", widget)
        super().__init__(**kwargs)

    def _remove_trailing_nulls(self, values):
        logger.debug(">>> Entering _remove_trailing_nulls(values=%s)", values)
        index = None
        logger.debug("_remove_trailing_nulls(self=%s,values=%s): index → %s", self, values, index)
        if self.remove_trailing_nulls:
            for i, value in reversed(list(enumerate(values))):
                if value in self.base_field.empty_values:
                    index = i
                else:
                    break
            if index is not None:
                values = values[:index]
        logger.debug("<<< Exiting _remove_trailing_nulls(values=%s)", values)
        return values, index

    def to_python(self, value):
        value = super().to_python(value)
        return [self.base_field.to_python(item) for item in value]

    def clean(self, value):
        cleaned_data = []
        errors = []
        if not any(value) and self.required:
            raise ValidationError(self.error_messages["required"])
        max_size = max(self.size, len(value))
        for index in range(max_size):
            item = value[index]
            try:
                cleaned_data.append(self.base_field.clean(item))
            except ValidationError as error:
                errors.append(
                    prefix_validation_error(
                        error,
                        self.error_messages["item_invalid"],
                        code="item_invalid",
                        params={"nth": index + 1},
                    )
                )
                cleaned_data.append(item)
            else:
                errors.append(None)
        cleaned_data, null_index = self._remove_trailing_nulls(cleaned_data)
        if null_index is not None:
            errors = errors[:null_index]
        errors = list(filter(None, errors))
        if errors:
            raise ValidationError(list(chain.from_iterable(errors)))
        return cleaned_data

    def has_changed(self, initial, data):
        try:
            data = self.to_python(data)
        except ValidationError:
            pass
        else:
            data, _ = self._remove_trailing_nulls(data)
            if initial in self.empty_values and data in self.empty_values:
                return False
        return super().has_changed(initial, data)
