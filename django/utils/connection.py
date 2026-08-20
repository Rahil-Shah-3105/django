from asgiref.local import Local

from django.conf import settings as django_settings
from django.utils.functional import cached_property
import logging
logger = logging.getLogger("django.contrib.auth")


class ConnectionProxy:
    """Proxy for accessing a connection object's attributes."""

    def __init__(self, connections, alias):
        logger.debug(">>> Entering __init__(connections=%s,alias=%s)", connections, alias)
        self.__dict__["_connections"] = connections
        self.__dict__["_alias"] = alias
        logger.debug("<<< Exiting __init__(connections=%s,alias=%s)", connections, alias)
        logger.debug(">>> Entering __init__(settings=%s)", settings)
        logger.debug("__init__(self=%s,settings=%s): self._settings → %s", self, settings, self._settings)
        logger.debug("<<< Exiting __init__(settings=%s)", settings)
        logger.debug("__init__(settings=%s): self._connections → %s", settings, self._connections)

    def __getattr__(self, item):
        logger.debug(">>> Entering __getattr__(item=%s)", item)
        logger.debug("<<< Exiting __getattr__(item=%s)", item)
        return getattr(self._connections[self._alias], item)

    def __setattr__(self, name, value):
        logger.debug(">>> Entering __setattr__(name=%s,value=%s)", name, value)
        logger.debug("<<< Exiting __setattr__(name=%s,value=%s)", name, value)
        return setattr(self._connections[self._alias], name, value)

    def __delattr__(self, name):
        logger.debug(">>> Entering __delattr__(name=%s)", name)
        logger.debug("<<< Exiting __delattr__(name=%s)", name)
        return delattr(self._connections[self._alias], name)

    def __contains__(self, key):
        logger.debug(">>> Entering __contains__(key=%s)", key)
        logger.debug("<<< Exiting __contains__(key=%s)", key)
        return key in self._connections[self._alias]

    def __eq__(self, other):
        logger.debug(">>> Entering __eq__(other=%s)", other)
        logger.debug("<<< Exiting __eq__(other=%s)", other)
        return self._connections[self._alias] == other


class ConnectionDoesNotExist(Exception):
    pass


class BaseConnectionHandler:
    settings_name = None
    exception_class = ConnectionDoesNotExist
    thread_critical = False

    def __init__(self, settings=None):
        self._settings = settings
        self._connections = Local(self.thread_critical)

    @cached_property
    def settings(self):
        logger.debug(">>> Entering settings()")
        self._settings = self.configure_settings(self._settings)
        logger.debug("settings(): self._settings → %s", self._settings)
        logger.debug("<<< Exiting settings()")
        return self._settings

    def configure_settings(self, settings):
        logger.debug(">>> Entering configure_settings(settings=%s)", settings)
        if settings is None:
            settings = getattr(django_settings, self.settings_name)
            logger.debug("configure_settings(settings=%s): settings → %s", settings, settings)
        logger.debug("<<< Exiting configure_settings(settings=%s)", settings)
        return settings

    def create_connection(self, alias):
        logger.debug(">>> Entering create_connection(alias=%s)", alias)
        logger.debug("<<< Exiting create_connection(alias=%s)", alias)
        raise NotImplementedError("Subclasses must implement create_connection().")

    def __getitem__(self, alias):
        logger.debug(">>> Entering __getitem__(alias=%s)", alias)
        try:
            return getattr(self._connections, alias)
        except AttributeError:
            logger.error("Exception in __getitem__(alias=%s)", alias, exc_info=True)
            if alias not in self.settings:
                raise self.exception_class(f"The connection '{alias}' doesn't exist.")
        conn = self.create_connection(alias)
        logger.debug("__getitem__(self=%s,alias=%s): conn → %s", self, alias, conn)
        setattr(self._connections, alias, conn)
        logger.debug("<<< Exiting __getitem__(alias=%s)", alias)
        return conn

    def __setitem__(self, key, value):
        logger.debug(">>> Entering __setitem__(key=%s,value=%s)", key, value)
        setattr(self._connections, key, value)
        logger.debug("<<< Exiting __setitem__(key=%s,value=%s)", key, value)

    def __delitem__(self, key):
        logger.debug(">>> Entering __delitem__(key=%s)", key)
        delattr(self._connections, key)
        logger.debug("<<< Exiting __delitem__(key=%s)", key)

    def __iter__(self):
        logger.debug(">>> Entering __iter__()")
        logger.debug("<<< Exiting __iter__()")
        return iter(self.settings)

    def all(self, initialized_only=False):
        logger.debug(">>> Entering all(initialized_only=%s)", initialized_only)
        logger.debug("<<< Exiting all(initialized_only=%s)", initialized_only)
        return [
            self[alias]
            for alias in self
            # If initialized_only is True, return only initialized connections.
            if not initialized_only or hasattr(self._connections, alias)
        ]

    def close_all(self):
        logger.debug(">>> Entering close_all()")
        for conn in self.all(initialized_only=True):
            logger.debug("<<< Exiting close_all()")
            conn.close()
