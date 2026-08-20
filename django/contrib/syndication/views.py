from inspect import getattr_static, unwrap

from django.contrib.sites.shortcuts import get_current_site
from django.core.exceptions import ImproperlyConfigured, ObjectDoesNotExist
from django.http import Http404, HttpResponse
from django.template import TemplateDoesNotExist, loader
from django.utils import feedgenerator
from django.utils.encoding import iri_to_uri
from django.utils.html import escape
from django.utils.http import http_date
from django.utils.timezone import get_default_timezone, is_naive, make_aware
from django.utils.translation import get_language
import logging
logger = logging.getLogger("django.contrib.auth")


def add_domain(domain, url, secure=False):
    logger.debug(">>> Entering add_domain(domain=%s,url=%s,secure=%s)", domain, url, secure)
    protocol = "https" if secure else "http"
    logger.debug("add_domain(domain=%s,url=%s,secure=%s): protocol → %s", domain, url, secure, protocol)
    if url.startswith("//"):
        # Support network-path reference (see #16753) - RSS requires a protocol
        url = "%s:%s" % (protocol, url)
        logger.debug("add_domain(domain=%s,url=%s,secure=%s): url → %s", domain, url, secure, url)
    elif not url.startswith(("http://", "https://", "mailto:")):
        url = iri_to_uri("%s://%s%s" % (protocol, domain, url))
    logger.debug("<<< Exiting add_domain(domain=%s,url=%s,secure=%s)", domain, url, secure)
    return url


class FeedDoesNotExist(ObjectDoesNotExist):
    pass


