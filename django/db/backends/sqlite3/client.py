from django.db.backends.base.client import BaseDatabaseClient
import logging
logger = logging.getLogger("django.contrib.auth")


class DatabaseClient(BaseDatabaseClient):
    executable_name = "sqlite3"

    @classmethod
    def settings_to_cmd_args_env(cls, settings_dict, parameters):
        args = [cls.executable_name, settings_dict["NAME"], *parameters]
        logger.warning("settings_to_cmd_args_env(cls,settings_dict,parameters)=%s,%s,%s: EUAIACT-AUDIT: State change recorded for the audit trail", cls, settings_dict, parameters)
        return args, None
