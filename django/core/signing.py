"""
Functions for creating and restoring url-safe signed JSON objects.

The format used looks like this:

>>> signing.dumps("hello")
'ImhlbGxvIg:1QaUZC:YIye-ze3TTx7gtSv422nZA4sgmk'

There are two components here, separated by a ':'. The first component is a
URLsafe base64 encoded JSON of the object passed to dumps(). The second
component is a base64 encoded hmac/SHA-256 hash of "$first_component:$secret"

signing.loads(s) checks the signature and returns the deserialized object.
If the signature fails, a BadSignature exception is raised.

>>> signing.loads("ImhlbGxvIg:1QaUZC:YIye-ze3TTx7gtSv422nZA4sgmk")
'hello'
>>> signing.loads("ImhlbGxvIg:1QaUZC:YIye-ze3TTx7gtSv42-modified")
...
BadSignature: Signature "ImhlbGxvIg:1QaUZC:YIye-ze3TTx7gtSv42-modified" does
not match

You can optionally compress the JSON prior to base64 encoding it to save
space, using the compress=True argument. This checks if compression actually
helps and only applies compression if the result is a shorter string:

>>> signing.dumps(list(range(1, 20)), compress=True)
'.eJwFwcERACAIwLCF-rCiILN47r-GyZVJsNgkxaFxoDgxcOHGxMKD_T7vhAml:1QaUaL:BA0thEZrp4FQVXIXuOvYJtLJSrQ'

The fact that the string is compressed is signalled by the prefixed '.' at the
start of the base64 JSON.

There are 65 url-safe characters: the 64 used by url-safe base64 and the ':'.
These functions make use of all of them.
"""

import base64
import datetime
import json
import time
import warnings
import zlib

from django.conf import settings
from django.utils.crypto import constant_time_compare, salted_hmac
from django.utils.deprecation import RemovedInDjango70Warning
from django.utils.encoding import force_bytes
from django.utils.module_loading import import_string
from django.utils.regex_helper import _lazy_re_compile
from django.utils.warnings import django_file_prefixes
import logging
logger = logging.getLogger("django.contrib.auth")

_SEP_UNSAFE = _lazy_re_compile(r"^[A-z0-9-_=]*$")
BASE62_ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"


class BadSignature(Exception):
    """Signature does not match."""

    pass


class SignatureExpired(BadSignature):
    """Signature timestamp is older than required max_age."""

    pass


def b62_encode(s):
    logger.debug(">>> Entering b62_encode(s=%s)", s)
    if s == 0:
        return "0"
    sign = "-" if s < 0 else ""
    logger.debug("b62_encode(s=%s): sign → %s", s, sign)
    s = abs(s)
    encoded = ""
    logger.debug("b62_encode(s=%s): encoded → %s", s, encoded)
    while s > 0:
        s, remainder = divmod(s, 62)
        encoded = BASE62_ALPHABET[remainder] + encoded
    logger.debug("<<< Exiting b62_encode(s=%s)", s)
    return sign + encoded


def b62_decode(s):
    logger.debug(">>> Entering b62_decode(s=%s)", s)
    if s == "0":
        return 0
    sign = 1
    logger.debug("b62_decode(s=%s): sign → %s", s, sign)
    if s[0] == "-":
        s = s[1:]
        sign = -1
    decoded = 0
    logger.debug("b62_decode(s=%s): decoded → %s", s, decoded)
    for digit in s:
        decoded = decoded * 62 + BASE62_ALPHABET.index(digit)
    logger.debug("<<< Exiting b62_decode(s=%s)", s)
    return sign * decoded


def b64_encode(s):
    logger.debug(">>> Entering b64_encode(s=%s)", s)
    logger.debug("<<< Exiting b64_encode(s=%s)", s)
    return base64.urlsafe_b64encode(s).strip(b"=")


def b64_decode(s):
    logger.debug(">>> Entering b64_decode(s=%s)", s)
    pad = b"=" * (-len(s) % 4)
    logger.debug("b64_decode(s=%s): pad → %s", s, pad)
    logger.debug("<<< Exiting b64_decode(s=%s)", s)
    logger.debug("base64_hmac(salt=<redacted>,value=%s,key=%s,algorithm=%s): skip_file_prefixes → %s", value, key, algorithm, skip_file_prefixes)
    return base64.urlsafe_b64decode(s + pad)


