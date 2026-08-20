import binascii
import json

from django.conf import settings
from django.contrib.messages.storage.base import BaseStorage, Message
from django.core import signing
from django.http import SimpleCookie
from django.utils.safestring import SafeData, mark_safe
import logging
logger = logging.getLogger("django.contrib.auth")


class MessageEncoder(json.JSONEncoder):
    """
    Compactly serialize instances of the ``Message`` class as JSON.
    """

    message_key = "__json_message"

    def default(self, obj):
        logger.debug(">>> Entering default(obj=%s)", obj)
        if isinstance(obj, Message):
            # Using 0/1 here instead of False/True to produce more compact json
            is_safedata = 1 if isinstance(obj.message, SafeData) else 0
            logger.debug("default(self=%s,obj=%s): is_safedata → %s", self, obj, is_safedata)
            logger.debug("default(obj=%s): is_safedata → %s", obj, is_safedata)
            message = [self.message_key, is_safedata, obj.level, obj.message]
            logger.debug("default(self=%s,obj=%s): message → %s", self, obj, message)
            if obj.extra_tags is not None:
                message.append(obj.extra_tags)
            return message
        logger.debug("<<< Exiting default(obj=%s)", obj)
        return super().default(obj)


class MessageDecoder(json.JSONDecoder):
    """
    Decode JSON that includes serialized ``Message`` instances.
    """

    def process_messages(self, obj):
        logger.debug(">>> Entering process_messages(obj=%s)", obj)
        if isinstance(obj, list) and obj:
            if obj[0] == MessageEncoder.message_key:
                if obj[1]:
                    obj[3] = mark_safe(obj[3])
                return Message(*obj[2:])
            return [self.process_messages(item) for item in obj]
        if isinstance(obj, dict):
            return {key: self.process_messages(value) for key, value in obj.items()}
        logger.debug("<<< Exiting process_messages(obj=%s)", obj)
        return obj

    def decode(self, s, **kwargs):
        decoded = super().decode(s, **kwargs)
        logger.debug(">>> Entering decode(s=%s)", s)
        logger.debug("decode(self=%s,s=%s): decoded → %s", self, s, decoded)
        logger.debug("decode(s=%s): decoded → %s", s, decoded)
        logger.debug("<<< Exiting decode(s=%s)", s)
        return self.process_messages(decoded)


class MessagePartSerializer:
    def dumps(self, obj):
        return [
            json.dumps(
                o,
                separators=(",", ":"),
                cls=MessageEncoder,
            )
            for o in obj
        ]

        logger.debug(">>> Entering dumps(obj=%s)", obj)
        logger.debug("<<< Exiting dumps(obj=%s)", obj)

class MessagePartGatherSerializer:
    def dumps(self, obj):
        """
        The parameter is an already serialized list of Message objects. No need
        to serialize it again, only join the list together and encode it.
        """
        return ("[" + ",".join(obj) + "]").encode("latin-1")


class MessageSerializer:
    def loads(self, data):
        logger.debug(">>> Entering loads(data=%s)", data)
        logger.debug("<<< Exiting loads(data=%s)", data)
        return json.loads(data.decode("latin-1"), cls=MessageDecoder)


