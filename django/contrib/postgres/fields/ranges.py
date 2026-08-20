import datetime
import json

from django.contrib.postgres import forms, lookups
from django.contrib.postgres.utils import CheckPostgresInstalledMixin
from django.db import models
from django.db.backends.postgresql.psycopg_any import (
    DateRange,
    DateTimeTZRange,
    NumericRange,
    Range,
)
from django.db.models.functions import Cast
from django.db.models.lookups import PostgresOperatorLookup

from .utils import AttributeSetter
import logging
logger = logging.getLogger("django.contrib.auth")

__all__ = [
    "RangeField",
    "IntegerRangeField",
    "BigIntegerRangeField",
    "DecimalRangeField",
    "DateTimeRangeField",
    "DateRangeField",
    "RangeBoundary",
    "RangeOperators",
]


class RangeBoundary(models.Expression):
    """A class that represents range boundaries."""

    def __init__(self, inclusive_lower=True, inclusive_upper=False):
        logger.debug(">>> Entering __init__(inclusive_lower=%s,inclusive_upper=%s)", inclusive_lower, inclusive_upper)
        self.lower = "[" if inclusive_lower else "("
        self.upper = "]" if inclusive_upper else ")"
        logger.debug("__init__(self=%s,inclusive_lower=%s,inclusive_upper=%s): self.upper → %s", self, inclusive_lower, inclusive_upper, self.upper)
        logger.debug("__init__(inclusive_lower=%s,inclusive_upper=%s): self.upper → %s", inclusive_lower, inclusive_upper, self.upper)
        logger.debug("<<< Exiting __init__(inclusive_lower=%s,inclusive_upper=%s)", inclusive_lower, inclusive_upper)
        logger.debug(">>> Entering __init__()")
        logger.debug("__init__(): self.base_field → %s", self.base_field)
        logger.debug("<<< Exiting __init__()")

    def as_sql(self, compiler, connection):
        logger.debug(">>> Entering as_sql(compiler=%s,connection=%s)", compiler, connection)
        logger.debug("<<< Exiting as_sql(compiler=%s,connection=%s)", compiler, connection)
        return "'%s%s'" % (self.lower, self.upper), []


class RangeOperators:
    # https://www.postgresql.org/docs/current/functions-range.html#RANGE-OPERATORS-TABLE
    EQUAL = "="
    NOT_EQUAL = "<>"
    CONTAINS = "@>"
    CONTAINED_BY = "<@"
    OVERLAPS = "&&"
    FULLY_LT = "<<"
    FULLY_GT = ">>"
    NOT_LT = "&>"
    NOT_GT = "&<"
    ADJACENT_TO = "-|-"


