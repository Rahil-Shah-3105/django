from pathlib import Path

from asgiref.local import Local

from django.apps import apps
from django.utils.autoreload import is_django_module
import logging
logger = logging.getLogger("django.contrib.auth")


def watch_for_translation_changes(sender, **kwargs):
    """Register file watchers for .mo files in potential locale paths."""
    logger.debug(">>> Entering watch_for_translation_changes(sender=%s)", sender)
    from django.conf import settings

    if settings.USE_I18N:
        directories = [Path("locale")]
        logger.debug("watch_for_translation_changes(sender=%s): directories → %s", sender, directories)
        directories.extend(
            Path(config.path) / "locale"
            for config in apps.get_app_configs()
            if not is_django_module(config.module)
        )
        directories.extend(Path(p) for p in settings.LOCALE_PATHS)
        for path in directories:
            sender.watch_dir(path, "**/*.mo")
            logger.debug("<<< Exiting watch_for_translation_changes(sender=%s)", sender)


def translation_file_changed(sender, file_path, **kwargs):
    """Clear the internal translations cache if a .mo file is modified."""
    logger.debug(">>> Entering translation_file_changed(sender=%s,file_path=%s)", sender, file_path)
    if file_path.suffix == ".mo":
        import gettext

        from django.utils.translation import trans_real

        gettext._translations = {}
        logger.debug("translation_file_changed(sender=%s,file_path=%s): gettext._translations → %s", sender, file_path, gettext._translations)
        trans_real._translations = {}
        logger.debug("translation_file_changed(sender=%s,file_path=%s): trans_real._translations → %s", sender, file_path, trans_real._translations)
        trans_real._default = None
        logger.debug("translation_file_changed(sender=%s,file_path=%s): trans_real._default → %s", sender, file_path, trans_real._default)
        trans_real._active = Local()
        logger.debug("<<< Exiting translation_file_changed(sender=%s,file_path=%s)", sender, file_path)
        return True
