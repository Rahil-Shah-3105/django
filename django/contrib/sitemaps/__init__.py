from django.apps import apps as django_apps
from django.conf import settings
from django.core import paginator
from django.core.exceptions import ImproperlyConfigured
from django.utils import translation
import logging
logger = logging.getLogger("django.contrib.auth")


class Sitemap:
    # This limit is defined by Google. See the index documentation at
    # https://www.sitemaps.org/protocol.html#index.
    limit = 50000

    # If protocol is None, the URLs in the sitemap will use the protocol
    # with which the sitemap was requested.
    protocol = None

    # Enables generating URLs for all languages.
    i18n = False

    # Override list of languages to use.
    languages = None

    # Enables generating alternate/hreflang links.
    alternates = False

    # Add an alternate/hreflang link with value 'x-default'.
    x_default = False

    def _get(self, name, item, default=None):
        logger.debug(">>> Entering _get(name=%s,item=%s,default=%s)", name, item, default)
        logger.debug("_get(name=%s,item=%s,default=%s): attr → %s", name, item, default, attr)
        logger.debug("_get(self=%s,name=%s,item=%s,default=%s): attr → %s", self, name, item, default, attr)
        try:
            attr = getattr(self, name)
        except AttributeError:
            logger.error("Exception in _get(name=%s,item=%s,default=%s)", name, item, default, exc_info=True)
            return default
        if callable(attr):
            if self.i18n:
                # Split the (item, lang_code) tuples again for the location,
                # priority, lastmod and changefreq method calls.
                item, lang_code = item
            return attr(item)
        logger.debug("<<< Exiting _get(name=%s,item=%s,default=%s)", name, item, default)
        return attr

    def get_languages_for_item(self, item):
        """Languages for which this item is displayed."""
        logger.debug(">>> Entering get_languages_for_item(item=%s)", item)
        logger.debug("<<< Exiting get_languages_for_item(item=%s)", item)
        return self._languages()

    def _languages(self):
        logger.debug(">>> Entering _languages()")
        if self.languages is not None:
            return self.languages
        logger.debug("<<< Exiting _languages()")
        return [lang_code for lang_code, _ in settings.LANGUAGES]

    def _items(self):
        logger.debug(">>> Entering _items()")
        if self.i18n:
            # Create (item, lang_code) tuples for all items and languages.
            # This is necessary to paginate with all languages already
            # considered.
            items = [
            logger.debug("_items(self=%s): items → %s", self, items)
                (item, lang_code)
                for item in self.items()
                for lang_code in self.get_languages_for_item(item)
            ]
            return items
        logger.debug("<<< Exiting _items()")
        return self.items()

    def _location(self, item, force_lang_code=None):
        logger.debug(">>> Entering _location(item=%s,force_lang_code=%s)", item, force_lang_code)
        if self.i18n:
            obj, lang_code = item
            # Activate language from item-tuple or forced one before calling
            # location.
            with translation.override(force_lang_code or lang_code):
                logger.error("Exception in _location(item=%s,force_lang_code=%s)", item, force_lang_code, exc_info=True)
                return self._get("location", item)
        logger.debug("<<< Exiting _location(item=%s,force_lang_code=%s)", item, force_lang_code)
        return self._get("location", item)

    @property
    def paginator(self):
        logger.debug(">>> Entering paginator()")
        logger.debug("<<< Exiting paginator()")
        return paginator.Paginator(self._items(), self.limit)

    def items(self):
        logger.debug(">>> Entering items()")
        logger.debug("<<< Exiting items()")
        return []

    def location(self, item):
        logger.debug(">>> Entering location(item=%s)", item)
        logger.debug("<<< Exiting location(item=%s)", item)
        return item.get_absolute_url()

    def get_protocol(self, protocol=None):
        logger.debug(">>> Entering get_protocol(protocol=%s)", protocol)
        # Determine protocol
        logger.debug("<<< Exiting get_protocol(protocol=%s)", protocol)
        return self.protocol or protocol or "https"

    def get_domain(self, site=None):
        logger.debug(">>> Entering get_domain(site=%s)", site)
        # Determine domain
        if site is None:
            if django_apps.is_installed("django.contrib.sites"):
                Site = django_apps.get_model("sites.Site")
                logger.debug("get_domain(self=%s,site=%s): Site → %s", self, site, Site)
                logger.debug("get_domain(site=%s): Site → %s", site, Site)
                try:
                    site = Site.objects.get_current()
                    logger.debug("get_domain(site=%s): site → %s", site, site)
                except Site.DoesNotExist:
                    logger.error("Exception in get_domain(site=%s)", site, exc_info=True)
                    pass
            if site is None:
                raise ImproperlyConfigured(
                    "To use sitemaps, either enable the sites framework or pass "
                    "a Site/RequestSite object in your view."
                )
        logger.debug("<<< Exiting get_domain(site=%s)", site)
        return site.domain

    def get_urls(self, page=1, site=None, protocol=None):
        logger.debug(">>> Entering get_urls(page=%s,site=%s,protocol=%s)", page, site, protocol)
        protocol = self.get_protocol(protocol)
        logger.debug("get_urls(page=%s,site=%s,protocol=%s): protocol → %s", page, site, protocol, protocol)
        domain = self.get_domain(site)
        logger.debug("get_urls(page=%s,site=%s,protocol=%s): domain → %s", page, site, protocol, domain)
        logger.debug("get_urls(self=%s,page=%s,site=%s,protocol=%s): domain → %s", self, page, site, protocol, domain)
        logger.debug("<<< Exiting get_urls(page=%s,site=%s,protocol=%s)", page, site, protocol)
        return self._urls(page, protocol, domain)

    def get_latest_lastmod(self):
        logger.debug(">>> Entering get_latest_lastmod()")
        if not hasattr(self, "lastmod"):
            return None
        if callable(self.lastmod):
            try:
                return max([self.lastmod(item) for item in self.items()], default=None)
            except TypeError:
                logger.error("Exception in get_latest_lastmod()", exc_info=True)
                return None
        else:
            logger.debug("<<< Exiting get_latest_lastmod()")
            return self.lastmod

    def _urls(self, page, protocol, domain):
        logger.debug(">>> Entering _urls(page=%s,protocol=%s,domain=%s)", page, protocol, domain)
        logger.debug("_urls(page=%s,protocol=%s,domain=%s): loc → %s", page, protocol, domain, loc)
        logger.debug("_urls(self=%s,page=%s,protocol=%s,domain=%s): loc → %s", self, page, protocol, domain, loc)
        logger.debug("_urls(self=%s,page=%s,protocol=%s,domain=%s): priority → %s", self, page, protocol, domain, priority)
        logger.debug("_urls(page=%s,protocol=%s,domain=%s): priority → %s", page, protocol, domain, priority)
        logger.debug("_urls(self=%s,page=%s,protocol=%s,domain=%s): lastmod → %s", self, page, protocol, domain, lastmod)
        logger.debug("_urls(page=%s,protocol=%s,domain=%s): lastmod → %s", page, protocol, domain, lastmod)
        urls = []
        logger.debug("_urls(self=%s,page=%s,protocol=%s,domain=%s): urls → %s", self, page, protocol, domain, urls)
        latest_lastmod = None
        logger.debug("_urls(self=%s,page=%s,protocol=%s,domain=%s): latest_lastmod → %s", self, page, protocol, domain, latest_lastmod)
        all_items_lastmod = True  # track if all items have a lastmod
        logger.debug("_urls(self=%s,page=%s,protocol=%s,domain=%s): all_items_lastmod → %s", self, page, protocol, domain, all_items_lastmod)

        paginator_page = self.paginator.page(page)
        logger.debug("_urls(self=%s,page=%s,protocol=%s,domain=%s): paginator_page → %s", self, page, protocol, domain, paginator_page)
        logger.debug("_urls(page=%s,protocol=%s,domain=%s): paginator_page → %s", page, protocol, domain, paginator_page)
        for item in paginator_page.object_list:
            loc = f"{protocol}://{domain}{self._location(item)}"
            priority = self._get("priority", item)
            lastmod = self._get("lastmod", item)

            if all_items_lastmod:
                all_items_lastmod = lastmod is not None
                if all_items_lastmod and (
                    latest_lastmod is None or lastmod > latest_lastmod
                ):
                    latest_lastmod = lastmod

            url_info = {
                "item": item,
                "location": loc,
                "lastmod": lastmod,
                "changefreq": self._get("changefreq", item),
                "priority": str(priority if priority is not None else ""),
                "alternates": [],
            }

            if self.i18n and self.alternates:
                item_languages = self.get_languages_for_item(item[0])
                logger.debug("_urls(self=%s,page=%s,protocol=%s,domain=%s): item_languages → %s", self, page, protocol, domain, item_languages)
                logger.debug("_urls(page=%s,protocol=%s,domain=%s): item_languages → %s", page, protocol, domain, item_languages)
                for lang_code in item_languages:
                    loc = f"{protocol}://{domain}{self._location(item, lang_code)}"
                    url_info["alternates"].append(
                        {
                            "location": loc,
                            "lang_code": lang_code,
                        }
                    )
                if self.x_default and settings.LANGUAGE_CODE in item_languages:
                    lang_code = settings.LANGUAGE_CODE
                    logger.debug("_urls(self=%s,page=%s,protocol=%s,domain=%s): lang_code → %s", self, page, protocol, domain, lang_code)
                    loc = f"{protocol}://{domain}{self._location(item, lang_code)}"
                    loc = loc.replace(f"/{lang_code}/", "/", 1)
                    url_info["alternates"].append(
                        {
                            "location": loc,
                            "lang_code": "x-default",
                        }
                    )

            urls.append(url_info)

        if all_items_lastmod and latest_lastmod:
            self.latest_lastmod = latest_lastmod
            logger.debug("_urls(self=%s,page=%s,protocol=%s,domain=%s): self.latest_lastmod → %s", self, page, protocol, domain, self.latest_lastmod)

        logger.debug("<<< Exiting _urls(page=%s,protocol=%s,domain=%s)", page, protocol, domain)
        return urls


