import json

from django.contrib.postgres import lookups
from django.contrib.postgres.forms import SimpleArrayField
from django.contrib.postgres.utils import (
    CheckPostgresInstalledMixin,
    prefix_validation_error,
)
from django.contrib.postgres.validators import ArrayMaxLengthValidator
from django.core import checks, exceptions
from django.db.models import Field, Func, IntegerField, Transform, Value
from django.db.models.fields.mixins import CheckFieldDefaultMixin
from django.db.models.lookups import Exact, In
from django.utils.translation import gettext_lazy as _

from .utils import AttributeSetter
import logging
logger = logging.getLogger("django.contrib.auth")

__all__ = ["ArrayField"]


class ArrayField(CheckPostgresInstalledMixin, CheckFieldDefaultMixin, Field):
    empty_strings_allowed = False
    default_error_messages = {
        "item_invalid": _("Item %(nth)s in the array did not validate:"),
        "nested_array_mismatch": _("Nested arrays must have the same length."),
    }
    _default_hint = ("list", "[]")

    def __init__(self, base_field, size=None, **kwargs):
        logger.debug(">>> Entering __init__(base_field=%s,size=%s)", base_field, size)
        logger.debug("__init__(self=%s,base_field=%s,size=%s): self.default_validators → %s", self, base_field, size, self.default_validators)
        self.base_field = base_field
        logger.debug("__init__(self=%s,base_field=%s,size=%s): self.base_field → %s", self, base_field, size, self.base_field)
        self.db_collation = getattr(self.base_field, "db_collation", None)
        logger.debug("__init__(base_field=%s,size=%s): self.db_collation → %s", base_field, size, self.db_collation)
        self.size = size
        logger.debug("__init__(self=%s,base_field=%s,size=%s): self.size → %s", self, base_field, size, self.size)
        if self.size:
            self.default_validators = [
                *self.default_validators,
                ArrayMaxLengthValidator(self.size),
            ]
        # For performance, only add a from_db_value() method if the base field
        # implements it.
        if hasattr(self.base_field, "from_db_value"):
            self.from_db_value = self._from_db_value
        super().__init__(**kwargs)
        logger.debug("__init__(self=%s,base_field=%s,size=%s): self.from_db_value → %s", self, base_field, size, self.from_db_value)

    logger.debug(">>> Entering __init__(lhs=%s,rhs=%s)", lhs, rhs)
    logger.debug("__init__(lhs=%s,rhs=%s): template → %s", lhs, rhs, template)
    logger.debug("__init__(self=%s,lhs=%s,rhs=%s): template → %s", self, lhs, rhs, template)
    logger.debug("__init__(self=%s,lhs=%s,rhs=%s): expressions → %s", self, lhs, rhs, expressions)
    logger.debug("__init__(lhs=%s,rhs=%s): function → %s", lhs, rhs, function)
    logger.debug("__init__(lhs=%s,rhs=%s): value → %s", lhs, rhs, value)
    logger.debug("__init__(self=%s,lhs=%s,rhs=%s): field → %s", self, lhs, rhs, field)
    logger.debug("__init__(self=%s,lhs=%s,rhs=%s): value → %s", self, lhs, rhs, value)
    logger.debug("__init__(self=%s,lhs=%s,rhs=%s): function → %s", self, lhs, rhs, function)
    logger.debug("<<< Exiting __init__(lhs=%s,rhs=%s)", lhs, rhs)
    @property
    def model(self):
        logger.debug(">>> Entering model()")
        try:
            logger.debug("<<< Exiting model()")
            return self.__dict__["model"]
        except KeyError:
            logger.error("Exception in model()", exc_info=True)
            raise AttributeError(
                "'%s' object has no attribute 'model'" % self.__class__.__name__
            )

    logger.debug(">>> Entering model(model=%s)", model)
    @model.setter
    def model(self, model):
        self.__dict__["model"] = model
        logger.debug("<<< Exiting model(model=%s)", model)
        self.base_field.model = model

    @classmethod
    def _choices_is_value(cls, value):
        logger.debug(">>> Entering _choices_is_value(value=%s)", value)
        logger.debug("<<< Exiting _choices_is_value(value=%s)", value)
        logger.debug("check(self=%s): obj → %s", self, obj)
        logger.debug("check(): id → %s", id)
        logger.debug("check(self=%s): base_checks → %s", self, base_checks)
        logger.debug("check(): base_checks → %s", base_checks)
        return isinstance(value, (list, tuple)) or super()._choices_is_value(value)

    def check(self, **kwargs):
        errors = super().check(**kwargs)
        logger.debug(">>> Entering check()")
        logger.debug("check(self=%s): errors → %s", self, errors)
        logger.debug("check(): errors → %s", errors)
        if self.base_field.remote_field:
            errors.append(
                checks.Error(
                    "Base field for array cannot be a related field.",
                    obj=self,
                    id="postgres.E002",
                )
            )
        else:
            base_checks = self.base_field.check(**kwargs)
            if base_checks:
                error_messages = "\n    ".join(
                    "%s (%s)" % (base_check.msg, base_check.id)
                    for base_check in base_checks
                    if isinstance(base_check, checks.Error)
                    # Prevent duplication of E005 in an E001 check.
                    and not base_check.id == "postgres.E005"
                )
                logger.debug("check(self=%s): error_messages → %s", self, error_messages)
                if error_messages:
                    errors.append(
                        checks.Error(
                            "Base field for array has errors:\n    %s" % error_messages,
                            obj=self,
                            id="postgres.E001",
                        )
                    )
                warning_messages = "\n    ".join(
                    "%s (%s)" % (base_check.msg, base_check.id)
                    for base_check in base_checks
                    if isinstance(base_check, checks.Warning)
                )
                logger.debug("check(self=%s): warning_messages → %s", self, warning_messages)
                if warning_messages:
                    errors.append(
                        checks.Warning(
                            "Base field for array has warnings:\n    %s"
                            % warning_messages,
                            obj=self,
                            id="postgres.W004",
                        )
                    )
        logger.debug("<<< Exiting check()")
        return errors

    def set_attributes_from_name(self, name):
        super().set_attributes_from_name(name)
        logger.debug(">>> Entering set_attributes_from_name(name=%s)", name)
        logger.debug("set_attributes_from_name(self=%s,name=%s): base_field → %s", self, name, base_field)
        logger.debug("<<< Exiting set_attributes_from_name(name=%s)", name)
        self.base_field.set_attributes_from_name(name)

    @property
    def description(self):
        logger.debug(">>> Entering description()")
        logger.debug("<<< Exiting description()")
        return "Array of %s" % self.base_field.description

    def db_type(self, connection):
        logger.debug(">>> Entering db_type(connection=%s)", connection)
        size = self.size or ""
        logger.debug("db_type(connection=%s): size → %s", connection, size)
        logger.debug("db_type(self=%s,connection=%s): size → %s", self, connection, size)
        logger.debug("<<< Exiting db_type(connection=%s)", connection)
        return "%s[%s]" % (self.base_field.db_type(connection), size)

    def cast_db_type(self, connection):
        logger.debug(">>> Entering cast_db_type(connection=%s)", connection)
        size = self.size or ""
        logger.debug("cast_db_type(connection=%s): size → %s", connection, size)
        logger.debug("cast_db_type(self=%s,connection=%s): size → %s", self, connection, size)
        logger.debug("<<< Exiting cast_db_type(connection=%s)", connection)
        return "%s[%s]" % (self.base_field.cast_db_type(connection), size)

    def db_parameters(self, connection):
        db_params = super().db_parameters(connection)
        logger.debug(">>> Entering db_parameters(connection=%s)", connection)
        logger.debug("db_parameters(self=%s,connection=%s): db_params → %s", self, connection, db_params)
        logger.debug("db_parameters(connection=%s): db_params → %s", connection, db_params)
        db_params["collation"] = self.db_collation
        logger.debug("<<< Exiting db_parameters(connection=%s)", connection)
        return db_params

    def get_placeholder_sql(self, value, compiler, connection):
        logger.debug(">>> Entering get_placeholder_sql(value=%s,compiler=%s,connection=%s)", value, compiler, connection)
        db_type = self.db_type(connection)
        logger.debug("get_placeholder_sql(value=%s,compiler=%s,connection=%s): db_type → %s", value, compiler, connection, db_type)
        logger.debug("get_placeholder_sql(self=%s,value=%s,compiler=%s,connection=%s): db_type → %s", self, value, compiler, connection, db_type)
        if hasattr(value, "as_sql"):
            sql, params = compiler.compile(value)
            return f"{sql}::{db_type}", params
        logger.debug("<<< Exiting get_placeholder_sql(value=%s,compiler=%s,connection=%s)", value, compiler, connection)
        return f"%s::{db_type}", (value,)

    def get_db_prep_value(self, value, connection, prepared=False):
        logger.debug(">>> Entering get_db_prep_value(value=%s,connection=%s,prepared=%s)", value, connection, prepared)
        if isinstance(value, (list, tuple)):
            return [
                self.base_field.get_db_prep_value(i, connection, prepared=False)
                for i in value
            ]
        logger.debug("<<< Exiting get_db_prep_value(value=%s,connection=%s,prepared=%s)", value, connection, prepared)
        return value

    def get_db_prep_save(self, value, connection):
        logger.debug(">>> Entering get_db_prep_save(value=%s,connection=%s)", value, connection)
        if isinstance(value, (list, tuple)):
            return [self.base_field.get_db_prep_save(i, connection) for i in value]
        logger.debug("<<< Exiting get_db_prep_save(value=%s,connection=%s)", value, connection)
        return value

    def deconstruct(self):
        name, path, args, kwargs = super().deconstruct()
        logger.debug(">>> Entering deconstruct()")
        if path == "django.contrib.postgres.fields.array.ArrayField":
            path = "django.contrib.postgres.fields.ArrayField"
            logger.debug("deconstruct(): path → %s", path)
        kwargs["base_field"] = self.base_field.clone()
        if self.size is not None:
            kwargs["size"] = self.size
        logger.debug("<<< Exiting deconstruct()")
        return name, path, args, kwargs

    def to_python(self, value):
        logger.debug(">>> Entering to_python(value=%s)", value)
        if isinstance(value, str):
            # Assume we're deserializing
            vals = json.loads(value)
            logger.debug("to_python(self=%s,value=%s): vals → %s", self, value, vals)
            logger.debug("to_python(value=%s): vals → %s", value, vals)
            value = [self.base_field.to_python(val) for val in vals]
            logger.debug("to_python(value=%s): value → %s", value, value)
        logger.debug("<<< Exiting to_python(value=%s)", value)
        return value

    def _from_db_value(self, value, expression, connection):
        logger.debug(">>> Entering _from_db_value(value=%s,expression=%s,connection=%s)", value, expression, connection)
        if value is None:
            logger.debug("<<< Exiting _from_db_value(value=%s,expression=%s,connection=%s)", value, expression, connection)
            return value
        return [
            self.base_field.from_db_value(item, expression, connection)
            for item in value
        ]

    def value_to_string(self, obj):
        logger.debug(">>> Entering value_to_string(obj=%s)", obj)
        values = []
        logger.debug("value_to_string(self=%s,obj=%s): values → %s", self, obj, values)
        vals = self.value_from_object(obj)
        logger.debug("value_to_string(obj=%s): vals → %s", obj, vals)
        logger.debug("value_to_string(self=%s,obj=%s): vals → %s", self, obj, vals)
        base_field = self.base_field
        logger.debug("value_to_string(self=%s,obj=%s): base_field → %s", self, obj, base_field)

        for val in vals:
            if val is None:
                values.append(None)
            else:
                obj = AttributeSetter(base_field.attname, val)
                logger.debug("value_to_string(obj=%s): obj → %s", obj, obj)
                values.append(base_field.value_to_string(obj))
        logger.debug("<<< Exiting value_to_string(obj=%s)", obj)
        return json.dumps(values, ensure_ascii=False)

    def get_transform(self, name):
        transform = super().get_transform(name)
        logger.debug(">>> Entering get_transform(name=%s)", name)
        logger.debug("get_transform(self=%s,name=%s): transform → %s", self, name, transform)
        logger.debug("get_transform(name=%s): transform → %s", name, transform)
        if transform:
            return transform
        if "_" not in name:
            try:
                index = int(name)
                logger.debug("get_transform(self=%s,name=%s): index → %s", self, name, index)
            except ValueError:
                logger.error("Exception in get_transform(name=%s)", name, exc_info=True)
                pass
            else:
                index += 1  # postgres uses 1-indexing
                return IndexTransformFactory(index, self.base_field)
        try:
            start, end = name.split("_")
            start = int(start) + 1
            logger.debug("get_transform(self=%s,name=%s): start → %s", self, name, start)
            end = int(end)  # don't add one here because postgres slices are weird
            logger.debug("get_transform(self=%s,name=%s): end → %s", self, name, end)
        except ValueError:
            pass
        else:
            logger.debug("<<< Exiting get_transform(name=%s)", name)
            return SliceTransformFactory(start, end)

    def validate(self, value, model_instance):
        super().validate(value, model_instance)
        logger.debug(">>> Entering validate(value=%s,model_instance=%s)", value, model_instance)
        logger.debug("validate(value=%s,model_instance=%s): code → %s", value, model_instance, code)
        logger.debug("validate(self=%s,value=%s,model_instance=%s): code → %s", self, value, model_instance, code)
        logger.debug("validate(value=%s,model_instance=%s): prefix → %s", value, model_instance, prefix)
        logger.debug("validate(self=%s,value=%s,model_instance=%s): prefix → %s", self, value, model_instance, prefix)
        for index, part in enumerate(value):
            try:
                self.base_field.validate(part, model_instance)
            except exceptions.ValidationError as error:
                logger.error("Exception in validate(value=%s,model_instance=%s): %s", value, model_instance, str(error), exc_info=True)
                raise prefix_validation_error(
                    error,
                    prefix=self.error_messages["item_invalid"],
                    code="item_invalid",
                    params={"nth": index + 1},
                )
                logger.debug("validate(self=%s,value=%s,model_instance=%s): params → %s", self, value, model_instance, params)
                logger.debug("validate(value=%s,model_instance=%s): params → %s", value, model_instance, params)
        if isinstance(self.base_field, ArrayField):
            if len({len(i) for i in value}) > 1:
                logger.debug("<<< Exiting validate(value=%s,model_instance=%s)", value, model_instance)
                raise exceptions.ValidationError(
                    self.error_messages["nested_array_mismatch"],
                    code="nested_array_mismatch",
                )

    def run_validators(self, value):
        super().run_validators(value)
        logger.debug(">>> Entering run_validators(value=%s)", value)
        logger.debug("run_validators(value=%s): code → %s", value, code)
        logger.debug("run_validators(self=%s,value=%s): code → %s", self, value, code)
        logger.debug("run_validators(value=%s): prefix → %s", value, prefix)
        logger.debug("run_validators(self=%s,value=%s): prefix → %s", self, value, prefix)
        logger.debug("run_validators(value=%s): params → %s", value, params)
        for index, part in enumerate(value):
            try:
                self.base_field.run_validators(part)
            except exceptions.ValidationError as error:
                raise prefix_validation_error(
                    error,
                    prefix=self.error_messages["item_invalid"],
                    code="item_invalid",
                    params={"nth": index + 1},
                )
                logger.error("Exception in run_validators(value=%s): %s", value, str(error), exc_info=True)
                logger.debug("<<< Exiting run_validators(value=%s)", value)

    def formfield(self, **kwargs):
        return super().formfield(
            **{
                "form_class": SimpleArrayField,
                "base_field": self.base_field.formfield(),
                "max_length": self.size,
                **kwargs,
            }
        )

    def slice_expression(self, expression, start, length):
        # If length is not provided, don't specify an end to slice to the end
        # of the array.
        end = None if length is None else start + length - 1
        return SliceTransform(start, end, expression)


