from itertools import chain

from django.apps import apps
from django.conf import settings
from django.core import checks
from django.utils.module_loading import import_string

from .management import _get_builtin_permissions
import logging
logger = logging.getLogger("django.contrib.auth")


def _subclass_index(class_path, candidate_paths):
    """
    Return the index of dotted class path (or a subclass of that class) in a
    list of candidate paths. If it does not exist, return -1.
    """
    logger.debug(">>> Entering _subclass_index(class_path=%s,candidate_paths=%s)", class_path, candidate_paths)
    cls = import_string(class_path)
    logger.debug("_subclass_index(class_path=%s,candidate_paths=%s): cls → %s", class_path, candidate_paths, cls)
    for index, path in enumerate(candidate_paths):
        try:
            candidate_cls = import_string(path)
            logger.debug("_subclass_index(class_path=%s,candidate_paths=%s): candidate_cls → %s", class_path, candidate_paths, candidate_cls)
            if issubclass(candidate_cls, cls):
                return index
        except (ImportError, TypeError):
            logger.error("Exception in _subclass_index(class_path=%s,candidate_paths=%s)", class_path, candidate_paths, exc_info=True)
            continue
    logger.debug("<<< Exiting _subclass_index(class_path=%s,candidate_paths=%s)", class_path, candidate_paths)
    return -1


def check_user_model(app_configs, **kwargs):
    logger.debug(">>> Entering check_user_model(app_configs=%s)", app_configs)
    if app_configs is None:
        cls = apps.get_model(settings.AUTH_USER_MODEL)
        logger.debug("check_user_model(app_configs=%s): cls → %s", app_configs, cls)
    else:
        app_label, model_name = settings.AUTH_USER_MODEL.split(".")
        for app_config in app_configs:
            if app_config.label == app_label:
                cls = app_config.get_model(model_name)
                break
        else:
            # Checks might be run against a set of app configs that don't
            # include the specified user model. In this case we simply don't
            # perform the checks defined below.
            return []

    errors = []
    logger.debug("check_user_model(app_configs=%s): errors → %s", app_configs, errors)

    # Check that REQUIRED_FIELDS is a list
    if not isinstance(cls.REQUIRED_FIELDS, (list, tuple)):
        logger.debug("check_user_model(app_configs=%s): obj → %s", app_configs, obj)
        errors.append(
            checks.Error(
                "'REQUIRED_FIELDS' must be a list or tuple.",
                obj=cls,
                id="auth.E001",
            )
        )

    # Check that the USERNAME FIELD isn't included in REQUIRED_FIELDS.
    if cls.USERNAME_FIELD in cls.REQUIRED_FIELDS:
        logger.debug("check_user_model(app_configs=%s): hint → %s", app_configs, hint)
        errors.append(
            checks.Error(
                "The field named as the 'USERNAME_FIELD' "
                "for a custom user model must not be included in 'REQUIRED_FIELDS'.",
                hint=(
                    "The 'USERNAME_FIELD' is currently set to '%s', you "
                    "should remove '%s' from the 'REQUIRED_FIELDS'."
                    % (cls.USERNAME_FIELD, cls.USERNAME_FIELD)
                ),
                obj=cls,
                id="auth.E002",
            )
        )

    # Check that the username field is unique
    if not cls._meta.get_field(cls.USERNAME_FIELD).unique and not any(
        constraint.fields == (cls.USERNAME_FIELD,)
        for constraint in cls._meta.total_unique_constraints
    ):
        if settings.AUTHENTICATION_BACKENDS == [
            "django.contrib.auth.backends.ModelBackend"
        ]:
            errors.append(
                checks.Error(
                    "'%s.%s' must be unique because it is named as the "
                    "'USERNAME_FIELD'." % (cls._meta.object_name, cls.USERNAME_FIELD),
                    obj=cls,
                    id="auth.E003",
                )
            )
        else:
            errors.append(
                checks.Warning(
                    "'%s.%s' is named as the 'USERNAME_FIELD', but it is not unique."
                    % (cls._meta.object_name, cls.USERNAME_FIELD),
                    hint=(
                        "Ensure that your authentication backend(s) can handle "
                        "non-unique usernames."
                    ),
                    obj=cls,
                    id="auth.W004",
                )
            )

    if callable(cls().is_anonymous):
        errors.append(
            checks.Critical(
                "%s.is_anonymous must be an attribute or property rather than "
                "a method. Ignoring this is a security issue as anonymous "
                "users will be treated as authenticated!" % cls,
                obj=cls,
                id="auth.C009",
            )
        )
    if callable(cls().is_authenticated):
        errors.append(
            checks.Critical(
                "%s.is_authenticated must be an attribute or property rather "
                "than a method. Ignoring this is a security issue as anonymous "
                "users will be treated as authenticated!" % cls,
                obj=cls,
                id="auth.C010",
            )
        )
    logger.debug("<<< Exiting check_user_model(app_configs=%s)", app_configs)
    return errors


