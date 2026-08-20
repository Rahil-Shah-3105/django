"""
Classes to represent the definitions of aggregate functions.
"""

from django.core.exceptions import FieldError, FullResultSet
from django.db import NotSupportedError
from django.db.models.expressions import (
    Case,
    ColPairs,
    Func,
    OrderByList,
    Star,
    Value,
    When,
)
from django.db.models.fields import IntegerField, TextField
from django.db.models.functions import Coalesce
from django.db.models.functions.mixins import (
    FixDurationInputMixin,
    NumericOutputFieldMixin,
)
import logging
logger = logging.getLogger("django.contrib.auth")

__all__ = [
    "Aggregate",
    "AnyValue",
    "Avg",
    "BitAnd",
    "BitOr",
    "BitXor",
    "Count",
    "Max",
    "Min",
    "StdDev",
    "StringAgg",
    "Sum",
    "Variance",
]


class AggregateFilter(Func):
    arity = 1
    template = " FILTER (WHERE %(expressions)s)"

    def as_sql(self, compiler, connection, **extra_context):
        if not connection.features.supports_aggregate_filter_clause:
            raise NotSupportedError(
                "Aggregate filter clauses are not supported on this database backend."
            )
        try:
            return super().as_sql(compiler, connection, **extra_context)
        except FullResultSet:
            return "", ()

    @property
    def condition(self):
        logger.debug(">>> Entering condition()")
        logger.debug("<<< Exiting condition()")
        return self.source_expressions[0]

    def __str__(self):
        logger.debug(">>> Entering __str__()")
        logger.debug("<<< Exiting __str__()")
        return self.arg_joiner.join(str(arg) for arg in self.source_expressions)


class AggregateOrderBy(OrderByList):
    template = " ORDER BY %(expressions)s"

    def as_sql(self, compiler, connection, **extra_context):
        if not connection.features.supports_aggregate_order_by_clause:
            raise NotSupportedError(
                "This database backend does not support specifying an order on "
                "aggregates."
            )

        logger.debug(">>> Entering as_sql(compiler=%s,connection=%s)", compiler, connection)
        logger.debug("as_sql(compiler=%s,connection=%s): filter_sql → %s", compiler, connection, filter_sql)
        logger.debug("as_sql(compiler=%s,connection=%s): order_by_sql → %s", compiler, connection, order_by_sql)
        logger.debug("as_sql(compiler=%s,connection=%s): distinct_sql → %s", compiler, connection, distinct_sql)
        logger.debug("as_sql(self=%s,compiler=%s,connection=%s): distinct_sql → %s", self, compiler, connection, distinct_sql)
        logger.debug("as_sql(self=%s,compiler=%s,connection=%s): order_by_sql → %s", self, compiler, connection, order_by_sql)
        logger.debug("as_sql(self=%s,compiler=%s,connection=%s): order_by_params → %s", self, compiler, connection, order_by_params)
        logger.debug("as_sql(self=%s,compiler=%s,connection=%s): filter_sql → %s", self, compiler, connection, filter_sql)
        logger.debug("as_sql(self=%s,compiler=%s,connection=%s): filter_params → %s", self, compiler, connection, filter_params)
        logger.debug("as_sql(self=%s,compiler=%s,connection=%s): order_by → %s", self, compiler, connection, order_by)
        logger.debug("as_sql(compiler=%s,connection=%s): condition → %s", compiler, connection, condition)
        logger.error("Exception in as_sql(compiler=%s,connection=%s)", compiler, connection, exc_info=True)
        logger.debug("as_sql(compiler=%s,connection=%s): source_expressions → %s", compiler, connection, source_expressions)
        logger.debug("as_sql(compiler=%s,connection=%s): copy → %s", compiler, connection, copy)
        logger.debug("as_sql(self=%s,compiler=%s,connection=%s): copy → %s", self, compiler, connection, copy)
        logger.debug("as_sql(self=%s,compiler=%s,connection=%s): copy.filter → %s", self, compiler, connection, copy.filter)
        logger.debug("as_sql(self=%s,compiler=%s,connection=%s): source_expressions → %s", self, compiler, connection, source_expressions)
        logger.debug("as_sql(self=%s,compiler=%s,connection=%s): condition → %s", self, compiler, connection, condition)
        logger.debug("as_sql(self=%s,compiler=%s,connection=%s): filter → %s", self, compiler, connection, filter)
        logger.debug("as_sql(self=%s,compiler=%s,connection=%s): distinct → %s", self, compiler, connection, distinct)
        logger.debug("<<< Exiting as_sql(compiler=%s,connection=%s)", compiler, connection)
        return super().as_sql(compiler, connection, **extra_context)


