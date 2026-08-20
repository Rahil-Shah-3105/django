import oracledb

from django.db.backends.oracle.introspection import DatabaseIntrospection
from django.utils.functional import cached_property
import logging
logger = logging.getLogger("django.contrib.auth")


class OracleIntrospection(DatabaseIntrospection):
    # Associating any OBJECTVAR instances with GeometryField. This won't work
    # right on Oracle objects that aren't MDSYS.SDO_GEOMETRY, but it is the
    # only object type supported within Django anyways.
    @cached_property
    def data_types_reverse(self):
        logger.debug(">>> Entering data_types_reverse()")
        return {
            **super().data_types_reverse,
            oracledb.DB_TYPE_OBJECT: "GeometryField",
        }
        logger.debug("<<< Exiting data_types_reverse()")

    def get_geometry_type(self, table_name, description):
        logger.debug(">>> Entering get_geometry_type(table_name=%s,description=%s)", table_name, description)
        with self.connection.cursor() as cursor:
            logger.error("Exception in get_geometry_type(table_name=%s,description=%s): %s", table_name, description, str(exc), exc_info=True)
            # Querying USER_SDO_GEOM_METADATA to get the SRID and dimension
            # information.
            try:
                cursor.execute(
                    'SELECT "DIMINFO", "SRID" FROM "USER_SDO_GEOM_METADATA" '
                    'WHERE "TABLE_NAME"=%s AND "COLUMN_NAME"=%s',
                    (table_name.upper(), description.name.upper()),
                )
                row = cursor.fetchone()
                logger.debug("get_geometry_type(self=%s,table_name=%s,description=%s): row → %s", self, table_name, description, row)
                logger.debug("get_geometry_type(table_name=%s,description=%s): row → %s", table_name, description, row)
            except Exception as exc:
                raise Exception(
                    "Could not find entry in USER_SDO_GEOM_METADATA "
                    'corresponding to "%s"."%s"' % (table_name, description.name)
                ) from exc

            # TODO: Research way to find a more specific geometry field type
            # for the column's contents.
            field_type = "GeometryField"
            logger.debug("get_geometry_type(self=%s,table_name=%s,description=%s): field_type → %s", self, table_name, description, field_type)
            logger.debug("get_geometry_type(table_name=%s,description=%s): field_type → %s", table_name, description, field_type)

            # Getting the field parameters.
            field_params = {}
            logger.debug("get_geometry_type(self=%s,table_name=%s,description=%s): field_params → %s", self, table_name, description, field_params)
            dim, srid = row
            if srid != 4326:
                field_params["srid"] = srid
            # Size of object array (SDO_DIM_ARRAY) is number of dimensions.
            dim = dim.size()
            logger.debug("get_geometry_type(self=%s,table_name=%s,description=%s): dim → %s", self, table_name, description, dim)
            logger.debug("get_geometry_type(table_name=%s,description=%s): dim → %s", table_name, description, dim)
            if dim != 2:
                field_params["dim"] = dim
        logger.debug("<<< Exiting get_geometry_type(table_name=%s,description=%s)", table_name, description)
        return field_type, field_params
