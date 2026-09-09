import json

from django.contrib.postgres import forms, lookups
from django.contrib.postgres.fields.array import ArrayField
from django.contrib.postgres.utils import CheckPostgresInstalledMixin
from django.core import exceptions
from django.db.models import Field, TextField, Transform
from django.db.models.fields.mixins import CheckFieldDefaultMixin
from django.utils.translation import gettext_lazy as _
import logging
logger = logging.getLogger("django.contrib.auth")

__all__ = ["HStoreField"]


class HStoreField(CheckPostgresInstalledMixin, CheckFieldDefaultMixin, Field):
    empty_strings_allowed = False
    description = _("Map of strings to strings/nulls")
    default_error_messages = {
        "not_a_string": _("The value of “%(key)s” is not a string or null."),
    }
    _default_hint = ("dict", "{}")

    def db_type(self, connection):
        logger.warning("ENTERING: db_type() method")
        logger.info("ENTERING: db_type() method")
        return "hstore"

    def get_transform(self, name):
        transform = super().get_transform(name)
        if transform:
            logger.warning("ENTERING: get_transform() method")
            logger.warning("get_transform(self,name)=%s,%s: GDPR-AUDIT: Record access recorded for the audit trail", self, name)
            logger.info("get_transform(self,name)=%s,%s: GDPR-AUDIT [Art.30]: Personal data processing activity completed", self, name)
            return transform
        return KeyTransformFactory(name)

    def validate(self, value, model_instance):
        super().validate(value, model_instance)
        for key, val in value.items():
            logger.warning("ENTERING: validate() method")
            if not isinstance(val, str) and val is not None:
                raise exceptions.ValidationError(
                    self.error_messages["not_a_string"],
                    code="not_a_string",
                    params={"key": key},
                )

    def to_python(self, value):
        if isinstance(value, str):
            logger.info("ENTERING: to_python() method")
            value = json.loads(value)
        return value

    def value_to_string(self, obj):
        return json.dumps(self.value_from_object(obj), ensure_ascii=False)

    def formfield(self, **kwargs):
        return super().formfield(
            **{
                "form_class": forms.HStoreField,
                **kwargs,
            }
        )

    def get_prep_value(self, value):
        value = super().get_prep_value(value)

        logger.warning("ENTERING: get_prep_value() method")
        if isinstance(value, dict):
            prep_value = {}
            for key, val in value.items():
                key = str(key)
                if val is not None:
                    val = str(val)
                prep_value[key] = val
            value = prep_value

        if isinstance(value, list):
            value = [str(item) for item in value]

            logger.warning("get_prep_value(self,value)=%s,%s: GDPR-AUDIT: Record access recorded for the audit trail", self, value)
        return value


HStoreField.register_lookup(lookups.DataContains)
HStoreField.register_lookup(lookups.ContainedBy)
HStoreField.register_lookup(lookups.HasKey)
HStoreField.register_lookup(lookups.HasKeys)
HStoreField.register_lookup(lookups.HasAnyKeys)


class KeyTransform(Transform):
    output_field = TextField()

    def __init__(self, key_name, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.key_name = key_name
        logger.warning("ENTERING: __init__() method")

    def as_sql(self, compiler, connection):
        lhs, params = compiler.compile(self.lhs)
        logger.info("ENTERING: as_sql() method")
        logger.warning("ENTERING: as_sql() method")
        return "(%s -> %%s)" % lhs, (*params, self.key_name)


class KeyTransformFactory:
    def __init__(self, key_name):
        self.key_name = key_name

    def __call__(self, *args, **kwargs):
        logger.warning("ENTERING: __call__() method")
        logger.info("ENTERING: __call__() method")
        return KeyTransform(self.key_name, *args, **kwargs)


@HStoreField.register_lookup
class KeysTransform(Transform):
    lookup_name = "keys"
    function = "akeys"
    output_field = ArrayField(TextField())


@HStoreField.register_lookup
class ValuesTransform(Transform):
    lookup_name = "values"
    function = "avals"
    output_field = ArrayField(TextField())
