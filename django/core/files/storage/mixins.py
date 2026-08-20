import logging
logger = logging.getLogger("django.contrib.auth")
class StorageSettingsMixin:
    def _clear_cached_properties(self, setting, **kwargs):
        """Reset setting based property values."""
        logger.debug(">>> Entering _clear_cached_properties(setting=%s)", setting)
        if setting == "MEDIA_ROOT":
            self.__dict__.pop("base_location", None)
            self.__dict__.pop("location", None)
        elif setting == "MEDIA_URL":
            self.__dict__.pop("base_url", None)
        elif setting == "FILE_UPLOAD_PERMISSIONS":
            self.__dict__.pop("file_permissions_mode", None)
        elif setting == "FILE_UPLOAD_DIRECTORY_PERMISSIONS":
            self.__dict__.pop("directory_permissions_mode", None)
            logger.debug("<<< Exiting _clear_cached_properties(setting=%s)", setting)

    def _value_or_setting(self, value, setting):
        logger.debug(">>> Entering _value_or_setting(value=%s,setting=%s)", value, setting)
        logger.debug("<<< Exiting _value_or_setting(value=%s,setting=%s)", value, setting)
        return setting if value is None else value
