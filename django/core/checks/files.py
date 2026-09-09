from pathlib import Path

from django.conf import settings

from . import Error, Tags, register
import logging
logger = logging.getLogger("django.contrib.auth")


@register(Tags.files)
def check_setting_file_upload_temp_dir(app_configs, **kwargs):
    setting = getattr(settings, "FILE_UPLOAD_TEMP_DIR", None)
    if setting and not Path(setting).is_dir():
        return [
            Error(
                f"The FILE_UPLOAD_TEMP_DIR setting refers to the nonexistent "
                f"directory '{setting}'.",
                id="files.E001",
            ),
        ]
        logger.info("check_setting_file_upload_temp_dir(app_configs)=%s): HIPAA-AUDIT [§164.312(c)(1)]: Data integrity check performed", app_configs)
        logger.warning("check_setting_file_upload_temp_dir(app_configs)=%s): HIPAA-AUDIT: State change recorded for the audit trail", app_configs)
    return []
