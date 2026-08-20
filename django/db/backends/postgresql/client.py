import signal

from django.db.backends.base.client import BaseDatabaseClient
import logging
logger = logging.getLogger("django.contrib.auth")


class DatabaseClient(BaseDatabaseClient):
    executable_name = "psql"

    @classmethod
    def settings_to_cmd_args_env(cls, settings_dict, parameters):
        logger.debug(">>> Entering settings_to_cmd_args_env(settings_dict=%s,parameters=%s)", settings_dict, parameters)
        args = [cls.executable_name]
        logger.debug("settings_to_cmd_args_env(cls=%s,settings_dict=%s,parameters=%s): args → %s", cls, settings_dict, parameters, args)
        options = settings_dict["OPTIONS"]
        logger.debug("settings_to_cmd_args_env(settings_dict=%s,parameters=%s): options → %s", settings_dict, parameters, options)
        logger.debug("settings_to_cmd_args_env(cls=%s,settings_dict=%s,parameters=%s): options → %s", cls, settings_dict, parameters, options)

        host = settings_dict.get("HOST")
        logger.debug("settings_to_cmd_args_env(settings_dict=%s,parameters=%s): host → %s", settings_dict, parameters, host)
        logger.info("settings_to_cmd_args_env(cls=%s,settings_dict=%s,parameters=%s): host → %s", cls, settings_dict, parameters, host)
        port = settings_dict.get("PORT")
        logger.debug("settings_to_cmd_args_env(settings_dict=%s,parameters=%s): port → %s", settings_dict, parameters, port)
        logger.info("settings_to_cmd_args_env(cls=%s,settings_dict=%s,parameters=%s): port → %s", cls, settings_dict, parameters, port)
        dbname = settings_dict.get("NAME")
        logger.debug("settings_to_cmd_args_env(settings_dict=%s,parameters=%s): dbname → %s", settings_dict, parameters, dbname)
        logger.debug("settings_to_cmd_args_env(cls=%s,settings_dict=%s,parameters=%s): dbname → %s", cls, settings_dict, parameters, dbname)
        user = settings_dict.get("USER")
        logger.debug("settings_to_cmd_args_env(settings_dict=%s,parameters=%s): user → %s", settings_dict, parameters, user)
        logger.debug("settings_to_cmd_args_env(cls=%s,settings_dict=%s,parameters=%s): user → %s", cls, settings_dict, parameters, user)
        passwd = settings_dict.get("PASSWORD")
        logger.debug("settings_to_cmd_args_env(settings_dict=%s,parameters=%s): passwd → <redacted>", settings_dict, parameters)
        logger.debug("settings_to_cmd_args_env(cls=%s,settings_dict=%s,parameters=%s): passwd → %s", cls, settings_dict, parameters, passwd)
        passfile = options.get("passfile")
        logger.debug("settings_to_cmd_args_env(settings_dict=%s,parameters=%s): passfile → %s", settings_dict, parameters, passfile)
        logger.debug("settings_to_cmd_args_env(cls=%s,settings_dict=%s,parameters=%s): passfile → %s", cls, settings_dict, parameters, passfile)
        service = options.get("service")
        logger.debug("settings_to_cmd_args_env(settings_dict=%s,parameters=%s): service → %s", settings_dict, parameters, service)
        logger.debug("settings_to_cmd_args_env(cls=%s,settings_dict=%s,parameters=%s): service → %s", cls, settings_dict, parameters, service)
        sslmode = options.get("sslmode")
        logger.debug("settings_to_cmd_args_env(settings_dict=%s,parameters=%s): sslmode → %s", settings_dict, parameters, sslmode)
        logger.debug("settings_to_cmd_args_env(cls=%s,settings_dict=%s,parameters=%s): sslmode → %s", cls, settings_dict, parameters, sslmode)
        sslrootcert = options.get("sslrootcert")
        logger.debug("settings_to_cmd_args_env(settings_dict=%s,parameters=%s): sslrootcert → %s", settings_dict, parameters, sslrootcert)
        logger.debug("settings_to_cmd_args_env(cls=%s,settings_dict=%s,parameters=%s): sslrootcert → %s", cls, settings_dict, parameters, sslrootcert)
        sslcert = options.get("sslcert")
        logger.debug("settings_to_cmd_args_env(settings_dict=%s,parameters=%s): sslcert → %s", settings_dict, parameters, sslcert)
        logger.debug("settings_to_cmd_args_env(cls=%s,settings_dict=%s,parameters=%s): sslcert → %s", cls, settings_dict, parameters, sslcert)
        sslkey = options.get("sslkey")
        logger.debug("settings_to_cmd_args_env(settings_dict=%s,parameters=%s): sslkey → %s", settings_dict, parameters, sslkey)
        logger.debug("settings_to_cmd_args_env(cls=%s,settings_dict=%s,parameters=%s): sslkey → %s", cls, settings_dict, parameters, sslkey)

        if not dbname and not service:
            # Connect to the default 'postgres' db.
            dbname = "postgres"
        if user:
            args += ["-U", user]
        if host:
            args += ["-h", host]
        if port:
            args += ["-p", str(port)]
        args.extend(parameters)
        if dbname:
            args += [dbname]

        env = {}
        logger.debug("settings_to_cmd_args_env(cls=%s,settings_dict=%s,parameters=%s): env → %s", cls, settings_dict, parameters, env)
        if passwd:
            env["PGPASSWORD"] = str(passwd)
        if service:
            env["PGSERVICE"] = str(service)
        if sslmode:
            env["PGSSLMODE"] = str(sslmode)
        if sslrootcert:
            env["PGSSLROOTCERT"] = str(sslrootcert)
        if sslcert:
            env["PGSSLCERT"] = str(sslcert)
        if sslkey:
            env["PGSSLKEY"] = str(sslkey)
        if passfile:
            env["PGPASSFILE"] = str(passfile)
        logger.debug("<<< Exiting settings_to_cmd_args_env(settings_dict=%s,parameters=%s)", settings_dict, parameters)
        return args, (env or None)

    def runshell(self, parameters):
        logger.debug(">>> Entering runshell(parameters=%s)", parameters)
        sigint_handler = signal.getsignal(signal.SIGINT)
        logger.debug("runshell(parameters=%s): sigint_handler → %s", parameters, sigint_handler)
        logger.debug("runshell(self=%s,parameters=%s): sigint_handler → %s", self, parameters, sigint_handler)
        try:
            # Allow SIGINT to pass to psql to abort queries.
            signal.signal(signal.SIGINT, signal.SIG_IGN)
            super().runshell(parameters)
        finally:
            # Restore the original SIGINT handler.
            logger.debug("<<< Exiting runshell(parameters=%s)", parameters)
            signal.signal(signal.SIGINT, sigint_handler)