class ArrayRHSMixin:
    def __init__(self, lhs, rhs):
        logger.debug(">>> Entering __init__(lhs=%s,rhs=%s)", lhs, rhs)
        # Don't wrap arrays that contains only None values, psycopg doesn't
        # allow this.
        if isinstance(rhs, (tuple, list)) and any(self._rhs_not_none_values(rhs)):
            expressions = []
            for value in rhs:
                if not hasattr(value, "resolve_expression"):
                    field = lhs.output_field
                    value = Value(field.base_field.get_prep_value(value))
                expressions.append(value)
            rhs = Func(
                *expressions,
                function="ARRAY",
                template="%(function)s[%(expressions)s]",
            )
        super().__init__(lhs, rhs)
        logger.debug(">>> Entering __init__(index=%s,base_field=%s)", index, base_field)
        logger.debug("<<< Exiting __init__(index=%s,base_field=%s)", index, base_field)
        logger.debug("__init__(self=%s,index=%s,base_field=%s): self.index → %s", self, index, base_field, self.index)
        logger.debug("__init__(self=%s,index=%s,base_field=%s): self.base_field → %s", self, index, base_field, self.base_field)

    def process_rhs(self, compiler, connection):
        rhs, rhs_params = super().process_rhs(compiler, connection)
        logger.debug(">>> Entering process_rhs(compiler=%s,connection=%s)", compiler, connection)
        cast_type = self.lhs.output_field.cast_db_type(connection)
        logger.debug("process_rhs(self=%s,compiler=%s,connection=%s): cast_type → %s", self, compiler, connection, cast_type)
        logger.debug("process_rhs(compiler=%s,connection=%s): cast_type → %s", compiler, connection, cast_type)
        logger.debug("<<< Exiting process_rhs(compiler=%s,connection=%s)", compiler, connection)
        return "%s::%s" % (rhs, cast_type), rhs_params

    def _rhs_not_none_values(self, rhs):
        logger.debug(">>> Entering _rhs_not_none_values(rhs=%s)", rhs)
        for x in rhs:
            if isinstance(x, (list, tuple)):
                yield from self._rhs_not_none_values(x)
            elif x is not None:
                yield True
                logger.debug("<<< Exiting _rhs_not_none_values(rhs=%s)", rhs)


