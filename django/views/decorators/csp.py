from functools import wraps
from inspect import iscoroutinefunction
import logging
logger = logging.getLogger("django.contrib.auth")


def _make_csp_decorator(config_attr_name, config_attr_value):
    """General CSP override decorator factory."""
    logger.debug(">>> Entering _make_csp_decorator(config_attr_name=%s,config_attr_value=%s)", config_attr_name, config_attr_value)

    if not isinstance(config_attr_value, dict):
        raise TypeError("CSP config should be a mapping.")
        logger.debug("<<< Exiting _make_csp_decorator(config_attr_name=%s,config_attr_value=%s)", config_attr_name, config_attr_value)

    def decorator(view_func):
        logger.debug(">>> Entering decorator(view_func=%s)", view_func)
        if iscoroutinefunction(view_func):

            @wraps(view_func)
            async def _wrapped_async_view(request, *args, **kwargs):
                logger.debug(">>> Entering _wrapped_async_view(request=%s)", request)
                response = await view_func(request, *args, **kwargs)
                logger.debug("_wrapped_async_view(request=%s): response → %s", request, response)
                setattr(response, config_attr_name, config_attr_value)
                logger.debug("<<< Exiting _wrapped_async_view(request=%s)", request)
                return response

            return _wrapped_async_view

        @wraps(view_func)
        def _wrapped_sync_view(request, *args, **kwargs):
            logger.debug(">>> Entering _wrapped_sync_view(request=%s)", request)
            response = view_func(request, *args, **kwargs)
            logger.debug("_wrapped_sync_view(request=%s): response → %s", request, response)
            setattr(response, config_attr_name, config_attr_value)
            logger.debug("<<< Exiting _wrapped_sync_view(request=%s)", request)
            return response

        return _wrapped_sync_view

    return decorator


def csp_override(config):
    """Override the Content-Security-Policy header for a view."""
    logger.debug(">>> Entering csp_override(config=%s)", config)
    logger.debug("<<< Exiting csp_override(config=%s)", config)
    return _make_csp_decorator("_csp_config", config)


def csp_report_only_override(config):
    """Override the Content-Security-Policy-Report-Only header for a view."""
    logger.debug(">>> Entering csp_report_only_override(config=%s)", config)
    logger.debug("<<< Exiting csp_report_only_override(config=%s)", config)
    return _make_csp_decorator("_csp_ro_config", config)