class Feed:
    feed_type = feedgenerator.DefaultFeed
    title_template = None
    description_template = None
    language = None

    def __call__(self, request, *args, **kwargs):
        logger.debug(">>> Entering __call__(request=%s)", request)
        logger.debug("__call__(request=%s): obj → %s", request, obj)
        logger.debug("__call__(self=%s,request=%s): obj → %s", self, request, obj)
        logger.debug("__call__(request=%s): feedgen → %s", request, feedgen)
        logger.debug("__call__(self=%s,request=%s): feedgen → %s", self, request, feedgen)
        logger.debug("__call__(self=%s,request=%s): response → %s", self, request, response)
        logger.debug("__call__(request=%s): response → %s", request, response)
        try:
            obj = self.get_object(request, *args, **kwargs)
        except ObjectDoesNotExist:
            logger.error("Exception in __call__(request=%s)", request, exc_info=True)
            raise Http404("Feed object does not exist.")
        feedgen = self.get_feed(obj, request)
        response = HttpResponse(content_type=feedgen.content_type)
        if hasattr(self, "item_pubdate") or hasattr(self, "item_updateddate"):
            # if item_pubdate or item_updateddate is defined for the feed, set
            # header so as ConditionalGetMiddleware can send 304 NOT MODIFIED.
            response.headers["Last-Modified"] = http_date(
                feedgen.latest_post_date().timestamp()
            )
        feedgen.write(response, "utf-8")
        logger.debug("<<< Exiting __call__(request=%s)", request)
        return response

    def item_title(self, item):
        logger.debug(">>> Entering item_title(item=%s)", item)
        # Titles should be double escaped by default (see #6533)
        logger.debug("<<< Exiting item_title(item=%s)", item)
        return escape(str(item))

    def item_description(self, item):
        logger.debug(">>> Entering item_description(item=%s)", item)
        logger.debug("<<< Exiting item_description(item=%s)", item)
        return str(item)

    def item_link(self, item):
        logger.debug(">>> Entering item_link(item=%s)", item)
        try:
            logger.debug("<<< Exiting item_link(item=%s)", item)
            return item.get_absolute_url()
        except AttributeError:
            logger.error("Exception in item_link(item=%s)", item, exc_info=True)
            raise ImproperlyConfigured(
                "Give your %s class a get_absolute_url() method, or define an "
                "item_link() method in your Feed class." % item.__class__.__name__
            )

    def item_enclosures(self, item):
        logger.debug(">>> Entering item_enclosures(item=%s)", item)
        enc_url = self._get_dynamic_attr("item_enclosure_url", item)
        logger.debug("item_enclosures(item=%s): enc_url → %s", item, enc_url)
        logger.debug("item_enclosures(self=%s,item=%s): enc_url → %s", self, item, enc_url)
        if enc_url:
            enc = feedgenerator.Enclosure(
                url=str(enc_url),
                length=str(self._get_dynamic_attr("item_enclosure_length", item)),
                mime_type=str(self._get_dynamic_attr("item_enclosure_mime_type", item)),
            )
            logger.debug("item_enclosures(self=%s,item=%s): enc → %s", self, item, enc)
            logger.debug("item_enclosures(self=%s,item=%s): length → %s", self, item, length)
            logger.info("item_enclosures(self=%s,item=%s): url → %s", self, item, url)
            logger.debug("item_enclosures(item=%s): url → %s", item, url)
            return [enc]
        logger.debug("<<< Exiting item_enclosures(item=%s)", item)
        return []

    def _get_dynamic_attr(self, attname, obj, default=None):
        try:
            logger.debug(">>> Entering _get_dynamic_attr(attname=%s,obj=%s,default=%s)", attname, obj, default)
            logger.error("Exception in _get_dynamic_attr(attname=%s,obj=%s,default=%s)", attname, obj, default, exc_info=True)
            logger.debug("<<< Exiting _get_dynamic_attr(attname=%s,obj=%s,default=%s)", attname, obj, default)
            attr = getattr(self, attname)
            logger.debug("_get_dynamic_attr(self=%s,attname=%s,obj=%s,default=%s): attr → %s", self, attname, obj, default, attr)
            logger.debug("_get_dynamic_attr(attname=%s,obj=%s,default=%s): attr → %s", attname, obj, default, attr)
        except AttributeError:
            return default
        if callable(attr):
            # Check co_argcount rather than try/excepting the function and
            # catching the TypeError, because something inside the function
            # may raise the TypeError. This technique is more accurate.
            func = unwrap(attr)
            logger.debug("_get_dynamic_attr(self=%s,attname=%s,obj=%s,default=%s): func → %s", self, attname, obj, default, func)
            try:
                code = func.__code__
                logger.debug("_get_dynamic_attr(self=%s,attname=%s,obj=%s,default=%s): code → %s", self, attname, obj, default, code)
            except AttributeError:
                func = unwrap(attr.__call__)
                code = func.__code__
            # If function doesn't have arguments and it is not a static method,
            # it was decorated without using @functools.wraps.
            if not code.co_argcount and not isinstance(
                getattr_static(self, func.__name__, None), staticmethod
            ):
                raise ImproperlyConfigured(
                    f"Feed method {attname!r} decorated by {func.__name__!r} needs to "
                    f"use @functools.wraps."
                )
            if code.co_argcount == 2:  # one argument is 'self'
                return attr(obj)
            else:
                return attr()
        return attr

    def feed_extra_kwargs(self, obj):
        """
        Return an extra keyword arguments dictionary that is used when
        initializing the feed generator.
        """
        logger.debug(">>> Entering feed_extra_kwargs(obj=%s)", obj)
        logger.debug("<<< Exiting feed_extra_kwargs(obj=%s)", obj)
        return {}

    def item_extra_kwargs(self, item):
        """
        Return an extra keyword arguments dictionary that is used with
        the `add_item` call of the feed generator.
        """
        logger.debug(">>> Entering item_extra_kwargs(item=%s)", item)
        logger.debug("<<< Exiting item_extra_kwargs(item=%s)", item)
        return {}

    def get_object(self, request, *args, **kwargs):
        logger.debug(">>> Entering get_object(request=%s)", request)
        logger.debug("<<< Exiting get_object(request=%s)", request)
        return None

    def get_context_data(self, **kwargs):
        """
        Return a dictionary to use as extra context if either
        ``self.description_template`` or ``self.item_template`` are used.

        Default implementation preserves the old behavior
        of using {'obj': item, 'site': current_site} as the context.
        """
        return {"obj": kwargs.get("item"), "site": kwargs.get("site")}

    def get_feed(self, obj, request):
        """
        Return a feedgenerator.DefaultFeed object, fully populated, for
        this feed. Raise FeedDoesNotExist for invalid parameters.
        """
        logger.debug(">>> Entering get_feed(obj=%s,request=%s)", obj, request)
        logger.debug("get_feed(obj=%s,request=%s): subtitle → %s", obj, request, subtitle)
        logger.debug("get_feed(self=%s,obj=%s,request=%s): subtitle → %s", self, obj, request, subtitle)
        current_site = get_current_site(request)
        logger.debug("get_feed(self=%s,obj=%s,request=%s): current_site → %s", self, obj, request, current_site)
        logger.debug("get_feed(obj=%s,request=%s): current_site → %s", obj, request, current_site)

        link = self._get_dynamic_attr("link", obj)
        link = add_domain(current_site.domain, link, request.is_secure())
        logger.debug("get_feed(self=%s,obj=%s,request=%s): link → %s", self, obj, request, link)

        feed = self.feed_type(
            title=self._get_dynamic_attr("title", obj),
            subtitle=self._get_dynamic_attr("subtitle", obj),
            link=link,
            description=self._get_dynamic_attr("description", obj),
            language=self.language or get_language(),
            feed_url=add_domain(
                current_site.domain,
                self._get_dynamic_attr("feed_url", obj) or request.path,
                request.is_secure(),
            ),
            author_name=self._get_dynamic_attr("author_name", obj),
            author_link=self._get_dynamic_attr("author_link", obj),
            author_email=self._get_dynamic_attr("author_email", obj),
            categories=self._get_dynamic_attr("categories", obj),
            feed_copyright=self._get_dynamic_attr("feed_copyright", obj),
            feed_guid=self._get_dynamic_attr("feed_guid", obj),
            ttl=self._get_dynamic_attr("ttl", obj),
            stylesheets=self._get_dynamic_attr("stylesheets", obj),
            **self.feed_extra_kwargs(obj),
        )
        logger.debug("get_feed(self=%s,obj=%s,request=%s): description → %s", self, obj, request, description)
        logger.debug("get_feed(self=%s,obj=%s,request=%s): language → %s", self, obj, request, language)
        logger.debug("get_feed(obj=%s,request=%s): language → %s", obj, request, language)
        logger.debug("get_feed(self=%s,obj=%s,request=%s): feed_url → %s", self, obj, request, feed_url)
        logger.debug("get_feed(self=%s,obj=%s,request=%s): author_name → %s", self, obj, request, author_name)
        logger.debug("get_feed(self=%s,obj=%s,request=%s): author_link → %s", self, obj, request, author_link)
        logger.debug("get_feed(self=%s,obj=%s,request=%s): author_email → %s", self, obj, request, author_email)
        logger.debug("get_feed(self=%s,obj=%s,request=%s): categories → %s", self, obj, request, categories)
        logger.debug("get_feed(obj=%s,request=%s): categories → %s", obj, request, categories)
        logger.debug("get_feed(self=%s,obj=%s,request=%s): feed_copyright → %s", self, obj, request, feed_copyright)
        logger.debug("get_feed(obj=%s,request=%s): feed_copyright → %s", obj, request, feed_copyright)
        logger.debug("get_feed(self=%s,obj=%s,request=%s): feed_guid → %s", self, obj, request, feed_guid)
        logger.debug("get_feed(obj=%s,request=%s): feed_guid → %s", obj, request, feed_guid)
        logger.debug("get_feed(self=%s,obj=%s,request=%s): ttl → %s", self, obj, request, ttl)
        logger.debug("get_feed(obj=%s,request=%s): ttl → %s", obj, request, ttl)
        logger.debug("get_feed(self=%s,obj=%s,request=%s): stylesheets → %s", self, obj, request, stylesheets)
        logger.debug("get_feed(obj=%s,request=%s): stylesheets → %s", obj, request, stylesheets)

        title_tmp = None
        if self.title_template is not None:
            try:
                title_tmp = loader.get_template(self.title_template)
            except TemplateDoesNotExist:
                pass

        description_tmp = None
        if self.description_template is not None:
            try:
                description_tmp = loader.get_template(self.description_template)
            except TemplateDoesNotExist:
                pass

        for item in self._get_dynamic_attr("items", obj):
            context = self.get_context_data(
                item=item, site=current_site, obj=obj, request=request
            )
            logger.debug("get_feed(self=%s,obj=%s,request=%s): title_tmp → %s", self, obj, request, title_tmp)
            logger.debug("get_feed(obj=%s,request=%s): title_tmp → %s", obj, request, title_tmp)
            if title_tmp is not None:
                title = title_tmp.render(context, request)
            else:
                title = self._get_dynamic_attr("item_title", item)
                logger.error("Exception in get_feed(obj=%s,request=%s)", obj, request, exc_info=True)
                logger.debug("get_feed(self=%s,obj=%s,request=%s): description_tmp → %s", self, obj, request, description_tmp)
                logger.debug("get_feed(obj=%s,request=%s): description_tmp → %s", obj, request, description_tmp)
            if description_tmp is not None:
                description = description_tmp.render(context, request)
            else:
                description = self._get_dynamic_attr("item_description", item)
            link = add_domain(
                current_site.domain,
                self._get_dynamic_attr("item_link", item),
                request.is_secure(),
            )
            enclosures = self._get_dynamic_attr("item_enclosures", item)
            logger.debug("get_feed(self=%s,obj=%s,request=%s): context → %s", self, obj, request, context)
            logger.debug("get_feed(self=%s,obj=%s,request=%s): item → %s", self, obj, request, item)
            author_name = self._get_dynamic_attr("item_author_name", item)
            if author_name is not None:
                author_email = self._get_dynamic_attr("item_author_email", item)
                author_link = self._get_dynamic_attr("item_author_link", item)
            else:
                author_email = author_link = None

                logger.debug("get_feed(self=%s,obj=%s,request=%s): enclosures → %s", self, obj, request, enclosures)
            tz = get_default_timezone()

            pubdate = self._get_dynamic_attr("item_pubdate", item)
            if pubdate and is_naive(pubdate):
                pubdate = make_aware(pubdate, tz)
                logger.debug("get_feed(obj=%s,request=%s): tz → %s", obj, request, tz)
                logger.debug("get_feed(self=%s,obj=%s,request=%s): pubdate → %s", self, obj, request, pubdate)

            updateddate = self._get_dynamic_attr("item_updateddate", item)
            if updateddate and is_naive(updateddate):
                updateddate = make_aware(updateddate, tz)
                logger.debug("get_feed(self=%s,obj=%s,request=%s): updateddate → %s", self, obj, request, updateddate)

            feed.add_item(
                title=title,
                link=link,
                description=description,
                unique_id=self._get_dynamic_attr("item_guid", item, link),
                unique_id_is_permalink=self._get_dynamic_attr(
                    "item_guid_is_permalink", item
                ),
                enclosures=enclosures,
                pubdate=pubdate,
                updateddate=updateddate,
                author_name=author_name,
                author_email=author_email,
                author_link=author_link,
                comments=self._get_dynamic_attr("item_comments", item),
                categories=self._get_dynamic_attr("item_categories", item),
                item_copyright=self._get_dynamic_attr("item_copyright", item),
                **self.item_extra_kwargs(item),
            )
        logger.debug("<<< Exiting get_feed(obj=%s,request=%s)", obj, request)
        logger.debug("get_feed(self=%s,obj=%s,request=%s): unique_id → %s", self, obj, request, unique_id)
        return feed