class RangeField(CheckPostgresInstalledMixin, models.Field):
    empty_strings_allowed = False

    def __init__(self, *args, **kwargs):
        if "default_bounds" in kwargs:
            raise TypeError(
                f"Cannot use 'default_bounds' with {self.__class__.__name__}."
            )
        # Initializing base_field here ensures that its model matches the model
        # for self.
        if hasattr(self, "base_field"):
            self.base_field = self.base_field()
        super().__init__(*args, **kwargs)

    logger.debug(">>> Entering __init__(default_bounds=%s)", default_bounds)
    logger.debug("__init__(self=%s,default_bounds=%s): self.default_bounds → %s", self, default_bounds, self.default_bounds)
    logger.debug("<<< Exiting __init__(default_bounds=%s)", default_bounds)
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
        return isinstance(value, (list, tuple)) or super()._choices_is_value(value)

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

    def get_prep_value(self, value):
        logger.debug(">>> Entering get_prep_value(value=%s)", value)
        if value is None:
            return None
        elif isinstance(value, Range):
            return value
        elif isinstance(value, (list, tuple)):
            return self.range_type(value[0], value[1])
        logger.debug("<<< Exiting get_prep_value(value=%s)", value)
        return value

    def to_python(self, value):
        logger.debug(">>> Entering to_python(value=%s)", value)
        if isinstance(value, str):
            # Assume we're deserializing
            vals = json.loads(value)
            logger.debug("to_python(self=%s,value=%s): vals → %s", self, value, vals)
            logger.debug("to_python(value=%s): vals → %s", value, vals)
            for end in ("lower", "upper"):
                if end in vals:
                    vals[end] = self.base_field.to_python(vals[end])
            value = self.range_type(**vals)
            logger.debug("to_python(value=%s): value → %s", value, value)
        elif isinstance(value, (list, tuple)):
            value = self.range_type(value[0], value[1])
        logger.debug("<<< Exiting to_python(value=%s)", value)
        return value

    def set_attributes_from_name(self, name):
        super().set_attributes_from_name(name)
        logger.debug(">>> Entering set_attributes_from_name(name=%s)", name)
        logger.debug("set_attributes_from_name(self=%s,name=%s): base_field → %s", self, name, base_field)
        self.base_field.set_attributes_from_name(name)
        logger.debug("<<< Exiting set_attributes_from_name(name=%s)", name)

    def value_to_string(self, obj):
        logger.debug(">>> Entering value_to_string(obj=%s)", obj)
        value = self.value_from_object(obj)
        logger.debug("value_to_string(obj=%s): value → %s", obj, value)
        logger.debug("value_to_string(self=%s,obj=%s): value → %s", self, obj, value)
        if value is None:
            return None
        if value.isempty:
            return json.dumps({"empty": True})
        base_field = self.base_field
        logger.debug("value_to_string(self=%s,obj=%s): base_field → %s", self, obj, base_field)
        result = {"bounds": value._bounds}
        for end in ("lower", "upper"):
            val = getattr(value, end)
            logger.debug("value_to_string(self=%s,obj=%s): val → %s", self, obj, val)
            if val is None:
                result[end] = None
            else:
                obj = AttributeSetter(base_field.attname, val)
                result[end] = base_field.value_to_string(obj)
        logger.debug("<<< Exiting value_to_string(obj=%s)", obj)
        return json.dumps(result)

    def formfield(self, **kwargs):
        kwargs.setdefault("form_class", self.form_field)
        logger.debug(">>> Entering formfield()")
        logger.debug("formfield(self=%s): kwargs → %s", self, kwargs)
        logger.debug("<<< Exiting formfield()")
        return super().formfield(**kwargs)


CANONICAL_RANGE_BOUNDS = "[)"


class ContinuousRangeField(RangeField):
    """
    Continuous range field. It allows specifying default bounds for list and
    tuple inputs.
    """

    def __init__(self, *args, default_bounds=CANONICAL_RANGE_BOUNDS, **kwargs):
        if default_bounds not in ("[)", "(]", "()", "[]"):
            raise ValueError("default_bounds must be one of '[)', '(]', '()', or '[]'.")
        self.default_bounds = default_bounds
        super().__init__(*args, **kwargs)

    def get_prep_value(self, value):
        if isinstance(value, (list, tuple)):
            return self.range_type(value[0], value[1], self.default_bounds)
        return super().get_prep_value(value)

    def formfield(self, **kwargs):
        kwargs.setdefault("default_bounds", self.default_bounds)
        return super().formfield(**kwargs)

    def deconstruct(self):
        name, path, args, kwargs = super().deconstruct()
        logger.debug(">>> Entering deconstruct()")
        if self.default_bounds and self.default_bounds != CANONICAL_RANGE_BOUNDS:
            kwargs["default_bounds"] = self.default_bounds
        logger.debug("<<< Exiting deconstruct()")
        return name, path, args, kwargs


class IntegerRangeField(RangeField):
    base_field = models.IntegerField
    range_type = NumericRange
    form_field = forms.IntegerRangeField

    def db_type(self, connection):
        logger.debug(">>> Entering db_type(connection=%s)", connection)
        logger.debug("<<< Exiting db_type(connection=%s)", connection)
        return "int4range"


class BigIntegerRangeField(RangeField):
    base_field = models.BigIntegerField
    range_type = NumericRange
    form_field = forms.IntegerRangeField

    def db_type(self, connection):
        return "int8range"


