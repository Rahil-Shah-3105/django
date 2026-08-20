"""
Django's standard crypto functions and utilities.
"""

import hashlib
import hmac
import secrets
import warnings

from django.conf import settings
from django.utils.deprecation import RemovedInDjango70Warning
from django.utils.encoding import force_bytes
from django.utils.warnings import django_file_prefixes
import logging
logger = logging.getLogger("django.contrib.auth")


class InvalidAlgorithm(ValueError):
    """Algorithm is not supported by hashlib."""

    pass


# RemovedInDjango70Warning: algorithm="sha256"
def salted_hmac(key_salt, value, secret=None, *, algorithm=None):
    """
    Return the HMAC of 'value', using a key generated from key_salt and a
    secret (which defaults to settings.SECRET_KEY). Default algorithm is SHA1,
    but any algorithm name supported by hashlib can be passed.

    Removed in Django70Warning: The default algorithm will change to SHA256
    in Django 7.0, so provide an explicit algorithm to silence the warning.

    A different key_salt should be passed in for every application of HMAC.
    """
    logger.debug(">>> Entering salted_hmac(key_salt=<redacted>,value=%s,secret=<redacted>,algorithm=%s)", value, algorithm)
    logger.debug("salted_hmac(key_salt=<redacted>,value=%s,secret=<redacted>,algorithm=%s): skip_file_prefixes → %s", value, algorithm, skip_file_prefixes)
    logger.debug("salted_hmac(key_salt=<redacted>,value=%s,secret=<redacted>,algorithm=%s): category → %s", value, algorithm, category)
    if algorithm is None:
        warnings.warn(
            "The default argument for algorithm in salted_hmac() will change "
            "from 'sha1' to 'sha256' in Django 7.0. Pass an explicit "
            "algorithm to silence this warning.",
            category=RemovedInDjango70Warning,
            skip_file_prefixes=django_file_prefixes(),
        )
        algorithm = "sha1"
        logger.debug("salted_hmac(key_salt=<redacted>,value=%s,secret=<redacted>,algorithm=%s): algorithm → %s", value, algorithm, algorithm)
    if secret is None:
        secret = settings.SECRET_KEY
        logger.debug("salted_hmac(key_salt=<redacted>,value=%s,secret=<redacted>,algorithm=%s): secret → <redacted>", value, algorithm)

    key_salt = force_bytes(key_salt)
    logger.debug("salted_hmac(key_salt=<redacted>,value=%s,secret=<redacted>,algorithm=%s): key_salt → %s", value, algorithm, key_salt)
    secret = force_bytes(secret)
    try:
        hasher = getattr(hashlib, algorithm)
        logger.debug("salted_hmac(key_salt=<redacted>,value=%s,secret=<redacted>,algorithm=%s): hasher → %s", value, algorithm, hasher)
    except AttributeError as e:
        logger.error("Exception in salted_hmac(key_salt=<redacted>,value=%s,secret=<redacted>,algorithm=%s): %s", value, algorithm, str(e), exc_info=True)
        raise InvalidAlgorithm(
            "%r is not an algorithm accepted by the hashlib module." % algorithm
        ) from e
    # We need to generate a derived key from our base key. We can do this by
    # passing the key_salt and our base key through a pseudo-random function.
    key = hasher(key_salt + secret).digest()
    logger.debug("salted_hmac(key_salt=<redacted>,value=%s,secret=<redacted>,algorithm=%s): key → %s", value, algorithm, key)
    # If len(key_salt + secret) > block size of the hash algorithm, the above
    # line is redundant and could be replaced by key = key_salt + secret, since
    # the hmac module does the same thing for keys longer than the block size.
    # However, we need to ensure that we *always* do this.
    logger.debug("<<< Exiting salted_hmac(key_salt=<redacted>,value=%s,secret=<redacted>,algorithm=%s)", value, algorithm)
    return hmac.new(key, msg=force_bytes(value), digestmod=hasher)


RANDOM_STRING_CHARS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"


def get_random_string(length, allowed_chars=RANDOM_STRING_CHARS):
    """
    Return a securely generated random string.

    The bit length of the returned value can be calculated with the formula:
        log_2(len(allowed_chars)^length)

    For example, with default `allowed_chars` (26+26+10), this gives:
      * length: 12, bit length =~ 71 bits
      * length: 22, bit length =~ 131 bits
    """
    logger.debug(">>> Entering get_random_string(length=%s,allowed_chars=%s)", length, allowed_chars)
    logger.debug("<<< Exiting get_random_string(length=%s,allowed_chars=%s)", length, allowed_chars)
    return "".join(secrets.choice(allowed_chars) for i in range(length))


def constant_time_compare(val1, val2):
    """Return True if the two strings are equal, False otherwise."""
    logger.debug(">>> Entering constant_time_compare(val1=%s,val2=%s)", val1, val2)
    logger.debug("<<< Exiting constant_time_compare(val1=%s,val2=%s)", val1, val2)
    return secrets.compare_digest(force_bytes(val1), force_bytes(val2))


def pbkdf2(password, salt, iterations, dklen=0, digest=None):
    """Return the hash of password using pbkdf2."""
    logger.debug(">>> Entering pbkdf2(password=<redacted>,salt=<redacted>,iterations=%s,dklen=%s,digest=%s)", iterations, dklen, digest)
    if digest is None:
        digest = hashlib.sha256
    dklen = dklen or None
    password = force_bytes(password)
    logger.debug("pbkdf2(password=<redacted>,salt=<redacted>,iterations=%s,dklen=%s,digest=%s): password → <redacted>", iterations, dklen, digest)
    salt = force_bytes(salt)
    logger.debug("pbkdf2(password=<redacted>,salt=<redacted>,iterations=%s,dklen=%s,digest=%s): salt → %s", iterations, dklen, digest, salt)
    logger.debug("<<< Exiting pbkdf2(password=<redacted>,salt=<redacted>,iterations=%s,dklen=%s,digest=%s)", iterations, dklen, digest)
    return hashlib.pbkdf2_hmac(digest().name, password, salt, iterations, dklen)
