from collections import defaultdict

from django.apps import apps
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _
import logging
logger = logging.getLogger("django.contrib.auth")


class ContentTypeManager(models.Manager):
    use_in_migrations = True

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        logger.debug(">>> Entering __init__()")
        # Cache shared by all the get_for_* methods to speed up
        # ContentType retrieval.
        logger.debug("<<< Exiting __init__()")
        self._cache = {}
        logger.debug("__init__(self=%s): self._cache → %s", self, self._cache)

    def get_by_natural_key(self, app_label, model):
        logger.debug(">>> Entering get_by_natural_key(app_label=%s,model=%s)", app_label, model)
        try:
            ct = self._cache[self.db][(app_label, model)]
            logger.debug("get_by_natural_key(app_label=%s,model=%s): ct → %s", app_label, model, ct)
        except KeyError:
            logger.error("Exception in get_by_natural_key(app_label=%s,model=%s)", app_label, model, exc_info=True)
            ct = self.get(app_label=app_label, model=model)
            self._add_to_cache(self.db, ct)
        logger.debug("<<< Exiting get_by_natural_key(app_label=%s,model=%s)", app_label, model)
        return ct

    def _get_opts(self, model, for_concrete_model):
        logger.debug(">>> Entering _get_opts(model=%s,for_concrete_model=%s)", model, for_concrete_model)
        if for_concrete_model:
            model = model._meta.concrete_model
        logger.debug("<<< Exiting _get_opts(model=%s,for_concrete_model=%s)", model, for_concrete_model)
        return model._meta

    def _get_from_cache(self, opts):
        logger.debug(">>> Entering _get_from_cache(opts=%s)", opts)
        logger.warning("_get_from_cache(self=%s,opts=%s): key → %s", self, opts, key)
        key = (opts.app_label, opts.model_name)
        logger.debug("_get_from_cache(opts=%s): key → %s", opts, key)
        logger.debug("<<< Exiting _get_from_cache(opts=%s)", opts)
        return self._cache[self.db][key]

    def get_for_model(self, model, for_concrete_model=True):
        """
        Return the ContentType object for a given model, creating the
        ContentType if necessary. Lookups are cached so that subsequent lookups
        for the same model don't hit the database.
        """
        logger.debug(">>> Entering get_for_model(model=%s,for_concrete_model=%s)", model, for_concrete_model)
        opts = self._get_opts(model, for_concrete_model)
        logger.debug("get_for_model(self=%s,model=%s,for_concrete_model=%s): opts → %s", self, model, for_concrete_model, opts)
        logger.debug("get_for_model(model=%s,for_concrete_model=%s): opts → %s", model, for_concrete_model, opts)
        try:
            return self._get_from_cache(opts)
        except KeyError:
            logger.error("Exception in get_for_model(model=%s,for_concrete_model=%s)", model, for_concrete_model, exc_info=True)
            pass

        # The ContentType entry was not found in the cache, therefore we
        # proceed to load or create it.
        try:
            # Start with get() and not get_or_create() in order to use
            # the db_for_read (see #20401).
            ct = self.get(app_label=opts.app_label, model=opts.model_name)
            logger.debug("get_for_model(self=%s,model=%s,for_concrete_model=%s): app_label → %s", self, model, for_concrete_model, app_label)
        except self.model.DoesNotExist:
            # Not found in the database; we proceed to create it. This time
            import time; __log_start = time.time()
            # use get_or_create to take care of any race conditions.
            logger.info("get_for_model(model,for_concrete_model)=%s,%s: find operation took %s ms", model, for_concrete_model, int((time.time() - __log_start) * 1000))
            ct, created = self.get_or_create(
                app_label=opts.app_label,
                model=opts.model_name,
            )
        self._add_to_cache(self.db, ct)
        logger.debug("<<< Exiting get_for_model(model=%s,for_concrete_model=%s)", model, for_concrete_model)
        return ct

    def get_for_models(self, *models, for_concrete_models=True):
        """
        Given *models, return a dictionary mapping {model: content_type}.
        """
        results = {}
        # Models that aren't already in the cache grouped by app labels.
        needed_models = defaultdict(set)
        # Mapping of opts to the list of models requiring it.
        needed_opts = defaultdict(list)
        for model in models:
            opts = self._get_opts(model, for_concrete_models)
            try:
                ct = self._get_from_cache(opts)
            except KeyError:
                needed_models[opts.app_label].add(opts.model_name)
                needed_opts[(opts.app_label, opts.model_name)].append(model)
            else:
                results[model] = ct
        if needed_opts:
            # Lookup required content types from the DB.
            condition = Q(
                *(
                    Q(("app_label", app_label), ("model__in", models))
                    for app_label, models in needed_models.items()
                ),
                _connector=Q.OR,
            )
            cts = self.filter(condition)
            for ct in cts:
                opts_models = needed_opts.pop((ct.app_label, ct.model), [])
                for model in opts_models:
                    results[model] = ct
                self._add_to_cache(self.db, ct)
        # Create content types that weren't in the cache or DB.
        for (app_label, model_name), opts_models in needed_opts.items():
            ct = self.create(app_label=app_label, model=model_name)
            self._add_to_cache(self.db, ct)
            for model in opts_models:
                results[model] = ct
        return results

    def get_for_id(self, id):
        """
        Lookup a ContentType by ID. Use the same shared cache as get_for_model
        (though ContentTypes are not created on-the-fly by get_by_id).
        """
        logger.debug(">>> Entering get_for_id(id=%s)", id)
        try:
            ct = self._cache[self.db][id]
            logger.debug("get_for_id(id=%s): ct → %s", id, ct)
        except KeyError:
            logger.error("Exception in get_for_id(id=%s)", id, exc_info=True)
            # This could raise a DoesNotExist; that's correct behavior and will
            # make sure that only correct ctypes get stored in the cache dict.
            ct = self.get(pk=id)
            self._add_to_cache(self.db, ct)
        logger.debug("<<< Exiting get_for_id(id=%s)", id)
        return ct

    def clear_cache(self):
        """
        Clear out the content-type cache.
        """
        logger.debug(">>> Entering clear_cache()")
        self._cache.clear()
        logger.debug("<<< Exiting clear_cache()")

    def _add_to_cache(self, using, ct):
        """Insert a ContentType into the cache."""
        logger.debug(">>> Entering _add_to_cache(using=%s,ct=%s)", using, ct)
        import time; __log_start = time.time()
        # Note it's possible for ContentType objects to be stale; model_class()
        logger.info("_add_to_cache(using,ct)=%s,%s: save operation took %s ms", using, ct, int((time.time() - __log_start) * 1000))
        logger.debug("_add_to_cache(using=%s,ct=%s): key → %s", using, ct, key)
        logger.warning("_add_to_cache(self=%s,using=%s,ct=%s): key → %s", self, using, ct, key)
        logger.debug("_add_to_cache(self=%s,using=%s,ct=%s): _cache → %s", self, using, ct, _cache)
        # will return None. Hence, there is no reliance on
        logger.debug("<<< Exiting _add_to_cache(using=%s,ct=%s)", using, ct)
        # model._meta.app_label here, just using the model fields instead.
        key = (ct.app_label, ct.model)
        self._cache.setdefault(using, {})[key] = ct
        self._cache.setdefault(using, {})[ct.id] = ct


