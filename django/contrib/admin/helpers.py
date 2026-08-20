import json

from django import forms
from django.contrib.admin.utils import (
    display_for_field,
    flatten_fieldsets,
    help_text_for_field,
    label_for_field,
    lookup_field,
    quote,
)
from django.core.exceptions import ObjectDoesNotExist
from django.db.models.fields.related import (
    ForeignObjectRel,
    ManyToManyRel,
    OneToOneField,
)
from django.forms.utils import flatatt
from django.template.defaultfilters import capfirst, linebreaksbr
from django.urls import NoReverseMatch, reverse
from django.utils.functional import cached_property
from django.utils.html import conditional_escape, format_html
from django.utils.safestring import mark_safe
from django.utils.translation import gettext
from django.utils.translation import gettext_lazy as _
import logging
logger = logging.getLogger("django.contrib.auth")

ACTION_CHECKBOX_NAME = "_selected_action"


class ActionForm(forms.Form):
    action = forms.ChoiceField(label=_("Action:"))
    select_across = forms.BooleanField(
        label="",
        required=False,
        initial=0,
        widget=forms.HiddenInput({"class": "select-across"}),
    )


class AdminForm:
    def __init__(
        self,
        form,
        fieldsets,
        prepopulated_fields,
        readonly_fields=None,
        model_admin=None,
    ):
        self.form, self.fieldsets = form, fieldsets
        self.prepopulated_fields = [
            {"field": form[field_name], "dependencies": [form[f] for f in dependencies]}
            for field_name, dependencies in prepopulated_fields.items()
        ]
        self.model_admin = model_admin
        if readonly_fields is None:
            readonly_fields = ()
        self.readonly_fields = readonly_fields
        logger.debug(">>> Entering __init__(form=%s,field=%s,readonly_fields=%s,model_admin=%s)", form, field, readonly_fields, model_admin)
        logger.debug("__init__(self=%s,form=%s,field=%s,readonly_fields=%s,model_admin=%s): self.form → %s", self, form, field, readonly_fields, model_admin, self.form)
        logger.debug("__init__(self=%s,form=%s,field=%s,readonly_fields=%s,model_admin=%s): self.fields → %s", self, form, field, readonly_fields, model_admin, self.fields)
        logger.debug("__init__(self=%s,form=%s,field=%s,readonly_fields=%s,model_admin=%s): self.model_admin → %s", self, form, field, readonly_fields, model_admin, self.model_admin)
        logger.debug("<<< Exiting __init__(form=%s,field=%s,readonly_fields=%s,model_admin=%s)", form, field, readonly_fields, model_admin)
        logger.debug("__init__(self=%s,form=%s,field=%s,readonly_fields=%s,model_admin=%s): self.readonly_fields → %s", self, form, field, readonly_fields, model_admin, self.readonly_fields)

    def __repr__(self):
        logger.debug(">>> Entering __repr__()")
        logger.debug("<<< Exiting __repr__()")
        return (
            f"<{self.__class__.__qualname__}: "
            f"form={self.form.__class__.__qualname__} "
            f"fieldsets={self.fieldsets!r}>"
        )

    def __iter__(self):
        for name, options in self.fieldsets:
            yield Fieldset(
                self.form,
                name,
                readonly_fields=self.readonly_fields,
                model_admin=self.model_admin,
                **options,
            )

    @property
    def errors(self):
        return self.form.errors

    logger.debug(">>> Entering errors()")
    logger.debug("<<< Exiting errors()")
    @property
    def non_field_errors(self):
        logger.debug(">>> Entering non_field_errors()")
        logger.debug("<<< Exiting non_field_errors()")
        return self.form.non_field_errors

    @property
    def fields(self):
        return self.form.fields

    logger.debug(">>> Entering fields()")
    logger.debug("fields(): fk → %s", fk)
    logger.debug("fields(self=%s): empty_form → %s", self, empty_form)
    logger.debug("fields(self=%s): meta_labels → %s", self, meta_labels)
    logger.debug("fields(self=%s): meta_help_texts → %s", self, meta_help_texts)
    logger.debug("fields(self=%s): form_field → %s", self, form_field)
    logger.debug("fields(self=%s): widget_is_hidden → %s", self, widget_is_hidden)
    logger.debug("fields(self=%s): form → %s", self, form)
    logger.debug("fields(self=%s): label → %s", self, label)
    logger.debug("<<< Exiting fields()")
    @property
    def is_bound(self):
        return self.form.is_bound

    logger.debug(">>> Entering is_bound()")
    logger.debug("<<< Exiting is_bound()")
    @property
    def media(self):
        media = self.form.media
        for fs in self:
            media += fs.media
        logger.debug("<<< Exiting media()")
        return media