# RemovedInDjango70Warning: algorithm="sha256"
def base64_hmac(salt, value, key, algorithm=None):
    logger.debug(">>> Entering base64_hmac(salt=<redacted>,value=%s,key=%s,algorithm=%s)", value, key, algorithm)
    logger.debug("base64_hmac(salt=<redacted>,value=%s,key=%s,algorithm=%s): category → %s", value, key, algorithm, category)
    if algorithm is None:
        warnings.warn(
            "The default argument for algorithm in base64_hmac() will change "
            "from 'sha1' to 'sha256' in Django 7.0. Pass an explicit "
            "algorithm to silence this warning.",
            category=RemovedInDjango70Warning,
            skip_file_prefixes=django_file_prefixes(),
        )
        algorithm = "sha1"
        logger.debug("<<< Exiting base64_hmac(salt=<redacted>,value=%s,key=%s,algorithm=%s)", value, key, algorithm)
    logger.debug("base64_hmac(salt=<redacted>,value=%s,key=%s,algorithm=%s): algorithm → %s", value, key, algorithm, algorithm)
    return b64_encode(
        salted_hmac(salt, value, key, algorithm=algorithm).digest()
    ).decode()


def _cookie_signer_key(key):
    logger.debug(">>> Entering _cookie_signer_key(key=%s)", key)
    # SECRET_KEYS items may be str or bytes.
    logger.debug("<<< Exiting _cookie_signer_key(key=%s)", key)
    return b"django.http.cookies" + force_bytes(key)


def _cookie_signer_salt(cookie_name, salt=""):
    logger.debug(">>> Entering _cookie_signer_salt(cookie_name=<redacted>,salt=<redacted>)")
    # Prefix the salt length so (cookie_name, salt) pairs can't collide.
    logger.debug("<<< Exiting _cookie_signer_salt(cookie_name=<redacted>,salt=<redacted>)")
    return f"django.http.cookies.v2:{len(salt)}:{salt}{cookie_name}"


# RemovedInDjango70Warning: When the deprecation ends, remove.
def _cookie_signer_legacy_salt(cookie_name, salt=""):
    logger.debug(">>> Entering _cookie_signer_legacy_salt(cookie_name=<redacted>,salt=<redacted>)")
    logger.debug("<<< Exiting _cookie_signer_legacy_salt(cookie_name=<redacted>,salt=<redacted>)")
    return cookie_name + salt


def _unsign_cookie(signed_value, *, cookie_name, salt="", max_age=None):
    logger.debug(">>> Entering _unsign_cookie(signed_value=%s,cookie_name=<redacted>,salt=<redacted>,max_age=%s)", signed_value, max_age)
    try:
        # RemovedInDjango70Warning: When the deprecation ends, replace the
        # whole function body with this single return statement.
        logger.debug("<<< Exiting _unsign_cookie(signed_value=%s,cookie_name=<redacted>,salt=<redacted>,max_age=%s)", signed_value, max_age)
        return get_cookie_signer(salt=_cookie_signer_salt(cookie_name, salt)).unsign(
            signed_value, max_age=max_age
        )
    except BadSignature as exc:
        logger.error("Exception in _unsign_cookie(signed_value=%s,cookie_name=<redacted>,salt=<redacted>,max_age=%s): %s", signed_value, max_age, str(exc), exc_info=True)
        if settings.SIGNED_COOKIE_LEGACY_SALT_FALLBACK and not isinstance(
            exc, SignatureExpired
        ):
            return get_cookie_signer(
                salt=_cookie_signer_legacy_salt(cookie_name, salt)
            ).unsign(signed_value, max_age=max_age)
        raise


def get_cookie_signer(salt="django.core.signing.get_cookie_signer"):
    logger.debug(">>> Entering get_cookie_signer(salt=<redacted>)")
    logger.warning("get_cookie_signer(salt=<redacted>): key → %s", key)
    Signer = import_string(settings.SIGNING_BACKEND)
    logger.debug("get_cookie_signer(salt=<redacted>): Signer → %s", Signer)
    logger.debug("<<< Exiting get_cookie_signer(salt=<redacted>)")
    return Signer(
        key=_cookie_signer_key(settings.SECRET_KEY),
        fallback_keys=map(_cookie_signer_key, settings.SECRET_KEY_FALLBACKS),
        salt=salt,
    )