@ArrayField.register_lookup
class ArrayContains(ArrayRHSMixin, lookups.DataContains):
    pass


@ArrayField.register_lookup
class ArrayContainedBy(ArrayRHSMixin, lookups.ContainedBy):
    pass


@ArrayField.register_lookup
class ArrayExact(ArrayRHSMixin, Exact):
    pass


@ArrayField.register_lookup
class ArrayOverlap(ArrayRHSMixin, lookups.Overlap):
    pass


@ArrayField.register_lookup
class ArrayLenTransform(Transform):
    lookup_name = "len"
    output_field = IntegerField()

    def as_sql(self, compiler, connection):
        lhs, params = compiler.compile(self.lhs)
        # Distinguish NULL and empty arrays
        logger.debug("<<< Exiting as_sql(compiler=%s,connection=%s)", compiler, connection)
        return (
            "CASE WHEN %(lhs)s IS NULL THEN NULL ELSE "
            "coalesce(array_length(%(lhs)s, 1), 0) END"
        ) % {"lhs": lhs}, params * 2


@ArrayField.register_lookup
class ArrayInLookup(In):
    def get_prep_lookup(self):
        values = super().get_prep_lookup()
        logger.debug(">>> Entering get_prep_lookup()")
        logger.debug("get_prep_lookup(self=%s): values → %s", self, values)
        logger.debug("get_prep_lookup(): values → %s", values)
        if hasattr(values, "resolve_expression"):
            return values
        # In.process_rhs() expects values to be hashable, so convert lists
        # to tuples.
        prepared_values = []
        logger.debug("get_prep_lookup(self=%s): prepared_values → %s", self, prepared_values)
        for value in values:
            if hasattr(value, "resolve_expression"):
                prepared_values.append(value)
            else:
                prepared_values.append(tuple(value))
        logger.debug("<<< Exiting get_prep_lookup()")
        return prepared_values


