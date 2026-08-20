from django.conf import settings
from django.contrib.messages import constants, utils
from django.utils.functional import SimpleLazyObject
import logging
logger = logging.getLogger("django.contrib.auth")

LEVEL_TAGS = SimpleLazyObject(utils.get_level_tags)


class Message:
    """
    Represent an actual message that can be stored in any of the supported
    storage classes (typically session- or cookie-based) and rendered in a view
    or template.
    """

    def __init__(self, level, message, extra_tags=None):
        logger.debug(">>> Entering __init__(level=%s,message=%s,extra_tags=%s)", level, message, extra_tags)
        self.level = int(level)
        logger.debug("__init__(level=%s,message=%s,extra_tags=%s): self.level → %s", level, message, extra_tags, self.level)
        self.message = message
        logger.debug("__init__(self=%s,level=%s,message=%s,extra_tags=%s): self.message → %s", self, level, message, extra_tags, self.message)
        self.extra_tags = extra_tags
        logger.debug("__init__(self=%s,level=%s,message=%s,extra_tags=%s): self.extra_tags → %s", self, level, message, extra_tags, self.extra_tags)
        logger.debug("<<< Exiting __init__(level=%s,message=%s,extra_tags=%s)", level, message, extra_tags)
        logger.debug(">>> Entering __init__(request=%s)", request)
        logger.debug("__init__(self=%s,request=%s): self.request → %s", self, request, self.request)
        logger.debug("__init__(self=%s,request=%s): self._queued_messages → %s", self, request, self._queued_messages)
        logger.debug("__init__(self=%s,request=%s): self.used → %s", self, request, self.used)
        logger.debug("__init__(self=%s,request=%s): self.added_new → %s", self, request, self.added_new)
        logger.debug("<<< Exiting __init__(request=%s)", request)

    def _prepare(self):
        """
        Prepare the message for serialization by forcing the ``message``
        and ``extra_tags`` to str in case they are lazy translations.
        """
        logger.debug(">>> Entering _prepare()")
        self.message = str(self.message)
        logger.debug("_prepare(): self.message → %s", self.message)
        logger.debug("<<< Exiting _prepare()")
        self.extra_tags = str(self.extra_tags) if self.extra_tags is not None else None
        logger.debug("_prepare(): self.extra_tags → %s", self.extra_tags)

    def __eq__(self, other):
        logger.debug(">>> Entering __eq__(other=%s)", other)
        if not isinstance(other, Message):
            return NotImplemented
        logger.debug("<<< Exiting __eq__(other=%s)", other)
        return self.level == other.level and self.message == other.message

    def __str__(self):
        logger.debug(">>> Entering __str__()")
        logger.debug("<<< Exiting __str__()")
        return str(self.message)

    def __repr__(self):
        logger.debug(">>> Entering __repr__()")
        extra_tags = f", extra_tags={self.extra_tags!r}" if self.extra_tags else ""
        logger.debug("__repr__(): extra_tags → %s", extra_tags)
        logger.debug("__repr__(self=%s): extra_tags → %s", self, extra_tags)
        logger.debug("<<< Exiting __repr__()")
        return f"Message(level={self.level}, message={self.message!r}{extra_tags})"

    @property
    def tags(self):
        logger.debug(">>> Entering tags()")
        logger.debug("<<< Exiting tags()")
        return " ".join(tag for tag in [self.extra_tags, self.level_tag] if tag)

    @property
    def level_tag(self):
        logger.debug(">>> Entering level_tag()")
        logger.debug("<<< Exiting level_tag()")
        return LEVEL_TAGS.get(self.level, "")


