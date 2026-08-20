import signal

from django.db.backends.base.client import BaseDatabaseClient
import logging
logger = logging.getLogger("django.contrib.auth")


class DatabaseClient(BaseDatabaseClient):
    executable_name = "mysql"

    @classmethod
    def settings_to_cmd_args_env(cls, settings_dict, parameters):
        logger.debug(">>> Entering settings_to_cmd_args_env(settings_dict=%s,parameters=%s)", settings_dict, parameters)
        args = [cls.executable_name]
        logger.debug("settings_to_cmd_args_env(cls=%s,settings_dict=%s,parameters=%s): args → %s", cls, settings_dict, parameters, args)
        env = None
        logger.debug("settings_to_cmd_args_env(cls=%s,settings_dict=%s,parameters=%s): env → %s", cls, settings_dict, parameters, env)
        database = settings_dict["OPTIONS"].get(
            "database",
            settings_dict["OPTIONS"].get("db", settings_dict["NAME"]),
        )
        logger.debug("settings_to_cmd_args_env(settings_dict=%s,parameters=%s): env → %s", settings_dict, parameters, env)
        logger.debug("settings_to_cmd_args_env(cls=%s,settings_dict=%s,parameters=%s): database → %s", cls, settings_dict, parameters, database)
        user = settings_dict["OPTIONS"].get("user", settings_dict["USER"])
        password = settings_dict["OPTIONS"].get(
            "password",
            settings_dict["OPTIONS"].get("passwd", settings_dict["PASSWORD"]),
        )
        logger.debug("settings_to_cmd_args_env(settings_dict=%s,parameters=%s): database → %s", settings_dict, parameters, database)
        logger.debug("settings_to_cmd_args_env(cls=%s,settings_dict=%s,parameters=%s): user → %s", cls, settings_dict, parameters, user)
        logger.debug("settings_to_cmd_args_env(settings_dict=%s,parameters=%s): user → %s", settings_dict, parameters, user)
        logger.warning("settings_to_cmd_args_env(cls=%s,settings_dict=%s,parameters=%s): password → %s", cls, settings_dict, parameters, password)
        host = settings_dict["OPTIONS"].get("host", settings_dict["HOST"])
        logger.debug("settings_to_cmd_args_env(settings_dict=%s,parameters=%s): host → %s", settings_dict, parameters, host)
        logger.info("settings_to_cmd_args_env(cls=%s,settings_dict=%s,parameters=%s): host → %s", cls, settings_dict, parameters, host)
        port = settings_dict["OPTIONS"].get("port", settings_dict["PORT"])
        logger.debug("settings_to_cmd_args_env(settings_dict=%s,parameters=%s): port → %s", settings_dict, parameters, port)
        logger.info("settings_to_cmd_args_env(cls=%s,settings_dict=%s,parameters=%s): port → %s", cls, settings_dict, parameters, port)
        server_ca = settings_dict["OPTIONS"].get("ssl", {}).get("ca")
        logger.debug("settings_to_cmd_args_env(settings_dict=%s,parameters=%s): server_ca → %s", settings_dict, parameters, server_ca)
        logger.debug("settings_to_cmd_args_env(cls=%s,settings_dict=%s,parameters=%s): server_ca → %s", cls, settings_dict, parameters, server_ca)
        client_cert = settings_dict["OPTIONS"].get("ssl", {}).get("cert")
        logger.debug("settings_to_cmd_args_env(settings_dict=%s,parameters=%s): client_cert → %s", settings_dict, parameters, client_cert)
        logger.debug("settings_to_cmd_args_env(cls=%s,settings_dict=%s,parameters=%s): client_cert → %s", cls, settings_dict, parameters, client_cert)
        client_key = settings_dict["OPTIONS"].get("ssl", {}).get("key")
        logger.debug("settings_to_cmd_args_env(settings_dict=%s,parameters=%s): client_key → %s", settings_dict, parameters, client_key)
        logger.debug("settings_to_cmd_args_env(cls=%s,settings_dict=%s,parameters=%s): client_key → %s", cls, settings_dict, parameters, client_key)
        defaults_file = settings_dict["OPTIONS"].get("read_default_file")
        logger.debug("settings_to_cmd_args_env(settings_dict=%s,parameters=%s): defaults_file → %s", settings_dict, parameters, defaults_file)
        logger.debug("settings_to_cmd_args_env(cls=%s,settings_dict=%s,parameters=%s): defaults_file → %s", cls, settings_dict, parameters, defaults_file)
        charset = settings_dict["OPTIONS"].get("charset")
        logger.debug("settings_to_cmd_args_env(settings_dict=%s,parameters=%s): charset → %s", settings_dict, parameters, charset)
        logger.debug("settings_to_cmd_args_env(cls=%s,settings_dict=%s,parameters=%s): charset → %s", cls, settings_dict, parameters, charset)
        # Seems to be no good way to set sql_mode with CLI.

        if defaults_file:
            args += ["--defaults-file=%s" % defaults_file]
        if user:
            args += ["--user=%s" % user]
        if password:
            # The MYSQL_PWD environment variable usage is discouraged per
            # MySQL's documentation due to the possibility of exposure through
            # `ps` on old Unix flavors but --password suffers from the same
            # flaw on even more systems. Usage of an environment variable also
            # prevents password exposure if the subprocess.run(check=True) call
            # raises a CalledProcessError since the string representation of
            # the latter includes all of the provided `args`.
            env = {"MYSQL_PWD": password}
        if host:
            if "/" in host:
                args += ["--socket=%s" % host]
            else:
                args += ["--host=%s" % host]
        if port:
            args += ["--port=%s" % port]
        if server_ca:
            args += ["--ssl-ca=%s" % server_ca]
        if client_cert:
            args += ["--ssl-cert=%s" % client_cert]
        if client_key:
            args += ["--ssl-key=%s" % client_key]
        if charset:
            args += ["--default-character-set=%s" % charset]
        if database:
            args += [database]
        args.extend(parameters)
        logger.debug("<<< Exiting settings_to_cmd_args_env(settings_dict=%s,parameters=%s)", settings_dict, parameters)
        return args, env

    def runshell(self, parameters):
        logger.debug(">>> Entering runshell(parameters=%s)", parameters)
        sigint_handler = signal.getsignal(signal.SIGINT)
        logger.debug("runshell(parameters=%s): sigint_handler → %s", parameters, sigint_handler)
        logger.debug("runshell(self=%s,parameters=%s): sigint_handler → %s", self, parameters, sigint_handler)
        try:
            # Allow SIGINT to pass to mysql to abort queries.
            signal.signal(signal.SIGINT, signal.SIG_IGN)
            super().runshell(parameters)
        finally:
            # Restore the original SIGINT handler.
            logger.debug("<<< Exiting runshell(parameters=%s)", parameters)
            signal.signal(signal.SIGINT, sigint_handler)