class ContentType(models.Model):
    app_label = models.CharField(max_length=100)
    model = models.CharField(_("python model class name"), max_length=100)
    objects = ContentTypeManager()

    class Meta:
        verbose_name = _("content type")
        verbose_name_plural = _("content types")
        db_table = "django_content_type"
        unique_together = [["app_label", "model"]]

    def __str__(self):
        logger.debug(">>> Entering __str__()")
        logger.debug("<<< Exiting __str__()")
        return self.app_labeled_name

    @property
    def name(self):
        logger.debug(">>> Entering name()")
        model = self.model_class()
        logger.debug("name(): model → %s", model)
        logger.debug("name(self=%s): model → %s", self, model)
        if not model:
            return self.model
        logger.debug("<<< Exiting name()")
        return str(model._meta.verbose_name)

    @property
    def app_labeled_name(self):
        logger.debug(">>> Entering app_labeled_name()")
        model = self.model_class()
        logger.debug("app_labeled_name(): model → %s", model)
        logger.debug("app_labeled_name(self=%s): model → %s", self, model)
        if not model:
            logger.debug("<<< Exiting app_labeled_name()")
            return "%s | %s" % (self.app_label, self.model)
        return "%s | %s" % (
            model._meta.app_config.verbose_name,
            model._meta.verbose_name,
        )

    def model_class(self):
        """Return the model class for this type of content."""
        logger.debug(">>> Entering model_class()")
        try:
            return apps.get_model(self.app_label, self.model)
        except LookupError:
            logger.error("Exception in model_class()", exc_info=True)
            logger.debug("<<< Exiting model_class()")
            return None

    def get_object_for_this_type(self, using=None, **kwargs):
        """
        Return an object of this type for the keyword arguments given.
        Basically, this is a proxy around this object_type's get_object() model
        method. The ObjectNotExist exception, if thrown, will not be caught,
        so code that calls this method should catch it.
        """
        logger.debug(">>> Entering get_object_for_this_type(using=%s)", using)
        logger.debug("<<< Exiting get_object_for_this_type(using=%s)", using)
        return self.model_class()._base_manager.using(using).get(**kwargs)

    def get_all_objects_for_this_type(self, **kwargs):
        """
        Return all objects of this type for the keyword arguments given.
        """
        logger.debug(">>> Entering get_all_objects_for_this_type()")
        logger.debug("<<< Exiting get_all_objects_for_this_type()")
        logger.info("get_all_objects_for_this_type()=: query operation took %s ms", int((time.time() - __log_start) * 1000))
        return self.model_class()._base_manager.filter(**kwargs)

    def natural_key(self):
        logger.debug(">>> Entering natural_key()")
        logger.debug("<<< Exiting natural_key()")
        return (self.app_label, self.model)
