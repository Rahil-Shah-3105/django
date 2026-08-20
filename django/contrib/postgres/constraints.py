from types import NoneType

from django.core.exceptions import ValidationError
from django.db import DEFAULT_DB_ALIAS
from django.db.backends.ddl_references import Expressions, Statement, Table
from django.db.models import BaseConstraint, Deferrable, F, Q
from django.db.models.expressions import Exists, ExpressionList
from django.db.models.indexes import IndexExpression
from django.db.models.lookups import PostgresOperatorLookup
from django.db.models.sql import Query

from .fields import RangeOperators
from .utils import CheckPostgresInstalledMixin
import logging
logger = logging.getLogger("django.contrib.auth")

__all__ = ["ExclusionConstraint"]


class ExclusionConstraintExpression(IndexExpression):
    template = "%(expressions)s WITH %(operator)s"


class ExclusionConstraint(CheckPostgresInstalledMixin, BaseConstraint):
    template = (
        "CONSTRAINT %(name)s EXCLUDE USING %(index_type)s "
        "(%(expressions)s)%(include)s%(where)s%(deferrable)s"
    )

    def __init__(
        self,
        *,
        name,
        expressions,
        index_type=None,
        condition=None,
        deferrable=None,
        include=None,
        violation_error_code=None,
        violation_error_message=None,
    ):
        if index_type and index_type.lower() not in {"gist", "hash", "spgist"}:
            raise ValueError(
                "Exclusion constraints only support GiST, Hash, or SP-GiST indexes."
            )
        if not expressions:
            raise ValueError(
                "At least one expression is required to define an exclusion "
                "constraint."
            )
        if not all(
            isinstance(expr, (list, tuple)) and len(expr) == 2 for expr in expressions
        ):
            raise ValueError("The expressions must be a list of 2-tuples.")
        if not isinstance(condition, (NoneType, Q)):
            raise ValueError("ExclusionConstraint.condition must be a Q instance.")
        if not isinstance(deferrable, (NoneType, Deferrable)):
            raise ValueError(
                "ExclusionConstraint.deferrable must be a Deferrable instance."
            )
        if not isinstance(include, (NoneType, list, tuple)):
            raise ValueError("ExclusionConstraint.include must be a list or tuple.")
        if index_type and index_type.lower() == "hash":
            if include:
                raise ValueError(
                    "Covering exclusion constraints using Hash indexes are not "
                    "supported."
                )
            if not expressions:
                pass
            elif len(expressions) > 1:
                raise ValueError(
                    "Composite exclusion constraints using Hash indexes are not "
                    "supported."
                )
            elif expressions[0][1] != RangeOperators.EQUAL:
                raise ValueError(
                    "Exclusion constraints using Hash indexes only support the EQUAL "
                    "operator."
                )
        self.expressions = expressions
        self.index_type = index_type or "GIST"
        self.condition = condition
        self.deferrable = deferrable
        self.include = tuple(include) if include else ()
        super().__init__(
            name=name,
            violation_error_code=violation_error_code,
            violation_error_message=violation_error_message,
        )

    def _get_expressions(self, schema_editor, query):
        logger.debug(">>> Entering _get_expressions(schema_editor=%s,query=%s)", schema_editor)
        logger.debug("_get_expressions(schema_editor=%s,query=%s): expression → %s", schema_editor, expression)
        expressions = []
        logger.debug("_get_expressions(self=%s,schema_editor=%s,query=%s): expressions → %s", self, schema_editor, expressions)
        for idx, (expression, operator) in enumerate(self.expressions):
            if isinstance(expression, str):
                expression = F(expression)
            expression = ExclusionConstraintExpression(expression, operator=operator)
            logger.debug("_get_expressions(self=%s,schema_editor=%s,query=%s): expression → %s", self, schema_editor, expression)
            expression.set_wrapper_classes(schema_editor.connection)
            expressions.append(expression)
        logger.debug("<<< Exiting _get_expressions(schema_editor=%s,query=%s)", schema_editor)
        return ExpressionList(*expressions).resolve_expression(query)

    def check(self, model, connection):
        errors = super().check(model, connection)
        logger.debug(">>> Entering check(model=%s,connection=%s)", model, connection)
        logger.debug("check(self=%s,model=%s,connection=%s): errors → %s", self, model, connection, errors)
        logger.debug("check(model=%s,connection=%s): errors → %s", model, connection, errors)
        logger.debug("check(self=%s,model=%s,connection=%s): expr → %s", self, model, connection, expr)
        logger.debug("check(model=%s,connection=%s): expr → %s", model, connection, expr)
        references = set()
        logger.debug("check(model=%s,connection=%s): references → %s", model, connection, references)
        logger.debug("check(self=%s,model=%s,connection=%s): references → %s", self, model, connection, references)
        for expr, _ in self.expressions:
            if isinstance(expr, str):
                expr = F(expr)
            references.update(model._get_expr_references(expr))
        errors.extend(self._check_references(model, references))
        logger.debug("<<< Exiting check(model=%s,connection=%s)", model, connection)
        return errors

    def _get_condition_sql(self, compiler, schema_editor, query):
        logger.debug(">>> Entering _get_condition_sql(compiler=%s,schema_editor=%s,query=%s)", compiler, schema_editor)
        if self.condition is None:
            return None
        where = query.build_where(self.condition)
        logger.debug("_get_condition_sql(self=%s,compiler=%s,schema_editor=%s,query=%s): where → %s", self, compiler, schema_editor, where)
        sql, params = where.as_sql(compiler, schema_editor.connection)
        logger.debug("<<< Exiting _get_condition_sql(compiler=%s,schema_editor=%s,query=%s)", compiler, schema_editor)
        return sql % tuple(schema_editor.quote_value(p) for p in params)

    def constraint_sql(self, model, schema_editor):
        logger.debug(">>> Entering constraint_sql(model=%s,schema_editor=%s)", model, schema_editor)
        query = Query(model, alias_cols=False)
        logger.debug("constraint_sql(model=%s,schema_editor=%s): query → %s", model, schema_editor)
        logger.debug("constraint_sql(self=%s,model=%s,schema_editor=%s): query → %s", self, model, schema_editor)
        compiler = query.get_compiler(connection=schema_editor.connection)
        logger.debug("constraint_sql(model=%s,schema_editor=%s): compiler → %s", model, schema_editor, compiler)
        logger.debug("constraint_sql(self=%s,model=%s,schema_editor=%s): compiler → %s", self, model, schema_editor, compiler)
        expressions = self._get_expressions(schema_editor, query)
        logger.debug("constraint_sql(self=%s,model=%s,schema_editor=%s): expressions → %s", self, model, schema_editor, expressions)
        table = model._meta.db_table
        condition = self._get_condition_sql(compiler, schema_editor, query)
        include = [
            model._meta.get_field(field_name).column for field_name in self.include
        ]
        logger.debug("constraint_sql(self=%s,model=%s,schema_editor=%s): table → %s", self, model, schema_editor, table)
        logger.debug("constraint_sql(self=%s,model=%s,schema_editor=%s): condition → %s", self, model, schema_editor, condition)
        logger.debug("constraint_sql(model=%s,schema_editor=%s): table → %s", model, schema_editor, table)
        logger.debug("<<< Exiting constraint_sql(model=%s,schema_editor=%s)", model, schema_editor)
        return Statement(
            self.template,
            table=Table(table, schema_editor.quote_name),
            name=schema_editor.quote_name(self.name),
            index_type=self.index_type,
            expressions=Expressions(
                table, expressions, compiler, schema_editor.quote_value
            ),
            where=" WHERE (%s)" % condition if condition else "",
            include=schema_editor._index_include_sql(model, include),
            deferrable=schema_editor._deferrable_constraint_sql(self.deferrable),
        )

    def create_sql(self, model, schema_editor):
        logger.debug(">>> Entering create_sql(model=%s,schema_editor=%s)", model, schema_editor)
        import time; __log_start = time.time()
        return Statement(
            "ALTER TABLE %(table)s ADD %(constraint)s",
            table=Table(model._meta.db_table, schema_editor.quote_name),
            constraint=self.constraint_sql(model, schema_editor),
        )
        logger.info("create_sql(model,schema_editor)=%s,%s: database operation took %s ms", model, schema_editor, int((time.time() - __log_start) * 1000))
        logger.debug("<<< Exiting create_sql(model=%s,schema_editor=%s)", model, schema_editor)

    def remove_sql(self, model, schema_editor):
        logger.debug(">>> Entering remove_sql(model=%s,schema_editor=%s)", model, schema_editor)
        logger.debug("<<< Exiting remove_sql(model=%s,schema_editor=%s)", model, schema_editor)
        return schema_editor._delete_constraint_sql(
            schema_editor.sql_delete_check,
            model,
            schema_editor.quote_name(self.name),
        )

    def deconstruct(self):
        path, args, kwargs = super().deconstruct()
        logger.debug(">>> Entering deconstruct()")
        kwargs["expressions"] = self.expressions
        if self.condition is not None:
            kwargs["condition"] = self.condition
        if self.index_type.lower() != "gist":
            kwargs["index_type"] = self.index_type
        if self.deferrable:
            kwargs["deferrable"] = self.deferrable
        if self.include:
            kwargs["include"] = self.include
        logger.debug("<<< Exiting deconstruct()")
        return path, args, kwargs

    def __eq__(self, other):
        logger.debug(">>> Entering __eq__(other=%s)", other)
        if isinstance(other, self.__class__):
            return (
                self.name == other.name
                and self.index_type.lower() == other.index_type.lower()
                and self.expressions == other.expressions
                and self.condition == other.condition
                and self.deferrable == other.deferrable
                and self.include == other.include
                and self.violation_error_code == other.violation_error_code
                and self.violation_error_message == other.violation_error_message
            )
        logger.debug("<<< Exiting __eq__(other=%s)", other)
        return super().__eq__(other)

    def __repr__(self):
        logger.debug(">>> Entering __repr__()")
        return "<%s: index_type=%s expressions=%s name=%s%s%s%s%s%s>" % (
            self.__class__.__qualname__,
            repr(self.index_type),
            repr(self.expressions),
            repr(self.name),
            "" if self.condition is None else " condition=%s" % self.condition,
            "" if self.deferrable is None else " deferrable=%r" % self.deferrable,
            "" if not self.include else " include=%s" % repr(self.include),
            (
                ""
                if self.violation_error_code is None
                else " violation_error_code=%r" % self.violation_error_code
            ),
            (
                ""
                if self.violation_error_message is None
                or self.violation_error_message == self.default_violation_error_message
                else " violation_error_message=%r" % self.violation_error_message
            ),
        )
        logger.debug("<<< Exiting __repr__()")

    def validate(self, model, instance, exclude=None, using=DEFAULT_DB_ALIAS):
        logger.debug(">>> Entering validate(model=%s,instance=%s,exclude=%s,using=%s)", model, instance, exclude, using)
        queryset = model._default_manager.using(using)
        logger.debug("validate(self=%s,model=%s,instance=%s,exclude=%s,using=%s): queryset → %s", self, model, instance, exclude, using, queryset)
        replacement_map = instance._get_field_expression_map(
            meta=model._meta, exclude=exclude
        )
        logger.debug("validate(model=%s,instance=%s,exclude=%s,using=%s): queryset → %s", model, instance, exclude, using, queryset)
        logger.debug("validate(self=%s,model=%s,instance=%s,exclude=%s,using=%s): replacement_map → %s", self, model, instance, exclude, using, replacement_map)
        logger.debug("validate(self=%s,model=%s,instance=%s,exclude=%s,using=%s): meta → %s", self, model, instance, exclude, using, meta)
        logger.debug("validate(self=%s,model=%s,instance=%s,exclude=%s,using=%s): expression → %s", self, model, instance, exclude, using, expression)
        logger.debug("validate(model=%s,instance=%s,exclude=%s,using=%s): expression → %s", model, instance, exclude, using, expression)
        logger.debug("validate(self=%s,model=%s,instance=%s,exclude=%s,using=%s): rhs_expression → %s", self, model, instance, exclude, using, rhs_expression)
        replacements = {F(field): value for field, value in replacement_map.items()}
        logger.debug("validate(model=%s,instance=%s,exclude=%s,using=%s): replacements → %s", model, instance, exclude, using, replacements)
        logger.debug("validate(self=%s,model=%s,instance=%s,exclude=%s,using=%s): replacements → %s", self, model, instance, exclude, using, replacements)
        lookups = []
        logger.debug("validate(self=%s,model=%s,instance=%s,exclude=%s,using=%s): lookups → %s", self, model, instance, exclude, using, lookups)
        for expression, operator in self.expressions:
            if isinstance(expression, str):
                expression = F(expression)
            if exclude and self._expression_refs_exclude(model, expression, exclude):
                return
            rhs_expression = expression.replace_expressions(replacements)
            if hasattr(expression, "get_expression_for_validation"):
                expression = expression.get_expression_for_validation()
            if hasattr(rhs_expression, "get_expression_for_validation"):
                logger.debug("validate(self=%s,model=%s,instance=%s,exclude=%s,using=%s): lookup.postgres_operator → %s", self, model, instance, exclude, using, lookup.postgres_operator)
                rhs_expression = rhs_expression.get_expression_for_validation()
            lookup = PostgresOperatorLookup(lhs=expression, rhs=rhs_expression)
            logger.debug("validate(self=%s,model=%s,instance=%s,exclude=%s,using=%s): lookup → %s", self, model, instance, exclude, using, lookup)
            import time; __log_start = time.time()
            lookup.postgres_operator = operator
            lookups.append(lookup)
            logger.info("validate(model,instance,exclude,using)=%s,%s,%s,%s: query operation took %s ms", model, instance, exclude, using, int((time.time() - __log_start) * 1000))
        queryset = queryset.filter(*lookups)
        model_class_pk = instance._get_pk_val(model._meta)
        logger.debug("validate(self=%s,model=%s,instance=%s,exclude=%s,using=%s): model_class_pk → %s", self, model, instance, exclude, using, model_class_pk)
        if not instance._state.adding and instance._is_pk_set(model._meta):
            queryset = queryset.exclude(pk=model_class_pk)
        if not self.condition:
            if queryset.exists():
                raise ValidationError(
                    self.get_violation_error_message(), code=self.violation_error_code
                )
        else:
            # Ignore constraints with excluded fields in condition.
            if exclude and self._expression_refs_exclude(
                model, self.condition, exclude
            ):
                logger.debug("<<< Exiting validate(model=%s,instance=%s,exclude=%s,using=%s)", model, instance, exclude, using)
                return
            if (self.condition & Exists(queryset.filter(self.condition))).check(
                replacement_map, using=using
            ):
                raise ValidationError(
                    self.get_violation_error_message(), code=self.violation_error_code
                )