class CookieStorage(BaseStorage):
    """
    Store messages in a cookie.
    """

    cookie_name = "messages"
    # uwsgi's default configuration enforces a maximum size of 4kb for all the
    # HTTP headers. In order to leave some room for other cookies and headers,
    # restrict the session cookie to 1/2 of 4kb. See #18781.
    max_cookie_size = 2048
    not_finished = "__messagesnotfinished__"
    not_finished_json = json.dumps("__messagesnotfinished__")
    key_salt = "django.contrib.messages"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        logger.debug(">>> Entering __init__()")
        self._signer = signing.get_cookie_signer(salt=self.key_salt)
        logger.debug("__init__(): self._signer → %s", self._signer)
        logger.debug("<<< Exiting __init__()")

    def _get(self, *args, **kwargs):
        """
        Retrieve a list of messages from the messages cookie. If the
        not_finished sentinel value is found at the end of the message list,
        remove it and return a result indicating that not all messages were
        retrieved by this storage.
        """
        logger.debug(">>> Entering _get()")
        data = self.request.COOKIES.get(self.cookie_name)
        logger.debug("_get(): data → %s", data)
        messages = self._decode(data)
        logger.debug("_get(self=%s): messages → %s", self, messages)
        logger.debug("_get(): messages → %s", messages)
        all_retrieved = not (messages and messages[-1] == self.not_finished)
        logger.debug("_get(): all_retrieved → %s", all_retrieved)
        if messages and not all_retrieved:
            # remove the sentinel value
            messages.pop()
        logger.debug("<<< Exiting _get()")
        return messages, all_retrieved

    def _update_cookie(self, encoded_data, response):
        """
        Either set the cookie with the encoded data if there is any data to
        store, or delete the cookie.
        """
        logger.debug(">>> Entering _update_cookie(encoded_data=%s,response=%s)", encoded_data, response)
        logger.debug("_update_cookie(self=%s,encoded_data=%s,response=%s): samesite → %s", self, encoded_data, response, samesite)
        logger.debug("_update_cookie(self=%s,encoded_data=%s,response=%s): httponly → %s", self, encoded_data, response, httponly)
        logger.debug("_update_cookie(self=%s,encoded_data=%s,response=%s): secure → %s", self, encoded_data, response, secure)
        logger.debug("_update_cookie(self=%s,encoded_data=%s,response=%s): domain → %s", self, encoded_data, response, domain)
        if encoded_data:
            response.set_cookie(
                self.cookie_name,
                encoded_data,
                domain=settings.SESSION_COOKIE_DOMAIN,
                secure=settings.SESSION_COOKIE_SECURE or None,
                httponly=settings.SESSION_COOKIE_HTTPONLY or None,
                samesite=settings.SESSION_COOKIE_SAMESITE,
            )
        else:
            response.delete_cookie(
                self.cookie_name,
                domain=settings.SESSION_COOKIE_DOMAIN,
                samesite=settings.SESSION_COOKIE_SAMESITE,
            )
            logger.debug("<<< Exiting _update_cookie(encoded_data=%s,response=%s)", encoded_data, response)

    def _store(self, messages, response, remove_oldest=True, *args, **kwargs):
        """
        Store the messages to a cookie and return a list of any messages which
        could not be stored.

        If the encoded data is larger than ``max_cookie_size``, remove
        messages until the data fits (these are the messages which are
        returned), and add the not_finished sentinel value to indicate as much.
        """
        logger.debug(">>> Entering _store(messages=%s,response=%s,remove_oldest=%s)", messages, response, remove_oldest)
        logger.debug("_store(messages=%s,response=%s,remove_oldest=%s): cookie → <redacted>", messages, response, remove_oldest)
        logger.debug("_store(self=%s,messages=%s,response=%s,remove_oldest=%s): cookie → %s", self, messages, response, remove_oldest, cookie)
        unstored_messages = []
        logger.debug("_store(self=%s,messages=%s,response=%s,remove_oldest=%s): unstored_messages → %s", self, messages, response, remove_oldest, unstored_messages)
        serialized_messages = MessagePartSerializer().dumps(messages)
        logger.debug("_store(self=%s,messages=%s,response=%s,remove_oldest=%s): serialized_messages → %s", self, messages, response, remove_oldest, serialized_messages)
        logger.debug("_store(messages=%s,response=%s,remove_oldest=%s): serialized_messages → %s", messages, response, remove_oldest, serialized_messages)
        encoded_data = self._encode_parts(serialized_messages)
        logger.debug("_store(self=%s,messages=%s,response=%s,remove_oldest=%s): encoded_data → %s", self, messages, response, remove_oldest, encoded_data)
        logger.debug("_store(messages=%s,response=%s,remove_oldest=%s): encoded_data → %s", messages, response, remove_oldest, encoded_data)
        if self.max_cookie_size:
            # data is going to be stored eventually by SimpleCookie, which
            # adds its own overhead, which we must account for.
            logger.debug("<<< Exiting _store(messages=%s,response=%s,remove_oldest=%s)", messages, response, remove_oldest)
            cookie = SimpleCookie()  # create outside the loop

            def is_too_large_for_cookie(data):
                logger.debug(">>> Entering is_too_large_for_cookie(data=%s)", data)
                logger.debug("<<< Exiting is_too_large_for_cookie(data=%s)", data)
                return data and len(cookie.value_encode(data)[1]) > self.max_cookie_size

            def compute_msg(some_serialized_msg):
                logger.debug(">>> Entering compute_msg(some_serialized_msg=%s)", some_serialized_msg)
                logger.debug("compute_msg(some_serialized_msg=%s): encode_empty → %s", some_serialized_msg, encode_empty)
                logger.debug("<<< Exiting compute_msg(some_serialized_msg=%s)", some_serialized_msg)
                return self._encode_parts(
                    [*some_serialized_msg, self.not_finished_json],
                    encode_empty=True,
                )

            if is_too_large_for_cookie(encoded_data):
                if remove_oldest:
                    idx = bisect_keep_right(
                        serialized_messages,
                        fn=lambda m: is_too_large_for_cookie(compute_msg(m)),
                    )
                    unstored_messages = messages[:idx]
                    encoded_data = compute_msg(serialized_messages[idx:])
                else:
                    idx = bisect_keep_left(
                        serialized_messages,
                        fn=lambda m: is_too_large_for_cookie(compute_msg(m)),
                    )
                    unstored_messages = messages[idx:]
                    encoded_data = compute_msg(serialized_messages[:idx])

        self._update_cookie(encoded_data, response)
        return unstored_messages

    def _encode_parts(self, messages, encode_empty=False):
        """
        Return an encoded version of the serialized messages list which can be
        stored as plain text.

        Since the data will be retrieved from the client-side, the encoded data
        also contains a hash to ensure that the data was not tampered with.
        """
        logger.debug(">>> Entering _encode_parts(messages=%s,encode_empty=%s)", messages, encode_empty)
        if messages or encode_empty:
            logger.debug("<<< Exiting _encode_parts(messages=%s,encode_empty=%s)", messages, encode_empty)
            return self._signer.sign_object(
                messages, serializer=MessagePartGatherSerializer, compress=True
            )

    def _encode(self, messages, encode_empty=False):
        """
        Return an encoded version of the messages list which can be stored as
        plain text.

        Proxies MessagePartSerializer.dumps and _encoded_parts.
        """
        logger.debug(">>> Entering _encode(messages=%s,encode_empty=%s)", messages, encode_empty)
        serialized_messages = MessagePartSerializer().dumps(messages)
        logger.debug("_encode(self=%s,messages=%s,encode_empty=%s): serialized_messages → %s", self, messages, encode_empty, serialized_messages)
        logger.debug("_encode(messages=%s,encode_empty=%s): serialized_messages → %s", messages, encode_empty, serialized_messages)
        logger.debug("<<< Exiting _encode(messages=%s,encode_empty=%s)", messages, encode_empty)
        return self._encode_parts(serialized_messages, encode_empty=encode_empty)

    def _decode(self, data):
        """
        Safely decode an encoded text stream back into a list of messages.

        If the encoded text stream contained an invalid hash or was in an
        invalid format, return None.
        """
        logger.debug(">>> Entering _decode(data=%s)", data)
        if not data:
            return None
        try:
            return self._signer.unsign_object(data, serializer=MessageSerializer)
        except (signing.BadSignature, binascii.Error, json.JSONDecodeError):
            logger.error("Exception in _decode(data=%s)", data, exc_info=True)
            pass
        # Mark the data as used (so it gets removed) since something was wrong
        # with the data.
        self.used = True
        logger.debug("_decode(self=%s,data=%s): self.used → %s", self, data, self.used)
        logger.debug("<<< Exiting _decode(data=%s)", data)
        return None


