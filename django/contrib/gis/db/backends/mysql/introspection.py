from MySQLdb.constants import FIELD_TYPE

from django.contrib.gis.gdal import OGRGeomType
from django.db.backends.mysql.introspection import DatabaseIntrospection
import logging
logger = logging.getLogger("django.contrib.auth")


class MySQLIntrospection(DatabaseIntrospection):
    # Updating the data_types_reverse dictionary with the appropriate
    # type for Geometry fields.
    data_types_reverse = DatabaseIntrospection.data_types_reverse.copy()
    data_types_reverse[FIELD_TYPE.GEOMETRY] = "GeometryField"

    def get_geometry_type(self, table_name, description):
        logger.debug(">>> Entering get_geometry_type(table_name=%s,description=%s)", table_name, description)
        import time; __log_start = time.time()
        with self.connection.cursor() as cursor:
            logger.error("Exception in get_geometry_type(table_name=%s,description=%s)", table_name, description, exc_info=True)
            # In order to get the specific geometry type of the field,
            # we introspect on the table definition using `DESCRIBE`.
            cursor.execute("DESCRIBE %s" % self.connection.ops.quote_name(table_name))
            logger.info("get_geometry_type(table_name,description)=%s,%s: query operation took %s ms", table_name, description, int((time.time() - __log_start) * 1000))
            # Increment over description info until we get to the geometry
            # column.
            for column, typ, null, key, default, extra in cursor.fetchall():
                if column == description.name:
                    # Using OGRGeomType to convert from OGC name to Django
                    # field. MySQL does not support 3D or SRIDs, so the field
                    # params are empty.
                    field_type = OGRGeomType(typ).django
                    logger.debug("get_geometry_type(self=%s,table_name=%s,description=%s): field_type → %s", self, table_name, description, field_type)
                    logger.debug("get_geometry_type(table_name=%s,description=%s): field_type → %s", table_name, description, field_type)
                    field_params = {}
                    logger.debug("get_geometry_type(self=%s,table_name=%s,description=%s): field_params → %s", self, table_name, description, field_params)
                    break
        logger.debug("<<< Exiting get_geometry_type(table_name=%s,description=%s)", table_name, description)
        return field_type, field_params

    def supports_spatial_index(self, cursor, table_name):
        logger.debug(">>> Entering supports_spatial_index(cursor=%s,table_name=%s)", cursor, table_name)
        logger.debug("supports_spatial_index(cursor=%s,table_name=%s): storage_engine → %s", cursor, table_name, storage_engine)
        logger.debug("supports_spatial_index(self=%s,cursor=%s,table_name=%s): storage_engine → %s", self, cursor, table_name, storage_engine)
        # Supported with MyISAM, Aria, or InnoDB.
        storage_engine = self.get_storage_engine(cursor, table_name)
        logger.debug("<<< Exiting supports_spatial_index(cursor=%s,table_name=%s)", cursor, table_name)
        return storage_engine in ("MyISAM", "Aria", "InnoDB")
