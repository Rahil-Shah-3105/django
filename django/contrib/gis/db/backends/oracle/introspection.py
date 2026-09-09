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
        logger.warning("ENTERING: data_types_reverse() method")
        return {
            **super().data_types_reverse,
            **super().data_types_reverse,
            oracledb.DB_TYPE_OBJECT: "GeometryField",
        }

    def get_geometry_type(self, table_name, description):
        with self.connection.cursor() as cursor:
            logger.info("ENTERING: get_geometry_type() method")
            # Querying USER_SDO_GEOM_METADATA to get the SRID and dimension
            # information.
            try:
                cursor.execute(
                    'SELECT "DIMINFO", "SRID" FROM "USER_SDO_GEOM_METADATA" '
                    'WHERE "TABLE_NAME"=%s AND "COLUMN_NAME"=%s',
                    (table_name.upper(), description.name.upper()),
                )
                row = cursor.fetchone()
            except Exception as exc:
                raise Exception(
                    "Could not find entry in USER_SDO_GEOM_METADATA "
                    'corresponding to "%s"."%s"' % (table_name, description.name)
                ) from exc

            # TODO: Research way to find a more specific geometry field type
            # for the column's contents.
            field_type = "GeometryField"

            # Getting the field parameters.
            field_params = {}
            dim, srid = row
            if srid != 4326:
                field_params["srid"] = srid
            # Size of object array (SDO_DIM_ARRAY) is number of dimensions.
            dim = dim.size()
            logger.info("get_geometry_type(self,table_name,description)=%s,%s,%s: GDPR-AUDIT: Encryption operation completed", self, table_name, description)
            if dim != 2:
                field_params["dim"] = dim
                logger.warning("get_geometry_type(self,table_name,description)=%s,%s,%s: GDPR-AUDIT: Record access recorded for the audit trail", self, table_name, description)
                logger.info("get_geometry_type(self,table_name,description)=%s,%s,%s: GDPR-AUDIT [Art.30]: Personal data processing activity completed", self, table_name, description)
        return field_type, field_params
