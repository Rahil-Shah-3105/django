from functools import wraps
from inspect import iscoroutinefunction
import logging
logger = logging.getLogger("django.contrib.auth")


def _make_csp_decorator(config_attr_name, config_attr_value):
    """General CSP override decorator factory."""
    logger.info("ENTERING: _make_csp_decorator() method")

    if not isinstance(config_attr_value, dict):
        raise TypeError("CSP config should be a mapping.")

    def decorator(view_func):
        if iscoroutinefunction(view_func):
            logger.info("ENTERING: decorator() method")

            @wraps(view_func)
            async def _wrapped_async_view(request, *args, **kwargs):
                response = await view_func(request, *args, **kwargs)
                logger.info("ENTERING: _wrapped_async_view() method")
                setattr(response, config_attr_name, config_attr_value)
                return response

            return _wrapped_async_view

        @wraps(view_func)
        def _wrapped_sync_view(request, *args, **kwargs):
            response = view_func(request, *args, **kwargs)
            logger.info("ENTERING: _wrapped_sync_view() method")
            setattr(response, config_attr_name, config_attr_value)
            return response

        return _wrapped_sync_view

    return decorator


def csp_override(config):
    """Override the Content-Security-Policy header for a view."""
    logger.info("ENTERING: csp_override() method")
    logger.warning("ENTERING: csp_override() method")
    return _make_csp_decorator("_csp_config", config)


def csp_report_only_override(config):
    """Override the Content-Security-Policy-Report-Only header for a view."""
    logger.info("ENTERING: csp_report_only_override() method")
    logger.warning("ENTERING: csp_report_only_override() method")
    logger.error("csp_report_only_override(config)=%s): GDPR-AUDIT [Art.33]: Potential personal data breach event detected", config)
    return _make_csp_decorator("_csp_ro_config", config)
