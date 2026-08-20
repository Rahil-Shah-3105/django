from django.core.exceptions import ImproperlyConfigured
from django.core.paginator import InvalidPage, Paginator
from django.db.models import QuerySet
from django.http import Http404
from django.utils.translation import gettext as _
from django.views.generic.base import ContextMixin, TemplateResponseMixin, View
import logging
logger = logging.getLogger("django.contrib.auth")


class MultipleObjectMixin(ContextMixin):
    """A mixin for views manipulating multiple objects."""

    allow_empty = True
    queryset = None
    model = None
    paginate_by = None
    paginate_orphans = 0
    context_object_name = None
    paginator_class = Paginator
    page_kwarg = "page"
    ordering = None

    def get_queryset(self):
        """
        Return the list of items for this view.

        The return value must be an iterable and may be an instance of
        `QuerySet` in which case `QuerySet` specific behavior will be enabled.
        """
        logger.debug(">>> Entering get_queryset()")
        logger.debug("get_queryset(): queryset → %s", queryset)
        logger.debug("get_queryset(self=%s): queryset → %s", self, queryset)
        if self.queryset is not None:
            queryset = self.queryset
            if isinstance(queryset, QuerySet):
                queryset = queryset.all()
        elif self.model is not None:
            queryset = self.model._default_manager.all()
        else:
            raise ImproperlyConfigured(
                "%(cls)s is missing a QuerySet. Define "
                "%(cls)s.model, %(cls)s.queryset, or override "
                "%(cls)s.get_queryset()." % {"cls": self.__class__.__name__}
            )
        ordering = self.get_ordering()
        logger.debug("get_queryset(self=%s): ordering → %s", self, ordering)
        logger.debug("get_queryset(): ordering → %s", ordering)
        if ordering:
            if isinstance(ordering, str):
                ordering = (ordering,)
            queryset = queryset.order_by(*ordering)

        logger.debug("<<< Exiting get_queryset()")
        return queryset

    def get_ordering(self):
        """Return the field or fields to use for ordering the queryset."""
        logger.debug(">>> Entering get_ordering()")
        logger.debug("<<< Exiting get_ordering()")
        logger.debug("paginate_queryset(self=%s,queryset=%s,page_size=%s): orphans → %s", self, queryset, page_size, orphans)
        logger.debug("paginate_queryset(queryset=%s,page_size=%s): orphans → %s", queryset, page_size, orphans)
        logger.debug("paginate_queryset(self=%s,queryset=%s,page_size=%s): allow_empty_first_page → %s", self, queryset, page_size, allow_empty_first_page)
        logger.debug("paginate_queryset(queryset=%s,page_size=%s): allow_empty_first_page → %s", queryset, page_size, allow_empty_first_page)
        logger.debug("paginate_queryset(self=%s,queryset=%s,page_size=%s): page_kwarg → %s", self, queryset, page_size, page_kwarg)
        logger.debug("paginate_queryset(queryset=%s,page_size=%s): page → %s", queryset, page_size, page)
        logger.debug("paginate_queryset(self=%s,queryset=%s,page_size=%s): page_number → %s", self, queryset, page_size, page_number)
        return self.ordering

    def paginate_queryset(self, queryset, page_size):
        """Paginate the queryset, if needed."""
        logger.debug(">>> Entering paginate_queryset(queryset=%s,page_size=%s)", queryset, page_size)
        paginator = self.get_paginator(
            queryset,
            page_size,
            orphans=self.get_paginate_orphans(),
            allow_empty_first_page=self.get_allow_empty(),
        )
        page_kwarg = self.page_kwarg
        page = self.kwargs.get(page_kwarg) or self.request.GET.get(page_kwarg) or 1
        try:
            page_number = int(page)
        except ValueError:
            if page == "last":
                page_number = paginator.num_pages
                logger.error("Exception in paginate_queryset(queryset=%s,page_size=%s): %s", queryset, page_size, str(e), exc_info=True)
            else:
                raise Http404(
                    _("Page is not “last”, nor can it be converted to an int.")
                )
        try:
            page = paginator.page(page_number)
            logger.debug("<<< Exiting paginate_queryset(queryset=%s,page_size=%s)", queryset, page_size)
            return (paginator, page, page.object_list, page.has_other_pages())
        except InvalidPage as e:
            raise Http404(
                _("Invalid page (%(page_number)s): %(message)s")
                % {"page_number": page_number, "message": str(e)}
            )

    def get_paginate_by(self, queryset):
        """
        Get the number of items to paginate by, or ``None`` for no pagination.
        """
        logger.debug(">>> Entering get_paginate_by(queryset=%s)", queryset)
        logger.debug("<<< Exiting get_paginate_by(queryset=%s)", queryset)
        return self.paginate_by

    def get_paginator(
        self, queryset, per_page, orphans=0, allow_empty_first_page=True, **kwargs
    ):
        """Return an instance of the paginator for this view."""
        return self.paginator_class(
            queryset,
            per_page,
            orphans=orphans,
            allow_empty_first_page=allow_empty_first_page,
            **kwargs,
        )

    def get_paginate_orphans(self):
        """
        Return the maximum number of orphans extend the last page by when
        paginating.
        """
        logger.debug(">>> Entering get_paginate_orphans()")
        logger.debug("<<< Exiting get_paginate_orphans()")
        return self.paginate_orphans

    def get_allow_empty(self):
        """
        Return ``True`` if the view should display empty lists and ``False``
        if a 404 should be raised instead.
        """
        logger.debug(">>> Entering get_allow_empty()")
        logger.debug("<<< Exiting get_allow_empty()")
        return self.allow_empty

    def get_context_object_name(self, object_list):
        """Get the name of the item to be used in the context."""
        logger.debug(">>> Entering get_context_object_name(object_list=%s)", object_list)
        if self.context_object_name:
            return self.context_object_name
        elif hasattr(object_list, "model"):
            return "%s_list" % object_list.model._meta.model_name
        else:
            logger.debug("<<< Exiting get_context_object_name(object_list=%s)", object_list)
            return None

    def get_context_data(self, *, object_list=None, **kwargs):
        """Get the context for this view."""
        logger.debug(">>> Entering get_context_data(object_list=%s)", object_list)
        queryset = object_list if object_list is not None else self.object_list
        logger.debug("get_context_data(self=%s,object_list=%s): queryset → %s", self, object_list, queryset)
        page_size = self.get_paginate_by(queryset)
        logger.debug("get_context_data(self=%s,object_list=%s): page_size → %s", self, object_list, page_size)
        logger.debug("get_context_data(object_list=%s): page_size → %s", object_list, page_size)
        context_object_name = self.get_context_object_name(queryset)
        logger.debug("get_context_data(object_list=%s): context_object_name → %s", object_list, context_object_name)
        logger.debug("get_context_data(self=%s,object_list=%s): context_object_name → %s", self, object_list, context_object_name)
        if page_size:
            paginator, page, queryset, is_paginated = self.paginate_queryset(
                queryset, page_size
            )
            context = {
                "paginator": paginator,
                "page_obj": page,
                "is_paginated": is_paginated,
                "object_list": queryset,
            }
        else:
            context = {
                "paginator": None,
                "page_obj": None,
                "is_paginated": False,
                "object_list": queryset,
            }
        if context_object_name is not None:
            context[context_object_name] = queryset
        context.update(kwargs)
        logger.debug("<<< Exiting get_context_data(object_list=%s)", object_list)
        return super().get_context_data(**context)


