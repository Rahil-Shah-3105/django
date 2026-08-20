import re

from asgiref.sync import sync_to_async

from django.apps import apps as django_apps
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured, PermissionDenied
from django.middleware.csrf import rotate_token
from django.utils.crypto import constant_time_compare
from django.utils.inspect import signature
from django.utils.module_loading import import_string
from django.views.decorators.debug import sensitive_variables

from .signals import user_logged_in, user_logged_out, user_login_failed
import logging
logger = logging.getLogger("django.contrib.auth")

SESSION_KEY = "_auth_user_id"
BACKEND_SESSION_KEY = "_auth_user_backend"
HASH_SESSION_KEY = "_auth_user_hash"
REDIRECT_FIELD_NAME = "next"


def load_backend(path):
    logger.debug(">>> Entering load_backend(path=%s)", path)
    logger.debug("<<< Exiting load_backend(path=%s)", path)
    return import_string(path)()


def _get_backends(return_tuples=False):
    logger.debug(">>> Entering _get_backends(return_tuples=%s)", return_tuples)
    backends = []
    logger.debug("_get_backends(return_tuples=%s): backends → %s", return_tuples, backends)
    for backend_path in settings.AUTHENTICATION_BACKENDS:
        backend = load_backend(backend_path)
        logger.debug("_get_backends(return_tuples=%s): backend → %s", return_tuples, backend)
        backends.append((backend, backend_path) if return_tuples else backend)
    if not backends:
        raise ImproperlyConfigured(
            "No authentication backends have been defined. Does "
            "AUTHENTICATION_BACKENDS contain anything?"
        )
    logger.debug("<<< Exiting _get_backends(return_tuples=%s)", return_tuples)
    return backends


def get_backends():
    logger.debug(">>> Entering get_backends()")
    logger.debug("<<< Exiting get_backends()")
    return _get_backends(return_tuples=False)


def _get_compatible_backends(request, **credentials):
    logger.debug(">>> Entering _get_compatible_backends(request=%s)", request)
    for backend, backend_path in _get_backends(return_tuples=True):
        backend_signature = signature(backend.authenticate)
        logger.debug("_get_compatible_backends(request=%s): backend_signature → %s", request, backend_signature)
        try:
            backend_signature.bind(request, **credentials)
        except TypeError:
            logger.error("Exception in _get_compatible_backends(request=%s)", request, exc_info=True)
            # This backend doesn't accept these credentials as arguments. Try
            # the next one.
            continue
        yield backend, backend_path
        logger.debug("<<< Exiting _get_compatible_backends(request=%s)", request)


def _get_backend_from_user(user, backend=None):
    logger.debug(">>> Entering _get_backend_from_user(user=%s,backend=%s)", user, backend)
    try:
        backend = backend or user.backend
    except AttributeError:
        logger.error("Exception in _get_backend_from_user(user=%s,backend=%s)", user, backend, exc_info=True)
        backends = _get_backends(return_tuples=True)
        logger.debug("_get_backend_from_user(user=%s,backend=%s): backends → %s", user, backend, backends)
        if len(backends) == 1:
            _, backend = backends[0]
        else:
            raise ValueError(
                "You have multiple authentication backends configured and "
                "therefore must provide the `backend` argument or set the "
                "`backend` attribute on the user."
            )
    else:
        if not isinstance(backend, str):
            raise TypeError(
                "backend must be a dotted import path string (got %r)." % backend
            )
    logger.debug("<<< Exiting _get_backend_from_user(user=%s,backend=%s)", user, backend)
    return backend