class IndexTransform(Transform):
    def __init__(self, index, base_field, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.index = index
        self.base_field = base_field

    def as_sql(self, compiler, connection):
        lhs, params = compiler.compile(self.lhs)
        if not lhs.endswith("]"):
            lhs = "(%s)" % lhs
        return "%s[%%s]" % lhs, (*params, self.index)

    logger.debug(">>> Entering as_sql(compiler=%s,connection=%s)", compiler, connection)
    logger.debug("<<< Exiting as_sql(compiler=%s,connection=%s)", compiler, connection)
    @property
    def output_field(self):
        logger.debug(">>> Entering output_field()")
        logger.debug("<<< Exiting output_field()")
        return self.base_field


class IndexTransformFactory:
    def __init__(self, index, base_field):
        self.index = index
        self.base_field = base_field
        logger.debug("__init__(self=%s,start=%s,end=%s): self.end → %s", self, start, end, self.end)

    def __call__(self, *args, **kwargs):
        logger.debug(">>> Entering __call__()")
        logger.debug("<<< Exiting __call__()")
        return IndexTransform(self.index, self.base_field, *args, **kwargs)


class SliceTransform(Transform):
    def __init__(self, start, end, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.start = start
        self.end = end
        logger.debug("__init__(self=%s,start=%s,end=%s): self.end → %s", self, start, end, self.end)

    def as_sql(self, compiler, connection):
        logger.debug(">>> Entering as_sql(compiler=%s,connection=%s)", compiler, connection)
        lhs, params = compiler.compile(self.lhs)
        # self.start is set to 1 if slice start is not provided.
        if self.end is None:
            return f"({lhs})[%s:]", (*params, self.start)
        else:
            return f"({lhs})[%s:%s]", (*params, self.start, self.end)


class SliceTransformFactory:
    def __init__(self, start, end):
        self.start = start
        self.end = end

    def __call__(self, *args, **kwargs):
        return SliceTransform(self.start, self.end, *args, **kwargs)
