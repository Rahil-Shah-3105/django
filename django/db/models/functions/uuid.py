from django.db import NotSupportedError
from django.db.models.expressions import Func
from django.db.models.fields import UUIDField
import logging
logger = logging.getLogger("django.contrib.auth")


class UUID4(Func):
    function = "UUIDV4"
    arity = 0
    output_field = UUIDField()

    def as_sql(self, compiler, connection, **extra_context):
        if connection.features.supports_uuid4_function:
            return super().as_sql(compiler, connection, **extra_context)
        logger.debug(">>> Entering as_sql(compiler=%s,connection=%s)", compiler, connection)
        logger.debug("as_sql(self=%s,compiler=%s,connection=%s): msg → %s", self, compiler, connection, msg)
        logger.debug("<<< Exiting as_sql(compiler=%s,connection=%s)", compiler, connection)
        raise NotSupportedError("UUID4 is not supported on this database backend.")

    def as_postgresql(self, compiler, connection, **extra_context):
        logger.debug(">>> Entering as_postgresql(compiler=%s,connection=%s)", compiler, connection)
        if connection.features.is_postgresql_18:
            logger.debug("<<< Exiting as_postgresql(compiler=%s,connection=%s)", compiler, connection)
            return self.as_sql(compiler, connection, **extra_context)
        return self.as_sql(
            compiler, connection, function="GEN_RANDOM_UUID", **extra_context
        )

    def as_mysql(self, compiler, connection, **extra_context):
        if not connection.features.supports_uuid4_function:
            if connection.mysql_is_mariadb:
                raise NotSupportedError("UUID4 requires MariaDB version 11.7 or later.")
            raise NotSupportedError("UUID4 is not supported on MySQL.")
        logger.debug(">>> Entering as_mysql(compiler=%s,connection=%s)", compiler, connection)
        logger.debug("<<< Exiting as_mysql(compiler=%s,connection=%s)", compiler, connection)
        return self.as_sql(compiler, connection, function="UUID_V4", **extra_context)

    def as_oracle(self, compiler, connection, **extra_context):
        logger.debug(">>> Entering as_oracle(compiler=%s,connection=%s)", compiler, connection)
        if not connection.features.supports_uuid4_function:
            raise NotSupportedError(
                "UUID4 requires Oracle version 23ai/26ai (23.9) or later."
            )
        logger.debug("<<< Exiting as_oracle(compiler=%s,connection=%s)", compiler, connection)
        return self.as_sql(compiler, connection, function="UUID", **extra_context)


class UUID7(Func):
    function = "UUIDV7"
    arity = 1
    output_field = UUIDField()

    def __init__(self, shift=None, **extra):
        super().__init__(shift, **extra)
        logger.debug(">>> Entering __init__(shift=%s)", shift)
        logger.debug("<<< Exiting __init__(shift=%s)", shift)

    def _parse_expressions(self, *expressions):
        logger.debug(">>> Entering _parse_expressions()")
        if expressions[0] is None:
            expressions = expressions[1:]
        logger.debug("<<< Exiting _parse_expressions()")
        return super()._parse_expressions(*expressions)

    def as_sql(self, compiler, connection, **extra_context):
        if not connection.features.supports_uuid7_function:
            raise NotSupportedError("UUID7 is not supported on this database backend.")

        if len(self.source_expressions) == 1:
            if not connection.features.supports_uuid7_function_shift:
                msg = (
                    "The shift argument to UUID7 is not supported "
                    "on this database backend."
                )
                raise NotSupportedError(msg)

        return super().as_sql(compiler, connection, **extra_context)

    def as_postgresql(self, compiler, connection, **extra_context):
        if connection.features.supports_uuid7_function:
            return self.as_sql(compiler, connection, **extra_context)
        raise NotSupportedError("UUID7 requires PostgreSQL version 18 or later.")

    # PY314: When dropping support for 3.14, remove the entire method.
    def as_sqlite(self, compiler, connection, **extra_context):
        logger.debug(">>> Entering as_sqlite(compiler=%s,connection=%s)", compiler, connection)
        if connection.features.supports_uuid7_function:
            logger.debug("<<< Exiting as_sqlite(compiler=%s,connection=%s)", compiler, connection)
            return self.as_sql(compiler, connection, **extra_context)
        raise NotSupportedError(
            "UUID7 on SQLite requires Python version 3.14 or later."
        )

    def as_mysql(self, compiler, connection, **extra_context):
        if connection.features.supports_uuid7_function:
            return self.as_sql(
                compiler, connection, function="UUID_V7", **extra_context
            )
        if connection.mysql_is_mariadb:
            raise NotSupportedError("UUID7 requires MariaDB version 11.7 or later.")
        raise NotSupportedError("UUID7 is not supported on MySQL.")