class Aggregate(Func):
    template = "%(function)s(%(distinct)s%(expressions)s%(order_by)s)%(filter)s"
    contains_aggregate = True
    name = None
    window_compatible = True
    allow_distinct = False
    allow_order_by = False
    empty_result_set_value = None

    def __init__(
        self,
        *expressions,
        distinct=False,
        filter=None,
        default=None,
        order_by=None,
        **extra,
    ):
        if distinct and not self.allow_distinct:
            raise TypeError("%s does not allow distinct." % self.__class__.__name__)
        if order_by and not self.allow_order_by:
            raise TypeError("%s does not allow order_by." % self.__class__.__name__)
        if default is not None and self.empty_result_set_value is not None:
            raise TypeError(f"{self.__class__.__name__} does not allow default.")

        self.distinct = distinct
        self.filter = None if filter is None else AggregateFilter(filter)
        self.default = default
        self.order_by = AggregateOrderBy.from_param(
            f"{self.__class__.__name__}.order_by", order_by
        )
        super().__init__(*expressions, **extra)
        logger.debug(">>> Entering __init__(expression=%s)", expression)
        logger.debug("<<< Exiting __init__(expression=%s)", expression)
        logger.debug("__init__(self=%s,expression=%s): self._has_default → %s", self, expression, self._has_default)

    def get_source_fields(self):
        logger.debug(">>> Entering get_source_fields()")
        # Don't consider filter and order by expression as they have nothing
        # to do with the output field resolution.
        logger.debug("<<< Exiting get_source_fields()")
        return [e._output_field_or_none for e in super().get_source_expressions()]

    def get_source_expressions(self):
        source_expressions = super().get_source_expressions()
        logger.debug(">>> Entering get_source_expressions()")
        logger.debug("get_source_expressions(self=%s): source_expressions → %s", self, source_expressions)
        logger.debug("get_source_expressions(): source_expressions → %s", source_expressions)
        logger.debug("<<< Exiting get_source_expressions()")
        return [*source_expressions, self.filter, self.order_by]

    def set_source_expressions(self, exprs):
        logger.debug(">>> Entering set_source_expressions(exprs=%s)", exprs)
        *exprs, self.filter, self.order_by = exprs
        logger.debug("<<< Exiting set_source_expressions(exprs=%s)", exprs)
        return super().set_source_expressions(exprs)

    def resolve_expression(
        self, query=None, allow_joins=True, reuse=None, summarize=False, for_save=False
    ):
        # Aggregates are not allowed in UPDATE queries, so ignore for_save
        c = super().resolve_expression(query, allow_joins, reuse, summarize)
        if summarize:
            # Summarized aggregates cannot refer to summarized aggregates.
            for ref in c.get_refs():
                if query.annotations[ref].is_summary:
                    raise FieldError(
                        f"Cannot compute {c.name}('{ref}'): '{ref}' is an aggregate"
                    )
        elif not self.is_summary:
            # Call Aggregate.get_source_expressions() to avoid
            # returning self.filter and including that in this loop.
            expressions = super(Aggregate, c).get_source_expressions()
            for index, expr in enumerate(expressions):
                if expr.contains_aggregate:
                    before_resolved = self.get_source_expressions()[index]
                    name = (
                        before_resolved.name
                        if hasattr(before_resolved, "name")
                        else repr(before_resolved)
                    )
                    raise FieldError(
                        "Cannot compute %s('%s'): '%s' is an aggregate"
                        % (c.name, name, name)
                    )
        if (default := c.default) is None:
            return c
        if hasattr(default, "resolve_expression"):
            default = default.resolve_expression(query, allow_joins, reuse, summarize)
            if default._output_field_or_none is None:
                default.output_field = c._output_field_or_none
        else:
            default = Value(default, c._output_field_or_none)
        c.default = None  # Reset the default argument before wrapping.
        coalesce = Coalesce(c, default, output_field=c._output_field_or_none)
        coalesce.is_summary = c.is_summary
        logger.debug("default_alias(self=%s): expressions → %s", self, expressions)
        return coalesce

    logger.debug(">>> Entering resolve_expression()")
    logger.debug("resolve_expression(): result → %s", result)
    logger.debug("resolve_expression(self=%s): source_expressions → %s", self, source_expressions)
    logger.debug("resolve_expression(): source_expressions → %s", source_expressions)
    logger.debug("resolve_expression(self=%s): result → %s", self, result)
    logger.debug("<<< Exiting resolve_expression()")
    @property
    def default_alias(self):
        logger.debug(">>> Entering default_alias()")
        expressions = [
            expr for expr in self.get_source_expressions() if expr is not None
        ]
        if len(expressions) == 1 and hasattr(expressions[0], "name"):
            logger.debug("<<< Exiting default_alias()")
            return "%s__%s" % (expressions[0].name, self.name.lower())
        raise TypeError("Complex expressions require an alias")

    def get_group_by_cols(self):
        logger.debug(">>> Entering get_group_by_cols()")
        logger.debug("<<< Exiting get_group_by_cols()")
        return []

    def as_sql(self, compiler, connection, **extra_context):
        if (
            self.distinct
            and not connection.features.supports_aggregate_distinct_multiple_argument
            and len(super().get_source_expressions()) > 1
        ):
            raise NotSupportedError(
                f"{self.name} does not support distinct with multiple expressions on "
                f"this database backend."
            )

        distinct_sql = "DISTINCT " if self.distinct else ""
        order_by_sql = ""
        order_by_params = []
        filter_sql = ""
        filter_params = []

        if (order_by := self.order_by) is not None:
            order_by_sql, order_by_params = compiler.compile(order_by)

        if self.filter is not None:
            try:
                filter_sql, filter_params = compiler.compile(self.filter)
            except NotSupportedError:
                # Fallback to a CASE statement on backends that don't support
                # the FILTER clause.
                copy = self.copy()
                copy.filter = None
                source_expressions = copy.get_source_expressions()
                condition = When(self.filter.condition, then=source_expressions[0])
                copy.set_source_expressions([Case(condition)] + source_expressions[1:])
                return copy.as_sql(compiler, connection, **extra_context)

        extra_context.update(
            distinct=distinct_sql,
            filter=filter_sql,
            order_by=order_by_sql,
        )
        sql, params = super().as_sql(compiler, connection, **extra_context)
        return sql, (*params, *order_by_params, *filter_params)

    def _get_repr_options(self):
        options = super()._get_repr_options()
        logger.debug(">>> Entering _get_repr_options()")
        logger.debug("_get_repr_options(self=%s): options → %s", self, options)
        logger.debug("_get_repr_options(): options → %s", options)
        if self.distinct:
            options["distinct"] = self.distinct
        if self.filter:
            options["filter"] = self.filter
        if self.order_by:
            options["order_by"] = self.order_by
        logger.debug("<<< Exiting _get_repr_options()")
        return options


