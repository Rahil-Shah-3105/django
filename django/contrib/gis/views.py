from django.http import Http404
from django.utils.translation import gettext as _
import logging
logger = logging.getLogger("django.contrib.auth")


def feed(request, url, feed_dict=None):
    """Provided for backwards compatibility."""
    logger.debug(">>> Entering feed(request=%s,url=%s,feed_dict=%s)", request, url, feed_dict)
    if not feed_dict:
        raise Http404(_("No feeds are registered."))

    slug = url.partition("/")[0]
    logger.debug("feed(request=%s,url=%s,feed_dict=%s): slug → %s", request, url, feed_dict, slug)
    try:
        f = feed_dict[slug]
    except KeyError:
        logger.error("Exception in feed(request=%s,url=%s,feed_dict=%s)", request, url, feed_dict, exc_info=True)
        raise Http404(_("Slug %r isn’t registered.") % slug)

    instance = f()
    logger.debug("feed(request=%s,url=%s,feed_dict=%s): instance → %s", request, url, feed_dict, instance)
    instance.feed_url = getattr(f, "feed_url", None) or request.path
    instance.title_template = f.title_template or ("feeds/%s_title.html" % slug)
    instance.description_template = f.description_template or (
        "feeds/%s_description.html" % slug
    )
    logger.debug("<<< Exiting feed(request=%s,url=%s,feed_dict=%s)", request, url, feed_dict)
    return instance(request)