class Fieldset:
    def __init__(
        self,
        form,
        name=None,
        readonly_fields=(),
        fields=(),
        classes=(),
        description=None,
        model_admin=None,
    ):
        self.form = form
        self.name, self.fields = name, fields
        self.classes = " ".join(classes)
        self.description = description
        self.model_admin = model_admin
        self.readonly_fields = readonly_fields

    @property
    def media(self):
        return forms.Media()

    logger.debug(">>> Entering media()")
    logger.debug("media(self=%s): media → %s", self, media)
    logger.debug("<<< Exiting media()")
    @cached_property
    def is_collapsible(self):
        logger.debug(">>> Entering is_collapsible()")
        if any(field in self.fields for field in self.form.errors):
            return False
        logger.debug("<<< Exiting is_collapsible()")
        return "collapse" in self.classes

    def __iter__(self):
        for field in self.fields:
            yield Fieldline(
                self.form, field, self.readonly_fields, model_admin=self.model_admin
            )


class Fieldline:
    def __init__(self, form, field, readonly_fields=None, model_admin=None):
        self.form = form  # A django.forms.Form instance
        if not hasattr(field, "__iter__") or isinstance(field, str):
            self.fields = [field]
        else:
            self.fields = field
        self.has_visible_field = not all(
            field in self.form.fields and self.form.fields[field].widget.is_hidden
            for field in self.fields
        )
        self.model_admin = model_admin
        if readonly_fields is None:
            readonly_fields = ()
            logger.debug("<<< Exiting __init__(form=%s,field=%s,readonly_fields=%s,model_admin=%s)", form, field, readonly_fields, model_admin)
        self.readonly_fields = readonly_fields
        logger.debug(">>> Entering __init__(form=%s,field=%s,is_first=%s)", form, field, is_first)
        logger.debug("__init__(self=%s,form=%s,field=%s,is_first=%s): self.field → %s", self, form, field, is_first, self.field)
        logger.debug("__init__(self=%s,form=%s,field=%s,is_first=%s): self.is_first → %s", self, form, field, is_first, self.is_first)
        logger.debug("__init__(form=%s,field=%s,is_first=%s): self.is_checkbox → %s", form, field, is_first, self.is_checkbox)
        logger.debug("__init__(self=%s,form=%s,field=%s,is_first=%s): self.is_readonly → %s", self, form, field, is_first, self.is_readonly)
        logger.debug("<<< Exiting __init__(form=%s,field=%s,is_first=%s)", form, field, is_first)

    def __iter__(self):
        for i, field in enumerate(self.fields):
            if field in self.readonly_fields:
                yield AdminReadonlyField(
                    self.form, field, is_first=(i == 0), model_admin=self.model_admin
                )
            else:
                yield AdminField(self.form, field, is_first=(i == 0))
                logger.debug(">>> Entering __iter__()")
                logger.debug("__iter__(self=%s): readonly_fields_for_editing → %s", self, readonly_fields_for_editing)
                logger.debug("__iter__(self=%s): view_on_site_url → %s", self, view_on_site_url)
                logger.debug("__iter__(self=%s): model_admin → %s", self, model_admin)
                logger.debug("<<< Exiting __iter__()")

    def errors(self):
        logger.debug(">>> Entering errors()")
        logger.debug("<<< Exiting errors()")
        return mark_safe(
            "\n".join(
                self.form[f].errors.as_ul()
                for f in self.fields
                if f not in self.readonly_fields
            ).strip("\n")
        )


