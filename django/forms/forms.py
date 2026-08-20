"""
Form classes
"""

import copy
import datetime

from django.core.exceptions import NON_FIELD_ERRORS, ValidationError
from django.forms.fields import Field
from django.forms.utils import ErrorDict, ErrorList, RenderableFormMixin
from django.forms.widgets import Media, MediaDefiningClass
from django.utils.datastructures import MultiValueDict
from django.utils.functional import cached_property
from django.utils.translation import gettext as _

from .renderers import get_default_renderer
import logging
logger = logging.getLogger("django.contrib.auth")

__all__ = ("BaseForm", "Form")


class DeclarativeFieldsMetaclass(MediaDefiningClass):
    """Collect Fields declared on the base classes."""

    def __new__(mcs, name, bases, attrs):
        logger.debug(">>> Entering __new__(mcs=%s,name=%s,bases=%s,attrs=%s)", mcs, name, bases, attrs)
        # Collect fields from current class and remove them from attrs.
        attrs["declared_fields"] = {
            key: attrs.pop(key)
            for key, value in list(attrs.items())
            if isinstance(value, Field)
        }

        new_class = super().__new__(mcs, name, bases, attrs)

        # Walk through the MRO.
        declared_fields = {}
        logger.debug("__new__(mcs=%s,name=%s,bases=%s,attrs=%s): declared_fields → %s", mcs, name, bases, attrs, declared_fields)
        for base in reversed(new_class.__mro__):
            # Collect fields from base class.
            if hasattr(base, "declared_fields"):
                declared_fields.update(base.declared_fields)

            # Field shadowing.
            for attr, value in base.__dict__.items():
                if value is None and attr in declared_fields:
                    declared_fields.pop(attr)

        new_class.base_fields = declared_fields
        logger.debug("__new__(mcs=%s,name=%s,bases=%s,attrs=%s): new_class.base_fields → %s", mcs, name, bases, attrs, new_class.base_fields)
        new_class.declared_fields = declared_fields
        logger.debug("__new__(mcs=%s,name=%s,bases=%s,attrs=%s): new_class.declared_fields → %s", mcs, name, bases, attrs, new_class.declared_fields)

        logger.debug("<<< Exiting __new__(mcs=%s,name=%s,bases=%s,attrs=%s)", mcs, name, bases, attrs)
        return new_class