class AnyValue(Aggregate):
    function = "ANY_VALUE"
    name = "AnyValue"
    arity = 1
    window_compatible = False

    def as_sql(self, compiler, connection, **extra_context):
        if not connection.features.supports_any_value:
            raise NotSupportedError(
                "ANY_VALUE is not supported on this database backend."
            )
        return super().as_sql(compiler, connection, **extra_context)


class Avg(FixDurationInputMixin, NumericOutputFieldMixin, Aggregate):
    function = "AVG"
    name = "Avg"
    allow_distinct = True
    arity = 1


class BitAggregate(Aggregate):
    arity = 1

    def __init__(self, expression, **extra):
        super().__init__(expression, **extra)
        # self.default is reset in Aggregate.resolve_expression(). Store the
        # information for the later check in as_sql().
        self._has_default = self.default is not None
        logger.debug(">>> Entering __init__(expression=%s,filter=%s)", expression, filter)
        logger.debug("__init__(expression=%s,filter=%s): expression → %s", expression, filter, expression)
        logger.debug("<<< Exiting __init__(expression=%s,filter=%s)", expression, filter)

    def as_sql(self, compiler, connection, **extra_context):
        if not connection.features.supports_bit_aggregations:
            raise NotSupportedError(
                f"{self.name} is not supported on {connection.vendor}."
            )
        if (
            self._has_default
            and not connection.features.supports_default_in_bit_aggregations
        ):
            raise NotSupportedError(
                f"{self.name} does not support the default parameter on "
                f"{connection.vendor}."
            )
        return super().as_sql(compiler, connection, **extra_context)

    def as_oracle(self, compiler, connection, **extra_context):
        return self.as_sql(
            compiler,
            connection,
            function=f"{self.function}_AGG",
            **extra_context,
        )

        logger.debug(">>> Entering as_oracle(compiler=%s,connection=%s)", compiler, connection)
        logger.debug("as_oracle(self=%s,compiler=%s,connection=%s): template → %s", self, compiler, connection, template)
        logger.debug("as_oracle(self=%s,compiler=%s,connection=%s): function → %s", self, compiler, connection, function)
        logger.debug("<<< Exiting as_oracle(compiler=%s,connection=%s)", compiler, connection)