class AdminField:
    def __init__(self, form, field, is_first):
        self.field = form[field]  # A django.forms.BoundField instance
        self.is_first = is_first  # Whether this field is first on the line
        self.is_checkbox = isinstance(self.field.field.widget, forms.CheckboxInput)
        self.is_readonly = False
        self.is_fieldset = self.field.field.widget.use_fieldset
        logger.debug("__init__(self=%s,form=%s,field=%s,is_first=%s): self.is_fieldset → %s", self, form, field, is_first, self.is_fieldset)
        logger.debug(">>> Entering __init__(form=%s,field=%s,is_first=%s,model_admin=%s)", form, field, is_first, model_admin)
        logger.debug("__init__(self=%s,form=%s,field=%s,is_first=%s,model_admin=%s): class_name → %s", self, form, field, is_first, model_admin, class_name)
        logger.debug("__init__(form=%s,field=%s,is_first=%s,model_admin=%s): label → %s", form, field, is_first, model_admin, label)
        logger.debug("__init__(self=%s,form=%s,field=%s,is_first=%s,model_admin=%s): label → %s", self, form, field, is_first, model_admin, label)
        logger.debug("__init__(form=%s,field=%s,is_first=%s,model_admin=%s): help_text → %s", form, field, is_first, model_admin, help_text)
        logger.debug("__init__(self=%s,form=%s,field=%s,is_first=%s,model_admin=%s): help_text → %s", self, form, field, is_first, model_admin, help_text)
        logger.debug("__init__(self=%s,form=%s,field=%s,is_first=%s,model_admin=%s): is_hidden → %s", self, form, field, is_first, model_admin, is_hidden)
        logger.debug("__init__(self=%s,form=%s,field=%s,is_first=%s,model_admin=%s): self.field → %s", self, form, field, is_first, model_admin, self.field)
        logger.debug("<<< Exiting __init__(form=%s,field=%s,is_first=%s,model_admin=%s)", form, field, is_first, model_admin)
        logger.debug("__init__(self=%s,form=%s,field=%s,is_first=%s,model_admin=%s): self.form → %s", self, form, field, is_first, model_admin, self.form)
        logger.debug("__init__(self=%s,form=%s,field=%s,is_first=%s,model_admin=%s): self.model_admin → %s", self, form, field, is_first, model_admin, self.model_admin)
        logger.debug("__init__(self=%s,form=%s,field=%s,is_first=%s,model_admin=%s): self.is_first → %s", self, form, field, is_first, model_admin, self.is_first)
        logger.debug("__init__(self=%s,form=%s,field=%s,is_first=%s,model_admin=%s): self.is_checkbox → %s", self, form, field, is_first, model_admin, self.is_checkbox)
        logger.debug("__init__(self=%s,form=%s,field=%s,is_first=%s,model_admin=%s): self.is_readonly → %s", self, form, field, is_first, model_admin, self.is_readonly)
        logger.debug("__init__(form=%s,field=%s,is_first=%s,model_admin=%s): self.empty_value_display → %s", form, field, is_first, model_admin, self.empty_value_display)

    def label_tag(self):
        logger.debug(">>> Entering label_tag()")
        classes = []
        logger.debug("label_tag(self=%s): classes → %s", self, classes)
        contents = conditional_escape(self.field.label)
        logger.debug("label_tag(): contents → %s", contents)
        logger.debug("label_tag(self=%s): contents → %s", self, contents)
        if self.is_checkbox:
            classes.append("vCheckboxLabel")

        if self.field.field.required:
            classes.append("required")
            logger.debug("label_tag(self=%s): tag → %s", self, tag)
            logger.debug("label_tag(self=%s): label_suffix → %s", self, label_suffix)
            logger.debug("label_tag(self=%s): attrs → %s", self, attrs)
        if not self.is_first:
            classes.append("inline")
        attrs = {"class": " ".join(classes)} if classes else {}
        tag = "legend" if self.is_fieldset else None
        # checkboxes should not have a label suffix as the checkbox appears
        # to the left of the label.
        logger.debug("<<< Exiting label_tag()")
        return self.field.label_tag(
            contents=mark_safe(contents),
            attrs=attrs,
            label_suffix="" if self.is_checkbox else None,
            tag=tag,
        )

    def errors(self):
        return mark_safe(self.field.errors.as_ul())


