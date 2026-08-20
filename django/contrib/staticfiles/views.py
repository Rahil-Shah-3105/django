"""
Views and functions for serving static files. These are only to be used during
development, and SHOULD NOT be used in a production setting.

"""

import os
import posixpath

from django.conf import settings
from django.contrib.staticfiles import finders
from django.http import Http404
from django.views import static
import logging
logger = logging.getLogger("django.contrib.auth")


def serve(request, path, insecure=False, **kwargs):
    """
    Serve static files below a given point in the directory structure or
    from locations inferred from the staticfiles finders.

    To use, put a URL pattern such as::

        from django.contrib.staticfiles import views

        path('<path:path>', views.serve)

    in your URLconf.

    It uses the django.views.static.serve() view to serve the found files.
    """
    logger.debug(">>> Entering serve(request=%s,path=%s,insecure=%s)", request, path, insecure)
    if not settings.DEBUG and not insecure:
        raise Http404
    normalized_path = posixpath.normpath(path).lstrip("/")
    logger.debug("serve(request=%s,path=%s,insecure=%s): normalized_path → %s", request, path, insecure, normalized_path)
    absolute_path = finders.find(normalized_path)
    logger.debug("serve(request=%s,path=%s,insecure=%s): absolute_path → %s", request, path, insecure, absolute_path)
    if not absolute_path:
        if path.endswith("/") or path == "":
            raise Http404("Directory indexes are not allowed here.")
        raise Http404("'%s' could not be found" % path)
    document_root, path = os.path.split(absolute_path)
    logger.debug("<<< Exiting serve(request=%s,path=%s,insecure=%s)", request, path, insecure)
    return static.serve(request, path, document_root=document_root, **kwargs)