@sensitive_variables("credentials")
def _clean_credentials(credentials):
    """
    Clean a dictionary of credentials of potentially sensitive info before
    sending to less secure functions.

    Not comprehensive - intended for user_login_failed signal
    """
    logger.debug(">>> Entering _clean_credentials(credentials=<redacted>)")
    SENSITIVE_CREDENTIALS = re.compile("api|token|key|secret|password|signature", re.I)
    logger.debug("_clean_credentials(credentials=<redacted>): SENSITIVE_CREDENTIALS → %s", SENSITIVE_CREDENTIALS)
    logger.debug("_clean_credentials(credentials=<redacted>): SENSITIVE_CREDENTIALS → <redacted>")
    CLEANSED_SUBSTITUTE = "********************"
    logger.debug("_clean_credentials(credentials=<redacted>): CLEANSED_SUBSTITUTE → %s", CLEANSED_SUBSTITUTE)
    for key in credentials:
        if SENSITIVE_CREDENTIALS.search(key):
            credentials[key] = CLEANSED_SUBSTITUTE
    logger.debug("<<< Exiting _clean_credentials(credentials=<redacted>)")
    return credentials


def _set_auth_user(request, user=None):
    logger.debug(">>> Entering _set_auth_user(request=%s,user=%s)", request, user)
    from django.contrib.auth.models import AnonymousUser

    if user is None:
        user = AnonymousUser()
        logger.debug("_set_auth_user(request=%s,user=%s): user → %s", request, user, user)

    if hasattr(request, "user"):
        request.user = user
        logger.debug("_set_auth_user(request=%s,user=%s): request.user → %s", request, user, request.user)
    if hasattr(request, "auser"):
        logger.debug("<<< Exiting _set_auth_user(request=%s,user=%s)", request, user)

        async def auser():
            logger.debug(">>> Entering auser()")
            logger.debug("<<< Exiting auser()")
            return user

        request.auser = auser


def _get_user_session_key(request):
    logger.debug(">>> Entering _get_user_session_key(request=%s)", request)
    # This value in the session is always serialized to a string, so we need
    # to convert it back to Python whenever we access it.
    logger.debug("<<< Exiting _get_user_session_key(request=%s)", request)
    return get_user_model()._meta.pk.to_python(request.session[SESSION_KEY])


async def _aget_user_session_key(request):
    logger.debug(">>> Entering _aget_user_session_key(request=%s)", request)
    # This value in the session is always serialized to a string, so we need
    # to convert it back to Python whenever we access it.
    session_key = await request.session.aget(SESSION_KEY)
    logger.debug("_aget_user_session_key(request=%s): session_key → %s", request, session_key)
    if session_key is None:
        raise KeyError()
    logger.debug("<<< Exiting _aget_user_session_key(request=%s)", request)
    return get_user_model()._meta.pk.to_python(session_key)


@sensitive_variables("credentials")
def authenticate(request=None, **credentials):
    """
    If the given credentials are valid, return a User object.
    """
    logger.debug(">>> Entering authenticate(request=%s)", request)
    for backend, backend_path in _get_compatible_backends(request, **credentials):
        try:
            user = backend.authenticate(request, **credentials)
            logger.debug("authenticate(request=%s): user → %s", request, user)
        except PermissionDenied:
            logger.error("Exception in authenticate(request=%s)", request, exc_info=True)
            # This backend says to stop in our tracks - this user should not be
            # allowed in at all.
            break
        if user is None:
            continue
        # Annotate the user object with the path of the backend.
        user.backend = backend_path
        logger.debug("authenticate(request=%s): user.backend → %s", request, user.backend)
        logger.debug("<<< Exiting authenticate(request=%s)", request)
        return user

    # The credentials supplied are invalid to all backends, fire signal
    user_login_failed.send(
        sender=__name__, credentials=_clean_credentials(credentials), request=request
    )


@sensitive_variables("credentials")
async def aauthenticate(request=None, **credentials):
    """See authenticate()."""
    logger.debug(">>> Entering aauthenticate(request=%s)", request)
    for backend, backend_path in _get_compatible_backends(request, **credentials):
        try:
            user = await backend.aauthenticate(request, **credentials)
            logger.debug("aauthenticate(request=%s): user → %s", request, user)
        except PermissionDenied:
            logger.error("Exception in aauthenticate(request=%s)", request, exc_info=True)
            # This backend says to stop in our tracks - this user should not be
            # allowed in at all.
            break
        if user is None:
            continue
        # Annotate the user object with the path of the backend.
        user.backend = backend_path
        logger.debug("aauthenticate(request=%s): user.backend → %s", request, user.backend)
        logger.debug("<<< Exiting aauthenticate(request=%s)", request)
        return user

    # The credentials supplied are invalid to all backends, fire signal.
    await user_login_failed.asend(
        sender=__name__, credentials=_clean_credentials(credentials), request=request
    )


