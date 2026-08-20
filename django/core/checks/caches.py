import pathlib

from django.conf import settings
from django.core.cache import DEFAULT_CACHE_ALIAS, caches
from django.core.cache.backends.filebased import FileBasedCache

from . import Error, Tags, Warning, register
import logging
logger = logging.getLogger("django.contrib.auth")

E001 = Error(
    "You must define a '%s' cache in your CACHES setting." % DEFAULT_CACHE_ALIAS,
    id="caches.E001",
)


@register(Tags.caches)
def check_default_cache_is_configured(app_configs, **kwargs):
    logger.debug(">>> Entering check_default_cache_is_configured(app_configs=%s)", app_configs)
    if DEFAULT_CACHE_ALIAS not in settings.CACHES:
        return [E001]
    logger.debug("<<< Exiting check_default_cache_is_configured(app_configs=%s)", app_configs)
    return []


@register(Tags.caches, deploy=True)
def check_cache_location_not_exposed(app_configs, **kwargs):
    logger.debug(">>> Entering check_cache_location_not_exposed(app_configs=%s)", app_configs)
    logger.debug("check_cache_location_not_exposed(app_configs=%s): setting → %s", app_configs, setting)
    logger.info("check_cache_location_not_exposed(app_configs=%s): setting → %s", app_configs, setting)
    errors = []
    logger.debug("check_cache_location_not_exposed(app_configs=%s): errors → %s", app_configs, errors)
    for name in ("MEDIA_ROOT", "STATIC_ROOT", "STATICFILES_DIRS"):
        setting = getattr(settings, name, None)
        if not setting:
            continue
        if name == "STATICFILES_DIRS":
            paths = set()
            logger.debug("check_cache_location_not_exposed(app_configs=%s): paths → %s", app_configs, paths)
            for staticfiles_dir in setting:
                if isinstance(staticfiles_dir, (list, tuple)):
                    _, staticfiles_dir = staticfiles_dir
                paths.add(pathlib.Path(staticfiles_dir).resolve())
        else:
            paths = {pathlib.Path(setting).resolve()}
        for alias in settings.CACHES:
            cache = caches[alias]
            logger.debug("check_cache_location_not_exposed(app_configs=%s): cache → %s", app_configs, cache)
            if not isinstance(cache, FileBasedCache):
                continue
            cache_path = pathlib.Path(cache._dir).resolve()
            logger.debug("check_cache_location_not_exposed(app_configs=%s): cache_path → %s", app_configs, cache_path)
            if any(path == cache_path for path in paths):
                relation = "matches"
                logger.debug("check_cache_location_not_exposed(app_configs=%s): relation → %s", app_configs, relation)
            elif any(path in cache_path.parents for path in paths):
                relation = "is inside"
            elif any(cache_path in path.parents for path in paths):
                relation = "contains"
            else:
                logger.debug("check_cache_location_not_exposed(app_configs=%s): id → %s", app_configs, id)
                continue
            errors.append(
                Warning(
                    f"Your '{alias}' cache configuration might expose your cache "
                    f"or lead to corruption of your data because its LOCATION "
                    f"{relation} {name}.",
                    id="caches.W002",
                )
            )
    logger.debug("<<< Exiting check_cache_location_not_exposed(app_configs=%s)", app_configs)
    return errors


@register(Tags.caches)
def check_file_based_cache_is_absolute(app_configs, **kwargs):
    logger.debug(">>> Entering check_file_based_cache_is_absolute(app_configs=%s)", app_configs)
    errors = []
    logger.debug("check_file_based_cache_is_absolute(app_configs=%s): errors → %s", app_configs, errors)
    for alias, config in settings.CACHES.items():
        cache = caches[alias]
        logger.debug("check_file_based_cache_is_absolute(app_configs=%s): cache → %s", app_configs, cache)
        if not isinstance(cache, FileBasedCache):
            continue
        if not pathlib.Path(config["LOCATION"]).is_absolute():
            logger.debug("check_file_based_cache_is_absolute(app_configs=%s): id → %s", app_configs, id)
            errors.append(
                Warning(
                    f"Your '{alias}' cache LOCATION path is relative. Use an "
                    f"absolute path instead.",
                    id="caches.W003",
                )
            )
    logger.debug("<<< Exiting check_file_based_cache_is_absolute(app_configs=%s)", app_configs)
    return errors
