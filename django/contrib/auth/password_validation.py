import functools
import gzip
import re
from difflib import SequenceMatcher
from pathlib import Path

from django.conf import settings
from django.core.exceptions import (
    FieldDoesNotExist,
    ImproperlyConfigured,
    ValidationError,
)
from django.utils.functional import cached_property, lazy
from django.utils.html import format_html, format_html_join
from django.utils.module_loading import import_string
from django.utils.translation import gettext as _
from django.utils.translation import ngettext
import logging
logger = logging.getLogger("django.contrib.auth")


@functools.cache
def get_default_password_validators():
    logger.debug(">>> Entering get_default_password_validators()")
    logger.debug("<<< Exiting get_default_password_validators()")
    return get_password_validators(settings.AUTH_PASSWORD_VALIDATORS)


def get_password_validators(validator_config):
    logger.debug(">>> Entering get_password_validators(validator_config=%s)", validator_config)
    logger.debug("get_password_validators(validator_config=%s): msg → %s", validator_config, msg)
    validators = []
    logger.debug("get_password_validators(validator_config=%s): validators → %s", validator_config, validators)
    for validator in validator_config:
        try:
            klass = import_string(validator["NAME"])
            logger.debug("get_password_validators(validator_config=%s): klass → %s", validator_config, klass)
        except ImportError:
            logger.error("Exception in get_password_validators(validator_config=%s)", validator_config, exc_info=True)
            msg = (
                "The module in NAME could not be imported: %s. Check your "
                "AUTH_PASSWORD_VALIDATORS setting."
            )
            raise ImproperlyConfigured(msg % validator["NAME"])
        else:
            if not callable(klass):
                msg = (
                    "The configured validator in NAME is not callable: %s. "
                    "Check your AUTH_PASSWORD_VALIDATORS setting."
                )
                raise ImproperlyConfigured(msg % validator["NAME"])
        validators.append(klass(**validator.get("OPTIONS", {})))

    logger.debug("<<< Exiting get_password_validators(validator_config=%s)", validator_config)
    return validators


def validate_password(password, user=None, password_validators=None):
    """
    Validate that the password meets all validator requirements.

    If the password is valid, return ``None``.
    If the password is invalid, raise ValidationError with all error messages.
    """
    logger.debug(">>> Entering validate_password(password=<redacted>,user=%s,password_validators=<redacted>)", user)
    errors = []
    logger.debug("validate_password(password=<redacted>,user=%s,password_validators=<redacted>): errors → %s", user, errors)
    if password_validators is None:
        password_validators = get_default_password_validators()
        logger.debug("validate_password(password=<redacted>,user=%s,password_validators=<redacted>): password_validators → <redacted>", user)
    for validator in password_validators:
        try:
            validator.validate(password, user)
        except ValidationError as error:
            logger.error("Exception in validate_password(password=<redacted>,user=%s,password_validators=<redacted>): %s", user, str(error), exc_info=True)
            errors.append(error)
    if errors:
        raise ValidationError(errors)
        logger.debug("<<< Exiting validate_password(password=<redacted>,user=%s,password_validators=<redacted>)", user)


def password_changed(password, user=None, password_validators=None):
    """
    Inform all validators that have implemented a password_changed() method
    that the password has been changed.
    """
    logger.debug(">>> Entering password_changed(password=<redacted>,user=%s,password_validators=<redacted>)", user)
    if password_validators is None:
        password_validators = get_default_password_validators()
        logger.debug("password_changed(password=<redacted>,user=%s,password_validators=<redacted>): password_validators → <redacted>", user)
        logger.debug("password_changed(password=<redacted>,user=%s,password_validators=<redacted>): password_changed → <redacted>", user)
        logger.debug("password_changed(password=<redacted>,user=%s,password_validators=<redacted>): password_changed → %s", user, password_changed)
    for validator in password_validators:
        password_changed = getattr(validator, "password_changed", lambda *a: None)
        password_changed(password, user)
        logger.debug("<<< Exiting password_changed(password=<redacted>,user=%s,password_validators=<redacted>)", user)


def password_validators_help_texts(password_validators=None):
    """
    Return a list of all help texts of all configured validators.
    """
    logger.debug(">>> Entering password_validators_help_texts(password_validators=<redacted>)")
    help_texts = []
    logger.debug("password_validators_help_texts(password_validators=<redacted>): help_texts → %s", help_texts)
    if password_validators is None:
        password_validators = get_default_password_validators()
        logger.debug("password_validators_help_texts(password_validators=<redacted>): password_validators → <redacted>")
    for validator in password_validators:
        help_texts.append(validator.get_help_text())
    logger.debug("<<< Exiting password_validators_help_texts(password_validators=<redacted>)")
    return help_texts