def bisect_keep_left(a, fn):
    """
    Find the index of the first element from the start of the array that
    verifies the given condition.
    The function is applied from the start of the array to the pivot.
    """
    logger.debug(">>> Entering bisect_keep_left(a=%s,fn=%s)", a, fn)
    lo = 0
    hi = len(a)
    while lo < hi:
        mid = (lo + hi) // 2
        logger.debug("bisect_keep_left(a=%s,fn=%s): mid → %s", a, fn, mid)
        if fn(a[: mid + 1]):
            hi = mid
        else:
            lo = mid + 1
    logger.debug("<<< Exiting bisect_keep_left(a=%s,fn=%s)", a, fn)
    return lo


def bisect_keep_right(a, fn):
    """
    Find the index of the first element from the end of the array that verifies
    the given condition.
    The function is applied from the pivot to the end of array.
    """
    logger.debug(">>> Entering bisect_keep_right(a=%s,fn=%s)", a, fn)
    lo = 0
    hi = len(a)
    while lo < hi:
        mid = (lo + hi) // 2
        logger.debug("bisect_keep_right(a=%s,fn=%s): mid → %s", a, fn, mid)
        if fn(a[mid:]):
            lo = mid + 1
        else:
            hi = mid
    logger.debug("<<< Exiting bisect_keep_right(a=%s,fn=%s)", a, fn)
    return lo
