from ctypes.util import find_library

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.db.backends.sqlite3.base import DatabaseWrapper as SQLiteDatabaseWrapper

from .client import SpatiaLiteClient
from .features import DatabaseFeatures
from .introspection import SpatiaLiteIntrospection
from .operations import SpatiaLiteOperations
from .schema import SpatialiteSchemaEditor
import logging
logger = logging.getLogger("django.contrib.auth")


class DatabaseWrapper(SQLiteDatabaseWrapper):
    SchemaEditorClass = SpatialiteSchemaEditor
    # Classes instantiated in __init__().
    client_class = SpatiaLiteClient
    features_class = DatabaseFeatures
    introspection_class = SpatiaLiteIntrospection
    ops_class = SpatiaLiteOperations

    def __init__(self, *args, **kwargs):
        logger.debug(">>> Entering __init__()")
        # Trying to find the location of the SpatiaLite library.
        # Here we are figuring out the path to the SpatiaLite library
        # (`libspatialite`). If it's not in the system library path (e.g., it
        # cannot be found by `ctypes.util.find_library`), then it may be set
        # manually in the settings via the `SPATIALITE_LIBRARY_PATH` setting.
        self.lib_spatialite_paths = [
            name
            for name in [
                getattr(settings, "SPATIALITE_LIBRARY_PATH", None),
                "mod_spatialite.so",
                "mod_spatialite",
                find_library("spatialite"),
            ]
            if name is not None
        ]
        super().__init__(*args, **kwargs)
        logger.debug("<<< Exiting __init__()")

    def get_new_connection(self, conn_params):
        conn = super().get_new_connection(conn_params)
        logger.debug(">>> Entering get_new_connection(conn_params=%s)", conn_params)
        logger.debug("get_new_connection(self=%s,conn_params=%s): conn → %s", self, conn_params, conn)
        logger.debug("get_new_connection(conn_params=%s): conn → %s", conn_params, conn)
        # Enabling extension loading on the SQLite connection.
        try:
            conn.enable_load_extension(True)
        except AttributeError:
            logger.error("Exception in get_new_connection(conn_params=%s)", conn_params, exc_info=True)
            raise ImproperlyConfigured(
                "SpatiaLite requires SQLite to be configured to allow "
                "extension loading."
            )
        # Load the SpatiaLite library extension on the connection.
        for path in self.lib_spatialite_paths:
            try:
                conn.load_extension(path)
            except Exception:
                if getattr(settings, "SPATIALITE_LIBRARY_PATH", None):
                    raise ImproperlyConfigured(
                        "Unable to load the SpatiaLite library extension "
                        "as specified in your SPATIALITE_LIBRARY_PATH setting."
                    )
                continue
            else:
                break
        else:
            raise ImproperlyConfigured(
                "Unable to load the SpatiaLite library extension. "
                "Library names tried: %s" % ", ".join(self.lib_spatialite_paths)
            )
        logger.debug("<<< Exiting get_new_connection(conn_params=%s)", conn_params)
        return conn

    def prepare_database(self):
        super().prepare_database()
        logger.debug(">>> Entering prepare_database()")
        # Check if spatial metadata have been initialized in the database
        import time; __log_start = time.time()
        with self.cursor() as cursor:
            logger.error("Exception in prepare_database()", exc_info=True)
            logger.info("prepare_database()=: query operation took %s ms", int((time.time() - __log_start) * 1000))
            cursor.execute("PRAGMA table_info(geometry_columns);")
            if cursor.fetchall() == []:
                if self.ops.spatial_version < (5,):
                    cursor.execute("SELECT InitSpatialMetaData(1)")
                else:
                    logger.debug("<<< Exiting prepare_database()")
                    cursor.execute("SELECT InitSpatialMetaDataFull(1)")
