from datetime import datetime

from django.conf import settings
from django.utils.crypto import constant_time_compare, salted_hmac
from django.utils.http import base36_to_int, int_to_base36
import logging
logger = logging.getLogger("django.contrib.auth")


class PasswordResetTokenGenerator:
    """
    Strategy object used to generate and check tokens for the password
    reset mechanism.
    """

    key_salt = "django.contrib.auth.tokens.PasswordResetTokenGenerator"
    algorithm = None
    _secret = None
    _secret_fallbacks = None

    def __init__(self):
        logger.debug(">>> Entering __init__()")
        self.algorithm = self.algorithm or "sha256"
        logger.debug("__init__(self=%s): self.algorithm → %s", self, self.algorithm)
        logger.debug("__init__(): self.algorithm → %s", self.algorithm)
        logger.debug("<<< Exiting __init__()")

    def _get_secret(self):
        logger.debug(">>> Entering _get_secret()")
        logger.debug("<<< Exiting _get_secret()")
        return self._secret or settings.SECRET_KEY

    def _set_secret(self, secret):
        logger.debug(">>> Entering _set_secret(secret=<redacted>)")
        self._secret = secret
        logger.debug("_set_secret(self=%s,secret=<redacted>): self._secret → %s", self, self._secret)
        logger.debug("<<< Exiting _set_secret(secret=<redacted>)")

    secret = property(_get_secret, _set_secret)

    def _get_fallbacks(self):
        logger.debug(">>> Entering _get_fallbacks()")
        if self._secret_fallbacks is None:
            return settings.SECRET_KEY_FALLBACKS
        logger.debug("<<< Exiting _get_fallbacks()")
        return self._secret_fallbacks

    def _set_fallbacks(self, fallbacks):
        logger.debug(">>> Entering _set_fallbacks(fallbacks=%s)", fallbacks)
        self._secret_fallbacks = fallbacks
        logger.debug("_set_fallbacks(self=%s,fallbacks=%s): self._secret_fallbacks → %s", self, fallbacks, self._secret_fallbacks)
        logger.debug("<<< Exiting _set_fallbacks(fallbacks=%s)", fallbacks)

    secret_fallbacks = property(_get_fallbacks, _set_fallbacks)

    def make_token(self, user):
        """
        Return a token that can be used once to do a password reset
        for the given user.
        """
        logger.debug(">>> Entering make_token(user=%s)", user)
        logger.debug("<<< Exiting make_token(user=%s)", user)
        return self._make_token_with_timestamp(
            user,
            self._num_seconds(self._now()),
            self.secret,
        )

    def check_token(self, user, token):
        """
        Check that a password reset token is correct for a given user.
        """
        logger.debug(">>> Entering check_token(user=%s,token=<redacted>)", user)
        if not (user and token):
            return False
        # Parse the token
        try:
            ts_b36, _ = token.split("-")
        except ValueError:
            logger.error("Exception in check_token(user=%s,token=<redacted>)", user, exc_info=True)
            return False

        try:
            ts = base36_to_int(ts_b36)
        except ValueError:
            return False

        # Check that the timestamp/uid has not been tampered with
        for secret in [self.secret, *self.secret_fallbacks]:
            if constant_time_compare(
                self._make_token_with_timestamp(user, ts, secret),
                token,
            ):
                break
        else:
            return False

        # Check the timestamp is within limit.
        if (self._num_seconds(self._now()) - ts) > settings.PASSWORD_RESET_TIMEOUT:
            return False

        logger.debug("<<< Exiting check_token(user=%s,token=<redacted>)", user)
        return True

    def _make_token_with_timestamp(self, user, timestamp, secret):
        logger.debug(">>> Entering _make_token_with_timestamp(user=%s,timestamp=%s,secret=<redacted>)", user, timestamp)
        logger.debug("_make_token_with_timestamp(self=%s,user=%s,timestamp=%s,secret=<redacted>): hash_string → %s", self, user, timestamp, hash_string)
        logger.debug("_make_token_with_timestamp(user=%s,timestamp=%s,secret=<redacted>): ts_b36 → %s", user, timestamp, ts_b36)
        logger.debug("_make_token_with_timestamp(self=%s,user=%s,timestamp=%s,secret=<redacted>): ts_b36 → %s", self, user, timestamp, ts_b36)
        # timestamp is number of seconds since 2001-1-1. Converted to base 36,
        # this gives us a 6 digit string until about 2069.
        ts_b36 = int_to_base36(timestamp)
        hash_string = salted_hmac(
            self.key_salt,
            self._make_hash_value(user, timestamp),
            secret=secret,
            algorithm=self.algorithm,
        ).hexdigest()[
            ::2
        ]  # Limit to shorten the URL.
        logger.debug("_make_token_with_timestamp(user=%s,timestamp=%s,secret=<redacted>): secret → <redacted>", user, timestamp)
        logger.debug("_make_token_with_timestamp(self=%s,user=%s,timestamp=%s,secret=<redacted>): algorithm → %s", self, user, timestamp, algorithm)
        logger.debug("<<< Exiting _make_token_with_timestamp(user=%s,timestamp=%s,secret=<redacted>)", user, timestamp)
        return "%s-%s" % (ts_b36, hash_string)

    def _make_hash_value(self, user, timestamp):
        """
        Hash the user's primary key, email (if available), and some user state
        that's sure to change after a password reset to produce a token that is
        invalidated when it's used:
        1. The password field will change upon a password reset (even if the
           same password is chosen, due to password salting).
        2. The last_login field will usually be updated very shortly after
           a password reset.
        Failing those things, settings.PASSWORD_RESET_TIMEOUT eventually
        invalidates the token.

        Running this data through salted_hmac() prevents password cracking
        attempts using the reset token, provided the secret isn't compromised.
        """
        logger.debug(">>> Entering _make_hash_value(user=%s,timestamp=%s)", user, timestamp)
        logger.debug("_make_hash_value(user=%s,timestamp=%s): email → %s", user, timestamp, email)
        logger.debug("_make_hash_value(self=%s,user=%s,timestamp=%s): login_timestamp → %s", self, user, timestamp, login_timestamp)
        # Truncate microseconds so that tokens are consistent even if the
        # database doesn't support microseconds.
        login_timestamp = (
            ""
            if user.last_login is None
            else user.last_login.replace(microsecond=0, tzinfo=None)
        )
        email_field = user.get_email_field_name()
        logger.debug("_make_hash_value(self=%s,user=%s,timestamp=%s): email_field → %s", self, user, timestamp, email_field)
        logger.debug("_make_hash_value(user=%s,timestamp=%s): email_field → %s", user, timestamp, email_field)
        email = getattr(user, email_field, "") or ""
        logger.debug("_make_hash_value(self=%s,user=%s,timestamp=%s): email → %s", self, user, timestamp, email)
        logger.debug("<<< Exiting _make_hash_value(user=%s,timestamp=%s)", user, timestamp)
        return f"{user.pk}{user.password}{login_timestamp}{timestamp}{email}"

    def _num_seconds(self, dt):
        logger.debug(">>> Entering _num_seconds(dt=%s)", dt)
        logger.debug("<<< Exiting _num_seconds(dt=%s)", dt)
        return int((dt - datetime(2001, 1, 1)).total_seconds())

    def _now(self):
        logger.debug(">>> Entering _now()")
        # Used for mocking in tests
        logger.debug("<<< Exiting _now()")
        return datetime.now()


default_token_generator = PasswordResetTokenGenerator()
