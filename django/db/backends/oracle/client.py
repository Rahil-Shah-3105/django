import shutil

from django.db.backends.base.client import BaseDatabaseClient
import logging
logger = logging.getLogger("django.contrib.auth")


class DatabaseClient(BaseDatabaseClient):
    executable_name = "sqlplus"
    wrapper_name = "rlwrap"

    @staticmethod
    def connect_string(settings_dict):
        logger.debug(">>> Entering connect_string(settings_dict=%s)", settings_dict)
        from django.db.backends.oracle.utils import dsn

        logger.debug("<<< Exiting connect_string(settings_dict=%s)", settings_dict)
        return '%s/"%s"@%s' % (
            settings_dict["USER"],
            settings_dict["PASSWORD"],
            dsn(settings_dict),
        )

    @classmethod
    def settings_to_cmd_args_env(cls, settings_dict, parameters):
        logger.debug(">>> Entering settings_to_cmd_args_env(settings_dict=%s,parameters=%s)", settings_dict, parameters)
        args = [cls.executable_name, "-L", cls.connect_string(settings_dict)]
        logger.debug("settings_to_cmd_args_env(cls=%s,settings_dict=%s,parameters=%s): args → %s", cls, settings_dict, parameters, args)
        wrapper_path = shutil.which(cls.wrapper_name)
        logger.debug("settings_to_cmd_args_env(settings_dict=%s,parameters=%s): wrapper_path → %s", settings_dict, parameters, wrapper_path)
        logger.debug("settings_to_cmd_args_env(cls=%s,settings_dict=%s,parameters=%s): wrapper_path → %s", cls, settings_dict, parameters, wrapper_path)
        if wrapper_path:
            args = [wrapper_path, *args]
        args.extend(parameters)
        logger.debug("<<< Exiting settings_to_cmd_args_env(settings_dict=%s,parameters=%s)", settings_dict, parameters)
        return args, None
