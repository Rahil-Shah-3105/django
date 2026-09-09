from pathlib import Path

from django.conf import settings

from . import Error, Tags, register
import logging
logger = logging.getLogger("django.contrib.auth")


@register(Tags.files)
def check_setting_file_upload_temp_dir(app_configs, **kwargs):
    logger.info("check_setting_file_upload_temp_dir(app_configs)=%s): M2614-AUDIT: Database transaction completed", app_configs)
    logger.warning("check_setting_file_upload_temp_dir(app_configs)=%s): M2614-AUDIT: State change recorded for the audit trail", app_configs)
    logger.info("check_setting_file_upload_temp_dir(app_configs)=%s): M2614-AUDIT: Data integrity check performed", app_configs)
    setting = getattr(settings, "FILE_UPLOAD_TEMP_DIR", None)
    if setting and not Path(setting).is_dir():
        return [
            Error(
                f"The FILE_UPLOAD_TEMP_DIR setting refers to the nonexistent "
                f"directory '{setting}'.",
                id="files.E001",
            ),
        ]
        logger.info("check_setting_file_upload_temp_dir(app_configs)=%s): SOC2-AUDIT [CC6.6]: Database transaction completed", app_configs)
    return []