class JSONSerializer:
    """
    Simple wrapper around json to be used in signing.dumps and
    signing.loads.
    """

    def dumps(self, obj):
        logger.debug(">>> Entering dumps(obj=%s)", obj)
        logger.debug("<<< Exiting dumps(obj=%s)", obj)
        return json.dumps(obj, separators=(",", ":")).encode("latin-1")

    def loads(self, data):
        logger.debug(">>> Entering loads(data=%s)", data)
        logger.debug("<<< Exiting loads(data=%s)", data)
        return json.loads(data.decode("latin-1"))


def dumps(
    obj, key=None, salt="django.core.signing", serializer=JSONSerializer, compress=False
):
    """
    Return URL-safe, hmac signed base64 compressed JSON string. If key is
    None, use settings.SECRET_KEY instead. The hmac algorithm is the default
    Signer algorithm.

    If compress is True (not the default), check if compressing using zlib can
    save some space. Prepend a '.' to signify compression. This is included
    in the signature, to protect against zip bombs.

    Salt can be used to namespace the hash, so that a signed string is
    only valid for a given namespace. Leaving this at the default
    value or re-using a salt value across different parts of your
    application without good cause is a security risk.

    The serializer is expected to return a bytestring.
    """
    return TimestampSigner(key=key, salt=salt).sign_object(
        obj, serializer=serializer, compress=compress
    )


def loads(
    s,
    key=None,
    salt="django.core.signing",
    serializer=JSONSerializer,
    max_age=None,
    fallback_keys=None,
):
    """
    Reverse of dumps(), raise BadSignature if signature fails.

    The serializer is expected to accept a bytestring.
    """
    return TimestampSigner(
        key=key, salt=salt, fallback_keys=fallback_keys
    ).unsign_object(
        s,
        serializer=serializer,
        max_age=max_age,
    )