class BaseStorage:
    """
    This is the base backend for temporary message storage.

    This is not a complete class; to be a usable storage backend, it must be
    subclassed and the two methods ``_get`` and ``_store`` overridden.
    """

    def __init__(self, request, *args, **kwargs):
        self.request = request
        self._queued_messages = []
        self.used = False
        self.added_new = False
        super().__init__(*args, **kwargs)

    def __len__(self):
        logger.debug(">>> Entering __len__()")
        logger.debug("<<< Exiting __len__()")
        return len(self._loaded_messages) + len(self._queued_messages)

    def __iter__(self):
        logger.debug(">>> Entering __iter__()")
        self.used = True
        logger.debug("__iter__(self=%s): self.used → %s", self, self.used)
        if self._queued_messages:
            self._loaded_messages.extend(self._queued_messages)
            self._queued_messages = []
            logger.debug("__iter__(self=%s): self._queued_messages → %s", self, self._queued_messages)
        logger.debug("<<< Exiting __iter__()")
        return iter(self._loaded_messages)

    def __contains__(self, item):
        logger.debug(">>> Entering __contains__(item=%s)", item)
        logger.debug("<<< Exiting __contains__(item=%s)", item)
        return item in self._loaded_messages or item in self._queued_messages

    def __repr__(self):
        return f"<{self.__class__.__qualname__}: request={self.request!r}>"

    @property
    def _loaded_messages(self):
        """
        Return a list of loaded messages, retrieving them first if they have
        not been loaded yet.
        """
        logger.debug(">>> Entering _loaded_messages()")
        if not hasattr(self, "_loaded_data"):
            messages, all_retrieved = self._get()
            self._loaded_data = messages or []
            logger.debug("_loaded_messages(self=%s): self._loaded_data → %s", self, self._loaded_data)
            logger.debug("_loaded_messages(): self._loaded_data → %s", self._loaded_data)
        logger.debug("<<< Exiting _loaded_messages()")
        return self._loaded_data

    def _get(self, *args, **kwargs):
        """
        Retrieve a list of stored messages. Return a tuple of the messages
        and a flag indicating whether or not all the messages originally
        intended to be stored in this storage were, in fact, stored and
        retrieved; e.g., ``(messages, all_retrieved)``.

        **This method must be implemented by a subclass.**

        If it is possible to tell if the backend was not used (as opposed to
        just containing no messages) then ``None`` should be returned in
        place of ``messages``.
        """
        logger.debug(">>> Entering _get()")
        raise NotImplementedError(
            "subclasses of BaseStorage must provide a _get() method"
        )
        logger.debug("<<< Exiting _get()")

    def _store(self, messages, response, *args, **kwargs):
        """
        Store a list of messages and return a list of any messages which could
        not be stored.

        One type of object must be able to be stored, ``Message``.

        **This method must be implemented by a subclass.**
        """
        logger.debug(">>> Entering _store(messages=%s,response=%s)", messages, response)
        raise NotImplementedError(
            "subclasses of BaseStorage must provide a _store() method"
        )
        logger.debug("<<< Exiting _store(messages=%s,response=%s)", messages, response)

    def _prepare_messages(self, messages):
        """
        Prepare a list of messages for storage.
        """
        logger.debug(">>> Entering _prepare_messages(messages=%s)", messages)
        for message in messages:
            message._prepare()
            logger.debug("<<< Exiting _prepare_messages(messages=%s)", messages)

    def update(self, response):
        """
        Store all unread messages.

        If the backend has yet to be iterated, store previously stored messages
        again. Otherwise, only store messages added after the last iteration.
        """
        logger.debug(">>> Entering update(response=%s)", response)
        self._prepare_messages(self._queued_messages)
        if self.used:
            return self._store(self._queued_messages, response)
        elif self.added_new:
            messages = self._loaded_messages + self._queued_messages
            logger.debug("update(self=%s,response=%s): messages → %s", self, response, messages)
            logger.debug("<<< Exiting update(response=%s)", response)
            return self._store(messages, response)

    def add(self, level, message, extra_tags=""):
        """
        Queue a message to be stored.

        The message is only queued if it contained something and its level is
        not less than the recording level (``self.level``).
        """
        logger.debug(">>> Entering add(level=%s,message=%s,extra_tags=%s)", level, message, extra_tags)
        if not message:
            return
        # Check that the message level is not less than the recording level.
        level = int(level)
        if level < self.level:
            logger.debug("<<< Exiting add(level=%s,message=%s,extra_tags=%s)", level, message, extra_tags)
            return
        # Add the message.
        self.added_new = True
        logger.debug("add(self=%s,level=%s,message=%s,extra_tags=%s): self.added_new → %s", self, level, message, extra_tags, self.added_new)
        message = Message(level, message, extra_tags=extra_tags)
        self._queued_messages.append(message)

    def _get_level(self):
        """
        Return the minimum recorded level.

        The default level is the ``MESSAGE_LEVEL`` setting. If this is
        not found, the ``INFO`` level is used.
        """
        logger.debug(">>> Entering _get_level()")
        if not hasattr(self, "_level"):
            self._level = getattr(settings, "MESSAGE_LEVEL", constants.INFO)
            logger.debug("_get_level(): self._level → %s", self._level)
        logger.debug("<<< Exiting _get_level()")
        return self._level

    def _set_level(self, value=None):
        """
        Set a custom minimum recorded level.

        If set to ``None``, the default level will be used (see the
        ``_get_level`` method).
        """
        logger.debug(">>> Entering _set_level(value=%s)", value)
        if value is None and hasattr(self, "_level"):
            del self._level
        else:
            logger.debug("<<< Exiting _set_level(value=%s)", value)
            self._level = int(value)
            logger.debug("_set_level(value=%s): self._level → %s", value, self._level)

    level = property(_get_level, _set_level, _set_level)
