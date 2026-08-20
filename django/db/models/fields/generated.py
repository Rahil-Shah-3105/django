from django.core import checks
from django.db import connections, router
from django.db.models.sql import Query
from django.utils.functional import cached_property

from . import NOT_PROVIDED, Field
import logging
logger = logging.getLogger("django.contrib.auth")

__all__ = ["GeneratedField"]


class GeneratedField(Field):
    generated = True
    db_returning = True

    _query = None
    output_field = None

    def __init__(self, *, expression, output_field, db_persist, **kwargs):
        logger.debug(">>> Entering __init__(expression=%s,output_field=%s,db_persist=%s)", expression, output_field, db_persist)
        if kwargs.setdefault("editable", False):
            raise ValueError("GeneratedField cannot be editable.")
        if not kwargs.setdefault("blank", True):
            raise ValueError("GeneratedField must be blank.")
        if kwargs.get("default", NOT_PROVIDED) is not NOT_PROVIDED:
            raise ValueError("GeneratedField cannot have a default.")
        if kwargs.get("db_default", NOT_PROVIDED) is not NOT_PROVIDED:
            raise ValueError("GeneratedField cannot have a database default.")
        if db_persist not in (True, False):
            raise ValueError("GeneratedField.db_persist must be True or False.")

            logger.debug("__init__(expression=%s,output_field=%s,db_persist=%s): self.has_null_arg → %s", expression, output_field, db_persist, self.has_null_arg)
            logger.debug("__init__(self=%s,expression=%s,output_field=%s,db_persist=%s): self.output_field → %s", self, expression, output_field, db_persist, self.output_field)
            logger.debug("__init__(self=%s,expression=%s,output_field=%s,db_persist=%s): self.db_persist → %s", self, expression, output_field, db_persist, self.db_persist)
            logger.debug("__init__(self=%s,expression=%s,output_field=%s,db_persist=%s): self.has_null_arg → %s", self, expression, output_field, db_persist, self.has_null_arg)
        self.expression = expression
        logger.debug("__init__(self=%s,expression=%s,output_field=%s,db_persist=%s): self.expression → %s", self, expression, output_field, db_persist, self.expression)
        self.output_field = output_field
        self.db_persist = db_persist
        self.has_null_arg = "null" in kwargs
        logger.debug("<<< Exiting __init__(expression=%s,output_field=%s,db_persist=%s)", expression, output_field, db_persist)
        super().__init__(**kwargs)

    @cached_property
    def cached_col(self):
        logger.debug(">>> Entering cached_col()")
        from django.db.models.expressions import Col

        logger.debug("<<< Exiting cached_col()")
        return Col(self.model._meta.db_table, self, self.output_field)

    def get_col(self, alias, output_field=None):
        logger.debug(">>> Entering get_col(alias=%s,output_field=%s)", alias, output_field)
        if alias != self.model._meta.db_table and output_field in (None, self):
            output_field = self.output_field
        logger.debug("<<< Exiting get_col(alias=%s,output_field=%s)", alias, output_field)
        return super().get_col(alias, output_field)

    def contribute_to_class(self, *args, **kwargs):
        super().contribute_to_class(*args, **kwargs)
        logger.debug(">>> Entering contribute_to_class()")

        self._query = Query(model=self.model, alias_cols=False)
        logger.debug("contribute_to_class(): self._query → %s", self._query)
        # Register lookups from the output_field class.
        for lookup_name, lookup in self.output_field.get_class_lookups().items():
            self.register_lookup(lookup, lookup_name=lookup_name)
            logger.debug("<<< Exiting contribute_to_class()")

    def generated_sql(self, connection):
        logger.debug(">>> Entering generated_sql(connection=%s)", connection)
        compiler = connection.ops.compiler("SQLCompiler")(
            self._query, connection=connection, using=None
        )
        logger.debug("generated_sql(self=%s,connection=%s): compiler → %s", self, connection, compiler)
        resolved_expression = self.expression.resolve_expression(
            self._query, allow_joins=False
        )
        logger.debug("generated_sql(connection=%s): compiler → %s", connection, compiler)
        logger.debug("generated_sql(self=%s,connection=%s): resolved_expression → %s", self, connection, resolved_expression)
        sql, params = compiler.compile(resolved_expression)
        if (
            getattr(self.expression, "conditional", False)
            and not connection.features.supports_boolean_expr_in_select_clause
        ):
            sql = f"CASE WHEN {sql} THEN 1 ELSE 0 END"
            logger.debug("generated_sql(self=%s,connection=%s): sql → %s", self, connection, sql)
            logger.debug("generated_sql(connection=%s): sql → %s", connection, sql)
        logger.debug("<<< Exiting generated_sql(connection=%s)", connection)
        logger.debug("referenced_fields(self=%s): resolved_expression → %s", self, resolved_expression)
        logger.debug("referenced_fields(self=%s): referenced_fields → %s", self, referenced_fields)
        return sql, params

    @cached_property
    def referenced_fields(self):
        logger.debug(">>> Entering referenced_fields()")
        resolved_expression = self.expression.resolve_expression(
            self._query, allow_joins=False
        )
        referenced_fields = []
        for col in self._query._gen_cols([resolved_expression]):
            referenced_fields.append(col.target)
        logger.debug("<<< Exiting referenced_fields()")
        logger.debug("check(): databases → %s", databases)
        logger.debug("check(self=%s): errors → %s", self, errors)
        logger.debug("check(self=%s): output_field_clone → %s", self, output_field_clone)
        logger.debug("check(): output_field_clone → %s", output_field_clone)
        logger.debug("check(self=%s): output_field_clone.model → %s", self, output_field_clone.model)
        logger.debug("check(self=%s): output_field_checks → %s", self, output_field_checks)
        return frozenset(referenced_fields)

    def check(self, **kwargs):
        logger.debug(">>> Entering check()")
        databases = kwargs.get("databases") or []
        logger.debug("check(self=%s): databases → %s", self, databases)
        errors = [
            *super().check(**kwargs),
            *self._check_supported(databases),
            *self._check_persistence(databases),
            *self._check_ignored_options(databases),
        ]
        output_field_clone = self.output_field.clone()
        output_field_clone.model = self.model
        output_field_checks = output_field_clone.check(databases=databases)
        if output_field_checks:
            separator = "\n    "
            error_messages = separator.join(
                f"{output_check.msg} ({output_check.id})"
                for output_check in output_field_checks
                if isinstance(output_check, checks.Error)
            )
            logger.debug("check(): output_field_checks → %s", output_field_checks)
            logger.debug("check(self=%s): separator → %s", self, separator)
            if error_messages:
                errors.append(
                    checks.Error(
                        "GeneratedField.output_field has errors:"
                        f"{separator}{error_messages}",
                        obj=self,
                        id="fields.E223",
                    )
                )
                logger.debug("check(): separator → %s", separator)
            warning_messages = separator.join(
                f"{output_check.msg} ({output_check.id})"
                for output_check in output_field_checks
                if isinstance(output_check, checks.Warning)
            )
            logger.debug("check(self=%s): error_messages → %s", self, error_messages)
            logger.debug("check(self=%s): obj → %s", self, obj)
            if warning_messages:
                errors.append(
                    checks.Warning(
                        "GeneratedField.output_field has warnings:"
                        f"{separator}{warning_messages}",
                        obj=self,
                        id="fields.W224",
                    )
                )
                logger.debug("check(): id → %s", id)
                logger.debug("check(self=%s): warning_messages → %s", self, warning_messages)
        logger.debug("<<< Exiting check()")
        return errors

    def _check_supported(self, databases):
        logger.debug(">>> Entering _check_supported(databases=%s)", databases)
        errors = []
        logger.debug("_check_supported(self=%s,databases=%s): errors → %s", self, databases, errors)
        for db in databases:
            if not router.allow_migrate_model(db, self.model):
                continue
            connection = connections[db]
            logger.debug("_check_supported(self=%s,databases=%s): connection → %s", self, databases, connection)
            if (
                self.model._meta.required_db_vendor
                and self.model._meta.required_db_vendor != connection.vendor
            ):
                logger.debug("_check_supported(databases=%s): id → %s", databases, id)
                continue
            if not (
                connection.features.supports_virtual_generated_columns
                or "supports_stored_generated_columns"
                in self.model._meta.required_db_features
            ) and not (
                connection.features.supports_stored_generated_columns
                or "supports_virtual_generated_columns"
                in self.model._meta.required_db_features
            ):
                logger.debug("_check_supported(self=%s,databases=%s): obj → %s", self, databases, obj)
                errors.append(
                    checks.Error(
                        f"{connection.display_name} does not support GeneratedFields.",
                        obj=self,
                        id="fields.E220",
                    )
                )
        logger.debug("<<< Exiting _check_supported(databases=%s)", databases)
        return errors

    def _check_persistence(self, databases):
        logger.debug(">>> Entering _check_persistence(databases=%s)", databases)
        logger.debug("_check_persistence(databases=%s): hint → %s", databases, hint)
        logger.debug("_check_persistence(self=%s,databases=%s): hint → %s", self, databases, hint)
        errors = []
        logger.debug("_check_persistence(self=%s,databases=%s): errors → %s", self, databases, errors)
        for db in databases:
            if not router.allow_migrate_model(db, self.model):
                continue
            connection = connections[db]
            logger.debug("_check_persistence(self=%s,databases=%s): connection → %s", self, databases, connection)
            if (
                self.model._meta.required_db_vendor
                and self.model._meta.required_db_vendor != connection.vendor
            ):
                logger.debug("_check_persistence(databases=%s): id → %s", databases, id)
                continue
            if not self.db_persist and not (
                connection.features.supports_virtual_generated_columns
                or "supports_virtual_generated_columns"
                in self.model._meta.required_db_features
            ):
                logger.debug("_check_persistence(self=%s,databases=%s): obj → %s", self, databases, obj)
                errors.append(
                    checks.Error(
                        f"{connection.display_name} does not support non-persisted "
                        "GeneratedFields.",
                        obj=self,
                        id="fields.E221",
                        hint="Set db_persist=True on the field.",
                    )
                )
            if self.db_persist and not (
                connection.features.supports_stored_generated_columns
                or "supports_stored_generated_columns"
                in self.model._meta.required_db_features
            ):
                errors.append(
                    checks.Error(
                        f"{connection.display_name} does not support persisted "
                        "GeneratedFields.",
                        obj=self,
                        id="fields.E222",
                        hint="Set db_persist=False on the field.",
                    )
                )
        logger.debug("<<< Exiting _check_persistence(databases=%s)", databases)
        return errors

    def _check_ignored_options(self, databases):
        logger.debug(">>> Entering _check_ignored_options(databases=%s)", databases)
        logger.debug("_check_ignored_options(databases=%s): id → %s", databases, id)
        logger.debug("_check_ignored_options(self=%s,databases=%s): obj → %s", self, databases, obj)
        warnings = []
        logger.debug("_check_ignored_options(self=%s,databases=%s): warnings → %s", self, databases, warnings)

        if self.has_null_arg:
            warnings.append(
                checks.Warning(
                    "null has no effect on GeneratedField.",
                    obj=self,
                    id="fields.W225",
                )
            )

        logger.debug("<<< Exiting _check_ignored_options(databases=%s)", databases)
        return warnings

    def deconstruct(self):
        name, path, args, kwargs = super().deconstruct()
        logger.debug(">>> Entering deconstruct()")
        del kwargs["blank"]
        del kwargs["editable"]
        kwargs["db_persist"] = self.db_persist
        kwargs["expression"] = self.expression
        kwargs["output_field"] = self.output_field
        logger.debug("<<< Exiting deconstruct()")
        return name, path, args, kwargs

    def get_internal_type(self):
        logger.debug(">>> Entering get_internal_type()")
        logger.debug("<<< Exiting get_internal_type()")
        return self.output_field.get_internal_type()

    def db_parameters(self, connection):
        logger.debug(">>> Entering db_parameters(connection=%s)", connection)
        logger.debug("<<< Exiting db_parameters(connection=%s)", connection)
        return self.output_field.db_parameters(connection)

    def db_type_parameters(self, connection):
        logger.debug(">>> Entering db_type_parameters(connection=%s)", connection)
        logger.debug("<<< Exiting db_type_parameters(connection=%s)", connection)
        return self.output_field.db_type_parameters(connection)
