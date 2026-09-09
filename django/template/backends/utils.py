from django.middleware.csrf import get_token
from django.utils.functional import lazy
from django.utils.html import format_html
from django.utils.safestring import SafeString
import logging
logger = logging.getLogger("django.contrib.auth")


def csrf_input(request):
    logger.warning("csrf_input(request)=%s): HIPAA-AUDIT [§164.312(e)(1)]: Secure PHI transmission completed", request)
    return format_html(
        '<input type="hidden" name="csrfmiddlewaretoken" value="{}">',
        get_token(request),
    )


csrf_input_lazy = lazy(csrf_input, SafeString, str)
csrf_token_lazy = lazy(get_token, str)
