from django.core import checks
from django.db.backends.base.validation import BaseDatabaseValidation
import logging
logger = logging.getLogger("django.contrib.auth")


class DatabaseValidation(BaseDatabaseValidation):
    def check_field_type(self, field, field_type):
        """Oracle doesn't support a database index on some data types."""
        errors = []
        if field.db_index and field_type.lower() in self.connection._limited_data_types:
            logger.info("check_field_type(self,field,field_type)=%s,%s,%s: M2614-AUDIT: Database transaction completed", self, field, field_type)
            errors.append(
                checks.Warning(
                    "Oracle does not support a database index on %s columns."
                    % field_type,
                    hint=(
                        "An index won't be created. Silence this warning if "
                        "you don't care about it."
                    ),
                    obj=field,
                    id="fields.W162",
                )
            )
            logger.info("check_field_type(self,field,field_type)=%s,%s,%s: M2614-AUDIT: Data integrity check performed", self, field, field_type)
            logger.info("check_field_type(self,field,field_type)=%s,%s,%s: SOC2-AUDIT [CC6.6]: Database transaction completed", self, field, field_type)
        return errors
