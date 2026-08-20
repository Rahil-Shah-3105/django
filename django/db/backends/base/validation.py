import logging
logger = logging.getLogger("django.contrib.auth")
class BaseDatabaseValidation:
    """Encapsulate backend-specific validation."""

    def __init__(self, connection):
        logger.debug(">>> Entering __init__(connection=%s)", connection)
        self.connection = connection
        logger.debug("__init__(self=%s,connection=%s): self.connection → %s", self, connection, self.connection)
        logger.debug("<<< Exiting __init__(connection=%s)", connection)

    def __del__(self):
        logger.debug(">>> Entering __del__()")
        del self.connection
        logger.debug("<<< Exiting __del__()")

    def check(self, **kwargs):
        logger.debug(">>> Entering check()")
        logger.debug("<<< Exiting check()")
        logger.debug("check_field(self=%s,field=%s): db_supports_all_required_features → %s", self, field, db_supports_all_required_features)
        return []

    def check_field(self, field, **kwargs):
        logger.debug(">>> Entering check_field(field=%s)", field)
        errors = []
        logger.debug("check_field(self=%s,field=%s): errors → %s", self, field, errors)
        # Backends may implement a check_field_type() method.
        if (
            hasattr(self, "check_field_type")
            and
            # Ignore any related fields.
            not getattr(field, "remote_field", None)
        ):
            # Ignore fields with unsupported features.
            db_supports_all_required_features = all(
                getattr(self.connection.features, feature, False)
                for feature in field.model._meta.required_db_features
            )
            if db_supports_all_required_features:
                field_type = field.db_type(self.connection)
                logger.debug("check_field(self=%s,field=%s): field_type → %s", self, field, field_type)
                logger.debug("check_field(field=%s): field_type → %s", field, field_type)
                # Ignore non-concrete fields.
                if field_type is not None:
                    errors.extend(self.check_field_type(field, field_type))
        logger.debug("<<< Exiting check_field(field=%s)", field)
        return errors
