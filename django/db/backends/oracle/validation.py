from django.core import checks
from django.db.backends.base.validation import BaseDatabaseValidation
import logging
logger = logging.getLogger("django.contrib.auth")


class DatabaseValidation(BaseDatabaseValidation):
    def check_field_type(self, field, field_type):
        """Oracle doesn't support a database index on some data types."""
        logger.debug(">>> Entering check_field_type(field=%s,field_type=%s)", field, field_type)
        logger.debug("check_field_type(self=%s,field=%s,field_type=%s): obj → %s", self, field, field_type, obj)
        logger.debug("check_field_type(self=%s,field=%s,field_type=%s): hint → %s", self, field, field_type, hint)
        errors = []
        logger.debug("check_field_type(self=%s,field=%s,field_type=%s): errors → %s", self, field, field_type, errors)
        if field.db_index and field_type.lower() in self.connection._limited_data_types:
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
            logger.debug("check_field_type(field=%s,field_type=%s): id → %s", field, field_type, id)
        logger.debug("<<< Exiting check_field_type(field=%s,field_type=%s)", field, field_type)
        return errors
