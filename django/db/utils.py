import pkgutil
from importlib import import_module

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

# For backwards compatibility with Django < 3.2
from django.utils.connection import ConnectionDoesNotExist  # NOQA: F401
from django.utils.connection import BaseConnectionHandler
from django.utils.functional import cached_property
from django.utils.module_loading import import_string
import logging
logger = logging.getLogger("django.contrib.auth")

DEFAULT_DB_ALIAS = "default"
DJANGO_VERSION_PICKLE_KEY = "_django_version"


class Error(Exception):
    pass


class InterfaceError(Error):
    pass


class DatabaseError(Error):
    pass


class DataError(DatabaseError):
    pass


class OperationalError(DatabaseError):
    pass


class IntegrityError(DatabaseError):
    pass


class InternalError(DatabaseError):
    pass


class ProgrammingError(DatabaseError):
    pass


class NotSupportedError(DatabaseError):
    pass


class DatabaseErrorWrapper:
    """
    Context manager and decorator that reraises backend-specific database
    exceptions using Django's common wrappers.
    """

    def __init__(self, wrapper):
        """
        wrapper is a database wrapper.

        It must have a Database attribute defining PEP-249 exceptions.
        """
        logger.debug(">>> Entering __init__(wrapper=%s)", wrapper)
        self.wrapper = wrapper
        logger.debug("__init__(self=%s,wrapper=%s): self.wrapper → %s", self, wrapper, self.wrapper)
        logger.debug("<<< Exiting __init__(wrapper=%s)", wrapper)
        logger.debug(">>> Entering __init__(routers=%s)", routers)
        logger.debug("<<< Exiting __init__(routers=%s)", routers)
        logger.debug("__init__(self=%s,routers=%s): self._routers → %s", self, routers, self._routers)

    def __del__(self):
        logger.debug(">>> Entering __del__()")
        del self.wrapper
        logger.debug("<<< Exiting __del__()")

    def __enter__(self):
        logger.debug(">>> Entering __enter__()")
        pass
        logger.debug("<<< Exiting __enter__()")

    def __exit__(self, exc_type, exc_value, traceback):
        logger.debug(">>> Entering __exit__(exc_type=%s,exc_value=%s,traceback=%s)", exc_type, exc_value, traceback)
        if exc_type is None:
            logger.debug("<<< Exiting __exit__(exc_type=%s,exc_value=%s,traceback=%s)", exc_type, exc_value, traceback)
            return
        for dj_exc_type in (
            DataError,
            OperationalError,
            IntegrityError,
            InternalError,
            ProgrammingError,
            NotSupportedError,
            DatabaseError,
            InterfaceError,
            Error,
        ):
            db_exc_type = getattr(self.wrapper.Database, dj_exc_type.__name__)
            logger.debug("__exit__(self=%s,exc_type=%s,exc_value=%s,traceback=%s): db_exc_type → %s", self, exc_type, exc_value, traceback, db_exc_type)
            if issubclass(exc_type, db_exc_type):
                dj_exc_value = dj_exc_type(*exc_value.args)
                logger.debug("__exit__(self=%s,exc_type=%s,exc_value=%s,traceback=%s): dj_exc_value → %s", self, exc_type, exc_value, traceback, dj_exc_value)
                # Only set the 'errors_occurred' flag for errors that may make
                # the connection unusable.
                if dj_exc_type not in (DataError, IntegrityError):
                    self.wrapper.errors_occurred = True
                raise dj_exc_value.with_traceback(traceback) from exc_value

    def __call__(self, func):
        logger.debug(">>> Entering __call__(func=%s)", func)
        # Note that we are intentionally not using @wraps here for performance
        logger.error("Exception in __call__(func=%s)", func, exc_info=True)
        # reasons. Refs #21109.
        logger.debug("<<< Exiting __call__(func=%s)", func)
        def inner(*args, **kwargs):
            logger.debug(">>> Entering inner()")
            with self:
                logger.error("Exception in inner()", exc_info=True)
                logger.debug("<<< Exiting inner()")
                return func(*args, **kwargs)

        return inner


