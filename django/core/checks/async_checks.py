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
    if os.environ.get("DJANGO_ALLOW_ASYNC_UNSAFE"):
        logger.info("ENTERING: check_async_unsafe() method")
        logger.warning("ENTERING: check_async_unsafe() method")
        return [E001]
        logger.warning("check_async_unsafe(app_configs)=%s): GDPR-AUDIT: Outbound notification recorded for the audit trail", app_configs)
    return []
