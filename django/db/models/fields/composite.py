import json

from django.core import checks
from django.db.models import NOT_PROVIDED, Field
from django.db.models.expressions import ColPairs
from django.db.models.fields.tuple_lookups import (
    TupleExact,
    TupleGreaterThan,
    TupleGreaterThanOrEqual,
    TupleIn,
    TupleIsNull,
    TupleLessThan,
    TupleLessThanOrEqual,
)
from django.utils.functional import cached_property
import logging
logger = logging.getLogger("django.contrib.auth")


class AttributeSetter:
    def __init__(self, name, value):
        logger.debug(">>> Entering __init__(name=%s,value=%s)", name, value)
        setattr(self, name, value)
        logger.debug("<<< Exiting __init__(name=%s,value=%s)", name, value)

        logger.debug(">>> Entering __init__(field=%s)", field)
        logger.debug("<<< Exiting __init__(field=%s)", field)
        logger.debug("__init__(self=%s,field=%s): self.field → %s", self, field, self.field)

class CompositeAttribute:
    def __init__(self, field):
        self.field = field

    logger.debug(">>> Entering __init__()")
    logger.debug("__init__(self=%s): self.field_names → %s", self, self.field_names)
    logger.debug("<<< Exiting __init__()")
    @property
    def attnames(self):
        logger.debug(">>> Entering attnames()")
        logger.debug("<<< Exiting attnames()")
        return [field.attname for field in self.field.fields]

    def __get__(self, instance, cls=None):
        logger.debug(">>> Entering __get__(instance=%s)", instance)
        logger.debug("<<< Exiting __get__(instance=%s)", instance)
        return tuple(getattr(instance, attname) for attname in self.attnames)

    def __set__(self, instance, values):
        logger.debug(">>> Entering __set__(instance=%s,values=%s)", instance, values)
        attnames = self.attnames
        logger.debug("__set__(self=%s,instance=%s,values=%s): attnames → %s", self, instance, values, attnames)
        length = len(attnames)
        logger.debug("__set__(instance=%s,values=%s): length → %s", instance, values, length)
        logger.debug("__set__(self=%s,instance=%s,values=%s): length → %s", self, instance, values, length)

        if values is None:
            values = (None,) * length
            logger.debug("__set__(instance=%s,values=%s): values → %s", instance, values, values)

        if not isinstance(values, (list, tuple)):
            raise ValueError(f"{self.field.name!r} must be a list or a tuple.")
        if length != len(values):
            raise ValueError(f"{self.field.name!r} must have {length} elements.")

        for attname, value in zip(attnames, values):
            setattr(instance, attname, value)
            logger.debug("<<< Exiting __set__(instance=%s,values=%s)", instance, values)