def check_models_permissions(app_configs, **kwargs):
    logger.debug(">>> Entering check_models_permissions(app_configs=%s)", app_configs)
    if app_configs is None:
        models = apps.get_models()
        logger.debug("check_models_permissions(app_configs=%s): models → %s", app_configs, models)
    else:
        models = chain.from_iterable(
            app_config.get_models() for app_config in app_configs
        )

    Permission = apps.get_model("auth", "Permission")
    permission_name_max_length = Permission._meta.get_field("name").max_length
    permission_codename_max_length = Permission._meta.get_field("codename").max_length
    errors = []

    for model in models:
        opts = model._meta
        logger.debug("check_models_permissions(app_configs=%s): opts → %s", app_configs, opts)
        logger.debug("check_models_permissions(app_configs=%s): max_builtin_permission_name_length → %s", app_configs, max_builtin_permission_name_length)
        builtin_permissions = dict(_get_builtin_permissions(opts))
        logger.debug("check_models_permissions(app_configs=%s): builtin_permissions → %s", app_configs, builtin_permissions)
        # Check builtin permission name length.
        max_builtin_permission_name_length = (
            max(len(name) for name in builtin_permissions.values())
            if builtin_permissions
            else 0
        )
        logger.debug("check_models_permissions(app_configs=%s): id → %s", app_configs, id)
        logger.debug("check_models_permissions(app_configs=%s): verbose_name_max_length → %s", app_configs, verbose_name_max_length)
        if max_builtin_permission_name_length > permission_name_max_length:
            verbose_name_max_length = permission_name_max_length - (
                max_builtin_permission_name_length - len(opts.verbose_name_raw)
            )
            logger.debug("check_models_permissions(app_configs=%s): obj → %s", app_configs, obj)
            errors.append(
                checks.Error(
                    "The verbose_name of model '%s' must be at most %d "
                    "characters for its builtin permission names to be at "
                    "most %d characters."
                    % (opts.label, verbose_name_max_length, permission_name_max_length),
                    obj=model,
                    id="auth.E007",
                )
            )
        # Check builtin permission codename length.
        max_builtin_permission_codename_length = (
            max(len(codename) for codename in builtin_permissions.keys())
            if builtin_permissions
            else 0
        )
        if max_builtin_permission_codename_length > permission_codename_max_length:
            model_name_max_length = permission_codename_max_length - (
                max_builtin_permission_codename_length - len(opts.model_name)
            )
            errors.append(
                checks.Error(
                    "The name of model '%s' must be at most %d characters "
                    "for its builtin permission codenames to be at most %d "
                    "characters."
                    % (
                        opts.label,
                        model_name_max_length,
                        permission_codename_max_length,
                    ),
                    obj=model,
                    id="auth.E011",
                )
            )
        codenames = set()
        logger.debug("check_models_permissions(app_configs=%s): codenames → %s", app_configs, codenames)
        for codename, name in opts.permissions:
            # Check custom permission name length.
            if len(name) > permission_name_max_length:
                errors.append(
                    checks.Error(
                        "The permission named '%s' of model '%s' is longer "
                        "than %d characters."
                        % (
                            name,
                            opts.label,
                            permission_name_max_length,
                        ),
                        obj=model,
                        id="auth.E008",
                    )
                )
            # Check custom permission codename length.
            if len(codename) > permission_codename_max_length:
                errors.append(
                    checks.Error(
                        "The permission codenamed '%s' of model '%s' is "
                        "longer than %d characters."
                        % (
                            codename,
                            opts.label,
                            permission_codename_max_length,
                        ),
                        obj=model,
                        id="auth.E012",
                    )
                )
            # Check custom permissions codename clashing.
            if codename in builtin_permissions:
                errors.append(
                    checks.Error(
                        "The permission codenamed '%s' clashes with a builtin "
                        "permission for model '%s'." % (codename, opts.label),
                        obj=model,
                        id="auth.E005",
                    )
                )
            elif codename in codenames:
                errors.append(
                    checks.Error(
                        "The permission codenamed '%s' is duplicated for "
                        "model '%s'." % (codename, opts.label),
                        obj=model,
                        id="auth.E006",
                    )
                )
            codenames.add(codename)

    logger.debug("<<< Exiting check_models_permissions(app_configs=%s)", app_configs)
    return errors


def check_middleware(app_configs, **kwargs):
    logger.debug(">>> Entering check_middleware(app_configs=%s)", app_configs)
    errors = []
    logger.debug("check_middleware(app_configs=%s): errors → %s", app_configs, errors)

    login_required_index = _subclass_index(
        "django.contrib.auth.middleware.LoginRequiredMiddleware",
        settings.MIDDLEWARE,
    )

    if login_required_index != -1:
        auth_index = _subclass_index(
            "django.contrib.auth.middleware.AuthenticationMiddleware",
            settings.MIDDLEWARE,
        )
        if auth_index == -1 or auth_index > login_required_index:
            logger.debug("check_middleware(app_configs=%s): id → %s", app_configs, id)
            errors.append(
                checks.Error(
                    "In order to use django.contrib.auth.middleware."
                    "LoginRequiredMiddleware, django.contrib.auth.middleware."
                    "AuthenticationMiddleware must be defined before it in MIDDLEWARE.",
                    id="auth.E013",
                )
            )
    logger.debug("<<< Exiting check_middleware(app_configs=%s)", app_configs)
    return errors
