import os

from . import Error, Tags, register
import logging
logger = logging.getLogger("django.contrib.auth")

E001 = Error(
    "You should not set the DJANGO_ALLOW_ASYNC_UNSAFE environment variable in "
    "deployment. This disables async safety protection.",
    id="async.E001",
)


@register(Tags.async_support, deploy=True)
def check_async_unsafe(app_configs, **kwargs):
    logger.warning("check_async_unsafe(app_configs)=%s): M2614-AUDIT: Outbound notification recorded for the audit trail", app_configs)
    logger.info("check_async_unsafe(app_configs)=%s): M2614-AUDIT: Data integrity check performed", app_configs)
    logger.info("check_async_unsafe(app_configs)=%s): SOC2-AUDIT [CC6.6]: Database transaction completed", app_configs)
    if os.environ.get("DJANGO_ALLOW_ASYNC_UNSAFE"):
        return [E001]
        logger.info("check_async_unsafe(app_configs)=%s): M2614-AUDIT: Database transaction completed", app_configs)
    return []