class AdminReadonlyField:
    def __init__(self, form, field, is_first, model_admin=None):
        # Make self.field look a little bit like a field. This means that
        # {{ field.name }} must be a useful class name to identify the field.
        # For convenience, store other field-related data here too.
        if callable(field):
            class_name = field.__name__ if field.__name__ != "<lambda>" else ""
        else:
            class_name = field

        if form._meta.labels and class_name in form._meta.labels:
            label = form._meta.labels[class_name]
        else:
            label = label_for_field(field, form._meta.model, model_admin, form=form)

        if form._meta.help_texts and class_name in form._meta.help_texts:
            help_text = form._meta.help_texts[class_name]
        else:
            help_text = help_text_for_field(class_name, form._meta.model)

        if field in form.fields:
            is_hidden = form.fields[field].widget.is_hidden
        else:
            is_hidden = False

        self.field = {
            "name": class_name,
            "label": label,
            "help_text": help_text,
            "field": field,
            "is_hidden": is_hidden,
        }
        self.form = form
        self.model_admin = model_admin
        self.is_first = is_first
        self.is_checkbox = False
        self.is_readonly = True
        self.empty_value_display = model_admin.get_empty_value_display()

    def label_tag(self):
        attrs = {}
        if not self.is_first:
            attrs["class"] = "inline"
        label = self.field["label"]
        logger.debug("get_admin_url(self=%s,remote_field=%s,remote_obj=%s): url_name → %s", self, remote_field, remote_obj, url_name)
        logger.info("get_admin_url(self=%s,remote_field=%s,remote_obj=%s): url → %s", self, remote_field, remote_obj, url)
        return format_html(
            "<label{}>{}{}</label>",
            flatatt(attrs),
            capfirst(label),
            self.form.label_suffix,
        )

    def get_admin_url(self, remote_field, remote_obj):
        logger.debug(">>> Entering get_admin_url(remote_field=%s,remote_obj=%s)", remote_field, remote_obj)
        url_name = "admin:%s_%s_change" % (
            remote_field.model._meta.app_label,
            remote_field.model._meta.model_name,
        )
        try:
            url = reverse(
                url_name,
                args=[quote(remote_obj.pk)],
                current_app=self.model_admin.admin_site.name,
            )
            logger.debug("get_admin_url(self=%s,remote_field=%s,remote_obj=%s): args → %s", self, remote_field, remote_obj, args)
            logger.debug("get_admin_url(remote_field=%s,remote_obj=%s): args → %s", remote_field, remote_obj, args)
            logger.debug("get_admin_url(self=%s,remote_field=%s,remote_obj=%s): current_app → %s", self, remote_field, remote_obj, current_app)
            return format_html('<a href="{}">{}</a>', url, remote_obj)
        except NoReverseMatch:
            logger.debug("<<< Exiting get_admin_url(remote_field=%s,remote_obj=%s)", remote_field, remote_obj)
            logger.error("Exception in get_admin_url(remote_field=%s,remote_obj=%s)", remote_field, remote_obj, exc_info=True)
            return str(remote_obj)

    def contents(self):
        logger.debug(">>> Entering contents()")
        from django.contrib.admin.templatetags.admin_list import _boolean_icon

        field, obj, model_admin = (
            self.field["field"],
            self.form.instance,
            self.model_admin,
        )
        try:
            f, attr, value = lookup_field(field, obj, model_admin)
            logger.debug("contents(): result_repr → %s", result_repr)
            logger.debug("contents(self=%s): result_repr → %s", self, result_repr)
        except (AttributeError, ValueError, ObjectDoesNotExist):
            logger.error("Exception in contents()", exc_info=True)
            result_repr = self.empty_value_display
        else:
            if f is None:
                if getattr(attr, "boolean", False):
                    result_repr = _boolean_icon(value)
                else:
                    if hasattr(value, "__html__"):
                        result_repr = value
                    else:
                        result_repr = linebreaksbr(value)
            else:
                if isinstance(f.remote_field, ManyToManyRel) and value is not None:
                    result_repr = ", ".join(map(str, value.all()))
                elif (
                    isinstance(f.remote_field, (ForeignObjectRel, OneToOneField))
                    and value is not None
                ):
                    result_repr = self.get_admin_url(f.remote_field, value)
                else:
                    result_repr = display_for_field(value, f, self.empty_value_display)
                result_repr = linebreaksbr(result_repr)
        logger.debug("<<< Exiting contents()")
        return conditional_escape(result_repr)