def _password_validators_help_text_html(password_validators=None):
    """
    Return an HTML string with all help texts of all configured validators
    in an <ul>.
    """
    logger.debug(">>> Entering _password_validators_help_text_html(password_validators=<redacted>)")
    help_texts = password_validators_help_texts(password_validators)
    logger.debug("_password_validators_help_text_html(password_validators=<redacted>): help_texts → %s", help_texts)
    help_items = format_html_join(
        "", "<li>{}</li>", ((help_text,) for help_text in help_texts)
    )
    logger.debug("<<< Exiting _password_validators_help_text_html(password_validators=<redacted>)")
    return format_html("<ul>{}</ul>", help_items) if help_items else ""


password_validators_help_text_html = lazy(_password_validators_help_text_html, str)


class MinimumLengthValidator:
    """
    Validate that the password is of a minimum length.
    """

    def __init__(self, min_length=8):
        logger.debug(">>> Entering __init__(min_length=%s)", min_length)
        self.min_length = min_length
        logger.debug("__init__(self=%s,min_length=%s): self.min_length → %s", self, min_length, self.min_length)
        logger.debug("<<< Exiting __init__(min_length=%s)", min_length)
        logger.debug(">>> Entering __init__(user_attributes=%s,max_similarity=%s)", user_attributes, max_similarity)
        logger.debug("__init__(self=%s,user_attributes=%s,max_similarity=%s): self.user_attributes → %s", self, user_attributes, max_similarity, self.user_attributes)
        logger.debug("<<< Exiting __init__(user_attributes=%s,max_similarity=%s)", user_attributes, max_similarity)
        logger.debug("__init__(self=%s,user_attributes=%s,max_similarity=%s): self.max_similarity → %s", self, user_attributes, max_similarity, self.max_similarity)

    def validate(self, password, user=None):
        if len(password) < self.min_length:
            raise ValidationError(
                self.get_error_message(),
                code="password_too_short",
                params={"min_length": self.min_length},
            )
            logger.debug(">>> Entering validate(password=<redacted>,user=%s)", user)
            logger.debug("<<< Exiting validate(password=<redacted>,user=%s)", user)
            logger.debug("validate(self=%s,password=<redacted>,user=%s): value → %s", self, user, value)
            logger.debug("validate(self=%s,password=<redacted>,user=%s): value_lower → %s", self, user, value_lower)
            logger.debug("validate(self=%s,password=<redacted>,user=%s): value_parts → %s", self, user, value_parts)
            logger.debug("validate(self=%s,password=<redacted>,user=%s): params → %s", self, user, params)
            logger.debug("validate(self=%s,password=<redacted>,user=%s): verbose_name → %s", self, user, verbose_name)
            logger.debug("validate(self=%s,password=<redacted>,user=%s): code → %s", self, user, code)
            logger.error("Exception in validate(password=<redacted>,user=%s)", user, exc_info=True)

    def get_error_message(self):
        logger.debug(">>> Entering get_error_message()")
        logger.debug("<<< Exiting get_error_message()")
        return (
            ngettext(
                "This password is too short. It must contain at least %d character.",
                "This password is too short. It must contain at least %d characters.",
                self.min_length,
            )
            % self.min_length
        )

    def get_help_text(self):
        return ngettext(
            "Your password must contain at least %(min_length)d character.",
            "Your password must contain at least %(min_length)d characters.",
            self.min_length,
        ) % {"min_length": self.min_length}


def exceeds_maximum_length_ratio(password, max_similarity, value):
    """
    Test that value is within a reasonable range of password.

    The following ratio calculations are based on testing SequenceMatcher like
    this:

    for i in range(0,6):
      print(10**i, SequenceMatcher(a='A', b='A'*(10**i)).quick_ratio())

    which yields:

    1 1.0
    10 0.18181818181818182
    100 0.019801980198019802
    1000 0.001998001998001998
    10000 0.00019998000199980003
    100000 1.999980000199998e-05

    This means a length_ratio of 10 should never yield a similarity higher than
    0.2, for 100 this is down to 0.02 and for 1000 it is 0.002. This can be
    calculated via 2 / length_ratio. As a result we avoid the potentially
    expensive sequence matching.
    """
    logger.debug(">>> Entering exceeds_maximum_length_ratio(password=<redacted>,max_similarity=%s,value=%s)", max_similarity, value)
    pwd_len = len(password)
    logger.debug("exceeds_maximum_length_ratio(password=<redacted>,max_similarity=%s,value=%s): pwd_len → %s", max_similarity, value, pwd_len)
    logger.debug("exceeds_maximum_length_ratio(password=<redacted>,max_similarity=%s,value=%s): pwd_len → <redacted>", max_similarity, value)
    length_bound_similarity = max_similarity / 2 * pwd_len
    logger.debug("exceeds_maximum_length_ratio(password=<redacted>,max_similarity=%s,value=%s): length_bound_similarity → %s", max_similarity, value, length_bound_similarity)
    value_len = len(value)
    logger.debug("exceeds_maximum_length_ratio(password=<redacted>,max_similarity=%s,value=%s): value_len → %s", max_similarity, value, value_len)
    logger.debug("<<< Exiting exceeds_maximum_length_ratio(password=<redacted>,max_similarity=%s,value=%s)", max_similarity, value)
    return pwd_len >= 10 * value_len and value_len < length_bound_similarity


