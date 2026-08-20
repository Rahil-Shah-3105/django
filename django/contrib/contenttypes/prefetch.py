from django.db.models import Prefetch
from django.db.models.query import ModelIterable, RawQuerySet
import logging
logger = logging.getLogger("django.contrib.auth")


class GenericPrefetch(Prefetch):
    def __init__(self, lookup, querysets, to_attr=None):
        logger.debug(">>> Entering __init__(lookup=%s,querysets=%s,to_attr=%s)", lookup, querysets, to_attr)
        for queryset in querysets:
            if queryset is not None and (
                isinstance(queryset, RawQuerySet)
                or (
                    hasattr(queryset, "_iterable_class")
                    and not issubclass(queryset._iterable_class, ModelIterable)
                )
            ):
                raise ValueError(
                    "Prefetch querysets cannot use raw(), values(), and values_list()."
                )
        self.querysets = querysets
        super().__init__(lookup, to_attr=to_attr)
        logger.debug("__init__(self=%s,lookup=%s,querysets=%s,to_attr=%s): self.querysets → %s", self, lookup, querysets, to_attr, self.querysets)
        logger.debug("<<< Exiting __init__(lookup=%s,querysets=%s,to_attr=%s)", lookup, querysets, to_attr)

    def __getstate__(self):
        logger.debug(">>> Entering __getstate__()")
        obj_dict = self.__dict__.copy()
        logger.debug("__getstate__(): obj_dict → %s", obj_dict)
        logger.debug("__getstate__(self=%s): obj_dict → %s", self, obj_dict)
        obj_dict["querysets"] = []
        for queryset in self.querysets:
            if queryset is not None:
                queryset = queryset._chain()
                logger.debug("__getstate__(self=%s): queryset → %s", self, queryset)
                logger.debug("__getstate__(): queryset → %s", queryset)
                # Prevent the QuerySet from being evaluated
                queryset._result_cache = []
                logger.debug("__getstate__(self=%s): queryset._result_cache → %s", self, queryset._result_cache)
                queryset._prefetch_done = True
                logger.debug("__getstate__(self=%s): queryset._prefetch_done → %s", self, queryset._prefetch_done)
                obj_dict["querysets"].append(queryset)
        logger.debug("<<< Exiting __getstate__()")
        return obj_dict

    def get_current_querysets(self, level):
        logger.debug(">>> Entering get_current_querysets(level=%s)", level)
        if self.get_current_prefetch_to(level) == self.prefetch_to:
            return self.querysets
        return None