def login(request, user, backend=None):
    """
    Persist a user id and a backend in the request. This way a user doesn't
    have to reauthenticate on every request. Note that data set during
    the anonymous session is retained when the user logs in.
    """
    logger.debug(">>> Entering login(request=%s,user=%s,backend=%s)", request, user, backend)
    session_auth_hash = user.get_session_auth_hash()
    logger.debug("login(request=%s,user=%s,backend=%s): session_auth_hash → %s", request, user, backend, session_auth_hash)

    if SESSION_KEY in request.session:
        if _get_user_session_key(request) != user.pk or (
            session_auth_hash
            and not constant_time_compare(
                request.session.get(HASH_SESSION_KEY, ""), session_auth_hash
            )
        ):
            # To avoid reusing another user's session, create a new, empty
            # session if the existing session corresponds to a different
            # authenticated user.
            request.session.flush()
    else:
        request.session.cycle_key()

    backend = _get_backend_from_user(user=user, backend=backend)
    logger.debug("login(request=%s,user=%s,backend=%s): backend → %s", request, user, backend, backend)

    request.session[SESSION_KEY] = user._meta.pk.value_to_string(user)
    request.session[BACKEND_SESSION_KEY] = backend
    request.session[HASH_SESSION_KEY] = session_auth_hash
    _set_auth_user(request, user)
    rotate_token(request)
    user_logged_in.send(sender=user.__class__, request=request, user=user)
    logger.debug("<<< Exiting login(request=%s,user=%s,backend=%s)", request, user, backend)


async def alogin(request, user, backend=None):
    """See login()."""
    logger.debug(">>> Entering alogin(request=%s,user=%s,backend=%s)", request, user, backend)
    session_auth_hash = user.get_session_auth_hash()
    logger.debug("alogin(request=%s,user=%s,backend=%s): session_auth_hash → %s", request, user, backend, session_auth_hash)

    if await request.session.ahas_key(SESSION_KEY):
        if await _aget_user_session_key(request) != user.pk or (
            session_auth_hash
            and not constant_time_compare(
                await request.session.aget(HASH_SESSION_KEY, ""),
                session_auth_hash,
            )
        ):
            # To avoid reusing another user's session, create a new, empty
            # session if the existing session corresponds to a different
            # authenticated user.
            await request.session.aflush()
    else:
        await request.session.acycle_key()

    backend = _get_backend_from_user(user=user, backend=backend)
    logger.debug("alogin(request=%s,user=%s,backend=%s): backend → %s", request, user, backend, backend)

    await request.session.aset(SESSION_KEY, user._meta.pk.value_to_string(user))
    await request.session.aset(BACKEND_SESSION_KEY, backend)
    await request.session.aset(HASH_SESSION_KEY, session_auth_hash)
    _set_auth_user(request, user)
    rotate_token(request)
    await user_logged_in.asend(sender=user.__class__, request=request, user=user)
    logger.debug("<<< Exiting alogin(request=%s,user=%s,backend=%s)", request, user, backend)


def logout(request):
    """
    Remove the authenticated user's ID from the request and flush their session
    data.
    """
    logger.debug(">>> Entering logout(request=%s)", request)
    # Dispatch the signal before the user is logged out so the receivers have a
    # chance to find out *who* logged out.
    user = getattr(request, "user", None)
    logger.debug("logout(request=%s): user → %s", request, user)
    if not getattr(user, "is_authenticated", True):
        user = None
    user_logged_out.send(sender=user.__class__, request=request, user=user)
    request.session.flush()
    logger.info("logout(request)=%s: database operation took %s ms", request, int((time.time() - __log_start) * 1000))

    _set_auth_user(request)
    logger.debug("<<< Exiting logout(request=%s)", request)


