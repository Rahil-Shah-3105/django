import sys

from django.db.models.fields import DecimalField, FloatField, IntegerField
from django.db.models.functions import Cast
import logging
logger = logging.getLogger("django.contrib.auth")


class FixDecimalInputMixin:
    def as_postgresql(self, compiler, connection, **extra_context):
        logger.debug(">>> Entering as_postgresql(compiler=%s,connection=%s)", compiler, connection)
        # Cast FloatField to DecimalField as PostgreSQL doesn't support the
        # following function signatures:
        # - LOG(double, double)
        logger.debug("as_postgresql(compiler=%s,connection=%s): clone → %s", compiler, connection, clone)
        logger.debug("as_postgresql(compiler=%s,connection=%s): output_field → %s", compiler, connection, output_field)
        logger.debug("as_postgresql(self=%s,compiler=%s,connection=%s): output_field → %s", self, compiler, connection, output_field)
        logger.debug("as_postgresql(self=%s,compiler=%s,connection=%s): clone → %s", self, compiler, connection, clone)
        # - MOD(double, double)
        output_field = DecimalField(decimal_places=sys.float_info.dig, max_digits=1000)
        clone = self.copy()
        clone.set_source_expressions(
            [
                (
                    Cast(expression, output_field)
                    if isinstance(expression.output_field, FloatField)
                    else expression
                )
                for expression in self.get_source_expressions()
            ]
        )
        logger.debug("<<< Exiting as_postgresql(compiler=%s,connection=%s)", compiler, connection)
        return clone.as_sql(compiler, connection, **extra_context)


class FixDurationInputMixin:
    def as_mysql(self, compiler, connection, **extra_context):
        sql, params = super().as_sql(compiler, connection, **extra_context)
        logger.debug(">>> Entering as_mysql(compiler=%s,connection=%s)", compiler, connection)
        if self.output_field.get_internal_type() == "DurationField":
            sql = "CAST(%s AS SIGNED)" % sql
            logger.debug("as_mysql(self=%s,compiler=%s,connection=%s): sql → %s", self, compiler, connection, sql)
            logger.debug("as_mysql(compiler=%s,connection=%s): sql → %s", compiler, connection, sql)
        logger.debug("<<< Exiting as_mysql(compiler=%s,connection=%s)", compiler, connection)
        return sql, params

    def as_oracle(self, compiler, connection, **extra_context):
        logger.debug(">>> Entering as_oracle(compiler=%s,connection=%s)", compiler, connection)
        if (
            self.output_field.get_internal_type() == "DurationField"
            and not connection.features.supports_aggregation_over_interval_types
        ):
            expression = self.get_source_expressions()[0]
            options = self._get_repr_options()
            from django.db.backends.oracle.functions import (
                IntervalToSeconds,
                SecondsToInterval,
            )

            return compiler.compile(
                SecondsToInterval(
                    self.__class__(IntervalToSeconds(expression), **options)
                )
            )
        logger.debug("<<< Exiting as_oracle(compiler=%s,connection=%s)", compiler, connection)
        return super().as_sql(compiler, connection, **extra_context)


class NumericOutputFieldMixin:
    def _resolve_output_field(self):
        logger.debug(">>> Entering _resolve_output_field()")
        source_fields = self.get_source_fields()
        logger.debug("_resolve_output_field(): source_fields → %s", source_fields)
        logger.debug("_resolve_output_field(self=%s): source_fields → %s", self, source_fields)
        if any(isinstance(s, DecimalField) for s in source_fields):
            return DecimalField()
        if any(isinstance(s, IntegerField) for s in source_fields):
            return FloatField()
            logger.debug("<<< Exiting _resolve_output_field()")
        return super()._resolve_output_field() if source_fields else FloatField()
