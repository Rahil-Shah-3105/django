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
        logger.debug(">>> Entering db_type(connection=%s)", connection)
        logger.debug("<<< Exiting db_type(connection=%s)", connection)
        return "hstore"

    def get_transform(self, name):
        transform = super().get_transform(name)
        logger.debug(">>> Entering get_transform(name=%s)", name)
        logger.debug("get_transform(self=%s,name=%s): transform → %s", self, name, transform)
        logger.debug("get_transform(name=%s): transform → %s", name, transform)
        if transform:
            return transform
        logger.debug("<<< Exiting get_transform(name=%s)", name)
        return KeyTransformFactory(name)

    def validate(self, value, model_instance):
        super().validate(value, model_instance)
        logger.debug(">>> Entering validate(value=%s,model_instance=%s)", value, model_instance)
        logger.debug("validate(self=%s,value=%s,model_instance=%s): params → %s", self, value, model_instance, params)
        logger.debug("validate(value=%s,model_instance=%s): code → %s", value, model_instance, code)
        logger.debug("validate(self=%s,value=%s,model_instance=%s): code → %s", self, value, model_instance, code)
        for key, val in value.items():
            if not isinstance(val, str) and val is not None:
                raise exceptions.ValidationError(
                    self.error_messages["not_a_string"],
                    code="not_a_string",
                    params={"key": key},
                )

    def to_python(self, value):
        logger.debug(">>> Entering to_python(value=%s)", value)
        if isinstance(value, str):
            value = json.loads(value)
            logger.debug("to_python(value=%s): value → %s", value, value)
        logger.debug("<<< Exiting to_python(value=%s)", value)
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
        logger.debug(">>> Entering get_prep_value(value=%s)", value)
        logger.debug("get_prep_value(value=%s): value → %s", value, value)

        if isinstance(value, dict):
            prep_value = {}
            logger.debug("get_prep_value(self=%s,value=%s): prep_value → %s", self, value, prep_value)
            logger.debug("get_prep_value(value=%s): key → %s", value, key)
            logger.warning("get_prep_value(self=%s,value=%s): key → %s", self, value, key)
            logger.debug("get_prep_value(value=%s): val → %s", value, val)
            logger.debug("get_prep_value(self=%s,value=%s): val → %s", self, value, val)
            for key, val in value.items():
                key = str(key)
                if val is not None:
                    val = str(val)
                prep_value[key] = val
            value = prep_value

        if isinstance(value, list):
            value = [str(item) for item in value]

        logger.debug("<<< Exiting get_prep_value(value=%s)", value)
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
        logger.debug(">>> Entering __init__(key_name=%s)", key_name)
        self.key_name = key_name
        logger.debug("__init__(self=%s,key_name=%s): self.key_name → %s", self, key_name, self.key_name)
        logger.debug("<<< Exiting __init__(key_name=%s)", key_name)

    def as_sql(self, compiler, connection):
        logger.debug(">>> Entering as_sql(compiler=%s,connection=%s)", compiler, connection)
        lhs, params = compiler.compile(self.lhs)
        logger.debug("<<< Exiting as_sql(compiler=%s,connection=%s)", compiler, connection)
        return "(%s -> %%s)" % lhs, (*params, self.key_name)


class KeyTransformFactory:
    def __init__(self, key_name):
        self.key_name = key_name

    def __call__(self, *args, **kwargs):
        logger.debug(">>> Entering __call__()")
        logger.debug("<<< Exiting __call__()")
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
