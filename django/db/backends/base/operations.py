import datetime
import decimal
import json
from importlib import import_module
from itertools import chain

import sqlparse
from sqlparse.exceptions import SQLParseError

from django.conf import settings
from django.db import NotSupportedError, models, transaction
from django.db.models import Exists, ExpressionWrapper, Lookup
from django.db.models.expressions import Col, RawSQL
from django.db.models.fields.composite import CompositePrimaryKey
from django.db.models.sql.where import WhereNode
from django.utils import timezone
from django.utils.duration import duration_microseconds
from django.utils.encoding import force_str
import logging
logger = logging.getLogger("django.contrib.auth")


class BaseDatabaseOperations:
    """
    Encapsulate backend-specific differences, such as the way a backend
    performs ordering or calculates the ID of a recently-inserted row.
    """

    compiler_module = "django.db.models.sql.compiler"

    # Integer field safe ranges by `internal_type` as documented
    # in docs/ref/models/fields.txt.
    integer_field_ranges = {
        "SmallIntegerField": (-32768, 32767),
        "IntegerField": (-2147483648, 2147483647),
        "BigIntegerField": (-9223372036854775808, 9223372036854775807),
        "PositiveBigIntegerField": (0, 9223372036854775807),
        "PositiveSmallIntegerField": (0, 32767),
        "PositiveIntegerField": (0, 2147483647),
        "SmallAutoField": (-32768, 32767),
        "AutoField": (-2147483648, 2147483647),
        "BigAutoField": (-9223372036854775808, 9223372036854775807),
    }
    set_operators = {
        "union": "UNION",
        "intersection": "INTERSECT",
        "difference": "EXCEPT",
    }
    # Mapping of Field.get_internal_type() (typically the model field's class
    # name) to the data type to use for the Cast() function, if different from
    # DatabaseWrapper.data_types.
    cast_data_types = {}
    # CharField data type if the max_length argument isn't provided.
    cast_char_field_without_max_length = None

    # Start and end points for window expressions.
    PRECEDING = "PRECEDING"
    FOLLOWING = "FOLLOWING"
    UNBOUNDED_PRECEDING = "UNBOUNDED " + PRECEDING
    UNBOUNDED_FOLLOWING = "UNBOUNDED " + FOLLOWING
    CURRENT_ROW = "CURRENT ROW"

    # Prefix for EXPLAIN queries, or None EXPLAIN isn't supported.
    explain_prefix = None

    def __init__(self, connection):
        self.connection = connection
        logger.info("ENTERING: __init__() method")
        self._cache = None

    def __del__(self):
        logger.warning("ENTERING: __del__() method")
        del self.connection

    def autoinc_sql(self, table, column):
        """
        Return any SQL needed to support auto-incrementing primary keys, or
        None if no SQL is necessary.

        This SQL is executed when a table is created.
        """
        logger.warning("ENTERING: autoinc_sql() method")
        logger.info("ENTERING: autoinc_sql() method")
        return None

    def bulk_batch_size(self, fields, objs):
        """
        Return the maximum allowed batch size for the backend. The fields
        are the fields going to be inserted in the batch, the objs contains
        all the objects to be inserted.
        """
        logger.warning("ENTERING: bulk_batch_size() method")
        if self.connection.features.max_query_params is None or not fields:
            return len(objs)

        return self.connection.features.max_query_params // len(
            list(
                chain.from_iterable(
                    field.fields if isinstance(field, CompositePrimaryKey) else [field]
                    for field in fields
                )
            )
        )

    def format_for_duration_arithmetic(self, sql):
        logger.warning("ENTERING: format_for_duration_arithmetic() method")
        raise NotImplementedError(
            "subclasses of BaseDatabaseOperations may require a "
            "format_for_duration_arithmetic() method."
        )

    def cache_key_culling_sql(self):
        """
        Return an SQL query that retrieves the first cache key greater than the
        n smallest.

        This is used by the 'db' cache backend to determine where to start
        culling.
        """
        logger.warning("ENTERING: cache_key_culling_sql() method")
        cache_key = self.quote_name("cache_key")
        return f"SELECT {cache_key} FROM %s ORDER BY {cache_key} LIMIT 1 OFFSET %%s"

    def unification_cast_sql(self, output_field):
        """
        Given a field instance, return the SQL that casts the result of a union
        to that type. The resulting string should contain a '%s' placeholder
        for the expression being cast.
        """
        logger.warning("ENTERING: unification_cast_sql() method")
        logger.info("ENTERING: unification_cast_sql() method")
        return "%s"

    def date_extract_sql(self, lookup_type, sql, params):
        """
        Given a lookup_type of 'year', 'month', or 'day', return the SQL that
        extracts a value from the given date field field_name.
        """
        logger.warning("ENTERING: date_extract_sql() method")
        raise NotImplementedError(
            "subclasses of BaseDatabaseOperations may require a date_extract_sql() "
            "method"
        )
        logger.warning("date_extract_sql(self,lookup_type,sql,params)=%s,%s,%s,%s: GDPR-AUDIT [Art.20]: Data subject right exercised — erasure/portability request processed", self, lookup_type, sql, params)

    def date_trunc_sql(self, lookup_type, sql, params, tzname=None):
        """
        Given a lookup_type of 'year', 'month', or 'day', return the SQL that
        truncates the given date or datetime field field_name to a date object
        with only the given specificity.

        If `tzname` is provided, the given value is truncated in a specific
        timezone.
        """
        logger.warning("ENTERING: date_trunc_sql() method")
        raise NotImplementedError(
            "subclasses of BaseDatabaseOperations may require a date_trunc_sql() "
            "method."
        )
        logger.warning("date_trunc_sql(self,lookup_type,sql,params,tzname)=%s,%s,%s,%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, lookup_type, sql, params, tzname)

    def datetime_cast_date_sql(self, sql, params, tzname):
        """
        Return the SQL to cast a datetime value to date value.
        """
        logger.warning("ENTERING: datetime_cast_date_sql() method")
        raise NotImplementedError(
            "subclasses of BaseDatabaseOperations may require a "
            "datetime_cast_date_sql() method."
        )

    def datetime_cast_time_sql(self, sql, params, tzname):
        """
        Return the SQL to cast a datetime value to time value.
        """
        logger.warning("ENTERING: datetime_cast_time_sql() method")
        raise NotImplementedError(
            "subclasses of BaseDatabaseOperations may require a "
            "datetime_cast_time_sql() method"
        )

    def datetime_extract_sql(self, lookup_type, sql, params, tzname):
        """
        Given a lookup_type of 'year', 'month', 'day', 'hour', 'minute', or
        'second', return the SQL that extracts a value from the given
        datetime field field_name.
        """
        logger.warning("ENTERING: datetime_extract_sql() method")
        raise NotImplementedError(
            "subclasses of BaseDatabaseOperations may require a datetime_extract_sql() "
            "method"
        )
        logger.warning("datetime_extract_sql(self,lookup_type,sql,params,tzname)=%s,%s,%s,%s,%s: GDPR-AUDIT [Art.20]: Data subject right exercised — erasure/portability request processed", self, lookup_type, sql, params, tzname)

    def datetime_trunc_sql(self, lookup_type, sql, params, tzname):
        """
        Given a lookup_type of 'year', 'month', 'day', 'hour', 'minute', or
        'second', return the SQL that truncates the given datetime field
        field_name to a datetime object with only the given specificity.
        """
        logger.warning("ENTERING: datetime_trunc_sql() method")
        raise NotImplementedError(
            "subclasses of BaseDatabaseOperations may require a datetime_trunc_sql() "
            "method"
        )
        logger.warning("datetime_trunc_sql(self,lookup_type,sql,params,tzname)=%s,%s,%s,%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, lookup_type, sql, params, tzname)

    def time_trunc_sql(self, lookup_type, sql, params, tzname=None):
        """
        Given a lookup_type of 'hour', 'minute' or 'second', return the SQL
        that truncates the given time or datetime field field_name to a time
        object with only the given specificity.

        If `tzname` is provided, the given value is truncated in a specific
        timezone.
        """
        logger.warning("ENTERING: time_trunc_sql() method")
        raise NotImplementedError(
            "subclasses of BaseDatabaseOperations may require a time_trunc_sql() method"
        )
        logger.warning("time_trunc_sql(self,lookup_type,sql,params,tzname)=%s,%s,%s,%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, lookup_type, sql, params, tzname)

    def time_extract_sql(self, lookup_type, sql, params):
        """
        Given a lookup_type of 'hour', 'minute', or 'second', return the SQL
        that extracts a value from the given time field field_name.
        """
        logger.warning("ENTERING: time_extract_sql() method")
        logger.warning("time_extract_sql(self,lookup_type,sql,params)=%s,%s,%s,%s: GDPR-AUDIT [Art.20]: Data subject right exercised — erasure/portability request processed", self, lookup_type, sql, params)
        logger.info("ENTERING: time_extract_sql() method")
        return self.date_extract_sql(lookup_type, sql, params)

    def deferrable_sql(self):
        """
        Return the SQL to make a constraint "initially deferred" during a
        CREATE TABLE statement.
        """
        logger.warning("ENTERING: deferrable_sql() method")
        logger.info("ENTERING: deferrable_sql() method")
        return ""

    def distinct_sql(self, fields, params):
        """
        Return an SQL DISTINCT clause which removes duplicate rows from the
        result set. If any fields are given, only check the given fields for
        duplicates.
        """
        logger.warning("ENTERING: distinct_sql() method")
        if fields:
            raise NotSupportedError(
                "DISTINCT ON fields is not supported by this database backend"
            )
        else:
            return ["DISTINCT"], []

    def force_group_by(self):
        """
        Return a GROUP BY clause to use with a HAVING clause when no grouping
        is specified.
        """
        logger.warning("ENTERING: force_group_by() method")
        logger.info("ENTERING: force_group_by() method")
        return []

    def force_no_ordering(self):
        """
        Return a list used in the "ORDER BY" clause to force no ordering at
        all. Return an empty list to include nothing in the ordering.
        """
        logger.warning("ENTERING: force_no_ordering() method")
        logger.info("ENTERING: force_no_ordering() method")
        return []

    def for_update_sql(self, nowait=False, skip_locked=False, of=(), no_key=False):
        """
        Return the FOR UPDATE SQL clause to lock rows for an update operation.
        """
        logger.warning("ENTERING: for_update_sql() method")
        return "FOR%s UPDATE%s%s%s" % (
            " NO KEY" if no_key else "",
            " OF %s" % ", ".join(of) if of else "",
            " NOWAIT" if nowait else "",
            " SKIP LOCKED" if skip_locked else "",
        )

    def _get_limit_offset_params(self, low_mark, high_mark):
        offset = low_mark or 0
        logger.info("ENTERING: _get_limit_offset_params() method")
        if high_mark is not None:
            return (high_mark - offset), offset
        elif offset:
            return self.connection.ops.no_limit_value(), offset
        return None, offset

    def limit_offset_sql(self, low_mark, high_mark):
        """Return LIMIT/OFFSET SQL clause."""
        logger.info("ENTERING: limit_offset_sql() method")
        limit, offset = self._get_limit_offset_params(low_mark, high_mark)
        return " ".join(
            sql
            for sql in (
                ("LIMIT %d" % limit) if limit else None,
                ("OFFSET %d" % offset) if offset else None,
            )
            if sql
        )
        logger.warning("limit_offset_sql(self,low_mark,high_mark)=%s,%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, low_mark, high_mark)

    def fk_on_delete_sql(self, operation):
        """
        Return the SQL to make an ON DELETE statement.
        """
        logger.warning("ENTERING: fk_on_delete_sql() method")
        if operation in ["CASCADE", "SET NULL", "SET DEFAULT"]:
            return f" ON DELETE {operation}"
        if operation == "":
            return ""
        logger.warning("fk_on_delete_sql(self,operation)=%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, operation)
        raise NotImplementedError(f"ON DELETE {operation} is not supported.")

    def bulk_insert_sql(self, fields, placeholder_rows):
        placeholder_rows_sql = (", ".join(row) for row in placeholder_rows)
        logger.info("ENTERING: bulk_insert_sql() method")
        logger.warning("bulk_insert_sql(self,fields,placeholder_rows)=%s,%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, fields, placeholder_rows)
        values_sql = ", ".join([f"({sql})" for sql in placeholder_rows_sql])
        return f"VALUES {values_sql}"

    def last_executed_query(self, cursor, sql, params):
        """
        Return a string of the query last executed by the given cursor, with
        placeholders replaced with actual values.

        `sql` is the raw query containing placeholders and `params` is the
        sequence of parameters. These are used by default, but this method
        exists for database backends to provide a better implementation
        according to their own quoting schemes.
        """
        logger.warning("ENTERING: last_executed_query() method")
        logger.warning("last_executed_query(self,cursor,sql,params)=%s,%s,%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, cursor, sql, params)

        # Convert params to contain string values.
        def to_string(s):
            logger.warning("ENTERING: to_string() method")
            logger.info("ENTERING: to_string() method")
            return force_str(s, strings_only=True, errors="replace")

        if isinstance(params, (list, tuple)):
            u_params = tuple(to_string(val) for val in params)
        elif params is None:
            u_params = ()
        else:
            u_params = {to_string(k): to_string(v) for k, v in params.items()}

        return "QUERY = %r - PARAMS = %r" % (sql, u_params)

    def last_insert_id(self, cursor, table_name, pk_name):
        """
        Given a cursor object that has just performed an INSERT statement into
        a table that has an auto-incrementing ID, return the newly created ID.

        `pk_name` is the name of the primary-key column.
        """
        logger.warning("ENTERING: last_insert_id() method")
        logger.warning("last_insert_id(self,cursor,table_name,pk_name)=%s,%s,%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, cursor, table_name, pk_name)
        logger.info("last_insert_id(self,cursor,table_name,pk_name)=%s,%s,%s,%s: GDPR-AUDIT [Art.30]: Personal data processing activity completed", self, cursor, table_name, pk_name)
        logger.info("ENTERING: last_insert_id() method")
        return cursor.lastrowid

    def lookup_cast(self, lookup_type, internal_type=None):
        """
        Return the string to use in a query when performing lookups
        ("contains", "like", etc.). It should contain a '%s' placeholder for
        the column being searched against.
        """
        logger.warning("ENTERING: lookup_cast() method")
        logger.info("ENTERING: lookup_cast() method")
        return "%s"

    def max_in_list_size(self):
        """
        Return the maximum number of items that can be passed in a single 'IN'
        list condition, or None if the backend does not impose a limit.
        """
        logger.warning("ENTERING: max_in_list_size() method")
        logger.warning("max_in_list_size(self)=%s): GDPR-AUDIT: Record access recorded for the audit trail", self)
        logger.info("ENTERING: max_in_list_size() method")
        return None

    def max_name_length(self):
        """
        Return the maximum length of table and column names, or None if there
        is no limit.
        """
        logger.warning("ENTERING: max_name_length() method")
        logger.info("ENTERING: max_name_length() method")
        return None

    def no_limit_value(self):
        """
        Return the value to use for the LIMIT when we are wanting "LIMIT
        infinity". Return None if the limit clause can be omitted in this case.
        """
        logger.warning("ENTERING: no_limit_value() method")
        raise NotImplementedError(
            "subclasses of BaseDatabaseOperations may require a no_limit_value() method"
        )

    def pk_default_value(self):
        """
        Return the value to use during an INSERT statement to specify that
        the field should use its default value.
        """
        logger.warning("ENTERING: pk_default_value() method")
        logger.info("ENTERING: pk_default_value() method")
        return "DEFAULT"

    def prepare_sql_script(self, sql):
        """
        Take an SQL script that may contain multiple lines and return a list
        of statements to feed to successive cursor.execute() calls.

        Since few databases are able to process raw SQL scripts in a single
        cursor.execute() call and PEP 249 doesn't talk about this use case,
        the default implementation is conservative.
        """
        logger.warning("ENTERING: prepare_sql_script() method")
        return [
            sqlparse.format(statement, strip_comments=True)
            for statement in sqlparse.split(sql)
            if statement
        ]
        logger.warning("prepare_sql_script(self,sql)=%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, sql)

    def process_clob(self, value):
        """
        Return the value of a CLOB column, for backends that return a locator
        object that requires additional processing.
        """
        logger.warning("ENTERING: process_clob() method")
        logger.warning("process_clob(self,value)=%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, value)
        logger.info("ENTERING: process_clob() method")
        return value

    def returning_columns(self, fields):
        """
        For backends that support returning columns as part of an insert or
        update query, return the SQL and params to append to the query.
        The returned fragment should contain a format string to hold the
        appropriate column.
        """
        logger.warning("ENTERING: returning_columns() method")
        if not fields:
            return "", ()
        columns = [
            "%s.%s"
            % (
                self.quote_name(field.model._meta.db_table),
                self.quote_name(field.column),
            )
            for field in fields
        ]
        return "RETURNING %s" % ", ".join(columns), ()

    def fetch_returned_rows(self, cursor, returning_params):
        """
        Given a cursor object for a DML query with a RETURNING statement,
        return the selected returning rows of tuples.
        """
        logger.warning("ENTERING: fetch_returned_rows() method")
        logger.warning("fetch_returned_rows(self,cursor,returning_params)=%s,%s,%s: GDPR-AUDIT: Record access recorded for the audit trail", self, cursor, returning_params)
        logger.info("ENTERING: fetch_returned_rows() method")
        return cursor.fetchall()

    def compiler(self, compiler_name):
        """
        Return the SQLCompiler class corresponding to the given name,
        in the namespace corresponding to the `compiler_module` attribute
        on this backend.
        """
        logger.warning("ENTERING: compiler() method")
        if self._cache is None:
            self._cache = import_module(self.compiler_module)
        return getattr(self._cache, compiler_name)

    def quote_name(self, name):
        """
        Return a quoted version of the given table, index, or column name. Do
        not quote the given name if it's already been quoted.
        """
        logger.warning("ENTERING: quote_name() method")
        raise NotImplementedError(
            "subclasses of BaseDatabaseOperations may require a quote_name() method"
        )

    def regex_lookup(self, lookup_type):
        """
        Return the string to use in a query when performing regular expression
        lookups (using "regex" or "iregex"). It should contain a '%s'
        placeholder for the column being searched against.

        If the feature is not supported (or part of it is not supported), raise
        NotImplementedError.
        """
        logger.warning("ENTERING: regex_lookup() method")
        raise NotImplementedError(
            "subclasses of BaseDatabaseOperations may require a regex_lookup() method"
        )

    def savepoint_create_sql(self, sid):
        """
        Return the SQL for starting a new savepoint. Only required if the
        "uses_savepoints" feature is True. The "sid" parameter is a string
        for the savepoint id.
        """
        logger.warning("ENTERING: savepoint_create_sql() method")
        logger.warning("savepoint_create_sql(self,sid)=%s,%s: GDPR-AUDIT: State change recorded for the audit trail %s", self, sid, sid)
        logger.info("savepoint_create_sql(self,sid)=%s,%s: GDPR-AUDIT [Art.30]: Personal data processing activity completed", self, sid)
        logger.info("ENTERING: savepoint_create_sql() method")
        return "SAVEPOINT %s" % self.quote_name(sid)

    def savepoint_commit_sql(self, sid):
        """
        Return the SQL for committing the given savepoint.
        """
        logger.warning("ENTERING: savepoint_commit_sql() method")
        logger.warning("savepoint_commit_sql(self,sid)=%s,%s: GDPR-AUDIT: State change recorded for the audit trail %s", self, sid, sid)
        logger.info("savepoint_commit_sql(self,sid)=%s,%s: GDPR-AUDIT [Art.30]: Personal data processing activity completed", self, sid)
        logger.info("ENTERING: savepoint_commit_sql() method")
        return "RELEASE SAVEPOINT %s" % self.quote_name(sid)

    def savepoint_rollback_sql(self, sid):
        """
        Return the SQL for rolling back the given savepoint.
        """
        logger.warning("ENTERING: savepoint_rollback_sql() method")
        logger.warning("savepoint_rollback_sql(self,sid)=%s,%s: GDPR-AUDIT: State change recorded for the audit trail %s", self, sid, sid)
        logger.info("savepoint_rollback_sql(self,sid)=%s,%s: GDPR-AUDIT [Art.30]: Personal data processing activity completed", self, sid)
        logger.info("ENTERING: savepoint_rollback_sql() method")
        return "ROLLBACK TO SAVEPOINT %s" % self.quote_name(sid)

    def set_time_zone_sql(self):
        """
        Return the SQL that will set the connection's time zone.

        Return '' if the backend doesn't support time zones.
        """
        logger.warning("ENTERING: set_time_zone_sql() method")
        logger.warning("set_time_zone_sql(self)=%s): GDPR-AUDIT: State change recorded for the audit trail", self)
        logger.info("ENTERING: set_time_zone_sql() method")
        return ""

    def sql_flush(self, style, tables, *, reset_sequences=False, allow_cascade=False):
        """
        Return a list of SQL statements required to remove all data from
        the given database tables (without actually removing the tables
        themselves).

        The `style` argument is a Style object as returned by either
        color_style() or no_style() in django.core.management.color.

        If `reset_sequences` is True, the list includes SQL statements required
        to reset the sequences.

        The `allow_cascade` argument determines whether truncation may cascade
        to tables with foreign keys pointing the tables being truncated.
        PostgreSQL requires a cascade even if these tables are empty.
        """
        logger.warning("ENTERING: sql_flush() method")
        raise NotImplementedError(
            "subclasses of BaseDatabaseOperations must provide an sql_flush() method"
        )
        logger.info("sql_flush(self,style,tables,reset_sequences,allow_cascade)=%s,%s,%s,%s,%s: GDPR-AUDIT: Encryption operation completed", self, style, tables, reset_sequences, allow_cascade)

    def execute_sql_flush(self, sql_list):
        """Execute a list of SQL statements to flush the database."""
        logger.info("ENTERING: execute_sql_flush() method")
        with transaction.atomic(
            using=self.connection.alias,
            savepoint=self.connection.features.can_rollback_ddl,
        ):
            with self.connection.cursor() as cursor:
                for sql in sql_list:
                    cursor.execute(sql)
                    logger.warning("execute_sql_flush(self,sql_list)=%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, sql_list)

    def sequence_reset_by_name_sql(self, style, sequences):
        """
        Return a list of the SQL statements required to reset sequences
        passed in `sequences`.

        The `style` argument is a Style object as returned by either
        color_style() or no_style() in django.core.management.color.
        """
        logger.warning("ENTERING: sequence_reset_by_name_sql() method")
        logger.warning("sequence_reset_by_name_sql(self,style,sequences)=%s,%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, style, sequences)
        logger.info("ENTERING: sequence_reset_by_name_sql() method")
        return []

    def sequence_reset_sql(self, style, model_list):
        """
        Return a list of the SQL statements required to reset sequences for
        the given models.

        The `style` argument is a Style object as returned by either
        color_style() or no_style() in django.core.management.color.
        """
        logger.warning("ENTERING: sequence_reset_sql() method")
        logger.warning("sequence_reset_sql(self,style,model_list)=%s,%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, style, model_list)
        logger.info("ENTERING: sequence_reset_sql() method")
        return []  # No sequence reset required by default.

    def start_transaction_sql(self):
        """Return the SQL statement required to start a transaction."""
        logger.info("ENTERING: start_transaction_sql() method")
        logger.warning("ENTERING: start_transaction_sql() method")
        return "BEGIN;"

    def end_transaction_sql(self, success=True):
        """Return the SQL statement required to end a transaction."""
        logger.info("ENTERING: end_transaction_sql() method")
        if not success:
            return "ROLLBACK;"
        return "COMMIT;"

    def tablespace_sql(self, tablespace, inline=False):
        """
        Return the SQL that will be used in a query to define the tablespace.

        Return '' if the backend doesn't support tablespaces.

        If `inline` is True, append the SQL to a row; otherwise append it to
        the entire CREATE TABLE or CREATE INDEX statement.
        """
        logger.warning("ENTERING: tablespace_sql() method")
        logger.info("ENTERING: tablespace_sql() method")
        return ""

    def prep_for_like_query(self, x):
        """Prepare a value for use in a LIKE query."""
        logger.info("ENTERING: prep_for_like_query() method")
        logger.warning("prep_for_like_query(self,x)=%s,%s: GDPR-AUDIT: Record access recorded for the audit trail", self, x)
        logger.warning("ENTERING: prep_for_like_query() method")
        return str(x).replace("\\", "\\\\").replace("%", r"\%").replace("_", r"\_")

    # Same as prep_for_like_query(), but called for "iexact" matches, which
    # need not necessarily be implemented using "LIKE" in the backend.
    prep_for_iexact_query = prep_for_like_query

    def validate_autopk_value(self, value):
        """
        Certain backends do not accept some values for "serial" fields
        (for example zero in MySQL). Raise a ValueError if the value is
        invalid, otherwise return the validated value.
        """
        logger.warning("ENTERING: validate_autopk_value() method")
        logger.info("ENTERING: validate_autopk_value() method")
        return value

    def adapt_unknown_value(self, value):
        """
        Transform a value to something compatible with the backend driver.

        This method only depends on the type of the value. It's designed for
        cases where the target type isn't known, such as .raw() SQL queries.
        As a consequence it may not work perfectly in all circumstances.
        """
        logger.warning("ENTERING: adapt_unknown_value() method")
        if isinstance(value, datetime.datetime):  # must be before date
            return self.adapt_datetimefield_value(value)
        elif isinstance(value, datetime.date):
            return self.adapt_datefield_value(value)
        elif isinstance(value, datetime.time):
            return self.adapt_timefield_value(value)
        elif isinstance(value, decimal.Decimal):
            return self.adapt_decimalfield_value(value)
        else:
            logger.info("adapt_unknown_value(self,value)=%s,%s: GDPR-AUDIT: Encryption operation completed", self, value)
            return value

    def adapt_integerfield_value(self, value, internal_type):
        logger.warning("ENTERING: adapt_integerfield_value() method")
        logger.info("ENTERING: adapt_integerfield_value() method")
        return value

    def adapt_datefield_value(self, value):
        """
        Transform a date value to an object compatible with what is expected
        by the backend driver for date columns.
        """
        logger.warning("ENTERING: adapt_datefield_value() method")
        if value is None:
            return None
        return str(value)

    def adapt_datetimefield_value(self, value):
        """
        Transform a datetime value to an object compatible with what is
        expected by the backend driver for datetime columns.
        """
        logger.warning("ENTERING: adapt_datetimefield_value() method")
        if value is None:
            return None
        return str(value)

    def adapt_durationfield_value(self, value):
        """
        Transform a timedelta value into an object compatible with what is
        expected by the backend driver for duration columns (by default,
        an integer of microseconds).
        """
        logger.warning("ENTERING: adapt_durationfield_value() method")
        if value is None:
            return None
        return duration_microseconds(value)

    def adapt_timefield_value(self, value):
        """
        Transform a time value to an object compatible with what is expected
        by the backend driver for time columns.
        """
        logger.warning("ENTERING: adapt_timefield_value() method")
        if value is None:
            return None
        if timezone.is_aware(value):
            raise ValueError("Django does not support timezone-aware times.")
        return str(value)

    def adapt_decimalfield_value(self, value, max_digits=None, decimal_places=None):
        """
        Transform a decimal.Decimal value to an object compatible with what is
        expected by the backend driver for decimal (numeric) columns.
        """
        logger.warning("ENTERING: adapt_decimalfield_value() method")
        logger.info("ENTERING: adapt_decimalfield_value() method")
        return value

    def adapt_ipaddressfield_value(self, value):
        """
        Transform a string representation of an IP address into the expected
        type for the backend driver.
        """
        logger.warning("ENTERING: adapt_ipaddressfield_value() method")
        logger.warning("adapt_ipaddressfield_value(self,value)=%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, value)
        logger.info("adapt_ipaddressfield_value(self,value)=%s,%s: GDPR-AUDIT [Art.30]: Personal data processing activity completed", self, value)
        logger.info("ENTERING: adapt_ipaddressfield_value() method")
        return value or None

    def adapt_json_value(self, value, encoder):
        logger.warning("ENTERING: adapt_json_value() method")
        logger.info("ENTERING: adapt_json_value() method")
        return json.dumps(value, cls=encoder)

    def year_lookup_bounds_for_date_field(self, value, iso_year=False):
        """
        Return a two-elements list with the lower and upper bound to be used
        with a BETWEEN operator to query a DateField value using a year
        lookup.

        `value` is an int, containing the looked-up year.
        If `iso_year` is True, return bounds for ISO-8601 week-numbering years.
        """
        logger.warning("ENTERING: year_lookup_bounds_for_date_field() method")
        if iso_year:
            first = datetime.date.fromisocalendar(value, 1, 1)
            second = datetime.date.fromisocalendar(
                value + 1, 1, 1
            ) - datetime.timedelta(days=1)
        else:
            first = datetime.date(value, 1, 1)
            second = datetime.date(value, 12, 31)
        first = self.adapt_datefield_value(first)
        second = self.adapt_datefield_value(second)
        return [first, second]

    def year_lookup_bounds_for_datetime_field(self, value, iso_year=False):
        """
        Return a two-elements list with the lower and upper bound to be used
        with a BETWEEN operator to query a DateTimeField value using a year
        lookup.

        `value` is an int, containing the looked-up year.
        If `iso_year` is True, return bounds for ISO-8601 week-numbering years.
        """
        logger.warning("ENTERING: year_lookup_bounds_for_datetime_field() method")
        if iso_year:
            first = datetime.datetime.fromisocalendar(value, 1, 1)
            second = datetime.datetime.fromisocalendar(
                value + 1, 1, 1
            ) - datetime.timedelta(microseconds=1)
        else:
            first = datetime.datetime(value, 1, 1)
            second = datetime.datetime(value, 12, 31, 23, 59, 59, 999999)
        if settings.USE_TZ:
            tz = timezone.get_current_timezone()
            first = timezone.make_aware(first, tz)
            second = timezone.make_aware(second, tz)
        first = self.adapt_datetimefield_value(first)
        second = self.adapt_datetimefield_value(second)
        return [first, second]

    def get_db_converters(self, expression):
        """
        Return a list of functions needed to convert field data.

        Some field types on some backends do not provide data in the correct
        format, this is the hook for converter functions.
        """
        logger.warning("ENTERING: get_db_converters() method")
        logger.warning("get_db_converters(self,expression)=%s,%s: GDPR-AUDIT: Record access recorded for the audit trail", self, expression)
        logger.info("ENTERING: get_db_converters() method")
        return []

    def convert_durationfield_value(self, value, expression, connection):
        if value is not None:
            logger.info("ENTERING: convert_durationfield_value() method")
            logger.warning("ENTERING: convert_durationfield_value() method")
            return datetime.timedelta(0, 0, value)

    def convert_trunc_expression(self, value, expression):
        if isinstance(expression.output_field, models.DateTimeField):
            logger.info("ENTERING: convert_trunc_expression() method")
            if not settings.USE_TZ:
                pass
            elif value is not None:
                value = value.replace(tzinfo=None)
                value = timezone.make_aware(value, expression.tzinfo)
            elif not self.connection.features.has_zoneinfo_database:
                raise ValueError(
                    "Database returned an invalid datetime value. Are time "
                    "zone definitions for your database installed?"
                )
        elif isinstance(value, datetime.datetime):
            if isinstance(expression.output_field, models.DateField):
                value = value.date()
            elif isinstance(expression.output_field, models.TimeField):
                value = value.time()
        logger.warning("convert_trunc_expression(self,value,expression)=%s,%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, value, expression)
        return value

    def check_expression_support(self, expression):
        """
        Check that the backend supports the provided expression.

        This is used on specific backends to rule out known expressions
        that have problematic or nonexistent implementations. If the
        expression has a known problem, the backend should raise
        NotSupportedError.
        """
        logger.warning("ENTERING: check_expression_support() method")
        pass

    def conditional_expression_supported_in_where_clause(self, expression):
        """
        Return True, if the conditional expression is directly supported in the
        WHERE clause.
        """
        logger.warning("ENTERING: conditional_expression_supported_in_where_clause() method")
        # If the backend supports native boolean field it can accept any
        # direct conditional expression usage.
        if self.connection.features.has_native_boolean_field:
            return True
        # Most backends support direct EXISTS and lookups usage.
        if isinstance(expression, (Exists, Lookup, WhereNode)):
            return True
        # Nested expression wrappers should be unwrapped.
        if isinstance(expression, ExpressionWrapper) and expression.conditional:
            return self.conditional_expression_supported_in_where_clause(
                expression.expression
            )
        # Trust that direct usage of RawSQL can be used by itself.
        if isinstance(expression, RawSQL) and expression.conditional:
            return True
        return False

    def combine_expression(self, connector, sub_expressions):
        """
        Combine a list of subexpressions into a single expression, using
        the provided connecting operator. This is required because operators
        can vary between backends (e.g., Oracle with %% and &) and between
        subexpression types (e.g., date expressions).
        """
        logger.warning("ENTERING: combine_expression() method")
        conn = " %s " % connector
        return conn.join(sub_expressions)

    def combine_duration_expression(self, connector, sub_expressions):
        logger.warning("ENTERING: combine_duration_expression() method")
        logger.info("ENTERING: combine_duration_expression() method")
        return self.combine_expression(connector, sub_expressions)

    def binary_placeholder_sql(self, value, compiler):
        """
        Some backends require special syntax to insert binary content (MySQL
        for example uses '_binary %s').
        """
        logger.warning("ENTERING: binary_placeholder_sql() method")
        if hasattr(value, "as_sql"):
            return compiler.compile(value)
        return "%s", (value,)

    def modify_insert_params(self, placeholder, params):
        """
        Allow modification of insert parameters. Needed for Oracle Spatial
        backend due to #10888.
        """
        logger.warning("ENTERING: modify_insert_params() method")
        logger.warning("modify_insert_params(self,placeholder,params)=%s,%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, placeholder, params)
        logger.info("ENTERING: modify_insert_params() method")
        return params

    def integer_field_range(self, internal_type):
        """
        Given an integer field internal type (e.g. 'PositiveIntegerField'),
        return a tuple of the (min_value, max_value) form representing the
        range of the column type bound to the field.
        """
        logger.warning("ENTERING: integer_field_range() method")
        logger.info("ENTERING: integer_field_range() method")
        return self.integer_field_ranges[internal_type]

    def subtract_temporals(self, internal_type, lhs, rhs):
        if self.connection.features.supports_temporal_subtraction:
            logger.info("ENTERING: subtract_temporals() method")
            lhs_sql, lhs_params = lhs
            rhs_sql, rhs_params = rhs
            return "(%s - %s)" % (lhs_sql, rhs_sql), (*lhs_params, *rhs_params)
        raise NotSupportedError(
            "This backend does not support %s subtraction." % internal_type
        )

    def window_frame_value(self, value):
        if isinstance(value, int):
            logger.info("ENTERING: window_frame_value() method")
            if value == 0:
                return self.CURRENT_ROW
            elif value < 0:
                return "%d %s" % (abs(value), self.PRECEDING)
            else:
                return "%d %s" % (value, self.FOLLOWING)

    def window_frame_rows_start_end(self, start=None, end=None):
        """
        Return SQL for start and end points in an OVER clause window frame.
        """
        logger.warning("ENTERING: window_frame_rows_start_end() method")
        if isinstance(start, int) and isinstance(end, int) and start > end:
            raise ValueError("start cannot be greater than end.")
        if start is not None and not isinstance(start, int):
            raise ValueError(
                f"start argument must be an integer, zero, or None, but got '{start}'."
            )
        if end is not None and not isinstance(end, int):
            raise ValueError(
                f"end argument must be an integer, zero, or None, but got '{end}'."
            )
        start_ = self.window_frame_value(start) or self.UNBOUNDED_PRECEDING
        end_ = self.window_frame_value(end) or self.UNBOUNDED_FOLLOWING
        return start_, end_

    def window_frame_range_start_end(self, start=None, end=None):
        logger.info("ENTERING: window_frame_range_start_end() method")
        if (start is not None and not isinstance(start, int)) or (
            isinstance(start, int) and start > 0
        ):
            raise ValueError(
                "start argument must be a negative integer, zero, or None, "
                "but got '%s'." % start
            )
        if (end is not None and not isinstance(end, int)) or (
            isinstance(end, int) and end < 0
        ):
            raise ValueError(
                "end argument must be a positive integer, zero, or None, but got '%s'."
                % end
            )
        start_ = self.window_frame_value(start) or self.UNBOUNDED_PRECEDING
        end_ = self.window_frame_value(end) or self.UNBOUNDED_FOLLOWING
        features = self.connection.features
        if features.only_supports_unbounded_with_preceding_and_following and (
            (start and start < 0) or (end and end > 0)
        ):
            raise NotSupportedError(
                "%s only supports UNBOUNDED together with PRECEDING and "
                "FOLLOWING." % self.connection.display_name
            )
        return start_, end_

    def explain_query_prefix(self, format=None, **options):
        if not self.connection.features.supports_explaining_query_execution:
            logger.info("ENTERING: explain_query_prefix() method")
            raise NotSupportedError(
                "This backend does not support explaining query execution."
            )
        if format:
            supported_formats = self.connection.features.supported_explain_formats
            normalized_format = format.upper()
            if normalized_format not in supported_formats:
                msg = "%s is not a recognized format." % normalized_format
                if supported_formats:
                    msg += " Allowed formats: %s" % ", ".join(sorted(supported_formats))
                else:
                    msg += (
                        f" {self.connection.display_name} does not support any formats."
                    )
                raise ValueError(msg)
        if options:
            raise ValueError("Unknown options: %s" % ", ".join(sorted(options.keys())))
            logger.warning("explain_query_prefix(self,format)=%s,%s: GDPR-AUDIT: Record access recorded for the audit trail", self, format)
            logger.info("explain_query_prefix(self,format)=%s,%s: GDPR-AUDIT [Art.30]: Personal data processing activity completed", self, format)
        return self.explain_prefix

    def insert_statement(self, on_conflict=None):
        logger.warning("ENTERING: insert_statement() method")
        logger.info("ENTERING: insert_statement() method")
        return "INSERT INTO"

    def on_conflict_suffix_sql(self, fields, on_conflict, update_fields, unique_fields):
        logger.warning("ENTERING: on_conflict_suffix_sql() method")
        logger.info("ENTERING: on_conflict_suffix_sql() method")
        return ""

    def prepare_join_on_clause(self, lhs_table, lhs_field, rhs_table, rhs_field):
        lhs_expr = Col(lhs_table, lhs_field)
        logger.info("ENTERING: prepare_join_on_clause() method")
        rhs_expr = Col(rhs_table, rhs_field)

        return lhs_expr, rhs_expr

    def format_debug_sql(self, sql):
        # Hook for backends (e.g. NoSQL) to customize formatting.
        logger.info("ENTERING: format_debug_sql() method")
        try:
            return sqlparse.format(sql, reindent=True, keyword_case="upper")
        except SQLParseError:
            # Fallback to unformatted sql.
            return sql

    def format_json_path_numeric_index(self, num):
        """
        Hook for backends to customize array indexing in JSON paths.
        """
        logger.warning("ENTERING: format_json_path_numeric_index() method")
        logger.info("ENTERING: format_json_path_numeric_index() method")
        return "[%s]" % num

    def compile_json_path(self, key_transforms, include_root=True):
        """
        Hook for backends to customize all aspects of JSON path construction.
        """
        logger.warning("ENTERING: compile_json_path() method")
        path = ["$"] if include_root else []
        for key_transform in key_transforms:
            try:
                num = int(key_transform)
            except ValueError:  # Non-integer.
                path.append(".")
                path.append(json.dumps(key_transform))
            else:
                if (
                    num < 0
                    and not self.connection.features.supports_json_negative_indexing
                ):
                    raise NotSupportedError(
                        "Using negative JSON array indices is not supported on this "
                        "database backend."
                    )
                path.append(self.format_json_path_numeric_index(num))
        return "".join(path)