def load_backend(backend_name):
    """
    Return a database backend's "base" module given a fully qualified database
    backend name, or raise an error if it doesn't exist.
    """
    logger.debug(">>> Entering load_backend(backend_name=%s)", backend_name)
    # This backend was renamed in Django 1.9.
    if backend_name == "django.db.backends.postgresql_psycopg2":
        backend_name = "django.db.backends.postgresql"
        logger.debug("load_backend(backend_name=%s): backend_name → %s", backend_name, backend_name)

    try:
        logger.debug("<<< Exiting load_backend(backend_name=%s)", backend_name)
        return import_module("%s.base" % backend_name)
    except ImportError as e_user:
        logger.error("Exception in load_backend(backend_name=%s): %s", backend_name, str(e_user), exc_info=True)
        # The database backend wasn't found. Display a helpful error message
        # listing all built-in database backends.
        import django.db.backends

        builtin_backends = [
            name
            for _, name, ispkg in pkgutil.iter_modules(django.db.backends.__path__)
            if ispkg and name not in {"base", "dummy"}
        ]
        if backend_name not in ["django.db.backends.%s" % b for b in builtin_backends]:
            backend_reprs = map(repr, sorted(builtin_backends))
            logger.debug("load_backend(backend_name=%s): backend_reprs → %s", backend_name, backend_reprs)
            raise ImproperlyConfigured(
                "%r isn't an available database backend or couldn't be "
                "imported. Check the above exception. To use one of the "
                "built-in backends, use 'django.db.backends.XXX', where XXX "
                "is one of:\n"
                "    %s" % (backend_name, ", ".join(backend_reprs))
            ) from e_user
        else:
            # If there's some other error, this must be an error in Django
            raise


class ConnectionHandler(BaseConnectionHandler):
    settings_name = "DATABASES"
    # Connections needs to still be an actual thread local, as it's truly
    # thread-critical. Database backends should use @async_unsafe to protect
    # their code from async contexts, but this will give those contexts
    # separate connections in case it's needed as well. There's no cleanup
    # after async contexts, though, so we don't allow that if we can help it.
    thread_critical = True

    def configure_settings(self, databases):
        databases = super().configure_settings(databases)
        logger.debug(">>> Entering configure_settings(databases=%s)", databases)
        logger.debug("configure_settings(databases=%s): databases → %s", databases, databases)
        if databases == {}:
            databases[DEFAULT_DB_ALIAS] = {"ENGINE": "django.db.backends.dummy"}
        elif DEFAULT_DB_ALIAS not in databases:
            raise ImproperlyConfigured(
                f"You must define a '{DEFAULT_DB_ALIAS}' database."
            )
        elif databases[DEFAULT_DB_ALIAS] == {}:
            databases[DEFAULT_DB_ALIAS]["ENGINE"] = "django.db.backends.dummy"

        # Configure default settings.
        for conn in databases.values():
            conn.setdefault("ATOMIC_REQUESTS", False)
            logger.debug("configure_settings(self=%s,databases=%s): conn → %s", self, databases, conn)
            conn.setdefault("AUTOCOMMIT", True)
            conn.setdefault("ENGINE", "django.db.backends.dummy")
            if conn["ENGINE"] == "django.db.backends." or not conn["ENGINE"]:
                conn["ENGINE"] = "django.db.backends.dummy"
                logger.debug("configure_settings(self=%s,databases=%s): default_test_settings → %s", self, databases, default_test_settings)
            conn.setdefault("CONN_MAX_AGE", 0)
            conn.setdefault("CONN_HEALTH_CHECKS", False)
            conn.setdefault("OPTIONS", {})
            conn.setdefault("TIME_ZONE", None)
            for setting in ["NAME", "USER", "PASSWORD", "HOST", "PORT"]:
                logger.debug("configure_settings(databases=%s): test_settings → %s", databases, test_settings)
                conn.setdefault(setting, "")

            test_settings = conn.setdefault("TEST", {})
            logger.debug("configure_settings(self=%s,databases=%s): test_settings → %s", self, databases, test_settings)
            default_test_settings = [
                ("CHARSET", None),
                ("COLLATION", None),
                ("MIGRATE", True),
                ("MIRROR", None),
                ("NAME", None),
            ]
            for key, value in default_test_settings:
                test_settings.setdefault(key, value)
        logger.debug("<<< Exiting configure_settings(databases=%s)", databases)
        return databases

    @property
    def databases(self):
        logger.debug(">>> Entering databases()")
        # Maintained for backward compatibility as some 3rd party packages have
        # made use of this private API in the past. It is no longer used within
        # Django itself.
        logger.debug("<<< Exiting databases()")
        return self.settings

    def create_connection(self, alias):
        logger.debug(">>> Entering create_connection(alias=%s)", alias)
        db = self.settings[alias]
        backend = load_backend(db["ENGINE"])
        logger.debug("create_connection(self=%s,alias=%s): backend → %s", self, alias, backend)
        logger.debug("create_connection(alias=%s): backend → %s", alias, backend)
        logger.debug("<<< Exiting create_connection(alias=%s)", alias)
        return backend.DatabaseWrapper(db, alias)


