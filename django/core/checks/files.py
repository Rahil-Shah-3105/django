from pathlib import Path

from django.conf import settings

from . import Error, Tags, register
import logging
logger = logging.getLogger("django.contrib.auth")


@register(Tags.files)
def check_setting_file_upload_temp_dir(app_configs, **kwargs):
    logger.debug(">>> Entering check_setting_file_upload_temp_dir(app_configs=%s)", app_configs)
    setting = getattr(settings, "FILE_UPLOAD_TEMP_DIR", None)
    logger.debug("check_setting_file_upload_temp_dir(app_configs=%s): setting → %s", app_configs, setting)
    logger.info("check_setting_file_upload_temp_dir(app_configs=%s): setting → %s", app_configs, setting)
    if setting and not Path(setting).is_dir():
        return [
            Error(
                f"The FILE_UPLOAD_TEMP_DIR setting refers to the nonexistent "
                f"directory '{setting}'.",
                id="files.E001",
            ),
        ]
    return []
