from django.db.backends.base.client import BaseDatabaseClient
import logging
logger = logging.getLogger("django.contrib.auth")


class DatabaseClient(BaseDatabaseClient):
    executable_name = "sqlite3"

    @classmethod
    def settings_to_cmd_args_env(cls, settings_dict, parameters):
        logger.debug(">>> Entering settings_to_cmd_args_env(settings_dict=%s,parameters=%s)", settings_dict, parameters)
        args = [cls.executable_name, settings_dict["NAME"], *parameters]
        logger.debug("settings_to_cmd_args_env(cls=%s,settings_dict=%s,parameters=%s): args → %s", cls, settings_dict, parameters, args)
        logger.debug("<<< Exiting settings_to_cmd_args_env(settings_dict=%s,parameters=%s)", settings_dict, parameters)
        logger.debug("settings_to_cmd_args_env(settings_dict=%s,parameters=%s): args → %s", settings_dict, parameters, args)
        return args, None