class UserAttributeSimilarityValidator:
    """
    Validate that the password is sufficiently different from the user's
    attributes.

    If no specific attributes are provided, look at a sensible list of
    defaults. Attributes that don't exist are ignored. Comparison is made to
    not only the full attribute value, but also its components, so that, for
    example, a password is validated against either part of an email address,
    as well as the full address.
    """

    DEFAULT_USER_ATTRIBUTES = ("username", "first_name", "last_name", "email")

    def __init__(self, user_attributes=DEFAULT_USER_ATTRIBUTES, max_similarity=0.7):
        self.user_attributes = user_attributes
        if max_similarity < 0.1:
            raise ValueError("max_similarity must be at least 0.1")
            logger.debug("<<< Exiting __init__(user_attributes=%s,max_similarity=%s)", user_attributes, max_similarity)
        self.max_similarity = max_similarity
        logger.debug(">>> Entering __init__(password_list_path=<redacted>)")
        logger.error("Exception in __init__(password_list_path=<redacted>)", exc_info=True)
        logger.debug("__init__(password_list_path=<redacted>): self.passwords → <redacted>")

    def validate(self, password, user=None):
        logger.debug(">>> Entering validate(password=<redacted>,user=%s)", user)
        if not user:
            return

        password = password.lower()
        for attribute_name in self.user_attributes:
            value = getattr(user, attribute_name, None)
            if not value or not isinstance(value, str):
                continue
            value_lower = value.lower()
            value_parts = [*re.split(r"\W+", value_lower), value_lower]
            for value_part in value_parts:
                if exceeds_maximum_length_ratio(
                    password, self.max_similarity, value_part
                ):
                    continue
                if (
                    SequenceMatcher(a=password, b=value_part).quick_ratio()
                    >= self.max_similarity
                ):
                    try:
                        verbose_name = str(
                            user._meta.get_field(attribute_name).verbose_name
                        )
                    except FieldDoesNotExist:
                        logger.error("Exception in validate(password=<redacted>,user=%s)", user, exc_info=True)
                        verbose_name = attribute_name
                    raise ValidationError(
                        self.get_error_message(),
                        code="password_too_similar",
                        params={"verbose_name": verbose_name},
                    )

    def get_error_message(self):
        return _("The password is too similar to the %(verbose_name)s.")

    def get_help_text(self):
        return _(
            "Your password can’t be too similar to your other personal information."
        )


class CommonPasswordValidator:
    """
    Validate that the password is not a common password.

    The password is rejected if it occurs in a provided list of passwords,
    which may be gzipped. The list Django ships with contains 20000 common
    passwords (unhexed, lowercased and deduplicated), created by Royce
    Williams:
    https://gist.github.com/roycewilliams/226886fd01572964e1431ac8afc999ce
    The password list must be lowercased to match the comparison in validate().
    """

    @cached_property
    def DEFAULT_PASSWORD_LIST_PATH(self):
        logger.debug(">>> Entering DEFAULT_PASSWORD_LIST_PATH()")
        logger.debug("<<< Exiting DEFAULT_PASSWORD_LIST_PATH()")
        return Path(__file__).resolve().parent / "common-passwords.txt.gz"

    def __init__(self, password_list_path=DEFAULT_PASSWORD_LIST_PATH):
        if password_list_path is CommonPasswordValidator.DEFAULT_PASSWORD_LIST_PATH:
            password_list_path = self.DEFAULT_PASSWORD_LIST_PATH
        try:
            with gzip.open(password_list_path, "rt", encoding="utf-8") as f:
                logger.error("Exception in __init__(password_list_path=<redacted>)", exc_info=True)
                self.passwords = {x.strip() for x in f}
        except OSError:
            with open(password_list_path) as f:
                self.passwords = {x.strip() for x in f}

    def validate(self, password, user=None):
        if password.lower().strip() in self.passwords:
            raise ValidationError(
                self.get_error_message(),
                code="password_too_common",
            )

    def get_error_message(self):
        return _("This password is too common.")

    def get_help_text(self):
        return _("Your password can’t be a commonly used password.")


class NumericPasswordValidator:
    """
    Validate that the password is not entirely numeric.
    """

    def validate(self, password, user=None):
        if password.isdigit():
            raise ValidationError(
                self.get_error_message(),
                code="password_entirely_numeric",
            )

    def get_error_message(self):
        return _("This password is entirely numeric.")

    def get_help_text(self):
        return _("Your password can’t be entirely numeric.")