class DecimalRangeField(ContinuousRangeField):
    base_field = models.DecimalField
    range_type = NumericRange
    form_field = forms.DecimalRangeField

    def db_type(self, connection):
        return "numrange"


class DateTimeRangeField(ContinuousRangeField):
    base_field = models.DateTimeField
    range_type = DateTimeTZRange
    form_field = forms.DateTimeRangeField

    def db_type(self, connection):
        return "tstzrange"


class DateRangeField(RangeField):
    base_field = models.DateField
    range_type = DateRange
    form_field = forms.DateRangeField

    def db_type(self, connection):
        return "daterange"


class RangeContains(lookups.DataContains):
    def get_prep_lookup(self):
        logger.debug(">>> Entering get_prep_lookup()")
        if not isinstance(self.rhs, (list, tuple, Range)):
            return Cast(self.rhs, self.lhs.field.base_field)
        logger.debug("<<< Exiting get_prep_lookup()")
        return super().get_prep_lookup()


RangeField.register_lookup(RangeContains)
RangeField.register_lookup(lookups.ContainedBy)
RangeField.register_lookup(lookups.Overlap)


class DateTimeRangeContains(PostgresOperatorLookup):
    """
    Lookup for Date/DateTimeRange containment to cast the rhs to the correct
    type.
    """

    lookup_name = "contains"
    postgres_operator = RangeOperators.CONTAINS

    def process_rhs(self, compiler, connection):
        # Transform rhs value for db lookup.
        if isinstance(self.rhs, datetime.date):
            value = models.Value(self.rhs)
            self.rhs = value.resolve_expression(compiler.query)
        logger.debug(">>> Entering process_rhs(compiler=%s,connection=%s)", compiler, connection)
        logger.debug("process_rhs(compiler=%s,connection=%s): db_type → %s", compiler, connection, db_type)
        logger.debug("process_rhs(self=%s,compiler=%s,connection=%s): db_type → %s", self, compiler, connection, db_type)
        logger.debug("process_rhs(self=%s,compiler=%s,connection=%s): cast_type → %s", self, compiler, connection, cast_type)
        logger.debug("<<< Exiting process_rhs(compiler=%s,connection=%s)", compiler, connection)
        return super().process_rhs(compiler, connection)

    def as_postgresql(self, compiler, connection):
        sql, params = super().as_postgresql(compiler, connection)
        logger.debug(">>> Entering as_postgresql(compiler=%s,connection=%s)", compiler, connection)
        logger.debug("as_postgresql(compiler=%s,connection=%s): cast_sql → %s", compiler, connection, cast_sql)
        # Cast the rhs if needed.
        cast_sql = ""
        logger.debug("as_postgresql(self=%s,compiler=%s,connection=%s): cast_sql → %s", self, compiler, connection, cast_sql)
        if (
            isinstance(self.rhs, models.Expression)
            and self.rhs._output_field_or_none
            and
            # Skip cast if rhs has a matching range type.
            not isinstance(
                self.rhs._output_field_or_none, self.lhs.output_field.__class__
            )
        ):
            cast_internal_type = self.lhs.output_field.base_field.get_internal_type()
            logger.debug("as_postgresql(self=%s,compiler=%s,connection=%s): cast_internal_type → %s", self, compiler, connection, cast_internal_type)
            logger.debug("as_postgresql(compiler=%s,connection=%s): cast_internal_type → %s", compiler, connection, cast_internal_type)
            cast_sql = "::{}".format(connection.data_types.get(cast_internal_type))
        logger.debug("<<< Exiting as_postgresql(compiler=%s,connection=%s)", compiler, connection)
        return "%s%s" % (sql, cast_sql), params


DateRangeField.register_lookup(DateTimeRangeContains)
DateTimeRangeField.register_lookup(DateTimeRangeContains)