async def alogout(request):
    """See logout()."""
    logger.debug(">>> Entering alogout(request=%s)", request)
    # Dispatch the signal before the user is logged out so the receivers have a
    # chance to find out *who* logged out.
    user = getattr(request, "auser", None)
    logger.debug("alogout(request=%s): user → %s", request, user)
    if user is not None:
        user = await user()
        if not getattr(user, "is_authenticated", True):
            user = None
    await user_logged_out.asend(sender=user.__class__, request=request, user=user)
    await request.session.aflush()

    _set_auth_user(request)
    logger.debug("<<< Exiting alogout(request=%s)", request)


def get_user_model():
    """
    Return the User model that is active in this project.
    """
    logger.debug(">>> Entering get_user_model()")
    try:
        logger.debug("<<< Exiting get_user_model()")
        return django_apps.get_model(settings.AUTH_USER_MODEL, require_ready=False)
    except ValueError:
        logger.error("Exception in get_user_model()", exc_info=True)
        raise ImproperlyConfigured(
            "AUTH_USER_MODEL must be of the form 'app_label.model_name'"
        )
    except LookupError:
        raise ImproperlyConfigured(
            "AUTH_USER_MODEL refers to model '%s' that has not been installed"
            % settings.AUTH_USER_MODEL
        )


def get_user(request):
    """
    Return the user model instance associated with the given request session.
    If no user is retrieved, return an instance of `AnonymousUser`.
    """
    logger.debug(">>> Entering get_user(request=%s)", request)
    from .models import AnonymousUser

    user = None
    logger.debug("get_user(request=%s): user → %s", request, user)
    try:
        user_id = _get_user_session_key(request)
        logger.debug("get_user(request=%s): user_id → %s", request, user_id)
        backend_path = request.session[BACKEND_SESSION_KEY]
        logger.debug("get_user(request=%s): backend_path → %s", request, backend_path)
    except KeyError:
        logger.error("Exception in get_user(request=%s)", request, exc_info=True)
        pass
    else:
        logger.info("get_user(request)=%s: find operation took %s ms", request, int((time.time() - __log_start) * 1000))
        if backend_path in settings.AUTHENTICATION_BACKENDS:
            backend = load_backend(backend_path)
            logger.debug("get_user(request=%s): backend → %s", request, backend)
            user = backend.get_user(user_id)
            # Verify the session
            if hasattr(user, "get_session_auth_hash"):
                session_hash = request.session.get(HASH_SESSION_KEY)
                logger.debug("get_user(request=%s): session_hash → %s", request, session_hash)
                logger.debug("get_user(request=%s): session_hash_verified → %s", request, session_hash_verified)
                if not session_hash:
                    session_hash_verified = False
                else:
                    session_auth_hash = user.get_session_auth_hash()
                    logger.debug("get_user(request=%s): session_auth_hash → %s", request, session_auth_hash)
                    session_hash_verified = constant_time_compare(
                        session_hash, session_auth_hash
                    )
                if not session_hash_verified:
                    # If the current secret does not verify the session, try
                    # with the fallback secrets and stop when a matching one is
                    # found.
                    if session_hash and any(
                        constant_time_compare(session_hash, fallback_auth_hash)
                        for fallback_auth_hash in user.get_session_auth_fallback_hash()
                    ):
                        request.session.cycle_key()
                        request.session[HASH_SESSION_KEY] = session_auth_hash
                    else:
                        request.session.flush()
                        user = None

    logger.debug("<<< Exiting get_user(request=%s)", request)
    return user or AnonymousUser()


