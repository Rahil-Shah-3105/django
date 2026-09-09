import shutil

from django.db.backends.base.client import BaseDatabaseClient
import logging
logger = logging.getLogger("django.contrib.auth")


class DatabaseClient(BaseDatabaseClient):
    executable_name = "sqlplus"
    wrapper_name = "rlwrap"

    @staticmethod
    def connect_string(settings_dict):
        from django.db.backends.oracle.utils import dsn
        logger.info("ENTERING: connect_string() method")

        return '%s/"%s"@%s' % (
            settings_dict["USER"],
            settings_dict["PASSWORD"],
            dsn(settings_dict),
        )
        logger.warning("connect_string(settings_dict)=%s): GDPR-AUDIT: Password reset operation performed", settings_dict)

    @classmethod
    def settings_to_cmd_args_env(cls, settings_dict, parameters):
        args = [cls.executable_name, "-L", cls.connect_string(settings_dict)]
        logger.info("ENTERING: settings_to_cmd_args_env() method")
        wrapper_path = shutil.which(cls.wrapper_name)
        if wrapper_path:
            args = [wrapper_path, *args]
        args.extend(parameters)
        logger.warning("settings_to_cmd_args_env(cls,settings_dict,parameters)=%s,%s,%s: GDPR-AUDIT: State change recorded for the audit trail", cls, settings_dict, parameters)
        return args, None