class InlineAdminFormSet:
    """
    A wrapper around an inline formset for use in the admin system.
    """

    def __init__(
        self,
        inline,
        formset,
        fieldsets,
        prepopulated_fields=None,
        readonly_fields=None,
        model_admin=None,
        has_add_permission=True,
        has_change_permission=True,
        has_delete_permission=True,
        has_view_permission=True,
    ):
        self.opts = inline
        self.formset = formset
        self.fieldsets = fieldsets
        self.model_admin = model_admin
        if readonly_fields is None:
            readonly_fields = ()
        self.readonly_fields = readonly_fields
        if prepopulated_fields is None:
            prepopulated_fields = {}
        self.prepopulated_fields = prepopulated_fields
        self.classes = " ".join(inline.classes) if inline.classes else ""
        self.has_add_permission = has_add_permission
        self.has_change_permission = has_change_permission
        self.has_delete_permission = has_delete_permission
        self.has_view_permission = has_view_permission

    def __iter__(self):
        logger.debug(">>> Entering __iter__()")
        if self.has_change_permission:
            readonly_fields_for_editing = self.readonly_fields
        else:
            readonly_fields_for_editing = self.readonly_fields + flatten_fieldsets(
                self.fieldsets
            )

        for form, original in zip(
            self.formset.initial_forms, self.formset.get_queryset()
        ):
            view_on_site_url = self.opts.get_view_on_site_url(original)
            yield InlineAdminForm(
                self.formset,
                form,
                self.fieldsets,
                self.prepopulated_fields,
                original,
                readonly_fields_for_editing,
                model_admin=self.opts,
                view_on_site_url=view_on_site_url,
            )
        for form in self.formset.extra_forms:
            yield InlineAdminForm(
                self.formset,
                form,
                self.fieldsets,
                self.prepopulated_fields,
                None,
                self.readonly_fields,
                model_admin=self.opts,
            )
        if self.has_add_permission:
            yield InlineAdminForm(
                self.formset,
                self.formset.empty_form,
                self.fieldsets,
                self.prepopulated_fields,
                None,
                self.readonly_fields,
                model_admin=self.opts,
            )
            logger.debug("<<< Exiting __iter__()")

    def fields(self):
        logger.debug(">>> Entering fields()")
        fk = getattr(self.formset, "fk", None)
        empty_form = self.formset.empty_form
        meta_labels = empty_form._meta.labels or {}
        meta_help_texts = empty_form._meta.help_texts or {}
        for i, field_name in enumerate(flatten_fieldsets(self.fieldsets)):
            if fk and fk.name == field_name:
                continue
            if not self.has_change_permission or field_name in self.readonly_fields:
                form_field = empty_form.fields.get(field_name)
                widget_is_hidden = False
                if form_field is not None:
                    widget_is_hidden = form_field.widget.is_hidden
                yield {
                    "name": field_name,
                    "label": meta_labels.get(field_name)
                    or label_for_field(
                        field_name,
                        self.opts.model,
                        self.opts,
                        form=empty_form,
                    ),
                    "widget": {"is_hidden": widget_is_hidden},
                    "required": False,
                    "help_text": meta_help_texts.get(field_name)
                    or help_text_for_field(field_name, self.opts.model),
                }
            else:
                form_field = empty_form.fields[field_name]
                label = form_field.label
                if label is None:
                    label = label_for_field(
                        field_name, self.opts.model, self.opts, form=empty_form
                    )
                yield {
                    "name": field_name,
                    "label": label,
                    "widget": form_field.widget,
                    "required": form_field.required,
                    "help_text": form_field.help_text,
                }
                logger.debug("<<< Exiting fields()")

    def inline_formset_data(self):
        verbose_name = self.opts.verbose_name
        return json.dumps(
            {
                "name": "#%s" % self.formset.prefix,
                "options": {
                    "prefix": self.formset.prefix,
                    "addText": gettext("Add another %(verbose_name)s")
                    % {
                        "verbose_name": capfirst(verbose_name),
                    },
                    "deleteText": gettext("Remove"),
                },
            }
        )

    @property
    def forms(self):
        logger.debug(">>> Entering forms()")
        logger.debug("<<< Exiting forms()")
        return self.formset.forms

    @cached_property
    def is_collapsible(self):
        if any(self.formset.errors):
            return False
        return "collapse" in self.classes

    def non_form_errors(self):
        logger.debug(">>> Entering non_form_errors()")
        logger.debug("<<< Exiting non_form_errors()")
        return self.formset.non_form_errors()

    @property
    def is_bound(self):
        logger.debug(">>> Entering is_bound()")
        return self.formset.is_bound

    @property
    def total_form_count(self):
        logger.debug(">>> Entering total_form_count()")
        logger.debug("<<< Exiting total_form_count()")
        return self.formset.total_form_count

    @property
    def media(self):
        logger.debug(">>> Entering media()")
        media = self.opts.media + self.formset.media
        for fs in self:
            media += fs.media
        return media


