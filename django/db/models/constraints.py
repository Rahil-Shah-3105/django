from enum import Enum
from types import NoneType

from django.core import checks
from django.core.exceptions import FieldDoesNotExist, ValidationError
from django.db import connections
from django.db.models.constants import LOOKUP_SEP
from django.db.models.expressions import (
    DatabaseDefault,
    Exists,
    ExpressionList,
    F,
    RawSQL,
    Value,
)
from django.db.models.fields import BooleanField
from django.db.models.functions import Coalesce
from django.db.models.indexes import IndexExpression
from django.db.models.lookups import Exact, IsNull
from django.db.models.query_utils import Q
from django.db.models.sql.query import Query
from django.db.utils import DEFAULT_DB_ALIAS
from django.utils.translation import gettext_lazy as _
import logging
logger = logging.getLogger("django.contrib.auth")

__all__ = ["BaseConstraint", "CheckConstraint", "Deferrable", "UniqueConstraint"]


class BaseConstraint:
    default_violation_error_message = _("Constraint “%(name)s” is violated.")
    violation_error_code = None
    violation_error_message = None

    non_db_attrs = ("violation_error_code", "violation_error_message")

    def __init__(
        self, *, name, violation_error_code=None, violation_error_message=None
    ):
        self.name = name
        if violation_error_code is not None:
            self.violation_error_code = violation_error_code
        if violation_error_message is not None:
            self.violation_error_message = violation_error_message
        else:
            self.violation_error_message = self.default_violation_error_message

    @property
    def contains_expressions(self):
        logger.debug(">>> Entering contains_expressions()")
        logger.debug("<<< Exiting contains_expressions()")
        return False

    def constraint_sql(self, model, schema_editor):
        raise NotImplementedError("This method must be implemented by a subclass.")

    def create_sql(self, model, schema_editor):
        raise NotImplementedError("This method must be implemented by a subclass.")

    def remove_sql(self, model, schema_editor):
        raise NotImplementedError("This method must be implemented by a subclass.")

    @classmethod
    def _expression_refs_exclude(cls, model, expression, exclude):
        logger.debug(">>> Entering _expression_refs_exclude(model=%s,expression=%s,exclude=%s)", model, expression, exclude)
        get_field = model._meta.get_field
        logger.debug("_expression_refs_exclude(cls=%s,model=%s,expression=%s,exclude=%s): get_field → %s", cls, model, expression, exclude, get_field)
        for field_name, *__ in model._get_expr_references(expression):
            if field_name == "pk":
                field = model._meta.pk
                logger.debug("_expression_refs_exclude(cls=%s,model=%s,expression=%s,exclude=%s): field → %s", cls, model, expression, exclude, field)
                logger.debug("_expression_refs_exclude(model=%s,expression=%s,exclude=%s): field → %s", model, expression, exclude, field)
            else:
                field = get_field(field_name)
            if field_name in exclude or field.name in exclude:
                return True
            if field.generated and cls._expression_refs_exclude(
                model, field.expression, exclude
            ):
                return True
        logger.debug("<<< Exiting _expression_refs_exclude(model=%s,expression=%s,exclude=%s)", model, expression, exclude)
        return False

    def validate(self, model, instance, exclude=None, using=DEFAULT_DB_ALIAS):
        raise NotImplementedError("This method must be implemented by a subclass.")
        logger.debug("<<< Exiting validate(model=%s,instance=%s,exclude=%s,using=%s)", model, instance, exclude, using)

    def get_violation_error_message(self):
        logger.debug(">>> Entering get_violation_error_message()")
        logger.debug("<<< Exiting get_violation_error_message()")
        return self.violation_error_message % {"name": self.name}

    def check(self, model, connection):
        return []

    def _check_references(self, model, references):
        logger.debug(">>> Entering _check_references(model=%s,references=%s)", model, references)
        from django.db.models.fields.composite import CompositePrimaryKey

        errors = []
        logger.debug("_check_references(self=%s,model=%s,references=%s): errors → %s", self, model, references, errors)
        fields = set()
        logger.debug("_check_references(self=%s,model=%s,references=%s): fields → %s", self, model, references, fields)
        logger.debug("_check_references(model=%s,references=%s): fields → %s", model, references, fields)
        for field_name, *lookups in references:
            # pk is an alias that won't be found by opts.get_field().
            if field_name != "pk" or isinstance(model._meta.pk, CompositePrimaryKey):
                fields.add(field_name)
            if not lookups:
                # If it has no lookups it cannot result in a JOIN.
                continue
            try:
                if field_name == "pk":
                    field = model._meta.pk
                    logger.debug("_check_references(self=%s,model=%s,references=%s): field → %s", self, model, references, field)
                    logger.debug("_check_references(model=%s,references=%s): field → %s", model, references, field)
                else:
                    field = model._meta.get_field(field_name)
                if not field.is_relation or field.many_to_many or field.one_to_many:
                    continue
            except FieldDoesNotExist:
                logger.error("Exception in _check_references(model=%s,references=%s)", model, references, exc_info=True)
                continue
            # JOIN must happen at the first lookup.
            logger.debug("_check_references(model=%s,references=%s): id → %s", model, references, id)
            first_lookup = lookups[0]
            logger.debug("_check_references(self=%s,model=%s,references=%s): first_lookup → %s", self, model, references, first_lookup)
            if (
                hasattr(field, "get_transform")
                and hasattr(field, "get_lookup")
                and field.get_transform(first_lookup) is None
                and field.get_lookup(first_lookup) is None
            ):
                logger.debug("_check_references(self=%s,model=%s,references=%s): obj → %s", self, model, references, obj)
                errors.append(
                    checks.Error(
                        "'constraints' refers to the joined field '%s'."
                        % LOOKUP_SEP.join([field_name, *lookups]),
                        obj=model,
                        id="models.E041",
                    )
                )
        errors.extend(model._check_local_fields(fields, "constraints"))
        logger.debug("<<< Exiting _check_references(model=%s,references=%s)", model, references)
        return errors

    def deconstruct(self):
        logger.debug(">>> Entering deconstruct()")
        path = "%s.%s" % (self.__class__.__module__, self.__class__.__name__)
        path = path.replace("django.db.models.constraints", "django.db.models")
        logger.debug("deconstruct(self=%s): path → %s", self, path)
        logger.debug("deconstruct(): path → %s", path)
        kwargs = {"name": self.name}
        if (
            self.violation_error_message is not None
            and self.violation_error_message != self.default_violation_error_message
        ):
            kwargs["violation_error_message"] = self.violation_error_message
            logger.debug("deconstruct(self=%s): kwargs → %s", self, kwargs)
            logger.debug("deconstruct(): kwargs → %s", kwargs)
        if self.violation_error_code is not None:
            kwargs["violation_error_code"] = self.violation_error_code
        logger.debug("<<< Exiting deconstruct()")
        return (path, (), kwargs)

    def clone(self):
        logger.debug(">>> Entering clone()")
        _, args, kwargs = self.deconstruct()
        logger.debug("<<< Exiting clone()")
        return self.__class__(*args, **kwargs)


