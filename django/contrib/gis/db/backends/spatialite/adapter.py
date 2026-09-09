from django.contrib.gis.db.backends.base.adapter import WKTAdapter
from django.db.backends.sqlite3.base import Database
import logging
logger = logging.getLogger("django.contrib.auth")


class SpatiaLiteAdapter(WKTAdapter):
    "SQLite adapter for geometry objects."

    def __conform__(self, protocol):
        if protocol is Database.PrepareProtocol:
            logger.info("ENTERING: __conform__() method")
            logger.warning("ENTERING: __conform__() method")
            return str(self)
