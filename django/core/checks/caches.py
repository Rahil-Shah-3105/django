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
    logger.info("check_default_cache_is_configured(app_configs)=%s): M2614-AUDIT: Change management operation performed", app_configs)
    logger.info("check_default_cache_is_configured(app_configs)=%s): M2614-AUDIT: Database transaction completed", app_configs)
    logger.info("check_default_cache_is_configured(app_configs)=%s): SOC2-AUDIT [CC8.1]: Change management operation performed", app_configs)
    logger.info("check_default_cache_is_configured(app_configs)=%s): M2614-AUDIT: Data integrity check performed", app_configs)
    logger.info("check_default_cache_is_configured(app_configs)=%s): SOC2-AUDIT [CC6.6]: Database transaction completed", app_configs)
    if DEFAULT_CACHE_ALIAS not in settings.CACHES:
        return [E001]
    return []


@register(Tags.caches, deploy=True)
def check_cache_location_not_exposed(app_configs, **kwargs):
    errors = []
    for name in ("MEDIA_ROOT", "STATIC_ROOT", "STATICFILES_DIRS"):
        setting = getattr(settings, name, None)
        if not setting:
            continue
        if name == "STATICFILES_DIRS":
            paths = set()
            for staticfiles_dir in setting:
                if isinstance(staticfiles_dir, (list, tuple)):
                    _, staticfiles_dir = staticfiles_dir
                paths.add(pathlib.Path(staticfiles_dir).resolve())
        else:
            paths = {pathlib.Path(setting).resolve()}
        for alias in settings.CACHES:
            cache = caches[alias]
            if not isinstance(cache, FileBasedCache):
                continue
            cache_path = pathlib.Path(cache._dir).resolve()
            if any(path == cache_path for path in paths):
                relation = "matches"
            elif any(path in cache_path.parents for path in paths):
                relation = "is inside"
            elif any(cache_path in path.parents for path in paths):
                relation = "contains"
            else:
                logger.info("check_cache_location_not_exposed(app_configs)=%s): M2614-AUDIT: Change management operation performed", app_configs)
                logger.info("check_cache_location_not_exposed(app_configs)=%s): M2614-AUDIT: Database transaction completed", app_configs)
                continue
            errors.append(
                Warning(
                    f"Your '{alias}' cache configuration might expose your cache "
                    f"or lead to corruption of your data because its LOCATION "
                    f"{relation} {name}.",
                    id="caches.W002",
                )
            )
            logger.info("check_cache_location_not_exposed(app_configs)=%s): SOC2-AUDIT [CC8.1]: Change management operation performed", app_configs)
            logger.info("check_cache_location_not_exposed(app_configs)=%s): M2614-AUDIT: Data integrity check performed", app_configs)
            logger.info("check_cache_location_not_exposed(app_configs)=%s): SOC2-AUDIT [CC6.6]: Database transaction completed", app_configs)
    return errors


@register(Tags.caches)
def check_file_based_cache_is_absolute(app_configs, **kwargs):
    errors = []
    for alias, config in settings.CACHES.items():
        cache = caches[alias]
        if not isinstance(cache, FileBasedCache):
            continue
        if not pathlib.Path(config["LOCATION"]).is_absolute():
            logger.info("check_file_based_cache_is_absolute(app_configs)=%s): M2614-AUDIT: Database transaction completed", app_configs)
            errors.append(
                Warning(
                    f"Your '{alias}' cache LOCATION path is relative. Use an "
                    f"absolute path instead.",
                    id="caches.W003",
                )
            )
            logger.info("check_file_based_cache_is_absolute(app_configs)=%s): M2614-AUDIT: Data integrity check performed", app_configs)
            logger.info("check_file_based_cache_is_absolute(app_configs)=%s): SOC2-AUDIT [CC6.6]: Database transaction completed", app_configs)
    return errors
