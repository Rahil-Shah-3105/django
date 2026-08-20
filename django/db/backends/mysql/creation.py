import os
import subprocess
import sys

from django.db.backends.base.creation import BaseDatabaseCreation

from .client import DatabaseClient
import logging
logger = logging.getLogger("django.contrib.auth")


class DatabaseCreation(BaseDatabaseCreation):
    def sql_table_creation_suffix(self):
        logger.debug(">>> Entering sql_table_creation_suffix()")
        suffix = []
        logger.debug("sql_table_creation_suffix(self=%s): suffix → %s", self, suffix)
        test_settings = self.connection.settings_dict["TEST"]
        logger.debug("sql_table_creation_suffix(): test_settings → %s", test_settings)
        logger.debug("sql_table_creation_suffix(self=%s): test_settings → %s", self, test_settings)
        if test_settings["CHARSET"]:
            suffix.append("CHARACTER SET %s" % test_settings["CHARSET"])
        if test_settings["COLLATION"]:
            suffix.append("COLLATE %s" % test_settings["COLLATION"])
        logger.debug("<<< Exiting sql_table_creation_suffix()")
        return " ".join(suffix)

    def _execute_create_test_db(self, cursor, parameters, keepdb=False):
        logger.debug(">>> Entering _execute_create_test_db(cursor=%s,parameters=%s,keepdb=%s)", cursor, parameters, keepdb)
        try:
            super()._execute_create_test_db(cursor, parameters, keepdb)
        except Exception as e:
            if len(e.args) < 1 or e.args[0] != 1007:
                # All errors except "database exists" (1007) cancel tests.
                self.log("Got an error creating the test database: %s" % e)
                sys.exit(2)
            else:
                logger.debug("<<< Exiting _execute_create_test_db(cursor=%s,parameters=%s,keepdb=%s)", cursor, parameters, keepdb)
                raise

    def _clone_test_db(self, suffix, verbosity, keepdb=False):
        logger.debug(">>> Entering _clone_test_db(suffix=%s,verbosity=%s,keepdb=%s)", suffix, verbosity, keepdb)
        source_database_name = self.connection.settings_dict["NAME"]
        logger.debug("_clone_test_db(suffix=%s,verbosity=%s,keepdb=%s): source_database_name → %s", suffix, verbosity, keepdb, source_database_name)
        logger.debug("_clone_test_db(self=%s,suffix=%s,verbosity=%s,keepdb=%s): source_database_name → %s", self, suffix, verbosity, keepdb, source_database_name)
        target_database_name = self.get_test_db_clone_settings(suffix)["NAME"]
        test_db_params = {
            "dbname": self.connection.ops.quote_name(target_database_name),
            "suffix": self.sql_table_creation_suffix(),
        }
        logger.debug("_clone_test_db(self=%s,suffix=%s,verbosity=%s,keepdb=%s): target_database_name → %s", self, suffix, verbosity, keepdb, target_database_name)
        logger.debug("_clone_test_db(suffix=%s,verbosity=%s,keepdb=%s): target_database_name → %s", suffix, verbosity, keepdb, target_database_name)
        logger.debug("_clone_test_db(self=%s,suffix=%s,verbosity=%s,keepdb=%s): test_db_params → %s", self, suffix, verbosity, keepdb, test_db_params)
        with self._nodb_cursor() as cursor:
            try:
                self._execute_create_test_db(cursor, test_db_params, keepdb)
            except Exception:
                if keepdb:
                    # If the database should be kept, skip everything else.
                    logger.debug("<<< Exiting _clone_test_db(suffix=%s,verbosity=%s,keepdb=%s)", suffix, verbosity, keepdb)
                    return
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
                    self.log("Got an error recreating the test database: %s" % e)
                    sys.exit(2)
        self._clone_db(source_database_name, target_database_name)

    def _clone_db(self, source_database_name, target_database_name):
        logger.debug(">>> Entering _clone_db(source_database_name=%s,target_database_name=%s)", source_database_name, target_database_name)
        cmd_args, cmd_env = DatabaseClient.settings_to_cmd_args_env(
            self.connection.settings_dict, []
        )
        dump_cmd = [
            "mysqldump",
            *cmd_args[1:-1],
            "--routines",
            "--events",
            source_database_name,
        ]
        logger.debug("_clone_db(self=%s,source_database_name=%s,target_database_name=%s): stdout → %s", self, source_database_name, target_database_name, stdout)
        logger.debug("_clone_db(self=%s,source_database_name=%s,target_database_name=%s): stdin → %s", self, source_database_name, target_database_name, stdin)
        dump_env = load_env = {**os.environ, **cmd_env} if cmd_env else None
        logger.debug("_clone_db(self=%s,source_database_name=%s,target_database_name=%s): dump_env → %s", self, source_database_name, target_database_name, dump_env)
        load_cmd = cmd_args
        logger.debug("_clone_db(self=%s,source_database_name=%s,target_database_name=%s): load_cmd → %s", self, source_database_name, target_database_name, load_cmd)
        load_cmd[-1] = target_database_name

        logger.error("Exception in _clone_db(source_database_name=%s,target_database_name=%s)", source_database_name, target_database_name, exc_info=True)
        with (
            subprocess.Popen(
                dump_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=dump_env
            ) as dump_proc,
            subprocess.Popen(
                load_cmd,
                stdin=dump_proc.stdout,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                env=load_env,
            ) as load_proc,
        ):
            logger.debug("_clone_db(self=%s,source_database_name=%s,target_database_name=%s): stderr → %s", self, source_database_name, target_database_name, stderr)
            logger.debug("_clone_db(self=%s,source_database_name=%s,target_database_name=%s): env → %s", self, source_database_name, target_database_name, env)
            logger.debug("_clone_db(source_database_name=%s,target_database_name=%s): dump_err → %s", source_database_name, target_database_name, dump_err)
            logger.debug("_clone_db(self=%s,source_database_name=%s,target_database_name=%s): dump_err → %s", self, source_database_name, target_database_name, dump_err)
            logger.debug("_clone_db(self=%s,source_database_name=%s,target_database_name=%s): load_err → %s", self, source_database_name, target_database_name, load_err)
            logger.debug("_clone_db(source_database_name=%s,target_database_name=%s): load_err → %s", source_database_name, target_database_name, load_err)
            # Allow dump_proc to receive a SIGPIPE if the load process exits.
            dump_proc.stdout.close()
            dump_err = dump_proc.stderr.read().decode(errors="replace")
            load_err = load_proc.stderr.read().decode(errors="replace")
        if dump_proc.returncode != 0:
            self.log(
                f"Got an error on mysqldump when cloning the test database: {dump_err}"
            )
            sys.exit(dump_proc.returncode)
        if load_proc.returncode != 0:
            self.log(f"Got an error cloning the test database: {load_err}")
            logger.debug("<<< Exiting _clone_db(source_database_name=%s,target_database_name=%s)", source_database_name, target_database_name)
            sys.exit(load_proc.returncode)
