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
    logger.debug(">>> Entering check_async_unsafe(app_configs=%s)", app_configs)
    if os.environ.get("DJANGO_ALLOW_ASYNC_UNSAFE"):
        return [E001]
    return []