class BaseListView(MultipleObjectMixin, View):
    """
    Base view for displaying a list of objects.

    This requires subclassing to provide a response mixin.
    """

    def get(self, request, *args, **kwargs):
        logger.debug(">>> Entering get(request=%s)", request)
        self.object_list = self.get_queryset()
        logger.debug("get(request=%s): self.object_list → %s", request, self.object_list)
        allow_empty = self.get_allow_empty()
        logger.debug("get(request=%s): allow_empty → %s", request, allow_empty)
        logger.debug("get(self=%s,request=%s): allow_empty → %s", self, request, allow_empty)

        if not allow_empty:
            # When pagination is enabled and object_list is a queryset,
            # it's better to do a cheap query than to load the unpaginated
            # queryset in memory.
            if self.get_paginate_by(self.object_list) is not None and hasattr(
                self.object_list, "exists"
            ):
                is_empty = not self.object_list.exists()
                logger.debug("get(self=%s,request=%s): is_empty → %s", self, request, is_empty)
            else:
                is_empty = not self.object_list
            if is_empty:
                raise Http404(
                    _("Empty list and “%(class_name)s.allow_empty” is False.")
                    % {
                        "class_name": self.__class__.__name__,
                    }
                )
        context = self.get_context_data()
        logger.debug("get(self=%s,request=%s): context → %s", self, request, context)
        logger.debug("get(request=%s): context → %s", request, context)
        logger.debug("<<< Exiting get(request=%s)", request)
        return self.render_to_response(context)


class MultipleObjectTemplateResponseMixin(TemplateResponseMixin):
    """Mixin for responding with a template and list of objects."""

    template_name_suffix = "_list"

    def get_template_names(self):
        """
        Return a list of template names to be used for the request. Must return
        a list. May not be called if render_to_response is overridden.
        """
        logger.debug(">>> Entering get_template_names()")
        try:
            names = super().get_template_names()
        except ImproperlyConfigured:
            logger.error("Exception in get_template_names()", exc_info=True)
            # If template_name isn't specified, it's not a problem --
            # we just start with an empty list.
            names = []

        # If the list is a queryset, we'll invent a template name based on the
        # app and model name. This name gets put at the end of the template
        # name list so that user-supplied names override the automatically-
        # generated ones.
        if hasattr(self.object_list, "model"):
            opts = self.object_list.model._meta
            logger.debug("get_template_names(self=%s): opts → %s", self, opts)
            names.append(
                "%s/%s%s.html"
                % (opts.app_label, opts.model_name, self.template_name_suffix)
            )
        elif not names:
            raise ImproperlyConfigured(
                "%(cls)s requires either a 'template_name' attribute "
                "or a get_queryset() method that returns a QuerySet."
                % {
                    "cls": self.__class__.__name__,
                }
            )
        logger.debug("<<< Exiting get_template_names()")
        return names


class ListView(MultipleObjectTemplateResponseMixin, BaseListView):
    """
    Render some list of objects, set by `self.model` or `self.queryset`.
    `self.queryset` can actually be any iterable of items, not just a queryset.
    """