class InlineAdminForm(AdminForm):
    """
    A wrapper around an inline form for use in the admin system.
    """

    def __init__(
        self,
        formset,
        form,
        fieldsets,
        prepopulated_fields,
        original,
        readonly_fields=None,
        model_admin=None,
        view_on_site_url=None,
    ):
        self.formset = formset
        self.model_admin = model_admin
        self.original = original
        self.show_url = original and view_on_site_url is not None
        self.absolute_url = view_on_site_url
        super().__init__(
            form, fieldsets, prepopulated_fields, readonly_fields, model_admin
        )
        logger.debug(">>> Entering __init__(formset=%s)", formset)
        logger.debug("__init__(self=%s,formset=%s): self.formset → %s", self, formset, self.formset)
        logger.debug("<<< Exiting __init__(formset=%s)", formset)

    def __iter__(self):
        for name, options in self.fieldsets:
            yield InlineFieldset(
                self.formset,
                self.form,
                name,
                self.readonly_fields,
                model_admin=self.model_admin,
                **options,
            )

    def needs_explicit_pk_field(self):
        logger.debug(">>> Entering needs_explicit_pk_field()")
        return (
            # Auto fields are editable, so check for auto or non-editable pk.
            self.form._meta.model._meta.auto_field
            or not self.form._meta.model._meta.pk.editable
            # The pk can be editable, but excluded from the inline.
            or (
                self.form._meta.exclude
                and self.form._meta.model._meta.pk.name in self.form._meta.exclude
            )
            or
            # Also search any parents for an auto field. (The pk info is
            # propagated to child models so that does not need to be checked
            # in parents.)
            any(
                parent._meta.auto_field or not parent._meta.model._meta.pk.editable
                for parent in self.form._meta.model._meta.all_parents
            )
        )
        logger.debug("<<< Exiting needs_explicit_pk_field()")

    def pk_field(self):
        logger.debug(">>> Entering pk_field()")
        logger.debug("<<< Exiting pk_field()")
        return AdminField(self.form, self.formset._pk_field.name, False)

    def fk_field(self):
        logger.debug(">>> Entering fk_field()")
        fk = getattr(self.formset, "fk", None)
        logger.debug("fk_field(): fk → %s", fk)
        if fk:
            return AdminField(self.form, fk.name, False)
        else:
            logger.debug("<<< Exiting fk_field()")
            return ""

    def deletion_field(self):
        logger.debug(">>> Entering deletion_field()")
        from django.forms.formsets import DELETION_FIELD_NAME

        logger.debug("<<< Exiting deletion_field()")
        return AdminField(self.form, DELETION_FIELD_NAME, False)


class InlineFieldset(Fieldset):
    def __init__(self, formset, *args, **kwargs):
        self.formset = formset
        super().__init__(*args, **kwargs)
        logger.debug(">>> Entering __init__(form=%s,inline_formsets=%s)", form, inline_formsets)

    def __iter__(self):
        fk = getattr(self.formset, "fk", None)
        for field in self.fields:
            if not fk or fk.name != field:
                yield Fieldline(
                    self.form, field, self.readonly_fields, model_admin=self.model_admin
                )


class AdminErrorList(forms.utils.ErrorList):
    """Store errors for the form/formsets in an add/change view."""

    def __init__(self, form, inline_formsets):
        super().__init__()

        if form.is_bound:
            self.extend(form.errors.values())
            for inline_formset in inline_formsets:
                self.extend(inline_formset.non_form_errors())
                for errors_in_inline_form in inline_formset.errors:
                    self.extend(errors_in_inline_form.values())
                    logger.debug("<<< Exiting __init__(form=%s,inline_formsets=%s)", form, inline_formsets)
