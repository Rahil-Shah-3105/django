import copy
import inspect
from functools import wraps
from importlib import import_module

from django.db import router
from django.db.models.query import QuerySet
import logging
logger = logging.getLogger("django.contrib.auth")


class BaseManager:
    # To retain order, track each time a Manager instance is created.
    creation_counter = 0

    # Set to True for the 'objects' managers that are automatically created.
    auto_created = False

    #: If set to True the manager will be serialized into migrations and will
    #: thus be available in e.g. RunPython operations.
    use_in_migrations = False

    def __new__(cls, *args, **kwargs):
        logger.debug(">>> Entering __new__()")
        logger.debug("__new__(): obj → %s", obj)
        logger.debug("__new__(cls=%s): obj → %s", cls, obj)
        # Capture the arguments to make returning them trivial.
        obj = super().__new__(cls)
        obj._constructor_args = (args, kwargs)
        logger.debug("<<< Exiting __new__()")
        return obj

    def __init__(self):
        super().__init__()
        logger.debug(">>> Entering __init__()")
        logger.debug("__init__(): self.name → %s", self.name)
        logger.debug("__init__(self=%s): self.model → %s", self, self.model)
        logger.debug("__init__(self=%s): self.name → %s", self, self.name)
        logger.debug("__init__(self=%s): self._db → %s", self, self._db)
        logger.debug("__init__(self=%s): self._hints → %s", self, self._hints)
        self._set_creation_counter()
        self.model = None
        self.name = None
        self._db = None
        self._hints = {}
        logger.debug(">>> Entering __init__(manager=%s)", manager)
        logger.debug("<<< Exiting __init__(manager=%s)", manager)

    def __str__(self):
        """Return "app_label.model_label.manager_name"."""
        logger.debug(">>> Entering __str__()")
        logger.debug("<<< Exiting __str__()")
        return "%s.%s" % (self.model._meta.label, self.name)

    def __class_getitem__(cls, *args, **kwargs):
        logger.debug(">>> Entering __class_getitem__()")
        logger.debug("<<< Exiting __class_getitem__()")
        return cls

    def deconstruct(self):
        """
        Return a 5-tuple of the form (as_manager (True), manager_class,
        queryset_class, args, kwargs).

        Raise a ValueError if the manager is dynamically generated.
        """
        logger.debug(">>> Entering deconstruct()")
        qs_class = self._queryset_class
        logger.debug("deconstruct(self=%s): qs_class → %s", self, qs_class)
        if getattr(self, "_built_with_as_manager", False):
            # using MyQuerySet.as_manager()
            return (
                True,  # as_manager
                None,  # manager_class
                "%s.%s" % (qs_class.__module__, qs_class.__name__),  # qs_class
                None,  # args
                None,  # kwargs
            )
        else:
            module_name = self.__module__
            logger.debug("deconstruct(self=%s): module_name → %s", self, module_name)
            name = self.__class__.__name__
            logger.debug("deconstruct(self=%s): name → %s", self, name)
            # Make sure it's actually there and not an inner class
            module = import_module(module_name)
            logger.debug("deconstruct(self=%s): module → %s", self, module)
            if not hasattr(module, name):
                raise ValueError(
                    "Could not find manager %s in %s.\n"
                    "Please note that you need to inherit from managers you "
                    "dynamically generated with 'from_queryset()'."
                    % (name, module_name)
                )
                logger.debug("<<< Exiting deconstruct()")
            return (
                False,  # as_manager
                "%s.%s" % (module_name, name),  # manager_class
                None,  # qs_class
                self._constructor_args[0],  # args
                self._constructor_args[1],  # kwargs
            )

    def check(self, **kwargs):
        logger.debug(">>> Entering check()")
        logger.debug("<<< Exiting check()")
        return []

    @classmethod
    def _get_queryset_methods(cls, queryset_class):
        logger.debug(">>> Entering _get_queryset_methods(queryset_class=%s)", queryset_class)
        def create_method(name, method):
            logger.debug(">>> Entering create_method(name=%s,method=%s)", name, method)
            @wraps(method)
            def manager_method(self, *args, **kwargs):
                logger.debug(">>> Entering manager_method()")
                logger.debug("<<< Exiting manager_method()")
                return getattr(self.get_queryset(), name)(*args, **kwargs)

            return manager_method

        new_methods = {}
        for name, method in inspect.getmembers(
            queryset_class, predicate=inspect.isfunction
        ):
            # Only copy missing methods.
            if hasattr(cls, name):
                continue
            # Only copy public methods or methods with the attribute
            # queryset_only=False.
            queryset_only = getattr(method, "queryset_only", None)
            if queryset_only or (queryset_only is None and name.startswith("_")):
                continue
            # Copy the method onto the manager.
            new_methods[name] = create_method(name, method)
        return new_methods

    @classmethod
    def from_queryset(cls, queryset_class, class_name=None):
        logger.debug(">>> Entering from_queryset(queryset_class=%s,class_name=<redacted>)", queryset_class)
        logger.debug("from_queryset(queryset_class=%s,class_name=<redacted>): class_name → <redacted>", queryset_class)
        if class_name is None:
            logger.debug("<<< Exiting from_queryset(queryset_class=%s,class_name=<redacted>)", queryset_class)
            class_name = "%sFrom%s" % (cls.__name__, queryset_class.__name__)
        return type(
            class_name,
            (cls,),
            {
                "_queryset_class": queryset_class,
                **cls._get_queryset_methods(queryset_class),
            },
        )

    def contribute_to_class(self, cls, name):
        logger.debug(">>> Entering contribute_to_class(name=%s)", name)
        self.name = self.name or name
        logger.debug("contribute_to_class(name=%s): self.name → %s", name, self.name)
        logger.debug("contribute_to_class(self=%s,cls=%s,name=%s): self.name → %s", self, cls, name, self.name)
        self.model = cls
        logger.debug("contribute_to_class(self=%s,cls=%s,name=%s): self.model → %s", self, cls, name, self.model)

        setattr(cls, name, ManagerDescriptor(self))

        cls._meta.add_manager(self)
        logger.debug("<<< Exiting contribute_to_class(name=%s)", name)

    def _set_creation_counter(self):
        """
        Set the creation counter value for this instance and increment the
        class-level copy.
        """
        logger.debug(">>> Entering _set_creation_counter()")
        self.creation_counter = BaseManager.creation_counter
        logger.debug("_set_creation_counter(self=%s): self.creation_counter → %s", self, self.creation_counter)
        BaseManager.creation_counter += 1
        logger.debug("<<< Exiting _set_creation_counter()")

    def db_manager(self, using=None, hints=None):
        logger.debug(">>> Entering db_manager(using=%s,hints=%s)", using, hints)
        obj = copy.copy(self)
        logger.debug("db_manager(using=%s,hints=%s): obj → %s", using, hints, obj)
        logger.debug("db_manager(self=%s,using=%s,hints=%s): obj → %s", self, using, hints, obj)
        obj._db = using or self._db
        logger.debug("db_manager(self=%s,using=%s,hints=%s): obj._db → %s", self, using, hints, obj._db)
        obj._hints = hints or self._hints
        logger.debug("db_manager(self=%s,using=%s,hints=%s): obj._hints → %s", self, using, hints, obj._hints)
        logger.debug("<<< Exiting db_manager(using=%s,hints=%s)", using, hints)
        return obj

    @property
    def db(self):
        logger.debug(">>> Entering db()")
        logger.debug("<<< Exiting db()")
        return self._db or router.db_for_read(self.model, **self._hints)

    #######################
    # PROXIES TO QUERYSET #
    #######################

    def get_queryset(self):
        """
        Return a new QuerySet object. Subclasses can override this method to
        customize the behavior of the Manager.
        """
        logger.debug(">>> Entering get_queryset()")
        logger.debug("<<< Exiting get_queryset()")
        return self._queryset_class(model=self.model, using=self._db, hints=self._hints)

    def all(self):
        logger.debug(">>> Entering all()")
        # We can't proxy this method through the `QuerySet` like we do for the
        # rest of the `QuerySet` methods. This is because `QuerySet.all()`
        # works by creating a "copy" of the current queryset and in making said
        # copy, all the cached `prefetch_related` lookups are lost. See the
        # implementation of `RelatedManager.get_queryset()` for a better
        # understanding of how this comes into play.
        logger.debug("<<< Exiting all()")
        return self.get_queryset()

    def __eq__(self, other):
        logger.debug(">>> Entering __eq__(other=%s)", other)
        logger.debug("<<< Exiting __eq__(other=%s)", other)
        return (
            isinstance(other, self.__class__)
            and self._constructor_args == other._constructor_args
        )

    def __hash__(self):
        logger.debug(">>> Entering __hash__()")
        logger.debug("<<< Exiting __hash__()")
        return id(self)


