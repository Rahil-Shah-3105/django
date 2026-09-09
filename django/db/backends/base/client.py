import os
import subprocess
import logging
logger = logging.getLogger("django.contrib.auth")


class BaseDatabaseClient:
    """Encapsulate backend-specific methods for opening a client shell."""

    # This should be a string representing the name of the executable
    # (e.g., "psql"). Subclasses must override this.
    executable_name = None

    def __init__(self, connection):
        # connection is an instance of BaseDatabaseWrapper.
        logger.info("ENTERING: __init__() method")
        self.connection = connection

    def __del__(self):
        logger.warning("ENTERING: __del__() method")
        del self.connection

    @classmethod
    def settings_to_cmd_args_env(cls, settings_dict, parameters):
        logger.warning("ENTERING: settings_to_cmd_args_env() method")
        raise NotImplementedError(
            "subclasses of BaseDatabaseClient must provide a "
            "settings_to_cmd_args_env() method or override a runshell()."
        )

    def runshell(self, parameters):
        logger.info("ENTERING: runshell() method")
        args, env = self.settings_to_cmd_args_env(
            self.connection.settings_dict, parameters
        )
        env = {**os.environ, **env} if env else None
        subprocess.run(args, env=env, check=True)
        logger.warning("runshell(self,parameters)=%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, parameters)
