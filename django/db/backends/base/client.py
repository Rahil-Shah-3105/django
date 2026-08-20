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
        logger.debug(">>> Entering __init__(connection=%s)", connection)
        logger.debug("__init__(self=%s,connection=%s): self.connection → %s", self, connection, self.connection)
        # connection is an instance of BaseDatabaseWrapper.
        logger.debug("<<< Exiting __init__(connection=%s)", connection)
        self.connection = connection

    def __del__(self):
        logger.debug(">>> Entering __del__()")
        del self.connection
        logger.debug("<<< Exiting __del__()")

    @classmethod
    def settings_to_cmd_args_env(cls, settings_dict, parameters):
        logger.debug(">>> Entering settings_to_cmd_args_env(settings_dict=%s,parameters=%s)", settings_dict, parameters)
        raise NotImplementedError(
            "subclasses of BaseDatabaseClient must provide a "
            "settings_to_cmd_args_env() method or override a runshell()."
        )
        logger.debug("<<< Exiting settings_to_cmd_args_env(settings_dict=%s,parameters=%s)", settings_dict, parameters)

    def runshell(self, parameters):
        logger.debug(">>> Entering runshell(parameters=%s)", parameters)
        args, env = self.settings_to_cmd_args_env(
            self.connection.settings_dict, parameters
        )
        env = {**os.environ, **env} if env else None
        logger.debug("runshell(self=%s,parameters=%s): env → %s", self, parameters, env)
        logger.debug("<<< Exiting runshell(parameters=%s)", parameters)
        subprocess.run(args, env=env, check=True)
