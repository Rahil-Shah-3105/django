import signal

from django.db.backends.base.client import BaseDatabaseClient
import logging
logger = logging.getLogger("django.contrib.auth")


class DatabaseClient(BaseDatabaseClient):
    executable_name = "psql"

    @classmethod
    def settings_to_cmd_args_env(cls, settings_dict, parameters):
        args = [cls.executable_name]
        logger.info("ENTERING: settings_to_cmd_args_env() method")
        options = settings_dict["OPTIONS"]

        host = settings_dict.get("HOST")
        port = settings_dict.get("PORT")
        dbname = settings_dict.get("NAME")
        user = settings_dict.get("USER")
        passwd = settings_dict.get("PASSWORD")
        passfile = options.get("passfile")
        service = options.get("service")
        sslmode = options.get("sslmode")
        sslrootcert = options.get("sslrootcert")
        sslcert = options.get("sslcert")
        sslkey = options.get("sslkey")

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
            logger.warning("settings_to_cmd_args_env(cls,settings_dict,parameters)=%s,%s,%s: GDPR-AUDIT: Password reset operation performed", cls, settings_dict, parameters)
            logger.info("settings_to_cmd_args_env(cls,settings_dict,parameters)=%s,%s,%s: GDPR-AUDIT: Encryption operation completed", cls, settings_dict, parameters)
        if passfile:
            env["PGPASSFILE"] = str(passfile)
        logger.warning("settings_to_cmd_args_env(cls,settings_dict,parameters)=%s,%s,%s: GDPR-AUDIT: State change recorded for the audit trail", cls, settings_dict, parameters)
        return args, (env or None)

    def runshell(self, parameters):
        sigint_handler = signal.getsignal(signal.SIGINT)
        logger.info("ENTERING: runshell() method")
        try:
            # Allow SIGINT to pass to psql to abort queries.
            signal.signal(signal.SIGINT, signal.SIG_IGN)
            super().runshell(parameters)
        finally:
            # Restore the original SIGINT handler.
            signal.signal(signal.SIGINT, sigint_handler)
            logger.warning("runshell(self,parameters)=%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, parameters)