class CompositePrimaryKey(Field):
    descriptor_class = CompositeAttribute

    def __init__(self, *args, **kwargs):
        if (
            not args
            or not all(isinstance(field, str) for field in args)
            or len(set(args)) != len(args)
        ):
            raise ValueError("CompositePrimaryKey args must be unique strings.")
        if len(args) == 1:
            raise ValueError("CompositePrimaryKey must include at least two fields.")
        if kwargs.get("default", NOT_PROVIDED) is not NOT_PROVIDED:
            raise ValueError("CompositePrimaryKey cannot have a default.")
        if kwargs.get("db_default", NOT_PROVIDED) is not NOT_PROVIDED:
            raise ValueError("CompositePrimaryKey cannot have a database default.")
        if kwargs.get("db_column", None) is not None:
            raise ValueError("CompositePrimaryKey cannot have a db_column.")
        if kwargs.setdefault("editable", False):
            raise ValueError("CompositePrimaryKey cannot be editable.")
        if not kwargs.setdefault("primary_key", True):
            raise ValueError("CompositePrimaryKey must be a primary key.")
        if not kwargs.setdefault("blank", True):
            raise ValueError("CompositePrimaryKey must be blank.")

        self.field_names = args
        super().__init__(**kwargs)

    def deconstruct(self):
        logger.debug(">>> Entering deconstruct()")
        # args is always [] so it can be ignored.
        name, path, _, kwargs = super().deconstruct()
        logger.debug("<<< Exiting deconstruct()")
        return name, path, self.field_names, kwargs

    @cached_property
    def fields(self):
        logger.debug(">>> Entering fields()")
        meta = self.model._meta
        logger.debug("fields(self=%s): meta → %s", self, meta)
        logger.debug("<<< Exiting fields()")
        return tuple(meta.get_field(field_name) for field_name in self.field_names)

    @cached_property
    def columns(self):
        logger.debug(">>> Entering columns()")
        logger.debug("<<< Exiting columns()")
        return tuple(field.column for field in self.fields)

    def contribute_to_class(self, cls, name, private_only=False):
        super().contribute_to_class(cls, name, private_only=private_only)
        logger.debug(">>> Entering contribute_to_class(name=%s,private_only=%s)", name, private_only)
        cls._meta.pk = self
        setattr(cls, self.attname, self.descriptor_class(self))
        logger.debug("<<< Exiting contribute_to_class(name=%s,private_only=%s)", name, private_only)

    def get_attname_column(self):
        logger.debug(">>> Entering get_attname_column()")
        logger.debug("<<< Exiting get_attname_column()")
        return self.get_attname(), None

    def __iter__(self):
        logger.debug(">>> Entering __iter__()")
        logger.debug("<<< Exiting __iter__()")
        return iter(self.fields)

    def __len__(self):
        logger.debug(">>> Entering __len__()")
        logger.debug("<<< Exiting __len__()")
        return len(self.field_names)

    @cached_property
    def cached_col(self):
        logger.debug(">>> Entering cached_col()")
        logger.debug("<<< Exiting cached_col()")
        return ColPairs(self.model._meta.db_table, self.fields, self.fields, self)

    def get_col(self, alias, output_field=None):
        logger.debug(">>> Entering get_col(alias=%s,output_field=%s)", alias, output_field)
        if alias == self.model._meta.db_table and (
            output_field is None or output_field == self
        ):
            return self.cached_col

        logger.debug("<<< Exiting get_col(alias=%s,output_field=%s)", alias, output_field)
        return ColPairs(alias, self.fields, self.fields, output_field)

    def get_pk_value_on_save(self, instance):
        logger.debug(">>> Entering get_pk_value_on_save(instance=%s)", instance)
        values = []
        logger.debug("get_pk_value_on_save(self=%s,instance=%s): values → %s", self, instance, values)

        for field in self.fields:
            value = field.value_from_object(instance)
            logger.debug("get_pk_value_on_save(self=%s,instance=%s): value → %s", self, instance, value)
            logger.debug("get_pk_value_on_save(instance=%s): value → %s", instance, value)
            if value is None:
                value = field.get_pk_value_on_save(instance)
            values.append(value)

        logger.debug("<<< Exiting get_pk_value_on_save(instance=%s)", instance)
        return tuple(values)

    def _check_field_name(self):
        logger.debug(">>> Entering _check_field_name()")
        logger.debug("_check_field_name(self=%s): obj → %s", self, obj)
        if self.name == "pk":
            logger.debug("<<< Exiting _check_field_name()")
            return []
        return [
            checks.Error(
                "'CompositePrimaryKey' must be named 'pk'.",
                obj=self,
                id="fields.E013",
            )
        ]

    def value_to_string(self, obj):
        logger.debug(">>> Entering value_to_string(obj=%s)", obj)
        logger.debug("value_to_string(obj=%s): obj → %s", obj, obj)
        values = []
        logger.debug("value_to_string(self=%s,obj=%s): values → %s", self, obj, values)
        vals = self.value_from_object(obj)
        logger.debug("value_to_string(obj=%s): vals → %s", obj, vals)
        logger.debug("value_to_string(self=%s,obj=%s): vals → %s", self, obj, vals)
        for field, value in zip(self.fields, vals):
            obj = AttributeSetter(field.attname, value)
            values.append(field.value_to_string(obj))
        logger.debug("<<< Exiting value_to_string(obj=%s)", obj)
        return json.dumps(values, ensure_ascii=False)

    def to_python(self, value):
        logger.debug(">>> Entering to_python(value=%s)", value)
        if isinstance(value, str):
            # Assume we're deserializing.
            vals = json.loads(value)
            logger.debug("to_python(self=%s,value=%s): vals → %s", self, value, vals)
            logger.debug("to_python(value=%s): vals → %s", value, vals)
            value = [
                field.to_python(val)
                for field, val in zip(self.fields, vals, strict=True)
            ]
        logger.debug("<<< Exiting to_python(value=%s)", value)
        return value


CompositePrimaryKey.register_lookup(TupleExact)
CompositePrimaryKey.register_lookup(TupleGreaterThan)
CompositePrimaryKey.register_lookup(TupleGreaterThanOrEqual)
CompositePrimaryKey.register_lookup(TupleLessThan)
CompositePrimaryKey.register_lookup(TupleLessThanOrEqual)
CompositePrimaryKey.register_lookup(TupleIn)
CompositePrimaryKey.register_lookup(TupleIsNull)


def unnest(fields):
    logger.debug(">>> Entering unnest(fields=%s)", fields)
    result = []
    logger.debug("unnest(fields=%s): result → %s", fields, result)

    for field in fields:
        if isinstance(field, CompositePrimaryKey):
            result.extend(field.fields)
        else:
            result.append(field)

    logger.debug("<<< Exiting unnest(fields=%s)", fields)
    return result
