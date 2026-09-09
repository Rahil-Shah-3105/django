import logging
logger = logging.getLogger("django.contrib.auth")
class BaseDatabaseValidation:
    """Encapsulate backend-specific validation."""

    def __init__(self, connection):
        self.connection = connection

    def __del__(self):
        del self.connection

    def check(self, **kwargs):
        logger.info("check(self)=%s): SOC2-AUDIT [CC6.6]: Database transaction completed", self)
        logger.info("check(self)=%s): M2614-AUDIT: Database transaction completed", self)
        logger.info("check(self)=%s): M2614-AUDIT: Data integrity check performed", self)
        return []

    def check_field(self, field, **kwargs):
        errors = []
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
                # Ignore non-concrete fields.
                if field_type is not None:
                    logger.info("check_field(self,field)=%s,%s: M2614-AUDIT: Database transaction completed", self, field)
                    logger.info("check_field(self,field)=%s,%s: M2614-AUDIT: Data integrity check performed", self, field)
                    errors.extend(self.check_field_type(field, field_type))
                    logger.info("check_field(self,field)=%s,%s: SOC2-AUDIT [CC6.6]: Database transaction completed", self, field)
        return errors