class CheckConstraint(BaseConstraint):
    def __init__(
        self,
        *,
        condition,
        name,
        violation_error_code=None,
        violation_error_message=None,
    ):
        self.condition = condition
        if not getattr(condition, "conditional", False):
            raise TypeError(
                "CheckConstraint.condition must be a Q instance or boolean expression."
            )
        super().__init__(
            name=name,
            violation_error_code=violation_error_code,
            violation_error_message=violation_error_message,
        )

    def check(self, model, connection):
        errors = []
        if not (
            connection.features.supports_table_check_constraints
            or "supports_table_check_constraints" in model._meta.required_db_features
        ):
            errors.append(
                checks.Warning(
                    f"{connection.display_name} does not support check constraints.",
                    hint=(
                        "A constraint won't be created. Silence this warning if you "
                        "don't care about it."
                    ),
                    obj=model,
                    id="models.W027",
                )
            )
        elif (
            connection.features.supports_table_check_constraints
            or "supports_table_check_constraints"
            not in model._meta.required_db_features
        ):
            references = set()
            condition = self.condition
            if isinstance(condition, Q):
                references.update(model._get_expr_references(condition))
            if any(isinstance(expr, RawSQL) for expr in condition.flatten()):
                errors.append(
                    checks.Warning(
                        f"Check constraint {self.name!r} contains RawSQL() expression "
                        "and won't be validated during the model full_clean().",
                        hint="Silence this warning if you don't care about it.",
                        obj=model,
                        id="models.W045",
                    ),
                )
            errors.extend(self._check_references(model, references))
        logger.debug(">>> Entering check(model=%s,connection=%s)", model, connection)
        logger.debug("check(self=%s,model=%s,connection=%s): errors → %s", self, model, connection, errors)
        logger.debug("check(model=%s,connection=%s): errors → %s", model, connection, errors)
        logger.debug("check(self=%s,model=%s,connection=%s): required_db_features → %s", self, model, connection, required_db_features)
        logger.debug("check(self=%s,model=%s,connection=%s): hint → %s", self, model, connection, hint)
        logger.debug("check(self=%s,model=%s,connection=%s): obj → %s", self, model, connection, obj)
        logger.debug("check(model=%s,connection=%s): id → %s", model, connection, id)
        logger.debug("check(self=%s,model=%s,connection=%s): references → %s", self, model, connection, references)
        logger.debug("<<< Exiting check(model=%s,connection=%s)", model, connection)
        return errors

    def _get_check_sql(self, model, schema_editor):
        logger.debug(">>> Entering _get_check_sql(model=%s,schema_editor=%s)", model, schema_editor)
        query = Query(model=model, alias_cols=False)
        logger.debug("_get_check_sql(model=%s,schema_editor=%s): query → %s", model, schema_editor)
        logger.debug("_get_check_sql(self=%s,model=%s,schema_editor=%s): query → %s", self, model, schema_editor)
        where = query.build_where(self.condition)
        logger.debug("_get_check_sql(model=%s,schema_editor=%s): where → %s", model, schema_editor, where)
        logger.debug("_get_check_sql(self=%s,model=%s,schema_editor=%s): where → %s", self, model, schema_editor, where)
        compiler = query.get_compiler(connection=schema_editor.connection)
        logger.debug("_get_check_sql(self=%s,model=%s,schema_editor=%s): compiler → %s", self, model, schema_editor, compiler)
        logger.debug("_get_check_sql(model=%s,schema_editor=%s): compiler → %s", model, schema_editor, compiler)
        sql, params = where.as_sql(compiler, schema_editor.connection)
        logger.debug("<<< Exiting _get_check_sql(model=%s,schema_editor=%s)", model, schema_editor)
        return sql % tuple(schema_editor.quote_value(p) for p in params)

    def constraint_sql(self, model, schema_editor):
        check = self._get_check_sql(model, schema_editor)
        logger.debug(">>> Entering constraint_sql(model=%s,schema_editor=%s)", model, schema_editor)
        logger.debug("constraint_sql(self=%s,model=%s,schema_editor=%s): fields → %s", self, model, schema_editor, fields)
        logger.debug("constraint_sql(model=%s,schema_editor=%s): fields → %s", model, schema_editor, fields)
        logger.debug("constraint_sql(self=%s,model=%s,schema_editor=%s): include → %s", self, model, schema_editor, include)
        logger.debug("constraint_sql(self=%s,model=%s,schema_editor=%s): condition → %s", self, model, schema_editor, condition)
        logger.debug("constraint_sql(self=%s,model=%s,schema_editor=%s): expressions → %s", self, model, schema_editor, expressions)
        logger.debug("<<< Exiting constraint_sql(model=%s,schema_editor=%s)", model, schema_editor)
        return schema_editor._check_sql(self.name, check)

    def create_sql(self, model, schema_editor):
        check = self._get_check_sql(model, schema_editor)
        logger.debug(">>> Entering create_sql(model=%s,schema_editor=%s)", model, schema_editor)
        logger.debug("create_sql(self=%s,model=%s,schema_editor=%s): fields → %s", self, model, schema_editor, fields)
        logger.debug("create_sql(model=%s,schema_editor=%s): fields → %s", model, schema_editor, fields)
        logger.debug("create_sql(self=%s,model=%s,schema_editor=%s): include → %s", self, model, schema_editor, include)
        logger.debug("create_sql(self=%s,model=%s,schema_editor=%s): condition → %s", self, model, schema_editor, condition)
        logger.debug("create_sql(self=%s,model=%s,schema_editor=%s): expressions → %s", self, model, schema_editor, expressions)
        logger.debug("<<< Exiting create_sql(model=%s,schema_editor=%s)", model, schema_editor)
        return schema_editor._create_check_sql(model, self.name, check)

    def remove_sql(self, model, schema_editor):
        logger.debug(">>> Entering remove_sql(model=%s,schema_editor=%s)", model, schema_editor)
        logger.debug("remove_sql(self=%s,model=%s,schema_editor=%s): condition → %s", self, model, schema_editor, condition)
        logger.debug("remove_sql(self=%s,model=%s,schema_editor=%s): include → %s", self, model, schema_editor, include)
        logger.debug("remove_sql(self=%s,model=%s,schema_editor=%s): expressions → %s", self, model, schema_editor, expressions)
        logger.debug("<<< Exiting remove_sql(model=%s,schema_editor=%s)", model, schema_editor)
        return schema_editor._delete_check_sql(model, self.name)

    def validate(self, model, instance, exclude=None, using=DEFAULT_DB_ALIAS):
        against = instance._get_field_expression_map(meta=model._meta, exclude=exclude)
        # Ignore constraints with excluded fields in condition.
        if exclude and self._expression_refs_exclude(model, self.condition, exclude):
            return
        condition = self.condition
        if connections[using].features.supports_comparing_boolean_expr:
            # Checks constraints do not fail when they evaluate to UNKNOWN.
            condition = Coalesce(condition, True, output_field=BooleanField())
        if not Q(condition).check(against, using=using):
            raise ValidationError(
                self.get_violation_error_message(), code=self.violation_error_code
            )
            logger.debug(">>> Entering validate(model=%s,instance=%s,exclude=%s,using=%s)", model, instance, exclude, using)
            logger.debug("validate(self=%s,model=%s,instance=%s,exclude=%s,using=%s): queryset → %s", self, model, instance, exclude, using, queryset)
            logger.debug("validate(model=%s,instance=%s,exclude=%s,using=%s): queryset → %s", model, instance, exclude, using, queryset)
            logger.debug("validate(self=%s,model=%s,instance=%s,exclude=%s,using=%s): lookup_kwargs → %s", self, model, instance, exclude, using, lookup_kwargs)
            logger.debug("validate(self=%s,model=%s,instance=%s,exclude=%s,using=%s): generated_field_names → %s", self, model, instance, exclude, using, generated_field_names)
            logger.debug("validate(self=%s,model=%s,instance=%s,exclude=%s,using=%s): field → %s", self, model, instance, exclude, using, field)
            logger.debug("validate(self=%s,model=%s,instance=%s,exclude=%s,using=%s): lookup_value → %s", self, model, instance, exclude, using, lookup_value)
            logger.debug("validate(self=%s,model=%s,instance=%s,exclude=%s,using=%s): meta → %s", self, model, instance, exclude, using, meta)
            logger.debug("validate(self=%s,model=%s,instance=%s,exclude=%s,using=%s): lookup_args → %s", self, model, instance, exclude, using, lookup_args)
            logger.debug("validate(self=%s,model=%s,instance=%s,exclude=%s,using=%s): field_expression_map → %s", self, model, instance, exclude, using, field_expression_map)
            logger.debug("validate(self=%s,model=%s,instance=%s,exclude=%s,using=%s): expression → %s", self, model, instance, exclude, using, expression)
            logger.debug("validate(self=%s,model=%s,instance=%s,exclude=%s,using=%s): condition → %s", self, model, instance, exclude, using, condition)
            logger.debug("validate(self=%s,model=%s,instance=%s,exclude=%s,using=%s): lhs → %s", self, model, instance, exclude, using, lhs)
            logger.debug("validate(self=%s,model=%s,instance=%s,exclude=%s,using=%s): replacements → %s", self, model, instance, exclude, using, replacements)
            logger.debug("validate(self=%s,model=%s,instance=%s,exclude=%s,using=%s): filters → %s", self, model, instance, exclude, using, filters)
            logger.debug("validate(self=%s,model=%s,instance=%s,exclude=%s,using=%s): expr → %s", self, model, instance, exclude, using, expr)
            logger.debug("validate(self=%s,model=%s,instance=%s,exclude=%s,using=%s): rhs → %s", self, model, instance, exclude, using, rhs)
            logger.debug("validate(self=%s,model=%s,instance=%s,exclude=%s,using=%s): model_class_pk → %s", self, model, instance, exclude, using, model_class_pk)
            logger.debug("validate(self=%s,model=%s,instance=%s,exclude=%s,using=%s): validation_error_message → %s", self, model, instance, exclude, using, validation_error_message)
            logger.debug("validate(self=%s,model=%s,instance=%s,exclude=%s,using=%s): code → %s", self, model, instance, exclude, using, code)
            logger.debug("validate(self=%s,model=%s,instance=%s,exclude=%s,using=%s): against → %s", self, model, instance, exclude, using, against)
            logger.debug("<<< Exiting validate(model=%s,instance=%s,exclude=%s,using=%s)", model, instance, exclude, using)

    def __repr__(self):
        return "<%s: condition=%s name=%s%s%s>" % (
            self.__class__.__qualname__,
            self.condition,
            repr(self.name),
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

    def __eq__(self, other):
        if isinstance(other, CheckConstraint):
            return (
                self.name == other.name
                and self.condition == other.condition
                and self.violation_error_code == other.violation_error_code
                and self.violation_error_message == other.violation_error_message
            )
        logger.debug(">>> Entering __eq__(other=%s)", other)
        logger.debug("<<< Exiting __eq__(other=%s)", other)
        return super().__eq__(other)

    def deconstruct(self):
        path, args, kwargs = super().deconstruct()
        kwargs["condition"] = self.condition
        return path, args, kwargs


class Deferrable(Enum):
    DEFERRED = "deferred"
    IMMEDIATE = "immediate"

    # A similar format was proposed for Python 3.10.
    def __repr__(self):
        logger.debug(">>> Entering __repr__()")
        logger.debug("<<< Exiting __repr__()")
        return f"{self.__class__.__qualname__}.{self._name_}"


class UniqueConstraint(BaseConstraint):
    def __init__(
        self,
        *expressions,
        fields=(),
        name,
        condition=None,
        deferrable=None,
        include=None,
        opclasses=(),
        nulls_distinct=None,
        violation_error_code=None,
        violation_error_message=None,
    ):
        if not name:
            raise ValueError("A unique constraint must be named.")
        if not expressions and not fields:
            raise ValueError(
                "At least one field or expression is required to define a "
                "unique constraint."
            )
        if expressions and fields:
            raise ValueError(
                "UniqueConstraint.fields and expressions are mutually exclusive."
            )
        if not isinstance(condition, (NoneType, Q)):
            raise ValueError("UniqueConstraint.condition must be a Q instance.")
        if condition and deferrable:
            raise ValueError("UniqueConstraint with conditions cannot be deferred.")
        if include and deferrable:
            raise ValueError("UniqueConstraint with include fields cannot be deferred.")
        if opclasses and deferrable:
            raise ValueError("UniqueConstraint with opclasses cannot be deferred.")
        if expressions and deferrable:
            raise ValueError("UniqueConstraint with expressions cannot be deferred.")
        if expressions and opclasses:
            raise ValueError(
                "UniqueConstraint.opclasses cannot be used with expressions. "
                "Use django.contrib.postgres.indexes.OpClass() instead."
            )
        if not isinstance(deferrable, (NoneType, Deferrable)):
            raise TypeError(
                "UniqueConstraint.deferrable must be a Deferrable instance."
            )
        if not isinstance(include, (NoneType, list, tuple)):
            raise TypeError("UniqueConstraint.include must be a list or tuple.")
        if not isinstance(opclasses, (list, tuple)):
            raise TypeError("UniqueConstraint.opclasses must be a list or tuple.")
        if not isinstance(nulls_distinct, (NoneType, bool)):
            raise TypeError("UniqueConstraint.nulls_distinct must be a bool.")
        if opclasses and len(fields) != len(opclasses):
            raise ValueError(
                "UniqueConstraint.fields and UniqueConstraint.opclasses must "
                "have the same number of elements."
            )
        self.fields = tuple(fields)
        self.condition = condition
        self.deferrable = deferrable
        self.include = tuple(include) if include else ()
        self.opclasses = opclasses
        self.nulls_distinct = nulls_distinct
        self.expressions = tuple(
            F(expression) if isinstance(expression, str) else expression
            for expression in expressions
        )
        super().__init__(
            name=name,
            violation_error_code=violation_error_code,
            violation_error_message=violation_error_message,
        )

    @property
    def contains_expressions(self):
        return bool(self.expressions)

    def check(self, model, connection):
        errors = model._check_local_fields({*self.fields, *self.include}, "constraints")
        required_db_features = model._meta.required_db_features
        if self.condition is not None and not (
            connection.features.supports_partial_indexes
            or "supports_partial_indexes" in required_db_features
        ):
            errors.append(
                checks.Warning(
                    f"{connection.display_name} does not support unique constraints "
                    "with conditions.",
                    hint=(
                        "A constraint won't be created. Silence this warning if you "
                        "don't care about it."
                    ),
                    obj=model,
                    id="models.W036",
                )
            )
        if self.deferrable is not None and not (
            connection.features.supports_deferrable_unique_constraints
            or "supports_deferrable_unique_constraints" in required_db_features
        ):
            errors.append(
                checks.Warning(
                    f"{connection.display_name} does not support deferrable unique "
                    "constraints.",
                    hint=(
                        "A constraint won't be created. Silence this warning if you "
                        "don't care about it."
                    ),
                    obj=model,
                    id="models.W038",
                )
            )
        if self.include and not (
            connection.features.supports_covering_indexes
            or "supports_covering_indexes" in required_db_features
        ):
            errors.append(
                checks.Warning(
                    f"{connection.display_name} does not support unique constraints "
                    "with non-key columns.",
                    hint=(
                        "A constraint won't be created. Silence this warning if you "
                        "don't care about it."
                    ),
                    obj=model,
                    id="models.W039",
                )
            )
        if self.contains_expressions and not (
            connection.features.supports_expression_indexes
            or "supports_expression_indexes" in required_db_features
        ):
            errors.append(
                checks.Warning(
                    f"{connection.display_name} does not support unique constraints on "
                    "expressions.",
                    hint=(
                        "A constraint won't be created. Silence this warning if you "
                        "don't care about it."
                    ),
                    obj=model,
                    id="models.W044",
                )
            )
        if self.nulls_distinct is not None and not (
            connection.features.supports_nulls_distinct_unique_constraints
            or "supports_nulls_distinct_unique_constraints" in required_db_features
        ):
            errors.append(
                checks.Warning(
                    f"{connection.display_name} does not support "
                    "UniqueConstraint.nulls_distinct.",
                    hint=(
                        "A constraint won't be created. Silence this warning if you "
                        "don't care about it."
                    ),
                    obj=model,
                    id="models.W047",
                )
            )
        references = set()
        if (
            connection.features.supports_partial_indexes
            or "supports_partial_indexes" not in required_db_features
        ) and isinstance(self.condition, Q):
            references.update(model._get_expr_references(self.condition))
        if self.contains_expressions and (
            connection.features.supports_expression_indexes
            or "supports_expression_indexes" not in required_db_features
        ):
            for expression in self.expressions:
                references.update(model._get_expr_references(expression))
        errors.extend(self._check_references(model, references))
        logger.debug("check(model=%s,connection=%s): references → %s", model, connection, references)
        return errors

    def _get_condition_sql(self, model, schema_editor):
        logger.debug(">>> Entering _get_condition_sql(model=%s,schema_editor=%s)", model, schema_editor)
        if self.condition is None:
            return None
        query = Query(model=model, alias_cols=False)
        logger.debug("_get_condition_sql(self=%s,model=%s,schema_editor=%s): query → %s", self, model, schema_editor, query)
        where = query.build_where(self.condition)
        logger.debug("_get_condition_sql(self=%s,model=%s,schema_editor=%s): where → %s", self, model, schema_editor, where)
        compiler = query.get_compiler(connection=schema_editor.connection)
        logger.debug("_get_condition_sql(self=%s,model=%s,schema_editor=%s): compiler → %s", self, model, schema_editor, compiler)
        sql, params = where.as_sql(compiler, schema_editor.connection)
        logger.debug("<<< Exiting _get_condition_sql(model=%s,schema_editor=%s)", model, schema_editor)
        return sql % tuple(schema_editor.quote_value(p) for p in params)

    def _get_index_expressions(self, model, schema_editor):
        logger.debug(">>> Entering _get_index_expressions(model=%s,schema_editor=%s)", model, schema_editor)
        if not self.expressions:
            return None
        index_expressions = []
        logger.debug("_get_index_expressions(self=%s,model=%s,schema_editor=%s): index_expressions → %s", self, model, schema_editor, index_expressions)
        for expression in self.expressions:
            index_expression = IndexExpression(expression)
            logger.debug("_get_index_expressions(self=%s,model=%s,schema_editor=%s): index_expression → %s", self, model, schema_editor, index_expression)
            index_expression.set_wrapper_classes(schema_editor.connection)
            index_expressions.append(index_expression)
            logger.debug("<<< Exiting _get_index_expressions(model=%s,schema_editor=%s)", model, schema_editor)
        return ExpressionList(*index_expressions).resolve_expression(
            Query(model, alias_cols=False),
        )

    def constraint_sql(self, model, schema_editor):
        fields = [model._meta.get_field(field_name) for field_name in self.fields]
        include = [
            model._meta.get_field(field_name).column for field_name in self.include
        ]
        condition = self._get_condition_sql(model, schema_editor)
        expressions = self._get_index_expressions(model, schema_editor)
        return schema_editor._unique_sql(
            model,
            fields,
            self.name,
            condition=condition,
            deferrable=self.deferrable,
            include=include,
            opclasses=self.opclasses,
            expressions=expressions,
            nulls_distinct=self.nulls_distinct,
        )

    def create_sql(self, model, schema_editor):
        fields = [model._meta.get_field(field_name) for field_name in self.fields]
        include = [
            model._meta.get_field(field_name).column for field_name in self.include
        ]
        condition = self._get_condition_sql(model, schema_editor)
        expressions = self._get_index_expressions(model, schema_editor)
        return schema_editor._create_unique_sql(
            model,
            fields,
            self.name,
            condition=condition,
            deferrable=self.deferrable,
            include=include,
            opclasses=self.opclasses,
            expressions=expressions,
            nulls_distinct=self.nulls_distinct,
        )

    def remove_sql(self, model, schema_editor):
        condition = self._get_condition_sql(model, schema_editor)
        include = [
            model._meta.get_field(field_name).column for field_name in self.include
        ]
        expressions = self._get_index_expressions(model, schema_editor)
        return schema_editor._delete_unique_sql(
            model,
            self.name,
            condition=condition,
            deferrable=self.deferrable,
            include=include,
            opclasses=self.opclasses,
            expressions=expressions,
            nulls_distinct=self.nulls_distinct,
        )

    def __repr__(self):
        return "<%s:%s%s%s%s%s%s%s%s%s%s>" % (
            self.__class__.__qualname__,
            "" if not self.fields else " fields=%s" % repr(self.fields),
            "" if not self.expressions else " expressions=%s" % repr(self.expressions),
            " name=%s" % repr(self.name),
            "" if self.condition is None else " condition=%s" % self.condition,
            "" if self.deferrable is None else " deferrable=%r" % self.deferrable,
            "" if not self.include else " include=%s" % repr(self.include),
            "" if not self.opclasses else " opclasses=%s" % repr(self.opclasses),
            (
                ""
                if self.nulls_distinct is None
                else " nulls_distinct=%r" % self.nulls_distinct
            ),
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

    def __eq__(self, other):
        if isinstance(other, UniqueConstraint):
            return (
                self.name == other.name
                and self.fields == other.fields
                and self.condition == other.condition
                and self.deferrable == other.deferrable
                and self.include == other.include
                and self.opclasses == other.opclasses
                and self.expressions == other.expressions
                and self.nulls_distinct is other.nulls_distinct
                and self.violation_error_code == other.violation_error_code
                and self.violation_error_message == other.violation_error_message
            )
        return super().__eq__(other)

    def deconstruct(self):
        path, args, kwargs = super().deconstruct()
        if self.fields:
            kwargs["fields"] = self.fields
        if self.condition:
            kwargs["condition"] = self.condition
        if self.deferrable:
            kwargs["deferrable"] = self.deferrable
        if self.include:
            kwargs["include"] = self.include
        if self.opclasses:
            kwargs["opclasses"] = self.opclasses
        if self.nulls_distinct is not None:
            kwargs["nulls_distinct"] = self.nulls_distinct
        return path, self.expressions, kwargs

    def validate(self, model, instance, exclude=None, using=DEFAULT_DB_ALIAS):
        logger.debug(">>> Entering validate(model=%s,instance=%s,exclude=%s,using=%s)", model, instance, exclude, using)
        queryset = model._default_manager.using(using)
        if self.fields:
            lookup_kwargs = {}
            generated_field_names = []
            for field_name in self.fields:
                if exclude and field_name in exclude:
                    return
                field = model._meta.get_field(field_name)
                if field.generated:
                    if exclude and self._expression_refs_exclude(
                        model, field.expression, exclude
                    ):
                        return
                    generated_field_names.append(field.name)
                else:
                    lookup_value = getattr(instance, field.attname)
                    if (
                        self.nulls_distinct is not False
                        and lookup_value is None
                        or (
                            lookup_value == ""
                            and connections[
                                using
                            ].features.interprets_empty_strings_as_nulls
                        )
                    ):
                        # A composite constraint containing NULL value cannot
                        # cause a violation since NULL != NULL in SQL.
                        return
                    if isinstance(lookup_value, DatabaseDefault) and not isinstance(
                        lookup_value.expression, Value
                    ):
                        # The value is generated by the database on INSERT and
                        # cannot be known beforehand.
                        return
                    lookup_kwargs[field.name] = lookup_value
            lookup_args = []
            if generated_field_names:
                field_expression_map = instance._get_field_expression_map(
                    meta=model._meta, exclude=exclude
                )
                for field_name in generated_field_names:
                    expression = field_expression_map[field_name]
                    if self.nulls_distinct is False:
                        lhs = F(field_name)
                        condition = Q(Exact(lhs, expression)) | Q(
                            IsNull(lhs, True), IsNull(expression, True)
                        )
                        lookup_args.append(condition)
                    else:
                        lookup_kwargs[field_name] = expression
            queryset = queryset.filter(*lookup_args, **lookup_kwargs)
        else:
            # Ignore constraints with excluded fields.
            if exclude and any(
                self._expression_refs_exclude(model, expression, exclude)
                for expression in self.expressions
            ):
                return
            replacements = {
                F(field): value
                for field, value in instance._get_field_expression_map(
                    meta=model._meta, exclude=exclude
                ).items()
            }
            filters = []
            for expr in self.expressions:
                if hasattr(expr, "get_expression_for_validation"):
                    expr = expr.get_expression_for_validation()
                rhs = expr.replace_expressions(replacements)
                condition = Exact(expr, rhs)
                if self.nulls_distinct is False:
                    condition = Q(condition) | Q(IsNull(expr, True), IsNull(rhs, True))
                filters.append(condition)
            queryset = queryset.filter(*filters)
        model_class_pk = instance._get_pk_val(model._meta)
        if not instance._state.adding and instance._is_pk_set(model._meta):
            queryset = queryset.exclude(pk=model_class_pk)
        if not self.condition:
            if queryset.exists():
                if (
                    self.fields
                    and self.violation_error_message
                    == self.default_violation_error_message
                ):
                    # When fields are defined, use the unique_error_message()
                    # as a default for backward compatibility.
                    validation_error_message = instance.unique_error_message(
                        model, self.fields
                    )
                    raise ValidationError(
                        validation_error_message,
                        code=validation_error_message.code,
                    )
                raise ValidationError(
                    self.get_violation_error_message(),
                    code=self.violation_error_code,
                )
        else:
            # Ignore constraints with excluded fields in condition.
            if exclude and self._expression_refs_exclude(
                model, self.condition, exclude
            ):
                return
            against = instance._get_field_expression_map(
                meta=model._meta, exclude=exclude
            )
            if (self.condition & Exists(queryset.filter(self.condition))).check(
                against, using=using
            ):
                raise ValidationError(
                    self.get_violation_error_message(),
                    code=self.violation_error_code,
                )
