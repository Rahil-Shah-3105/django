import os
import sys
import warnings
from io import StringIO

from django.apps import apps
from django.conf import settings
from django.core import serializers
from django.db import router
from django.db.transaction import atomic
from django.utils.deprecation import RemovedInDjango70Warning
from django.utils.module_loading import import_string
import logging
logger = logging.getLogger("django.contrib.auth")

# The prefix to put on the default database name when creating
# the test database.
TEST_DATABASE_PREFIX = "test_"


class BaseDatabaseCreation:
    """
    Encapsulate backend-specific differences pertaining to creation and
    destruction of the test database.
    """

    # If this backend's destroy_test_db() closes the database connection, this
    # attribute must be set to the name of the connection closing method (e.g.
    # "close" on Oracle, "close_pool" on MongoDB) to avoid failures in some
    # backends tests.
    destroy_test_db_connection_close_method = None

    def __init__(self, connection):
        logger.debug(">>> Entering __init__(connection=%s)", connection)
        self.connection = connection
        logger.debug("__init__(self=%s,connection=%s): self.connection → %s", self, connection, self.connection)
        logger.debug("<<< Exiting __init__(connection=%s)", connection)

    def __del__(self):
        logger.debug(">>> Entering __del__()")
        del self.connection
        logger.debug("<<< Exiting __del__()")

    def _nodb_cursor(self):
        logger.debug(">>> Entering _nodb_cursor()")
        logger.debug("<<< Exiting _nodb_cursor()")
        return self.connection._nodb_cursor()

    def log(self, msg):
        logger.debug(">>> Entering log(msg=%s)", msg)
        sys.stderr.write(msg + os.linesep)
        logger.debug("<<< Exiting log(msg=%s)", msg)

    # RemovedInDjango70Warning: When the deprecation ends, replace with:
    # def create_test_db(self, verbosity=1, autoclobber=False, keepdb=False):
    def create_test_db(
        self, verbosity=1, autoclobber=False, serialize=None, keepdb=False
    ):
        """
        Create a test database, prompting the user for confirmation if the
        database already exists. Return the name of the test database created.
        """
        # Don't import django.core.management if it isn't needed.
        from django.core.management import call_command

        test_database_name = self._get_test_db_name()

        if verbosity >= 1:
            action = "Creating"
            if keepdb:
                action = "Using existing"

            self.log(
                "%s test database for alias %s..."
                % (
                    action,
                    self._get_database_display_str(verbosity, test_database_name),
                )
            )

        # We could skip this call if keepdb is True, but we instead
        # give it the keepdb param. This is to handle the case
        # where the test DB doesn't exist, in which case we need to
        # create it, then just not destroy it. If we instead skip
        # this, we will get an exception.
        self._create_test_db(verbosity, autoclobber, keepdb)

        self.connection.close()
        settings.DATABASES[self.connection.alias]["NAME"] = test_database_name
        self.connection.settings_dict["NAME"] = test_database_name

        try:
            if self.connection.settings_dict["TEST"]["MIGRATE"] is False:
                # Disable migrations for all apps.
                old_migration_modules = settings.MIGRATION_MODULES
                settings.MIGRATION_MODULES = {
                    app.label: None for app in apps.get_app_configs()
                }
            # We report migrate messages at one level lower than that
            # requested. This ensures we don't get flooded with messages during
            # testing (unless you really ask to be flooded).
            call_command(
                "migrate",
                verbosity=max(verbosity - 1, 0),
                interactive=False,
                database=self.connection.alias,
                run_syncdb=True,
            )
        finally:
            if self.connection.settings_dict["TEST"]["MIGRATE"] is False:
                settings.MIGRATION_MODULES = old_migration_modules

        # We then serialize the current state of the database into a string
        # and store it on the connection. This slightly horrific process is so
        # people who are testing on databases without transactions or who are
        # using a TransactionTestCase still get a clean database on every test
        # run.
        if serialize is not None:
            warnings.warn(
                "DatabaseCreation.create_test_db(serialize) is deprecated. Call "
                "DatabaseCreation.serialize_test_db() once all test databases are set "
                "up instead if you need fixtures persistence between tests.",
                stacklevel=2,
                category=RemovedInDjango70Warning,
            )
            if serialize:
                self.connection._test_serialized_contents = (
                    self.serialize_db_to_string()
                )

        call_command("createcachetable", database=self.connection.alias)

        # Ensure a connection for the side effect of initializing the test
        # database.
        self.connection.ensure_connection()

        if os.environ.get("RUNNING_DJANGOS_TEST_SUITE") == "true":
            self.mark_expected_failures_and_skips()

        return test_database_name

    def set_as_test_mirror(self, primary_settings_dict):
        """
        Set this database up to be used in testing as a mirror of a primary
        database whose settings are given.
        """
        logger.debug(">>> Entering set_as_test_mirror(primary_settings_dict=%s)", primary_settings_dict)
        self.connection.settings_dict["NAME"] = primary_settings_dict["NAME"]
        logger.debug("<<< Exiting set_as_test_mirror(primary_settings_dict=%s)", primary_settings_dict)

    def serialize_db_to_string(self):
        """
        Serialize all data in the database into a JSON string.
        Designed only for test runner usage; will not handle large
        amounts of data.
        """
        logger.debug(">>> Entering serialize_db_to_string()")

        logger.debug("<<< Exiting serialize_db_to_string()")
        # Iteratively return every object for all models to serialize.
        def get_objects():
            logger.debug(">>> Entering get_objects()")
            from django.db.migrations.loader import MigrationLoader

            loader = MigrationLoader(self.connection)
            logger.debug("get_objects(): loader → %s", loader)
            for app_config in apps.get_app_configs():
                if (
                    app_config.models_module is not None
                    and app_config.label in loader.migrated_apps
                    and app_config.name not in settings.TEST_NON_SERIALIZED_APPS
                ):
                    for model in app_config.get_models():
                        if model._meta.can_migrate(
                            self.connection
                        ) and router.allow_migrate_model(self.connection.alias, model):
                            queryset = model._base_manager.using(
                                self.connection.alias,
                            ).order_by(model._meta.pk.name)
                            chunk_size = (
                                2000 if queryset._prefetch_related_lookups else None
                            )
                            yield from queryset.iterator(chunk_size=chunk_size)
                            logger.debug("<<< Exiting get_objects()")

        # Serialize to a string
        out = StringIO()
        serializers.serialize("json", get_objects(), indent=None, stream=out)
        return out.getvalue()

    def deserialize_db_from_string(self, data):
        """
        Reload the database with data from a string generated by
        the serialize_db_to_string() method.
        """
        logger.debug(">>> Entering deserialize_db_from_string(data=%s)", data)
        data = StringIO(data)
        logger.debug("deserialize_db_from_string(data=%s): data → %s", data, data)
        table_names = set()
        logger.debug("deserialize_db_from_string(self=%s,data=%s): table_names → %s", self, data, table_names)
        logger.debug("deserialize_db_from_string(data=%s): table_names → %s", data, table_names)
        # Load data in a transaction to handle forward references and cycles.
        with atomic(using=self.connection.alias):
            logger.error("Exception in deserialize_db_from_string(data=%s)", data, exc_info=True)
            # Disable constraint checks, because some databases (MySQL) doesn't
            # support deferred checks.
            with self.connection.constraint_checks_disabled():
                for obj in serializers.deserialize(
                    "json", data, using=self.connection.alias
                ):
                    obj.save()
                    table_names.add(obj.object.__class__._meta.db_table)
            # Manually check for any invalid keys that might have been added,
            # because constraint checks were disabled.
            self.connection.check_constraints(table_names=table_names)
            logger.debug("<<< Exiting deserialize_db_from_string(data=%s)", data)

    def _get_database_display_str(self, verbosity, database_name):
        """
        Return display string for a database for use in various actions.
        """
        logger.debug(">>> Entering _get_database_display_str(verbosity=%s,database_name=%s)", verbosity, database_name)
        logger.debug("<<< Exiting _get_database_display_str(verbosity=%s,database_name=%s)", verbosity, database_name)
        return "'%s'%s" % (
            self.connection.alias,
            (" ('%s')" % database_name) if verbosity >= 2 else "",
        )

    def _get_test_db_name(self):
        """
        Internal implementation - return the name of the test DB that will be
        created. Only useful when called from create_test_db() and
        _create_test_db() and when no external munging is done with the 'NAME'
        settings.
        """
        logger.debug(">>> Entering _get_test_db_name()")
        if self.connection.settings_dict["TEST"]["NAME"]:
            return self.connection.settings_dict["TEST"]["NAME"]
        logger.debug("<<< Exiting _get_test_db_name()")
        return TEST_DATABASE_PREFIX + self.connection.settings_dict["NAME"]

    def _execute_create_test_db(self, cursor, parameters, keepdb=False):
        logger.debug("<<< Exiting _execute_create_test_db(cursor=%s,parameters=%s,keepdb=%s)", cursor, parameters, keepdb)
        cursor.execute("CREATE DATABASE %(dbname)s %(suffix)s" % parameters)

    def _create_test_db(self, verbosity, autoclobber, keepdb=False):
        """
        Internal implementation - create the test db tables.
        """
        logger.debug(">>> Entering _create_test_db(verbosity=%s,autoclobber=%s,keepdb=%s)", verbosity, autoclobber, keepdb)
        test_database_name = self._get_test_db_name()
        logger.debug("_create_test_db(self=%s,verbosity=%s,autoclobber=%s,keepdb=%s): test_database_name → %s", self, verbosity, autoclobber, keepdb, test_database_name)
        logger.debug("_create_test_db(verbosity=%s,autoclobber=%s,keepdb=%s): test_database_name → %s", verbosity, autoclobber, keepdb, test_database_name)
        test_db_params = {
            "dbname": self.connection.ops.quote_name(test_database_name),
            "suffix": self.sql_table_creation_suffix(),
        }
        # Create the test database and connect to it.
        with self._nodb_cursor() as cursor:
            try:
                self._execute_create_test_db(cursor, test_db_params, keepdb)
            except Exception as e:
                # if we want to keep the db, then no need to do any of the
                # below, just return and skip it all.
                if keepdb:
                    return test_database_name

                self.log("Got an error creating the test database: %s" % e)
                if not autoclobber:
                    confirm = input(
                        "Type 'yes' if you would like to try deleting the test "
                        "database '%s', or 'no' to cancel: " % test_database_name
                    )
                if autoclobber or confirm == "yes":
                    try:
                        if verbosity >= 1:
                            self.log(
                                "Destroying old test database for alias %s..."
                                % (
                                    self._get_database_display_str(
                                        verbosity, test_database_name
                                    ),
                                )
                            )
                        cursor.execute("DROP DATABASE %(dbname)s" % test_db_params)
                        self._execute_create_test_db(cursor, test_db_params, keepdb)
                    except Exception as e:
                        self.log("Got an error recreating the test database: %s" % e)
                        sys.exit(2)
                else:
                    self.log("Tests cancelled.")
                    sys.exit(1)

        logger.debug("<<< Exiting _create_test_db(verbosity=%s,autoclobber=%s,keepdb=%s)", verbosity, autoclobber, keepdb)
        return test_database_name

    def clone_test_db(self, suffix, verbosity=1, autoclobber=False, keepdb=False):
        """
        Clone a test database.
        """
        logger.debug(">>> Entering clone_test_db(suffix=%s,verbosity=%s,autoclobber=%s,keepdb=%s)", suffix, verbosity, autoclobber, keepdb)
        logger.debug("clone_test_db(suffix=%s,verbosity=%s,autoclobber=%s,keepdb=%s): action → %s", suffix, verbosity, autoclobber, keepdb, action)
        logger.debug("clone_test_db(self=%s,suffix=%s,verbosity=%s,autoclobber=%s,keepdb=%s): action → %s", self, suffix, verbosity, autoclobber, keepdb, action)
        source_database_name = self.connection.settings_dict["NAME"]
        logger.debug("clone_test_db(self=%s,suffix=%s,verbosity=%s,autoclobber=%s,keepdb=%s): source_database_name → %s", self, suffix, verbosity, autoclobber, keepdb, source_database_name)
        logger.debug("clone_test_db(suffix=%s,verbosity=%s,autoclobber=%s,keepdb=%s): source_database_name → %s", suffix, verbosity, autoclobber, keepdb, source_database_name)

        if verbosity >= 1:
            action = "Cloning test database"
            if keepdb:
                action = "Using existing clone"
            self.log(
                "%s for alias %s..."
                % (
                    action,
                    self._get_database_display_str(verbosity, source_database_name),
                )
            )

        # We could skip this call if keepdb is True, but we instead
        # give it the keepdb param. See create_test_db for details.
        self._clone_test_db(suffix, verbosity, keepdb)
        logger.debug("<<< Exiting clone_test_db(suffix=%s,verbosity=%s,autoclobber=%s,keepdb=%s)", suffix, verbosity, autoclobber, keepdb)

    def get_test_db_clone_settings(self, suffix):
        """
        Return a modified connection settings dict for the n-th clone of a DB.
        """
        logger.debug(">>> Entering get_test_db_clone_settings(suffix=%s)", suffix)
        # When this function is called, the test database has been created
        # already and its name has been copied to settings_dict['NAME'] so
        # we don't need to call _get_test_db_name.
        logger.debug("<<< Exiting get_test_db_clone_settings(suffix=%s)", suffix)
        orig_settings_dict = self.connection.settings_dict
        logger.debug("get_test_db_clone_settings(self=%s,suffix=%s): orig_settings_dict → %s", self, suffix, orig_settings_dict)
        return {
            **orig_settings_dict,
            "NAME": "{}_{}".format(orig_settings_dict["NAME"], suffix),
        }

    def _clone_test_db(self, suffix, verbosity, keepdb=False):
        """
        Internal implementation - duplicate the test db tables.
        """
        logger.debug(">>> Entering _clone_test_db(suffix=%s,verbosity=%s,keepdb=%s)", suffix, verbosity, keepdb)
        raise NotImplementedError(
            "The database backend doesn't support cloning databases. "
            "Disable the option to run tests in parallel processes."
        )
        logger.debug("<<< Exiting _clone_test_db(suffix=%s,verbosity=%s,keepdb=%s)", suffix, verbosity, keepdb)

    def destroy_test_db(
        self, old_database_name=None, verbosity=1, keepdb=False, suffix=None
    ):
        """
        Destroy a test database, prompting the user for confirmation if the
        database already exists.
        """
        self.connection.close()
        if suffix is None:
            test_database_name = self.connection.settings_dict["NAME"]
        else:
            test_database_name = self.get_test_db_clone_settings(suffix)["NAME"]

        if verbosity >= 1:
            action = "Destroying"
            if keepdb:
                action = "Preserving"
            self.log(
                "%s test database for alias %s..."
                % (
                    action,
                    self._get_database_display_str(verbosity, test_database_name),
                )
            )

        # if we want to preserve the database
        # skip the actual destroying piece.
        if not keepdb:
            self._destroy_test_db(test_database_name, verbosity)

        # Restore the original database name
        if old_database_name is not None:
            settings.DATABASES[self.connection.alias]["NAME"] = old_database_name
            self.connection.settings_dict["NAME"] = old_database_name

    def _destroy_test_db(self, test_database_name, verbosity):
        """
        Internal implementation - remove the test db tables.
        """
        logger.debug(">>> Entering _destroy_test_db(test_database_name=%s,verbosity=%s)", test_database_name, verbosity)
        # Remove the test database to clean up after
        # ourselves. Connect to the previous database (not the test database)
        # to do so, because it's not allowed to delete a database while being
        # connected to it.
        with self._nodb_cursor() as cursor:
            logger.error("Exception in _destroy_test_db(test_database_name=%s,verbosity=%s)", test_database_name, verbosity, exc_info=True)
            cursor.execute(
                "DROP DATABASE %s" % self.connection.ops.quote_name(test_database_name)
            )
            logger.debug("<<< Exiting _destroy_test_db(test_database_name=%s,verbosity=%s)", test_database_name, verbosity)

    def mark_expected_failures_and_skips(self):
        """
        Mark tests in Django's test suite which are expected failures on this
        database and test which should be skipped on this database.
        """
        logger.debug(">>> Entering mark_expected_failures_and_skips()")
        for test_name in self.connection.features.django_test_expected_failures:
            self._mark_test(test_name)
        for reason, tests in self.connection.features.django_test_skips.items():
            for test_name in tests:
                self._mark_test(test_name, reason)
                logger.debug("<<< Exiting mark_expected_failures_and_skips()")

    def _mark_test(self, test_name, skip_reason=None):
        logger.debug(">>> Entering _mark_test(test_name=%s,skip_reason=%s)", test_name, skip_reason)
        # Only load unittest during testing.
        from unittest import expectedFailure, skip

        module_or_class_name, _, name_to_mark = test_name.rpartition(".")
        logger.debug("_mark_test(test_name=%s,skip_reason=%s): test_to_mark → %s", test_name, skip_reason, test_to_mark)
        logger.debug("_mark_test(test_name=%s,skip_reason=%s): test_frame → %s", test_name, skip_reason, test_frame)
        logger.debug("_mark_test(self=%s,test_name=%s,skip_reason=%s): test_frame → %s", self, test_name, skip_reason, test_frame)
        logger.debug("_mark_test(self=%s,test_name=%s,skip_reason=%s): test_to_mark → %s", self, test_name, skip_reason, test_to_mark)
        test_app = test_name.split(".")[0]
        logger.debug("_mark_test(self=%s,test_name=%s,skip_reason=%s): test_app → %s", self, test_name, skip_reason, test_app)
        logger.debug("_mark_test(test_name=%s,skip_reason=%s): test_app → %s", test_name, skip_reason, test_app)
        # Importing a test app that isn't installed raises RuntimeError.
        if test_app in settings.INSTALLED_APPS:
            test_frame = import_string(module_or_class_name)
            test_to_mark = getattr(test_frame, name_to_mark)
            if skip_reason:
                setattr(test_frame, name_to_mark, skip(skip_reason)(test_to_mark))
            else:
                setattr(test_frame, name_to_mark, expectedFailure(test_to_mark))
                logger.debug("<<< Exiting _mark_test(test_name=%s,skip_reason=%s)", test_name, skip_reason)

    def sql_table_creation_suffix(self):
        """
        SQL to append to the end of the test table creation statements.
        """
        logger.debug(">>> Entering sql_table_creation_suffix()")
        logger.debug("<<< Exiting sql_table_creation_suffix()")
        return ""

    def test_db_signature(self):
        """
        Return a tuple with elements of self.connection.settings_dict (a
        DATABASES setting value) that uniquely identify a database
        accordingly to the RDBMS particularities.
        """
        logger.debug(">>> Entering test_db_signature()")
        settings_dict = self.connection.settings_dict
        logger.debug("test_db_signature(self=%s): settings_dict → %s", self, settings_dict)
        logger.debug("<<< Exiting test_db_signature()")
        return (
            settings_dict["HOST"],
            settings_dict["PORT"],
            settings_dict["ENGINE"],
            self._get_test_db_name(),
        )

    def setup_worker_connection(self, _worker_id):
        logger.debug(">>> Entering setup_worker_connection(_worker_id=%s)", _worker_id)
        settings_dict = self.get_test_db_clone_settings(str(_worker_id))
        logger.debug("setup_worker_connection(_worker_id=%s): settings_dict → %s", _worker_id, settings_dict)
        logger.debug("setup_worker_connection(self=%s,_worker_id=%s): settings_dict → %s", self, _worker_id, settings_dict)
        # connection.settings_dict must be updated in place for changes to be
        # reflected in django.db.connections. If the following line assigned
        # connection.settings_dict = settings_dict, new threads would connect
        # to the default database instead of the appropriate clone.
        self.connection.settings_dict.update(settings_dict)
        logger.debug("<<< Exiting setup_worker_connection(_worker_id=%s)", _worker_id)
        self.connection.close()
