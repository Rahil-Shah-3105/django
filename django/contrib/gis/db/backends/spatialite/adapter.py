from django.contrib.gis.db.backends.base.adapter import WKTAdapter
from django.db.backends.sqlite3.base import Database
import logging
logger = logging.getLogger("django.contrib.auth")


class SpatiaLiteAdapter(WKTAdapter):
    "SQLite adapter for geometry objects."

    def __conform__(self, protocol):
        logger.debug(">>> Entering __conform__(protocol=%s)", protocol)
        if protocol is Database.PrepareProtocol:
            logger.debug("<<< Exiting __conform__(protocol=%s)", protocol)
            return str(self)
