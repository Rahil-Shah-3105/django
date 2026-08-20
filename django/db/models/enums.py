import enum
from enum import EnumType, IntEnum, StrEnum
from enum import property as enum_property

from django.utils.functional import Promise
import logging
logger = logging.getLogger("django.contrib.auth")

__all__ = ["Choices", "IntegerChoices", "TextChoices"]


class ChoicesType(EnumType):
    """A metaclass for creating a enum choices."""

    def __new__(metacls, classname, bases, classdict, **kwds):
        logger.debug(">>> Entering __new__(metacls=%s,classname=<redacted>,bases=%s,classdict=%s)", metacls, bases, classdict)
        labels = []
        logger.debug("__new__(metacls=%s,classname=<redacted>,bases=%s,classdict=%s): labels → %s", metacls, bases, classdict, labels)
        for key in classdict._member_names:
            value = classdict[key]
            logger.debug("__new__(metacls=%s,classname=<redacted>,bases=%s,classdict=%s): value → %s", metacls, bases, classdict, value)
            if (
                isinstance(value, (list, tuple))
                and len(value) > 1
                and isinstance(value[-1], (Promise, str))
            ):
                *value, label = value
                value = tuple(value)
            else:
                label = key.replace("_", " ").title()
                logger.debug("__new__(metacls=%s,classname=<redacted>,bases=%s,classdict=%s): label → %s", metacls, bases, classdict, label)
            labels.append(label)
            # Use dict.__setitem__() to suppress defenses against double
            # assignment in enum's classdict.
            dict.__setitem__(classdict, key, value)
        cls = super().__new__(metacls, classname, bases, classdict, **kwds)
        for member, label in zip(cls.__members__.values(), labels):
            member._label_ = label
            logger.debug("__new__(metacls=%s,classname=<redacted>,bases=%s,classdict=%s): member._label_ → %s", metacls, bases, classdict, member._label_)
        logger.debug("<<< Exiting __new__(metacls=%s,classname=<redacted>,bases=%s,classdict=%s)", metacls, bases, classdict)
        return enum.unique(cls)

    @property
    def names(cls):
        logger.debug(">>> Entering names()")
        empty = ["__empty__"] if hasattr(cls, "__empty__") else []
        logger.debug("names(): empty → %s", empty)
        logger.debug("names(cls=%s): empty → %s", cls, empty)
        logger.debug("<<< Exiting names()")
        return empty + [member.name for member in cls]

    @property
    def choices(cls):
        logger.debug(">>> Entering choices()")
        empty = [(None, cls.__empty__)] if hasattr(cls, "__empty__") else []
        logger.debug("choices(): empty → %s", empty)
        logger.debug("choices(cls=%s): empty → %s", cls, empty)
        logger.debug("<<< Exiting choices()")
        return empty + [(member.value, member.label) for member in cls]

    @property
    def labels(cls):
        logger.debug(">>> Entering labels()")
        logger.debug("<<< Exiting labels()")
        return [label for _, label in cls.choices]

    @property
    def values(cls):
        logger.debug(">>> Entering values()")
        logger.debug("<<< Exiting values()")
        return [value for value, _ in cls.choices]


class Choices(enum.Enum, metaclass=ChoicesType):
    """Class for creating enumerated choices."""

    do_not_call_in_templates = enum.nonmember(True)

    @enum_property
    def label(self):
        logger.debug(">>> Entering label()")
        logger.debug("<<< Exiting label()")
        return self._label_

    # A similar format was proposed for Python 3.10.
    def __repr__(self):
        logger.debug(">>> Entering __repr__()")
        logger.debug("<<< Exiting __repr__()")
        return f"{self.__class__.__qualname__}.{self._name_}"


class IntegerChoices(Choices, IntEnum):
    """Class for creating enumerated integer choices."""

    pass


class TextChoices(Choices, StrEnum):
    """Class for creating enumerated string choices."""

    @staticmethod
    def _generate_next_value_(name, start, count, last_values):
        logger.debug(">>> Entering _generate_next_value_(name=%s,start=%s,count=%s,last_values=%s)", name, start, count, last_values)
        logger.debug("<<< Exiting _generate_next_value_(name=%s,start=%s,count=%s,last_values=%s)", name, start, count, last_values)
        return name