class Manager(BaseManager.from_queryset(QuerySet)):
    pass


class ManagerDescriptor:
    def __init__(self, manager):
        self.manager = manager
        logger.debug("__init__(self=%s,manager=%s): self.manager → %s", self, manager, self.manager)
        logger.debug(">>> Entering __init__(model=%s)", model)
        logger.debug("<<< Exiting __init__(model=%s)", model)
        logger.debug("__init__(self=%s,model=%s): self.model → %s", self, model, self.model)

    def __get__(self, instance, cls=None):
        logger.debug(">>> Entering __get__(instance=%s)", instance)
        if instance is not None:
            raise AttributeError(
                "Manager isn't accessible via %s instances" % cls.__name__
            )

        if cls._meta.abstract:
            raise AttributeError(
                "Manager isn't available; %s is abstract" % (cls._meta.object_name,)
            )

        if cls._meta.swapped:
            raise AttributeError(
                "Manager isn't available; '%s' has been swapped for '%s'"
                % (
                    cls._meta.label,
                    cls._meta.swapped,
                )
            )

        logger.debug("<<< Exiting __get__(instance=%s)", instance)
        return cls._meta.managers_map[self.manager.name]


class EmptyManager(Manager):
    def __init__(self, model):
        super().__init__()
        self.model = model

    def get_queryset(self):
        return super().get_queryset().none()