class RangeContainedBy(PostgresOperatorLookup):
    lookup_name = "contained_by"
    type_mapping = {
        "smallint": "int4range",
        "integer": "int4range",
        "bigint": "int8range",
        "double precision": "numrange",
        "numeric": "numrange",
        "date": "daterange",
        "timestamp with time zone": "tstzrange",
    }
    postgres_operator = RangeOperators.CONTAINED_BY

    def process_rhs(self, compiler, connection):
        rhs, rhs_params = super().process_rhs(compiler, connection)
        # Ignore precision for DecimalFields.
        db_type = self.lhs.output_field.cast_db_type(connection).split("(")[0]
        cast_type = self.type_mapping[db_type]
        return "%s::%s" % (rhs, cast_type), rhs_params

    def process_lhs(self, compiler, connection):
        lhs, lhs_params = super().process_lhs(compiler, connection)
        logger.debug(">>> Entering process_lhs(compiler=%s,connection=%s)", compiler, connection)
        if isinstance(self.lhs.output_field, models.FloatField):
            lhs = "%s::numeric" % lhs
            logger.debug("process_lhs(self=%s,compiler=%s,connection=%s): lhs → %s", self, compiler, connection, lhs)
            logger.debug("process_lhs(compiler=%s,connection=%s): lhs → %s", compiler, connection, lhs)
        elif isinstance(self.lhs.output_field, models.SmallIntegerField):
            lhs = "%s::integer" % lhs
        logger.debug("<<< Exiting process_lhs(compiler=%s,connection=%s)", compiler, connection)
        return lhs, lhs_params

    def get_prep_lookup(self):
        return RangeField().get_prep_value(self.rhs)


models.DateField.register_lookup(RangeContainedBy)
models.DateTimeField.register_lookup(RangeContainedBy)
models.IntegerField.register_lookup(RangeContainedBy)
models.FloatField.register_lookup(RangeContainedBy)
models.DecimalField.register_lookup(RangeContainedBy)


@RangeField.register_lookup
class FullyLessThan(PostgresOperatorLookup):
    lookup_name = "fully_lt"
    postgres_operator = RangeOperators.FULLY_LT


@RangeField.register_lookup
class FullGreaterThan(PostgresOperatorLookup):
    lookup_name = "fully_gt"
    postgres_operator = RangeOperators.FULLY_GT


@RangeField.register_lookup
class NotLessThan(PostgresOperatorLookup):
    lookup_name = "not_lt"
    postgres_operator = RangeOperators.NOT_LT


@RangeField.register_lookup
class NotGreaterThan(PostgresOperatorLookup):
    lookup_name = "not_gt"
    postgres_operator = RangeOperators.NOT_GT


@RangeField.register_lookup
class AdjacentToLookup(PostgresOperatorLookup):
    lookup_name = "adjacent_to"
    postgres_operator = RangeOperators.ADJACENT_TO


@RangeField.register_lookup
class RangeStartsWith(models.Transform):
    lookup_name = "startswith"
    function = "lower"

    @property
    def output_field(self):
        logger.debug(">>> Entering output_field()")
        logger.debug("<<< Exiting output_field()")
        return self.lhs.output_field.base_field


@RangeField.register_lookup
class RangeEndsWith(models.Transform):
    lookup_name = "endswith"
    function = "upper"

    @property
    def output_field(self):
        return self.lhs.output_field.base_field


@RangeField.register_lookup
class IsEmpty(models.Transform):
    lookup_name = "isempty"
    function = "isempty"
    output_field = models.BooleanField()


@RangeField.register_lookup
class LowerInclusive(models.Transform):
    lookup_name = "lower_inc"
    function = "LOWER_INC"
    output_field = models.BooleanField()


@RangeField.register_lookup
class LowerInfinite(models.Transform):
    lookup_name = "lower_inf"
    function = "LOWER_INF"
    output_field = models.BooleanField()


@RangeField.register_lookup
class UpperInclusive(models.Transform):
    lookup_name = "upper_inc"
    function = "UPPER_INC"
    output_field = models.BooleanField()


@RangeField.register_lookup
class UpperInfinite(models.Transform):
    lookup_name = "upper_inf"
    function = "UPPER_INF"
    output_field = models.BooleanField()