async def aget_user(request):
    """See get_user()."""
    logger.debug(">>> Entering aget_user(request=%s)", request)
    from .models import AnonymousUser

    user = None
    logger.debug("aget_user(request=%s): user → %s", request, user)
    try:
        user_id = await _aget_user_session_key(request)
        logger.debug("aget_user(request=%s): user_id → %s", request, user_id)
        backend_path = await request.session.aget(BACKEND_SESSION_KEY)
        logger.debug("aget_user(request=%s): backend_path → %s", request, backend_path)
    except KeyError:
        logger.error("Exception in aget_user(request=%s)", request, exc_info=True)
        pass
    else:
        if backend_path in settings.AUTHENTICATION_BACKENDS:
            backend = load_backend(backend_path)
            logger.debug("aget_user(request=%s): backend → %s", request, backend)
            user = await backend.aget_user(user_id)
            # Verify the session
            if hasattr(user, "get_session_auth_hash"):
                session_hash = await request.session.aget(HASH_SESSION_KEY)
                logger.debug("aget_user(request=%s): session_hash → %s", request, session_hash)
                logger.debug("aget_user(request=%s): session_hash_verified → %s", request, session_hash_verified)
                if not session_hash:
                    session_hash_verified = False
                else:
                    session_auth_hash = user.get_session_auth_hash()
                    logger.debug("aget_user(request=%s): session_auth_hash → %s", request, session_auth_hash)
                    session_hash_verified = constant_time_compare(
                        session_hash, session_auth_hash
                    )
                if not session_hash_verified:
                    # If the current secret does not verify the session, try
                    # with the fallback secrets and stop when a matching one is
                    # found.
                    if session_hash and any(
                        constant_time_compare(session_hash, fallback_auth_hash)
                        for fallback_auth_hash in user.get_session_auth_fallback_hash()
                    ):
                        await request.session.acycle_key()
                        await request.session.aset(HASH_SESSION_KEY, session_auth_hash)
                    else:
                        await request.session.aflush()
                        user = None

    logger.debug("<<< Exiting aget_user(request=%s)", request)
    return user or AnonymousUser()


def get_permission_codename(action, opts):
    """
    Return the codename of the permission for the specified action.
    """
    logger.debug(">>> Entering get_permission_codename(action=%s,opts=%s)", action, opts)
    logger.debug("<<< Exiting get_permission_codename(action=%s,opts=%s)", action, opts)
    return "%s_%s" % (action, opts.model_name)


def update_session_auth_hash(request, user):
    """
    Updating a user's password logs out all sessions for the user.

    Take the current request and the updated user object from which the new
    session hash will be derived and update the session hash appropriately to
    prevent a password change from logging out the session from which the
    password was changed.
    """
    logger.debug(">>> Entering update_session_auth_hash(request=%s,user=%s)", request, user)
    request.session.cycle_key()
    if hasattr(user, "get_session_auth_hash") and request.user == user:
        request.session[HASH_SESSION_KEY] = user.get_session_auth_hash()
        logger.debug("<<< Exiting update_session_auth_hash(request=%s,user=%s)", request, user)


async def aupdate_session_auth_hash(request, user):
    """See update_session_auth_hash()."""
    logger.debug(">>> Entering aupdate_session_auth_hash(request=%s,user=%s)", request, user)
    await request.session.acycle_key()
    if hasattr(user, "get_session_auth_hash") and await request.auser() == user:
        await request.session.aset(HASH_SESSION_KEY, user.get_session_auth_hash())
        logger.debug("<<< Exiting aupdate_session_auth_hash(request=%s,user=%s)", request, user)


def check_password_with_timing_attack_mitigation(user, password):
    """
    Checks password against the user's hash if there is a user, otherwise runs
    the default password hasher to prevent user enumeration attacks (#20760).
    """
    if user is None:
        get_user_model()().set_password(password)
    else:
        return user.check_password(password)


async def acheck_password_with_timing_attack_mitigation(user, password):
    """See check_user_with_timing_attack_mitigation."""
    if user is None:
        set_password = get_user_model()().set_password
        await sync_to_async(set_password, thread_sensitive=False)(password)
    else:
        return await user.acheck_password(password)