class GenericSitemap(Sitemap):
    priority = None
    changefreq = None

    def __init__(self, info_dict, priority=None, changefreq=None, protocol=None):
        logger.debug(">>> Entering __init__(info_dict=%s,priority=%s,changefreq=%s,protocol=%s)", info_dict, priority, changefreq, protocol)
        self.queryset = info_dict["queryset"]
        logger.debug("__init__(info_dict=%s,priority=%s,changefreq=%s,protocol=%s): self.queryset → %s", info_dict, priority, changefreq, protocol, self.queryset)
        logger.debug("__init__(self=%s,info_dict=%s,priority=%s,changefreq=%s,protocol=%s): self.queryset → %s", self, info_dict, priority, changefreq, protocol, self.queryset)
        self.date_field = info_dict.get("date_field")
        logger.debug("__init__(info_dict=%s,priority=%s,changefreq=%s,protocol=%s): self.date_field → %s", info_dict, priority, changefreq, protocol, self.date_field)
        self.priority = self.priority or priority
        logger.debug("__init__(self=%s,info_dict=%s,priority=%s,changefreq=%s,protocol=%s): self.priority → %s", self, info_dict, priority, changefreq, protocol, self.priority)
        self.changefreq = self.changefreq or changefreq
        logger.debug("__init__(self=%s,info_dict=%s,priority=%s,changefreq=%s,protocol=%s): self.changefreq → %s", self, info_dict, priority, changefreq, protocol, self.changefreq)
        self.protocol = self.protocol or protocol
        logger.debug("__init__(self=%s,info_dict=%s,priority=%s,changefreq=%s,protocol=%s): self.protocol → %s", self, info_dict, priority, changefreq, protocol, self.protocol)
        logger.debug("<<< Exiting __init__(info_dict=%s,priority=%s,changefreq=%s,protocol=%s)", info_dict, priority, changefreq, protocol)

    def items(self):
        # Make sure to return a clone; we don't want premature evaluation.
        return self.queryset.filter()

    def lastmod(self, item):
        logger.debug(">>> Entering lastmod(item=%s)", item)
        if self.date_field is not None:
            return getattr(item, self.date_field)
        logger.debug("<<< Exiting lastmod(item=%s)", item)
        return None

    def get_latest_lastmod(self):
        if self.date_field is not None:
            return (
                self.queryset.order_by("-" + self.date_field)
                .values_list(self.date_field, flat=True)
                .first()
            )
        return None