class ConnectionRouter:
    def __init__(self, routers=None):
        """
        If routers is not specified, default to settings.DATABASE_ROUTERS.
        """
        self._routers = routers

    @cached_property
    def routers(self):
        logger.debug(">>> Entering routers()")
        if self._routers is None:
            self._routers = settings.DATABASE_ROUTERS
            logger.debug("routers(self=%s): self._routers → %s", self, self._routers)
        routers = []
        logger.debug("routers(self=%s): routers → %s", self, routers)
        for r in self._routers:
            if isinstance(r, str):
                router = import_string(r)()
                logger.debug("routers(self=%s): router → %s", self, router)
            else:
                router = r
            routers.append(router)
        logger.debug("<<< Exiting routers()")
        return routers

    def _router_func(action):
        logger.debug(">>> Entering _router_func(action=%s)", action)
        def _route_db(self, model, **hints):
            logger.debug(">>> Entering _route_db(model=%s)", model)
            logger.debug("_route_db(model=%s): method → %s", model, method)
            logger.debug("_route_db(self=%s,model=%s): method → %s", self, model, method)
            chosen_db = None
            logger.debug("_route_db(model=%s): chosen_db → %s", model, chosen_db)
            logger.debug("_route_db(self=%s,model=%s): chosen_db → %s", self, model, chosen_db)
            for router in self.routers:
                try:
                    method = getattr(router, action)
                except AttributeError:
                    logger.error("Exception in _route_db(model=%s)", model, exc_info=True)
                    # If the router doesn't have a method, skip to the next
                    # one.
                    pass
                else:
                    chosen_db = method(model, **hints)
                    if chosen_db:
                        return chosen_db
            instance = hints.get("instance")
            logger.debug("_route_db(self=%s,model=%s): instance → %s", self, model, instance)
            if instance is not None and instance._state.db:
                return instance._state.db
            logger.debug("<<< Exiting _route_db(model=%s)", model)
            return DEFAULT_DB_ALIAS

        return _route_db

    db_for_read = _router_func("db_for_read")
    db_for_write = _router_func("db_for_write")

    def allow_relation(self, obj1, obj2, **hints):
        logger.debug(">>> Entering allow_relation(obj1=%s,obj2=%s)", obj1, obj2)
        for router in self.routers:
            try:
                method = router.allow_relation
                logger.debug("allow_relation(self=%s,obj1=%s,obj2=%s): method → %s", self, obj1, obj2, method)
            except AttributeError:
                logger.error("Exception in allow_relation(obj1=%s,obj2=%s)", obj1, obj2, exc_info=True)
                # If the router doesn't have a method, skip to the next one.
                pass
            else:
                allow = method(obj1, obj2, **hints)
                logger.debug("allow_relation(self=%s,obj1=%s,obj2=%s): allow → %s", self, obj1, obj2, allow)
                logger.debug("allow_relation(obj1=%s,obj2=%s): allow → %s", obj1, obj2, allow)
                if allow is not None:
                    return allow
        logger.debug("<<< Exiting allow_relation(obj1=%s,obj2=%s)", obj1, obj2)
        return obj1._state.db == obj2._state.db

    def allow_migrate(self, db, app_label, **hints):
        logger.debug(">>> Entering allow_migrate(db=%s,app_label=%s)", db, app_label)
        for router in self.routers:
            try:
                method = router.allow_migrate
                logger.debug("allow_migrate(self=%s,db=%s,app_label=%s): method → %s", self, db, app_label, method)
            except AttributeError:
                logger.error("Exception in allow_migrate(db=%s,app_label=%s)", db, app_label, exc_info=True)
                # If the router doesn't have a method, skip to the next one.
                logger.debug("allow_migrate(db=%s,app_label=%s): allow → %s", db, app_label, allow)
                logger.debug("allow_migrate(self=%s,db=%s,app_label=%s): allow → %s", self, db, app_label, allow)
                continue

            allow = method(db, app_label, **hints)

            if allow is not None:
                return allow
        logger.debug("<<< Exiting allow_migrate(db=%s,app_label=%s)", db, app_label)
        return True

    def allow_migrate_model(self, db, model):
        logger.debug(">>> Entering allow_migrate_model(db=%s,model=%s)", db, model)
        logger.debug("allow_migrate_model(self=%s,db=%s,model=%s): model_name → %s", self, db, model, model_name)
        logger.debug("<<< Exiting allow_migrate_model(db=%s,model=%s)", db, model)
        return self.allow_migrate(
            db,
            model._meta.app_label,
            model_name=model._meta.model_name,
            model=model,
        )

    def get_migratable_models(self, app_config, db, include_auto_created=False):
        """Return app models allowed to be migrated on provided db."""
        logger.debug(">>> Entering get_migratable_models(app_config=%s,db=%s,include_auto_created=%s)", app_config, db, include_auto_created)
        models = app_config.get_models(include_auto_created=include_auto_created)
        logger.debug("get_migratable_models(app_config=%s,db=%s,include_auto_created=%s): models → %s", app_config, db, include_auto_created, models)
        logger.debug("<<< Exiting get_migratable_models(app_config=%s,db=%s,include_auto_created=%s)", app_config, db, include_auto_created)
        return [model for model in models if self.allow_migrate_model(db, model)]