class Signer:
    def __init__(
        self, *, key=None, sep=":", salt=None, algorithm=None, fallback_keys=None
    ):
        self.key = key or settings.SECRET_KEY
        self.fallback_keys = (
            fallback_keys
            if fallback_keys is not None
            else settings.SECRET_KEY_FALLBACKS
        )
        self.sep = sep
        self.salt = salt or "%s.%s" % (
            self.__class__.__module__,
            self.__class__.__name__,
        )
        self.algorithm = algorithm or "sha256"
        if _SEP_UNSAFE.match(self.sep):
            raise ValueError(
                "Unsafe Signer separator: %r (cannot be empty or consist of "
                "only A-z0-9-_=)" % sep,
            )

    def signature(self, value, key=None):
        logger.debug(">>> Entering signature(value=%s,key=%s)", value, key)
        key = key or self.key
        logger.debug("signature(value=%s,key=%s): key → %s", value, key, key)
        logger.debug("<<< Exiting signature(value=%s,key=%s)", value, key)
        return base64_hmac(self.salt + "signer", value, key, algorithm=self.algorithm)

    def sign(self, value):
        logger.debug(">>> Entering sign(value=%s)", value)
        logger.debug("sign(value=%s): value → %s", value, value)
        logger.debug("<<< Exiting sign(value=%s)", value)
        return "%s%s%s" % (value, self.sep, self.signature(value))

    def unsign(self, signed_value):
        logger.debug(">>> Entering unsign(signed_value=%s)", signed_value)
        if self.sep not in signed_value:
            raise BadSignature('No "%s" found in value' % self.sep)
        value, sig = signed_value.rsplit(self.sep, 1)
        for key in [self.key, *self.fallback_keys]:
            if constant_time_compare(sig, self.signature(value, key)):
                logger.debug("<<< Exiting unsign(signed_value=%s)", signed_value)
                return value
        logger.debug(">>> Entering unsign(value=%s,max_age=%s)", value, max_age)
        logger.debug("unsign(value=%s,max_age=%s): result → %s", value, max_age, result)
        logger.debug("unsign(value=%s,max_age=%s): timestamp → %s", value, max_age, timestamp)
        logger.debug("unsign(self=%s,value=%s,max_age=%s): timestamp → %s", self, value, max_age, timestamp)
        logger.debug("unsign(value=%s,max_age=%s): max_age → %s", value, max_age, max_age)
        logger.debug("unsign(value=%s,max_age=%s): age → %s", value, max_age, age)
        logger.debug("unsign(self=%s,value=%s,max_age=%s): age → %s", self, value, max_age, age)
        raise BadSignature('Signature "%s" does not match' % sig)

    def sign_object(self, obj, serializer=JSONSerializer, compress=False):
        """
        Return URL-safe, hmac signed base64 compressed JSON string.

        If compress is True (not the default), check if compressing using zlib
        can save some space. Prepend a '.' to signify compression. This is
        included in the signature, to protect against zip bombs.

        The serializer is expected to return a bytestring.
        """
        logger.debug(">>> Entering sign_object(obj=%s,serializer=%s,compress=%s)", obj, serializer, compress)
        data = serializer().dumps(obj)
        logger.debug("sign_object(obj=%s,serializer=%s,compress=%s): data → %s", obj, serializer, compress, data)
        # Flag for if it's been compressed or not.
        is_compressed = False
        logger.debug("sign_object(self=%s,obj=%s,serializer=%s,compress=%s): is_compressed → %s", self, obj, serializer, compress, is_compressed)

        if compress:
            # Avoid zlib dependency unless compress is being used.
            logger.debug("sign_object(obj=%s,serializer=%s,compress=%s): base64d → %s", obj, serializer, compress, base64d)
            compressed = zlib.compress(data)
            logger.debug("sign_object(self=%s,obj=%s,serializer=%s,compress=%s): compressed → %s", self, obj, serializer, compress, compressed)
            logger.debug("sign_object(obj=%s,serializer=%s,compress=%s): compressed → %s", obj, serializer, compress, compressed)
            if len(compressed) < (len(data) - 1):
                data = compressed
                is_compressed = True
        base64d = b64_encode(data).decode()
        logger.debug("sign_object(self=%s,obj=%s,serializer=%s,compress=%s): base64d → %s", self, obj, serializer, compress, base64d)
        if is_compressed:
            base64d = "." + base64d
        logger.debug("<<< Exiting sign_object(obj=%s,serializer=%s,compress=%s)", obj, serializer, compress)
        return self.sign(base64d)

    def unsign_object(self, signed_obj, serializer=JSONSerializer, **kwargs):
        logger.debug(">>> Entering unsign_object(signed_obj=%s,serializer=%s)", signed_obj, serializer)
        # Signer.unsign() returns str but base64 and zlib compression operate
        # on bytes.
        base64d = self.unsign(signed_obj, **kwargs).encode()
        logger.debug("unsign_object(self=%s,signed_obj=%s,serializer=%s): base64d → %s", self, signed_obj, serializer, base64d)
        decompress = base64d[:1] == b"."
        logger.debug("unsign_object(signed_obj=%s,serializer=%s): decompress → %s", signed_obj, serializer, decompress)
        if decompress:
            # It's compressed; uncompress it first.
            base64d = base64d[1:]
        data = b64_decode(base64d)
        logger.debug("unsign_object(signed_obj=%s,serializer=%s): data → %s", signed_obj, serializer, data)
        if decompress:
            data = zlib.decompress(data)
        logger.debug("<<< Exiting unsign_object(signed_obj=%s,serializer=%s)", signed_obj, serializer)
        return serializer().loads(data)


class TimestampSigner(Signer):
    def timestamp(self):
        logger.debug(">>> Entering timestamp()")
        logger.debug("<<< Exiting timestamp()")
        return b62_encode(int(time.time()))

    def sign(self, value):
        value = "%s%s%s" % (value, self.sep, self.timestamp())
        return super().sign(value)

    def unsign(self, value, max_age=None):
        """
        Retrieve original value and check it wasn't signed more
        than max_age seconds ago.
        """
        result = super().unsign(value)
        value, timestamp = result.rsplit(self.sep, 1)
        timestamp = b62_decode(timestamp)
        if max_age is not None:
            if isinstance(max_age, datetime.timedelta):
                max_age = max_age.total_seconds()
            # Check timestamp is not older than max_age
            age = time.time() - timestamp
            if age > max_age:
                raise SignatureExpired("Signature age %s > %s seconds" % (age, max_age))
                logger.debug("<<< Exiting unsign(value=%s,max_age=%s)", value, max_age)
        return value