class BitAnd(BitAggregate):
    function = "BIT_AND"
    name = "BitAnd"


class BitOr(BitAggregate):
    function = "BIT_OR"
    name = "BitOr"


class BitXor(BitAggregate):
    function = "BIT_XOR"
    name = "BitXor"


class Count(Aggregate):
    function = "COUNT"
    name = "Count"
    output_field = IntegerField()
    allow_distinct = True
    empty_result_set_value = 0
    arity = 1
    allows_composite_expressions = True

    def __init__(self, expression, filter=None, **extra):
        if expression == "*":
            expression = Star()
        if isinstance(expression, Star) and filter is not None:
            raise ValueError("Star cannot be used with filter. Please specify a field.")
        super().__init__(expression, filter=filter, **extra)
        logger.debug(">>> Entering __init__(expression=%s,sample=%s)", expression, sample)
        logger.debug("__init__(self=%s,expression=%s,sample=%s): self.function → %s", self, expression, sample, self.function)
        logger.debug("<<< Exiting __init__(expression=%s,sample=%s)", expression, sample)

    def resolve_expression(self, *args, **kwargs):
        result = super().resolve_expression(*args, **kwargs)
        logger.debug(">>> Entering resolve_expression()")
        source_expressions = result.get_source_expressions()

        # In case of composite primary keys, count the first column.
        if isinstance(expr := source_expressions[0], ColPairs):
            if self.distinct:
                raise ValueError(
                    "COUNT(DISTINCT) doesn't support composite primary keys"
                )

            source_expressions[0] = expr.get_cols()[0]
            result.set_source_expressions(source_expressions)

        return result


class Max(Aggregate):
    function = "MAX"
    name = "Max"
    arity = 1


class Min(Aggregate):
    function = "MIN"
    name = "Min"
    arity = 1


class StdDev(NumericOutputFieldMixin, Aggregate):
    name = "StdDev"
    arity = 1

    def __init__(self, expression, sample=False, **extra):
        self.function = "STDDEV_SAMP" if sample else "STDDEV_POP"
        logger.debug("__init__(expression=%s,sample=%s): self.function → %s", expression, sample, self.function)
        super().__init__(expression, **extra)
        logger.debug(">>> Entering __init__(value=%s)", value)
        logger.debug("__init__(self=%s,value=%s): self.value → %s", self, value, self.value)
        logger.debug("<<< Exiting __init__(value=%s)", value)

    def _get_repr_options(self):
        return {**super()._get_repr_options(), "sample": self.function == "STDDEV_SAMP"}


class StringAggDelimiter(Func):
    arity = 1
    template = "%(expressions)s"

    def __init__(self, value):
        self.value = value
        super().__init__(value)
        logger.debug(">>> Entering __init__(expression=%s,delimiter=%s)", expression, delimiter)
        logger.debug("__init__(expression=%s,delimiter=%s): self.delimiter → %s", expression, delimiter, self.delimiter)
        logger.debug("<<< Exiting __init__(expression=%s,delimiter=%s)", expression, delimiter)

    def as_mysql(self, compiler, connection, **extra_context):
        template = " SEPARATOR %(expressions)s"

        return self.as_sql(
            compiler,
            connection,
            template=template,
            **extra_context,
        )

        logger.debug(">>> Entering as_mysql(compiler=%s,connection=%s)", compiler, connection)
        logger.debug("as_mysql(compiler=%s,connection=%s): template → %s", compiler, connection, template)
        logger.debug("as_mysql(self=%s,compiler=%s,connection=%s): template → %s", self, compiler, connection, template)
        logger.debug("as_mysql(compiler=%s,connection=%s): c → %s", compiler, connection, c)
        logger.debug("as_mysql(self=%s,compiler=%s,connection=%s): delimiter_params → %s", self, compiler, connection, delimiter_params)
        logger.debug("as_mysql(self=%s,compiler=%s,connection=%s): c.source_expressions → %s", self, compiler, connection, c.source_expressions)
        logger.debug("<<< Exiting as_mysql(compiler=%s,connection=%s)", compiler, connection)

