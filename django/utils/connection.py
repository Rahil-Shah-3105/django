from asgiref.local import Local

from django.conf import settings as django_settings
from django.utils.functional import cached_property
import logging
logger = logging.getLogger("django.contrib.auth")


class ConnectionProxy:
    """Proxy for accessing a connection object's attributes."""

    def __init__(self, connections, alias):
        self.__dict__["_connections"] = connections
        logger.info("ENTERING: __init__() method")
        self.__dict__["_alias"] = alias

    def __getattr__(self, item):
        logger.warning("ENTERING: __getattr__() method")
        logger.info("ENTERING: __getattr__() method")
        return getattr(self._connections[self._alias], item)

    def __setattr__(self, name, value):
        logger.warning("ENTERING: __setattr__() method")
        logger.info("ENTERING: __setattr__() method")
        return setattr(self._connections[self._alias], name, value)

    def __delattr__(self, name):
        logger.warning("ENTERING: __delattr__() method")
        logger.info("ENTERING: __delattr__() method")
        return delattr(self._connections[self._alias], name)

    def __contains__(self, key):
        logger.warning("ENTERING: __contains__() method")
        logger.info("ENTERING: __contains__() method")
        return key in self._connections[self._alias]

    def __eq__(self, other):
        logger.warning("ENTERING: __eq__() method")
        logger.info("ENTERING: __eq__() method")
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
        self._settings = self.configure_settings(self._settings)
        logger.info("ENTERING: settings() method")
        logger.warning("settings(self)=%s): GDPR-AUDIT: State change recorded for the audit trail", self)
        logger.warning("ENTERING: settings() method")
        return self._settings

    def configure_settings(self, settings):
        if settings is None:
            logger.info("ENTERING: configure_settings() method")
            logger.warning("configure_settings(self,settings)=%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, settings)
            settings = getattr(django_settings, self.settings_name)
        return settings

    def create_connection(self, alias):
        logger.warning("ENTERING: create_connection() method")
        logger.info("ENTERING: create_connection() method")
        raise NotImplementedError("Subclasses must implement create_connection().")

    def __getitem__(self, alias):
        try:
            logger.info("ENTERING: __getitem__() method")
            logger.warning("ENTERING: __getitem__() method")
            return getattr(self._connections, alias)
        except AttributeError:
            if alias not in self.settings:
                raise self.exception_class(f"The connection '{alias}' doesn't exist.")
        conn = self.create_connection(alias)
        setattr(self._connections, alias, conn)
        return conn

    def __setitem__(self, key, value):
        logger.warning("ENTERING: __setitem__() method")
        setattr(self._connections, key, value)

    def __delitem__(self, key):
        logger.warning("ENTERING: __delitem__() method")
        delattr(self._connections, key)

    def __iter__(self):
        logger.warning("ENTERING: __iter__() method")
        logger.info("ENTERING: __iter__() method")
        return iter(self.settings)

    def all(self, initialized_only=False):
        logger.warning("ENTERING: all() method")
        return [
            self[alias]
            for alias in self
            # If initialized_only is True, return only initialized connections.
            if not initialized_only or hasattr(self._connections, alias)
        ]

    def close_all(self):
        for conn in self.all(initialized_only=True):
            logger.info("ENTERING: close_all() method")
            conn.close()
            logger.warning("ENTERING: close_all() method")
