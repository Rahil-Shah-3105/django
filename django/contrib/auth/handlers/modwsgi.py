from django import db
from django.contrib import auth
import logging
logger = logging.getLogger("django.contrib.auth")

UserModel = auth.get_user_model()


def _get_user(username):
    """
    Return the UserModel instance for `username`.

    If no matching user exists, or if the user is inactive, return None.
    """
    logger.debug(">>> Entering _get_user(username=%s)", username)
    try:
        user = UserModel._default_manager.get_by_natural_key(username)
        logger.debug("_get_user(username=%s): user → %s", username, user)
    except UserModel.DoesNotExist:
        logger.error("Exception in _get_user(username=%s)", username, exc_info=True)
        user = None
    else:
        if not user.is_active:
            user = None
    logger.debug("<<< Exiting _get_user(username=%s)", username)
    return user


def check_password(environ, username, password):
    """
    Authenticate against Django's auth database.

    mod_wsgi docs specify None, True, False as return value depending
    on whether the user exists and authenticates.

    Return None if the user does not exist, return False if the user exists but
    password is not correct, and return True otherwise.

    """
    logger.debug(">>> Entering check_password(environ=%s,username=%s,password=<redacted>)", environ, username)
    # db connection state is managed similarly to the wsgi handler
    # as mod_wsgi may call these functions outside of a request/response cycle
    db.reset_queries()
    try:
        user = _get_user(username)
        logger.debug("check_password(environ=%s,username=%s,password=<redacted>): user → %s", environ, username, user)
        logger.debug("<<< Exiting check_password(environ=%s,username=%s,password=<redacted>)", environ, username)
        return auth.check_password_with_timing_attack_mitigation(user, password)
    finally:
        db.close_old_connections()


def groups_for_user(environ, username):
    """
    Authorize a user based on groups
    """
    logger.debug(">>> Entering groups_for_user(environ=%s,username=%s)", environ, username)
    db.reset_queries()
    try:
        try:
            user = UserModel._default_manager.get_by_natural_key(username)
            logger.debug("groups_for_user(environ=%s,username=%s): user → %s", environ, username, user)
        except UserModel.DoesNotExist:
            logger.error("Exception in groups_for_user(environ=%s,username=%s)", environ, username, exc_info=True)
            return []
        if not user.is_active:
            return []
        logger.debug("<<< Exiting groups_for_user(environ=%s,username=%s)", environ, username)
        return [group.name.encode() for group in user.groups.all()]
    finally:
        db.close_old_connections()