class BaseForm(RenderableFormMixin):
    """
    The main implementation of all the Form logic. Note that this class is
    different than Form. See the comments by the Form class for more info. Any
    improvements to the form API should be made to this class, not to the Form
    class.
    """

    default_renderer = None
    field_order = None
    prefix = None
    use_required_attribute = True

    template_name_div = "django/forms/div.html"
    template_name_p = "django/forms/p.html"
    template_name_table = "django/forms/table.html"
    template_name_ul = "django/forms/ul.html"
    template_name_label = "django/forms/label.html"

    bound_field_class = None

    def __init__(
        self,
        data=None,
        files=None,
        auto_id="id_%s",
        prefix=None,
        initial=None,
        error_class=ErrorList,
        label_suffix=None,
        empty_permitted=False,
        field_order=None,
        use_required_attribute=None,
        renderer=None,
        bound_field_class=None,
    ):
        self.is_bound = data is not None or files is not None
        self.data = MultiValueDict() if data is None else data
        self.files = MultiValueDict() if files is None else files
        self.auto_id = auto_id
        if prefix is not None:
            self.prefix = prefix
        self.initial = initial or {}
        self.error_class = error_class
        # Translators: This is the default suffix added to form field labels
        self.label_suffix = label_suffix if label_suffix is not None else _(":")
        self.empty_permitted = empty_permitted
        self._errors = None  # Stores the errors after clean() has been called.

        # The base_fields class attribute is the *class-wide* definition of
        # fields. Because a particular *instance* of the class might want to
        # alter self.fields, we create self.fields here by copying base_fields.
        # Instances should always modify self.fields; they should not modify
        # self.base_fields.
        self.fields = copy.deepcopy(self.base_fields)
        self._bound_fields_cache = {}
        self.order_fields(self.field_order if field_order is None else field_order)

        if use_required_attribute is not None:
            self.use_required_attribute = use_required_attribute

        if self.empty_permitted and self.use_required_attribute:
            raise ValueError(
                "The empty_permitted and use_required_attribute arguments may "
                "not both be True."
            )

        # Initialize form renderer. Use a global default if not specified
        # either as an argument or as self.default_renderer.
        if renderer is None:
            if self.default_renderer is None:
                renderer = get_default_renderer()
            else:
                renderer = self.default_renderer
                if isinstance(self.default_renderer, type):
                    renderer = renderer()
        self.renderer = renderer

        self.bound_field_class = (
            bound_field_class
            or self.bound_field_class
            or getattr(self.renderer, "bound_field_class", None)
        )

    def order_fields(self, field_order):
        """
        Rearrange the fields according to field_order.

        field_order is a list of field names specifying the order. Append
        fields not included in the list in the default order for backward
        compatibility with subclasses not overriding field_order. If
        field_order is None, keep all fields in the order defined in the class.
        Ignore unknown fields in field_order to allow disabling fields in form
        subclasses without redefining ordering.
        """
        logger.debug(">>> Entering order_fields(field_order=%s)", field_order)
        if field_order is None:
            logger.debug("<<< Exiting order_fields(field_order=%s)", field_order)
            logger.debug("order_fields(self=%s,field_order=%s): fields → %s", self, field_order, fields)
            return
        fields = {}
        for key in field_order:
            try:
                fields[key] = self.fields.pop(key)
            except KeyError:  # ignore unknown fields
                logger.error("Exception in order_fields(field_order=%s)", field_order, exc_info=True)
                pass
        fields.update(self.fields)  # add remaining fields in original order
        self.fields = fields
        logger.debug("order_fields(self=%s,field_order=%s): self.fields → %s", self, field_order, self.fields)

    def __repr__(self):
        logger.debug(">>> Entering __repr__()")
        if self._errors is None:
            is_valid = "Unknown"
            logger.debug("__repr__(self=%s): is_valid → %s", self, is_valid)
        else:
            logger.debug("<<< Exiting __repr__()")
            is_valid = self.is_bound and not self._errors
        return "<%(cls)s bound=%(bound)s, valid=%(valid)s, fields=(%(fields)s)>" % {
            "cls": self.__class__.__name__,
            "bound": self.is_bound,
            "valid": is_valid,
            "fields": ";".join(self.fields),
        }

    def _bound_items(self):
        """Yield (name, bf) pairs, where bf is a BoundField object."""
        logger.debug(">>> Entering _bound_items()")
        for name in self.fields:
            yield name, self[name]
            logger.debug("<<< Exiting _bound_items()")

    def __iter__(self):
        """Yield the form's fields as BoundField objects."""
        logger.debug(">>> Entering __iter__()")
        for name in self.fields:
            yield self[name]
            logger.debug("<<< Exiting __iter__()")

    def __getitem__(self, name):
        """Return a BoundField with the given name."""
        logger.debug(">>> Entering __getitem__(name=%s)", name)
        try:
            field = self.fields[name]
            logger.debug("__getitem__(self=%s,name=%s): field → %s", self, name, field)
        except KeyError:
            logger.error("Exception in __getitem__(name=%s)", name, exc_info=True)
            raise KeyError(
                "Key '%s' not found in '%s'. Choices are: %s."
                % (
                    name,
                    self.__class__.__name__,
                    ", ".join(sorted(self.fields)),
                )
            )
        if name not in self._bound_fields_cache:
            self._bound_fields_cache[name] = field.get_bound_field(self, name)
        logger.debug("<<< Exiting __getitem__(name=%s)", name)
        return self._bound_fields_cache[name]

    @property
    def errors(self):
        """Return an ErrorDict for the data provided for the form."""
        logger.debug(">>> Entering errors()")
        if self._errors is None:
            self.full_clean()
        logger.debug("<<< Exiting errors()")
        return self._errors

    def is_valid(self):
        """Return True if the form has no errors, or False otherwise."""
        logger.debug(">>> Entering is_valid()")
        logger.debug("<<< Exiting is_valid()")
        return self.is_bound and not self.errors

    def add_prefix(self, field_name):
        """
        Return the field name with a prefix appended, if this Form has a
        prefix set.

        Subclasses may wish to override.
        """
        logger.debug(">>> Entering add_prefix(field_name=%s)", field_name)
        logger.debug("<<< Exiting add_prefix(field_name=%s)", field_name)
        return "%s-%s" % (self.prefix, field_name) if self.prefix else field_name

    def add_initial_prefix(self, field_name):
        """Add an 'initial' prefix for checking dynamic initial values."""
        logger.debug(">>> Entering add_initial_prefix(field_name=%s)", field_name)
        logger.debug("<<< Exiting add_initial_prefix(field_name=%s)", field_name)
        return "initial-%s" % self.add_prefix(field_name)

    def _widget_data_value(self, widget, html_name):
        logger.debug(">>> Entering _widget_data_value(widget=%s,html_name=%s)", widget, html_name)
        # value_from_datadict() gets the data from the data dictionaries.
        # Each widget type knows how to retrieve its own data, because some
        # widgets split data over several HTML fields.
        logger.debug("<<< Exiting _widget_data_value(widget=%s,html_name=%s)", widget, html_name)
        return widget.value_from_datadict(self.data, self.files, html_name)

    @property
    def template_name(self):
        logger.debug(">>> Entering template_name()")
        logger.debug("<<< Exiting template_name()")
        return self.renderer.form_template_name

    def get_context(self):
        fields = []
        hidden_fields = []
        top_errors = self.non_field_errors().copy()
        for name, bf in self._bound_items():
            if bf.is_hidden:
                if bf.errors:
                    top_errors += [
                        _("(Hidden field %(name)s) %(error)s")
                        % {"name": name, "error": str(e)}
                        for e in bf.errors
                    ]
                hidden_fields.append(bf)
            else:
                fields.append((bf, bf.errors))
        return {
            "form": self,
            "fields": fields,
            "hidden_fields": hidden_fields,
            "errors": top_errors,
        }

    def non_field_errors(self):
        """
        Return an ErrorList of errors that aren't associated with a particular
        field -- i.e., from Form.clean(). Return an empty ErrorList if there
        are none.
        """
        logger.debug(">>> Entering non_field_errors()")
        logger.debug("<<< Exiting non_field_errors()")
        return self.errors.get(
            NON_FIELD_ERRORS,
            self.error_class(error_class="nonfield", renderer=self.renderer),
        )

    def add_error(self, field, error):
        """
        Update the content of `self._errors`.

        The `field` argument is the name of the field to which the errors
        should be added. If it's None, treat the errors as NON_FIELD_ERRORS.

        The `error` argument can be a single error, a list of errors, or a
        dictionary that maps field names to lists of errors. An "error" can be
        either a simple string or an instance of ValidationError with its
        message attribute set and a "list or dictionary" can be an actual
        `list` or `dict` or an instance of ValidationError with its
        `error_list` or `error_dict` attribute set.

        If `error` is a dictionary, the `field` argument *must* be None and
        errors will be added to the fields that correspond to the keys of the
        dictionary.
        """
        logger.debug(">>> Entering add_error(field=%s,error=%s)", field, error)
        if not isinstance(error, ValidationError):
            # Normalize to ValidationError and let its constructor
            # do the hard work of making sense of the input.
            error = ValidationError(error)

        if hasattr(error, "error_dict"):
            if field is not None:
                raise TypeError(
                    "The argument `field` must be `None` when the `error` "
                    "argument is a dictionary."
                )
            else:
                error = error.error_dict
        else:
            error = {field or NON_FIELD_ERRORS: error.error_list}

        for field, error_list in error.items():
            if field not in self.errors:
                if field != NON_FIELD_ERRORS and field not in self.fields:
                    raise ValueError(
                        "'%s' has no field named '%s'."
                        % (self.__class__.__name__, field)
                    )
                    logger.debug("add_error(field=%s,error=%s): error_class → %s", field, error, error_class)
                    logger.debug("add_error(self=%s,field=%s,error=%s): error_class → %s", self, field, error, error_class)
                if field == NON_FIELD_ERRORS:
                    self._errors[field] = self.error_class(
                        error_class="nonfield", renderer=self.renderer
                    )
                    logger.debug("add_error(self=%s,field=%s,error=%s): field_id → %s", self, field, error, field_id)
                    logger.debug("add_error(self=%s,field=%s,error=%s): renderer → %s", self, field, error, renderer)
                else:
                    self._errors[field] = self.error_class(
                        renderer=self.renderer,
                        field_id=self[field].auto_id,
                    )
            self._errors[field].extend(error_list)
            if field in self.cleaned_data:
                del self.cleaned_data[field]
                logger.debug("<<< Exiting add_error(field=%s,error=%s)", field, error)

    def has_error(self, field, code=None):
        logger.debug(">>> Entering has_error(field=%s,code=%s)", field, code)
        logger.debug("<<< Exiting has_error(field=%s,code=%s)", field, code)
        return field in self.errors and (
            code is None
            or any(error.code == code for error in self.errors.as_data()[field])
        )

    def full_clean(self):
        """
        Clean all of self.data and populate self._errors and self.cleaned_data.
        """
        logger.debug(">>> Entering full_clean()")
        self._errors = ErrorDict(renderer=self.renderer)
        logger.debug("full_clean(): self._errors → %s", self._errors)
        if not self.is_bound:  # Stop further processing.
            return
        self.cleaned_data = {}
        logger.debug("full_clean(self=%s): self.cleaned_data → %s", self, self.cleaned_data)
        # If the form is permitted to be empty, and none of the form data has
        # changed from the initial data, short circuit any validation.
        if self.empty_permitted and not self.has_changed():
            logger.debug("<<< Exiting full_clean()")
            return

        self._clean_fields()
        self._clean_form()
        self._post_clean()

    def _clean_fields(self):
        logger.debug(">>> Entering _clean_fields()")
        for name, bf in self._bound_items():
            field = bf.field
            logger.debug("_clean_fields(self=%s): field → %s", self, field)
            try:
                self.cleaned_data[name] = field._clean_bound_field(bf)
                if hasattr(self, "clean_%s" % name):
                    value = getattr(self, "clean_%s" % name)()
                    logger.debug("_clean_fields(self=%s): value → %s", self, value)
                    logger.debug("_clean_fields(): value → %s", value)
                    self.cleaned_data[name] = value
            except ValidationError as e:
                logger.error("Exception in _clean_fields(): %s", str(e), exc_info=True)
                self.add_error(name, e)
                logger.debug("<<< Exiting _clean_fields()")

    def _clean_form(self):
        logger.debug(">>> Entering _clean_form()")
        logger.debug("_clean_form(): cleaned_data → %s", cleaned_data)
        logger.debug("_clean_form(self=%s): cleaned_data → %s", self, cleaned_data)
        try:
            cleaned_data = self.clean()
        except ValidationError as e:
            logger.error("Exception in _clean_form(): %s", str(e), exc_info=True)
            self.add_error(None, e)
        else:
            logger.debug("<<< Exiting _clean_form()")
            if cleaned_data is not None:
                self.cleaned_data = cleaned_data
                logger.debug("_clean_form(self=%s): self.cleaned_data → %s", self, self.cleaned_data)

    def _post_clean(self):
        """
        An internal hook for performing additional cleaning after form cleaning
        is complete. Used for model validation in model forms.
        """
        logger.debug(">>> Entering _post_clean()")
        pass
        logger.debug("<<< Exiting _post_clean()")

    def clean(self):
        """
        Hook for doing any extra form-wide cleaning after Field.clean() has
        been called on every field. Any ValidationError raised by this method
        will not be associated with a particular field; it will have a
        special-case association with the field named '__all__'.
        """
        logger.debug(">>> Entering clean()")
        logger.debug("<<< Exiting clean()")
        return self.cleaned_data

    def has_changed(self):
        """Return True if data differs from initial."""
        logger.debug(">>> Entering has_changed()")
        logger.debug("<<< Exiting has_changed()")
        return bool(self.changed_data)

    @cached_property
    def changed_data(self):
        logger.debug(">>> Entering changed_data()")
        logger.debug("<<< Exiting changed_data()")
        return [name for name, bf in self._bound_items() if bf._has_changed()]

    @property
    def media(self):
        """Return all media required to render the widgets on this form."""
        logger.debug(">>> Entering media()")
        media = Media()
        logger.debug("media(self=%s): media → %s", self, media)
        logger.debug("media(): media → %s", media)
        for field in self.fields.values():
            media += field.widget.media
        logger.debug("<<< Exiting media()")
        return media

    def is_multipart(self):
        """
        Return True if the form needs to be multipart-encoded, i.e. it has
        FileInput, or False otherwise.
        """
        logger.debug(">>> Entering is_multipart()")
        logger.debug("<<< Exiting is_multipart()")
        return any(field.widget.needs_multipart_form for field in self.fields.values())

    def hidden_fields(self):
        """
        Return a list of all the BoundField objects that are hidden fields.
        Useful for manual form layout in templates.
        """
        logger.debug(">>> Entering hidden_fields()")
        logger.debug("<<< Exiting hidden_fields()")
        return [field for field in self if field.is_hidden]

    def visible_fields(self):
        """
        Return a list of BoundField objects that aren't hidden fields.
        The opposite of the hidden_fields() method.
        """
        logger.debug(">>> Entering visible_fields()")
        logger.debug("<<< Exiting visible_fields()")
        return [field for field in self if not field.is_hidden]

    def get_initial_for_field(self, field, field_name):
        """
        Return initial data for field on form. Use initial data from the form
        or the field, in that order. Evaluate callable values.
        """
        logger.debug(">>> Entering get_initial_for_field(field=%s,field_name=%s)", field, field_name)
        value = self.initial.get(field_name, field.initial)
        logger.debug("get_initial_for_field(self=%s,field=%s,field_name=%s): value → %s", self, field, field_name, value)
        logger.debug("get_initial_for_field(field=%s,field_name=%s): value → %s", field, field_name, value)
        if callable(value):
            value = value()
        # If this is an auto-generated default date, nix the microseconds
        # for standardized handling. See #22502.
        if (
            isinstance(value, (datetime.datetime, datetime.time))
            and not field.widget.supports_microseconds
        ):
            value = value.replace(microsecond=0)
        logger.debug("<<< Exiting get_initial_for_field(field=%s,field_name=%s)", field, field_name)
        return value


class Form(BaseForm, metaclass=DeclarativeFieldsMetaclass):
    "A collection of Fields, plus their associated data."

    # This is a separate class from BaseForm in order to abstract the way
    # self.fields is specified. This class (Form) is the one that does the
    # fancy metaclass stuff purely for the semantic sugar -- it allows one
    # to define a form using declarative syntax.
    # BaseForm itself has no way of designating self.fields.