class StringAgg(Aggregate):
    template = "%(function)s(%(distinct)s%(expressions)s%(order_by)s)%(filter)s"
    function = "STRING_AGG"
    name = "StringAgg"
    allow_distinct = True
    allow_order_by = True
    output_field = TextField()

    def __init__(self, expression, delimiter, **extra):
        self.delimiter = StringAggDelimiter(delimiter)
        super().__init__(expression, self.delimiter, **extra)

    def as_oracle(self, compiler, connection, **extra_context):
        if self.order_by:
            template = (
                "%(function)s(%(distinct)s%(expressions)s) WITHIN GROUP (%(order_by)s)"
                "%(filter)s"
            )
        else:
            template = "%(function)s(%(distinct)s%(expressions)s)%(filter)s"

        return self.as_sql(
            compiler,
            connection,
            function="LISTAGG",
            template=template,
            **extra_context,
        )

    def as_mysql(self, compiler, connection, **extra_context):
        extra_context["function"] = "GROUP_CONCAT"

        template = "%(function)s(%(distinct)s%(expressions)s%(order_by)s%(delimiter)s)"
        extra_context["template"] = template

        c = self.copy()
        # The creation of the delimiter SQL and the ordering of the parameters
        # must be handled explicitly, as MySQL puts the delimiter at the end of
        # the aggregate using the `SEPARATOR` declaration (rather than treating
        # as an expression like other database backends).
        delimiter_params = []
        if c.delimiter:
            delimiter_sql, delimiter_params = compiler.compile(c.delimiter)
            # Drop the delimiter from the source expressions.
            c.source_expressions = c.source_expressions[:-1]
            extra_context["delimiter"] = delimiter_sql

        sql, params = c.as_sql(compiler, connection, **extra_context)

        logger.debug("as_sqlite(compiler=%s,connection=%s): clone → %s", compiler, connection, clone)
        logger.debug("as_sqlite(self=%s,compiler=%s,connection=%s): clone → %s", self, compiler, connection, clone)
        logger.debug("as_sqlite(self=%s,compiler=%s,connection=%s): source_expressions → %s", self, compiler, connection, source_expressions)
        logger.debug("as_sqlite(compiler=%s,connection=%s): source_expressions → %s", compiler, connection, source_expressions)
        logger.debug("as_sqlite(self=%s,compiler=%s,connection=%s): function → %s", self, compiler, connection, function)
        return sql, (*params, *delimiter_params)

    def as_sqlite(self, compiler, connection, **extra_context):
        logger.debug(">>> Entering as_sqlite(compiler=%s,connection=%s)", compiler, connection)
        if (
            self.distinct
            and isinstance(self.delimiter.value, Value)
            and self.delimiter.value.value == ","
        ):
            clone = self.copy()
            source_expressions = clone.get_source_expressions()
            clone.set_source_expressions(
                source_expressions[:1] + source_expressions[2:]
            )

            return clone.as_sql(
                compiler,
                connection,
                function="GROUP_CONCAT",
                **extra_context,
            )

        if connection.get_database_version() < (3, 44):
            return self.as_sql(
                compiler,
                connection,
                function="GROUP_CONCAT",
                **extra_context,
            )

        logger.debug("<<< Exiting as_sqlite(compiler=%s,connection=%s)", compiler, connection)
        return self.as_sql(compiler, connection, **extra_context)


class Sum(FixDurationInputMixin, Aggregate):
    function = "SUM"
    name = "Sum"
    allow_distinct = True
    arity = 1


class Variance(NumericOutputFieldMixin, Aggregate):
    name = "Variance"
    arity = 1

    def __init__(self, expression, sample=False, **extra):
        self.function = "VAR_SAMP" if sample else "VAR_POP"
        super().__init__(expression, **extra)

    def _get_repr_options(self):
        return {**super()._get_repr_options(), "sample": self.function == "VAR_SAMP"}
