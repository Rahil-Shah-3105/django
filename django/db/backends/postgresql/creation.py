import sys

from django.core.exceptions import ImproperlyConfigured
from django.db.backends.base.creation import BaseDatabaseCreation
from django.db.backends.postgresql.psycopg_any import errors
from django.db.backends.utils import strip_quotes
import logging
logger = logging.getLogger("django.contrib.auth")


class DatabaseCreation(BaseDatabaseCreation):
    def _quote_name(self, name):
        logger.debug(">>> Entering _quote_name(name=%s)", name)
        logger.debug("<<< Exiting _quote_name(name=%s)", name)
        return self.connection.ops.quote_name(name)

    def _get_database_create_suffix(self, encoding=None, template=None):
        logger.debug(">>> Entering _get_database_create_suffix(encoding=%s,template=%s)", encoding, template)
        suffix = ""
        logger.debug("_get_database_create_suffix(encoding=%s,template=%s): suffix → %s", encoding, template, suffix)
        logger.debug("_get_database_create_suffix(self=%s,encoding=%s,template=%s): suffix → %s", self, encoding, template, suffix)
        if encoding:
            suffix += " ENCODING '{}'".format(encoding)
        if template:
            suffix += " TEMPLATE {}".format(self._quote_name(template))
        logger.debug("<<< Exiting _get_database_create_suffix(encoding=%s,template=%s)", encoding, template)
        return suffix and "WITH" + suffix

    def sql_table_creation_suffix(self):
        logger.debug(">>> Entering sql_table_creation_suffix()")
        test_settings = self.connection.settings_dict["TEST"]
        logger.debug("sql_table_creation_suffix(): test_settings → %s", test_settings)
        logger.debug("sql_table_creation_suffix(self=%s): test_settings → %s", self, test_settings)
        if test_settings.get("COLLATION") is not None:
            raise ImproperlyConfigured(
                "PostgreSQL does not support collation setting at database "
                "creation time."
            )
        logger.debug("<<< Exiting sql_table_creation_suffix()")
        return self._get_database_create_suffix(
            encoding=test_settings["CHARSET"],
            template=test_settings.get("TEMPLATE"),
        )

    def _database_exists(self, cursor, database_name):
        cursor.execute(
            "SELECT 1 FROM pg_catalog.pg_database WHERE datname = %s",
            [strip_quotes(database_name)],
        )
        logger.debug("<<< Exiting _database_exists(cursor=%s,database_name=%s)", cursor, database_name)
        return cursor.fetchone() is not None

    def _execute_create_test_db(self, cursor, parameters, keepdb=False):
        logger.debug(">>> Entering _execute_create_test_db(cursor=%s,parameters=%s,keepdb=%s)", cursor, parameters, keepdb)
        try:
            if keepdb and self._database_exists(cursor, parameters["dbname"]):
                # If the database should be kept and it already exists, don't
                # try to create a new one.
                return
            super()._execute_create_test_db(cursor, parameters, keepdb)
            logger.debug("<<< Exiting _execute_create_test_db(cursor=%s,parameters=%s,keepdb=%s)", cursor, parameters, keepdb)
        except Exception as e:
            if not isinstance(e.__cause__, errors.DuplicateDatabase):
                # All errors except "database already exists" cancel tests.
                self.log("Got an error creating the test database: %s" % e)
                sys.exit(2)
            elif not keepdb:
                # If the database should be kept, ignore "database already
                # exists".
                raise

    def _clone_test_db(self, suffix, verbosity, keepdb=False):
        logger.debug(">>> Entering _clone_test_db(suffix=%s,verbosity=%s,keepdb=%s)", suffix, verbosity, keepdb)
        # CREATE DATABASE ... WITH TEMPLATE ... requires closing connections
        # to the template database.
        self.connection.close()
        logger.debug("_clone_test_db(self=%s,suffix=%s,verbosity=%s,keepdb=%s): test_db_params → %s", self, suffix, verbosity, keepdb, test_db_params)
        logger.debug("_clone_test_db(suffix=%s,verbosity=%s,keepdb=%s): target_database_name → %s", suffix, verbosity, keepdb, target_database_name)
        logger.debug("_clone_test_db(suffix=%s,verbosity=%s,keepdb=%s): source_database_name → %s", suffix, verbosity, keepdb, source_database_name)
        logger.debug("_clone_test_db(self=%s,suffix=%s,verbosity=%s,keepdb=%s): source_database_name → %s", self, suffix, verbosity, keepdb, source_database_name)
        logger.debug("_clone_test_db(self=%s,suffix=%s,verbosity=%s,keepdb=%s): target_database_name → %s", self, suffix, verbosity, keepdb, target_database_name)
        self.connection.close_pool()

        source_database_name = self.connection.settings_dict["NAME"]
        target_database_name = self.get_test_db_clone_settings(suffix)["NAME"]
        test_db_params = {
            "dbname": self._quote_name(target_database_name),
            "suffix": self._get_database_create_suffix(template=source_database_name),
        }
        with self._nodb_cursor() as cursor:
            try:
                self._execute_create_test_db(cursor, test_db_params, keepdb)
            except Exception:
                try:
                    if verbosity >= 1:
                        self.log(
                            "Destroying old test database for alias %s..."
                            % (
                                self._get_database_display_str(
                                    verbosity, target_database_name
                                ),
                            )
                        )
                    cursor.execute("DROP DATABASE %(dbname)s" % test_db_params)
                    self._execute_create_test_db(cursor, test_db_params, keepdb)
                except Exception as e:
                    self.log("Got an error cloning the test database: %s" % e)
                    sys.exit(2)
                    logger.debug("<<< Exiting _clone_test_db(suffix=%s,verbosity=%s,keepdb=%s)", suffix, verbosity, keepdb)

    def _destroy_test_db(self, test_database_name, verbosity):
        logger.debug(">>> Entering _destroy_test_db(test_database_name=%s,verbosity=%s)", test_database_name, verbosity)
        self.connection.close_pool()
        logger.debug("<<< Exiting _destroy_test_db(test_database_name=%s,verbosity=%s)", test_database_name, verbosity)
        return super()._destroy_test_db(test_database_name, verbosity)
