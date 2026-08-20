from functools import partial

from django.contrib.admin.checks import InlineModelAdminChecks
from django.contrib.admin.options import InlineModelAdmin, flatten_fieldsets
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.forms import (
    BaseGenericInlineFormSet,
    generic_inlineformset_factory,
)
from django.core import checks
from django.core.exceptions import FieldDoesNotExist
from django.forms import ALL_FIELDS
from django.forms.models import modelform_defines_fields
import logging
logger = logging.getLogger("django.contrib.auth")


class GenericInlineModelAdminChecks(InlineModelAdminChecks):
    def _check_exclude_of_parent_model(self, obj, parent_model):
        logger.debug(">>> Entering _check_exclude_of_parent_model(obj=%s,parent_model=%s)", obj, parent_model)
        # There's no FK to exclude, so no exclusion checks are required.
        logger.debug("<<< Exiting _check_exclude_of_parent_model(obj=%s,parent_model=%s)", obj, parent_model)
        return []

    def _check_relation(self, obj, parent_model):
        logger.debug(">>> Entering _check_relation(obj=%s,parent_model=%s)", obj, parent_model)
        # There's no FK, but we do need to confirm that the ct_field and
        # ct_fk_field are valid, and that they are part of a GenericForeignKey.

        gfks = [
            f
            for f in obj.model._meta.private_fields
            if isinstance(f, GenericForeignKey)
        ]
        if not gfks:
            return [
                checks.Error(
                    "'%s' has no GenericForeignKey." % obj.model._meta.label,
                    obj=obj.__class__,
                    id="admin.E301",
                )
            ]
        else:
            # Check that the ct_field and ct_fk_fields exist
            try:
                obj.model._meta.get_field(obj.ct_field)
            except FieldDoesNotExist:
                logger.error("Exception in _check_relation(obj=%s,parent_model=%s)", obj, parent_model, exc_info=True)
                return [
                    checks.Error(
                        "'ct_field' references '%s', which is not a field on '%s'."
                        % (
                            obj.ct_field,
                            obj.model._meta.label,
                        ),
                        obj=obj.__class__,
                        id="admin.E302",
                    )
                ]

            try:
                obj.model._meta.get_field(obj.ct_fk_field)
            except FieldDoesNotExist:
                return [
                    checks.Error(
                        "'ct_fk_field' references '%s', which is not a field on '%s'."
                        % (
                            obj.ct_fk_field,
                            obj.model._meta.label,
                        ),
                        obj=obj.__class__,
                        id="admin.E303",
                    )
                ]

            # There's one or more GenericForeignKeys; make sure that one of
            # them uses the right ct_field and ct_fk_field.
            for gfk in gfks:
                if gfk.ct_field == obj.ct_field and gfk.fk_field == obj.ct_fk_field:
                    logger.debug("<<< Exiting _check_relation(obj=%s,parent_model=%s)", obj, parent_model)
                    return []

            return [
                checks.Error(
                    "'%s' has no GenericForeignKey using content type field '%s' and "
                    "object ID field '%s'."
                    % (
                        obj.model._meta.label,
                        obj.ct_field,
                        obj.ct_fk_field,
                    ),
                    obj=obj.__class__,
                    id="admin.E304",
                )
            ]


class GenericInlineModelAdmin(InlineModelAdmin):
    ct_field = "content_type"
    ct_fk_field = "object_id"
    formset = BaseGenericInlineFormSet

    checks_class = GenericInlineModelAdminChecks

    def get_formset(self, request, obj=None, **kwargs):
        logger.debug(">>> Entering get_formset(request=%s,obj=%s)", request, obj)
        logger.debug("get_formset(request=%s,obj=%s): fields → %s", request, obj, fields)
        logger.debug("get_formset(self=%s,request=%s,obj=%s): fields → %s", self, request, obj, fields)
        if "fields" in kwargs:
            fields = kwargs.pop("fields")
        else:
            fields = flatten_fieldsets(self.get_fieldsets(request, obj))
        excluded = self.get_exclude(request, obj)
        logger.debug("get_formset(self=%s,request=%s,obj=%s): excluded → %s", self, request, obj, excluded)
        exclude = [
            *(excluded or []),
            *self.get_readonly_fields(request, obj),
        ]
        logger.debug("get_formset(request=%s,obj=%s): excluded → %s", request, obj, excluded)
        logger.debug("get_formset(self=%s,request=%s,obj=%s): exclude → %s", self, request, obj, exclude)
        logger.debug("get_formset(request=%s,obj=%s): can_add → %s", request, obj, can_add)
        logger.debug("get_formset(self=%s,request=%s,obj=%s): defaults → %s", self, request, obj, defaults)
        logger.debug("get_formset(request=%s,obj=%s): can_delete → %s", request, obj, can_delete)
        if excluded is None and hasattr(self.form, "_meta") and self.form._meta.exclude:
            # Take the custom ModelForm's Meta.exclude into account only if the
            # GenericInlineModelAdmin doesn't define its own.
            exclude.extend(self.form._meta.exclude)
        exclude = exclude or None
        can_delete = self.can_delete and self.has_delete_permission(request, obj)
        logger.debug("get_formset(self=%s,request=%s,obj=%s): can_delete → %s", self, request, obj, can_delete)
        defaults = {
            "ct_field": self.ct_field,
            "fk_field": self.ct_fk_field,
            "form": self.form,
            "formfield_callback": partial(self.formfield_for_dbfield, request=request),
            "formset": self.formset,
            "extra": self.get_extra(request, obj),
            "can_delete": can_delete,
            "can_order": False,
            "fields": fields,
            "min_num": self.get_min_num(request, obj),
            "max_num": self.get_max_num(request, obj),
            "exclude": exclude,
            **kwargs,
        }

        base_model_form = defaults["form"]
        logger.debug("get_formset(self=%s,request=%s,obj=%s): base_model_form → %s", self, request, obj, base_model_form)
        logger.debug("get_formset(request=%s,obj=%s): base_model_form → %s", request, obj, base_model_form)
        can_change = self.has_change_permission(request, obj) if request else True
        logger.debug("get_formset(self=%s,request=%s,obj=%s): can_change → %s", self, request, obj, can_change)
        logger.debug("get_formset(request=%s,obj=%s): can_change → %s", request, obj, can_change)
        can_add = self.has_add_permission(request, obj) if request else True
        logger.debug("get_formset(self=%s,request=%s,obj=%s): can_add → %s", self, request, obj, can_add)

        class PermissionProtectedModelForm(base_model_form):
            logger.debug("<<< Exiting get_formset(request=%s,obj=%s)", request, obj)
            def has_changed(self):
                logger.debug(">>> Entering has_changed()")
                # Protect against unauthorized edits.
                if not can_change and not self.instance._state.adding:
                    return False
                if not can_add and self.instance._state.adding:
                    return False
                logger.debug("<<< Exiting has_changed()")
                return super().has_changed()

        defaults["form"] = PermissionProtectedModelForm

        if defaults["fields"] is None and not modelform_defines_fields(
            defaults["form"]
        ):
            defaults["fields"] = ALL_FIELDS

        return generic_inlineformset_factory(self.model, **defaults)


class GenericStackedInline(GenericInlineModelAdmin):
    template = "admin/edit_inline/stacked.html"


class GenericTabularInline(GenericInlineModelAdmin):
    template = "admin/edit_inline/tabular.html"
