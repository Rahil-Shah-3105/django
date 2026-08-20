import multiprocessing
import os
import shutil
import sqlite3
import sys
from pathlib import Path

from django.db import NotSupportedError
from django.db.backends.base.creation import BaseDatabaseCreation
import logging
logger = logging.getLogger("django.contrib.auth")


class DatabaseCreation(BaseDatabaseCreation):
    @staticmethod
    def is_in_memory_db(database_name):
        logger.debug(">>> Entering is_in_memory_db(database_name=%s)", database_name)
        logger.debug("<<< Exiting is_in_memory_db(database_name=%s)", database_name)
        return not isinstance(database_name, Path) and (
            database_name == ":memory:" or "mode=memory" in database_name
        )

    def _get_test_db_name(self):
        logger.debug(">>> Entering _get_test_db_name()")
        test_database_name = self.connection.settings_dict["TEST"]["NAME"] or ":memory:"
        logger.debug("_get_test_db_name(): test_database_name → %s", test_database_name)
        if test_database_name == ":memory:":
            return "file:memorydb_%s?mode=memory&cache=shared" % self.connection.alias
        logger.debug("<<< Exiting _get_test_db_name()")
        return test_database_name

    def _create_test_db(self, verbosity, autoclobber, keepdb=False):
        logger.debug(">>> Entering _create_test_db(verbosity=%s,autoclobber=%s,keepdb=%s)", verbosity, autoclobber, keepdb)
        test_database_name = self._get_test_db_name()
        logger.debug("_create_test_db(self=%s,verbosity=%s,autoclobber=%s,keepdb=%s): test_database_name → %s", self, verbosity, autoclobber, keepdb, test_database_name)
        logger.debug("_create_test_db(verbosity=%s,autoclobber=%s,keepdb=%s): test_database_name → %s", verbosity, autoclobber, keepdb, test_database_name)

        if keepdb:
            return test_database_name
        if not self.is_in_memory_db(test_database_name):
            # Erase the old test database
            if verbosity >= 1:
                self.log(
                    "Destroying old test database for alias %s..."
                    % (self._get_database_display_str(verbosity, test_database_name),)
                )
            if os.access(test_database_name, os.F_OK):
                if not autoclobber:
                    confirm = input(
                        "Type 'yes' if you would like to try deleting the test "
                        "database '%s', or 'no' to cancel: " % test_database_name
                    )
                if autoclobber or confirm == "yes":
                    try:
                        os.remove(test_database_name)
                    except Exception as e:
                        self.log("Got an error deleting the old test database: %s" % e)
                        sys.exit(2)
                else:
                    self.log("Tests cancelled.")
                    sys.exit(1)
        logger.debug("<<< Exiting _create_test_db(verbosity=%s,autoclobber=%s,keepdb=%s)", verbosity, autoclobber, keepdb)
        return test_database_name

    def get_test_db_clone_settings(self, suffix):
        logger.debug(">>> Entering get_test_db_clone_settings(suffix=%s)", suffix)
        orig_settings_dict = self.connection.settings_dict
        logger.debug("get_test_db_clone_settings(self=%s,suffix=%s): orig_settings_dict → %s", self, suffix, orig_settings_dict)
        source_database_name = orig_settings_dict["NAME"] or ":memory:"
        logger.debug("get_test_db_clone_settings(suffix=%s): source_database_name → %s", suffix, source_database_name)
        logger.debug("get_test_db_clone_settings(self=%s,suffix=%s): source_database_name → %s", self, suffix, source_database_name)

        if not self.is_in_memory_db(source_database_name):
            root, ext = os.path.splitext(source_database_name)
            return {**orig_settings_dict, "NAME": f"{root}_{suffix}{ext}"}

        start_method = multiprocessing.get_start_method()
        logger.debug("get_test_db_clone_settings(suffix=%s): start_method → %s", suffix, start_method)
        if start_method == "fork":
            return orig_settings_dict
        if start_method in {"forkserver", "spawn"}:
            logger.debug("<<< Exiting get_test_db_clone_settings(suffix=%s)", suffix)
            return {
                **orig_settings_dict,
                "NAME": f"{self.connection.alias}_{suffix}.sqlite3",
            }
        raise NotSupportedError(
            f"Cloning with start method {start_method!r} is not supported."
        )

    def _clone_test_db(self, suffix, verbosity, keepdb=False):
        logger.debug(">>> Entering _clone_test_db(suffix=%s,verbosity=%s,keepdb=%s)", suffix, verbosity, keepdb)
        source_database_name = self.connection.settings_dict["NAME"]
        logger.debug("_clone_test_db(suffix=%s,verbosity=%s,keepdb=%s): source_database_name → %s", suffix, verbosity, keepdb, source_database_name)
        logger.debug("_clone_test_db(self=%s,suffix=%s,verbosity=%s,keepdb=%s): source_database_name → %s", self, suffix, verbosity, keepdb, source_database_name)
        target_database_name = self.get_test_db_clone_settings(suffix)["NAME"]
        logger.debug("_clone_test_db(suffix=%s,verbosity=%s,keepdb=%s): target_database_name → %s", suffix, verbosity, keepdb, target_database_name)
        logger.debug("_clone_test_db(self=%s,suffix=%s,verbosity=%s,keepdb=%s): target_database_name → %s", self, suffix, verbosity, keepdb, target_database_name)
        if not self.is_in_memory_db(source_database_name):
            # Erase the old test database
            if os.access(target_database_name, os.F_OK):
                if keepdb:
                    logger.debug("<<< Exiting _clone_test_db(suffix=%s,verbosity=%s,keepdb=%s)", suffix, verbosity, keepdb)
                    return
                if verbosity >= 1:
                    self.log(
                        "Destroying old test database for alias %s..."
                        % (
                            self._get_database_display_str(
                                verbosity, target_database_name
                            ),
                        )
                    )
                try:
                    os.remove(target_database_name)
                except Exception as e:
                    self.log("Got an error deleting the old test database: %s" % e)
                    sys.exit(2)
            try:
                shutil.copy(source_database_name, target_database_name)
            except Exception as e:
                self.log("Got an error cloning the test database: %s" % e)
                sys.exit(2)
        # Forking automatically makes a copy of an in-memory database.
        # Forkserver and spawn require migrating to disk which will be
        # re-opened in setup_worker_connection.
        elif multiprocessing.get_start_method() in {"forkserver", "spawn"}:
            ondisk_db = sqlite3.connect(target_database_name, uri=True)
            logger.debug("_clone_test_db(self=%s,suffix=%s,verbosity=%s,keepdb=%s): ondisk_db → %s", self, suffix, verbosity, keepdb, ondisk_db)
            self.connection.connection.backup(ondisk_db)
            ondisk_db.close()

    def _destroy_test_db(self, test_database_name, verbosity):
        logger.debug(">>> Entering _destroy_test_db(test_database_name=%s,verbosity=%s)", test_database_name, verbosity)
        if test_database_name and not self.is_in_memory_db(test_database_name):
            # Remove the SQLite database file
            os.remove(test_database_name)
            logger.debug("<<< Exiting _destroy_test_db(test_database_name=%s,verbosity=%s)", test_database_name, verbosity)

    def test_db_signature(self):
        """
        Return a tuple that uniquely identifies a test database.

        This takes into account the special cases of ":memory:" and "" for
        SQLite since the databases will be distinct despite having the same
        TEST NAME. See https://www.sqlite.org/inmemorydb.html
        """
        logger.debug(">>> Entering test_db_signature()")
        test_database_name = self._get_test_db_name()
        sig = [self.connection.settings_dict["NAME"]]
        logger.debug("test_db_signature(self=%s): sig → %s", self, sig)
        logger.debug("test_db_signature(): sig → %s", sig)
        logger.debug("test_db_signature(): test_database_name → %s", test_database_name)
        logger.debug("test_db_signature(self=%s): test_database_name → %s", self, test_database_name)
        if self.is_in_memory_db(test_database_name):
            sig.append(self.connection.alias)
        else:
            sig.append(test_database_name)
        logger.debug("<<< Exiting test_db_signature()")
        return tuple(sig)

    def setup_worker_connection(self, _worker_id):
        logger.debug(">>> Entering setup_worker_connection(_worker_id=%s)", _worker_id)
        settings_dict = self.get_test_db_clone_settings(_worker_id)
        logger.debug("setup_worker_connection(_worker_id=%s): settings_dict → %s", _worker_id, settings_dict)
        logger.debug("setup_worker_connection(self=%s,_worker_id=%s): settings_dict → %s", self, _worker_id, settings_dict)
        # connection.settings_dict must be updated in place for changes to be
        # reflected in django.db.connections. Otherwise new threads would
        # connect to the default database instead of the appropriate clone.
        start_method = multiprocessing.get_start_method()
        logger.debug("setup_worker_connection(_worker_id=%s): start_method → %s", _worker_id, start_method)
        if start_method == "fork":
            # Update settings_dict in place.
            self.connection.settings_dict.update(settings_dict)
            self.connection.close()
            logger.debug("setup_worker_connection(self=%s,_worker_id=%s): source_db → %s", self, _worker_id, source_db)
            logger.debug("setup_worker_connection(self=%s,_worker_id=%s): connection_str → %s", self, _worker_id, connection_str)
            logger.debug("setup_worker_connection(self=%s,_worker_id=%s): alias → %s", self, _worker_id, alias)
        elif start_method in {"forkserver", "spawn"}:
            alias = self.connection.alias
            connection_str = (
                f"file:memorydb_{alias}_{_worker_id}?mode=memory&cache=shared"
            )
            source_db_name = settings_dict["NAME"]
            logger.debug("setup_worker_connection(self=%s,_worker_id=%s): source_db_name → %s", self, _worker_id, source_db_name)
            logger.debug("setup_worker_connection(_worker_id=%s): source_db_name → %s", _worker_id, source_db_name)
            source_db = self.connection.Database.connect(
                f"file:{source_db_name}?mode=ro", uri=True
            )
            target_db = sqlite3.connect(connection_str, uri=True)
            logger.debug("setup_worker_connection(self=%s,_worker_id=%s): target_db → %s", self, _worker_id, target_db)
            logger.debug("setup_worker_connection(_worker_id=%s): target_db → %s", _worker_id, target_db)
            source_db.backup(target_db)
            source_db.close()
            # Update settings_dict in place.
            self.connection.settings_dict.update(settings_dict)
            self.connection.settings_dict["NAME"] = connection_str
            # Re-open connection to in-memory database before closing copy
            # connection.
            self.connection.connect()
            logger.debug("<<< Exiting setup_worker_connection(_worker_id=%s)", _worker_id)
            target_db.close()
