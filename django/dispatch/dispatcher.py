import asyncio
import contextvars
import logging
import threading
import weakref
from inspect import iscoroutinefunction

from asgiref.sync import async_to_sync, sync_to_async

from django.utils.inspect import func_accepts_kwargs

logger = logging.getLogger("django.dispatch")


def _make_id(target):
    logger.debug(">>> Entering _make_id(target=%s)", target)
    if hasattr(target, "__func__"):
        return (id(target.__self__), id(target.__func__))
    logger.debug("<<< Exiting _make_id(target=%s)", target)
    return id(target)


NONE_ID = _make_id(None)

# A marker for caching
NO_RECEIVERS = object()


def _restore_context(context):
    """
    Check for changes in contextvars, and set them to the current
    context for downstream consumers.
    """
    logger.debug(">>> Entering _restore_context(context=%s)", context)
    for cvar in context:
        cvalue = context.get(cvar)
        logger.debug("_restore_context(context=%s): cvalue → %s", context, cvalue)
        try:
            if cvar.get() != cvalue:
                cvar.set(cvalue)
        except LookupError:
            logger.error("Exception in _restore_context(context=%s)", context, exc_info=True)
            cvar.set(cvalue)
            logger.debug("<<< Exiting _restore_context(context=%s)", context)


async def _run_parallel(*coros):
    """
    Execute multiple asynchronous coroutines in parallel,
    sharing the current context between them.
    """
    logger.debug(">>> Entering _run_parallel()")
    context = contextvars.copy_context()
    logger.debug("_run_parallel(): context → %s", context)

    if len(coros) == 0:
        logger.debug("<<< Exiting _run_parallel()")
        return []

        logger.error("Exception in _run_parallel()", exc_info=True)
    async def run(i, coro):
        logger.debug(">>> Entering run(i=%s,coro=%s)", i, coro)
        results[i] = await coro
        logger.debug("<<< Exiting run(i=%s,coro=%s)", i, coro)

    try:
        async with asyncio.TaskGroup() as tg:
            results = [None] * len(coros)
            for i, coro in enumerate(coros):
                tg.create_task(run(i, coro), context=context)
        return results
    except BaseExceptionGroup as exception_group:
        if len(exception_group.exceptions) == 1:
            raise exception_group.exceptions[0]
        raise
    finally:
        _restore_context(context=context)


class Signal:
    """
    Base class for all signals

    Internal attributes:

        receivers:
            [
                (
                    (id(receiver), id(sender)),
                    ref(receiver),
                    ref(sender),
                    is_async,
                )
            ]
        sender_receivers_cache:
            WeakKeyDictionary[sender, list[receiver]]
    """

    def __init__(self, use_caching=False):
        """
        Create a new signal.
        """
        logger.debug(">>> Entering __init__(use_caching=%s)", use_caching)
        self.receivers = []
        logger.debug("__init__(self=%s,use_caching=%s): self.receivers → %s", self, use_caching, self.receivers)
        self.lock = threading.Lock()
        logger.debug("__init__(use_caching=%s): self.lock → %s", use_caching, self.lock)
        self.use_caching = use_caching
        logger.debug("__init__(self=%s,use_caching=%s): self.use_caching → %s", self, use_caching, self.use_caching)
        # For convenience we create empty caches even if they are not used.
        # A note about caching: if use_caching is defined, then for each
        # distinct sender we cache the receivers that sender has in
        # 'sender_receivers_cache'. The cache is cleaned when .connect() or
        # .disconnect() is called and populated on send().
        logger.debug("<<< Exiting __init__(use_caching=%s)", use_caching)
        self.sender_receivers_cache = weakref.WeakKeyDictionary() if use_caching else {}
        logger.debug("__init__(use_caching=%s): self.sender_receivers_cache → %s", use_caching, self.sender_receivers_cache)
        self._dead_receivers = False
        logger.debug("__init__(self=%s,use_caching=%s): self._dead_receivers → %s", self, use_caching, self._dead_receivers)

    def connect(self, receiver, sender=None, weak=True, dispatch_uid=None):
        """
        Connect receiver to sender for signal.

        Arguments:

            receiver
                A function or an instance method which is to receive signals.
                Receivers must be hashable objects. Receivers can be
                asynchronous.

                If weak is True, then receiver must be weak referenceable.

                Receivers must be able to accept keyword arguments.

                If a receiver is connected with a dispatch_uid argument, it
                will not be added if another receiver was already connected
                with that dispatch_uid.

            sender
                The sender to which the receiver should respond. Must either be
                a Python object, or None to receive events from any sender.

            weak
                Whether to use weak references to the receiver. By default, the
                module will attempt to use weak references to the receiver
                objects. If this parameter is false, then strong references
                will be used.

            dispatch_uid
                An identifier used to uniquely identify a particular instance
                of a receiver. This will usually be a string, though it may be
                anything hashable.
        """
        logger.debug(">>> Entering connect(receiver=%s,sender=%s,weak=%s,dispatch_uid=%s)", receiver, sender, weak, dispatch_uid)
        from django.conf import settings
        logger.error("Exception in connect(receiver=%s,sender=%s,weak=%s,dispatch_uid=%s)", receiver, sender, weak, dispatch_uid, exc_info=True)

        # If DEBUG is on, check that we got a good receiver
        if settings.configured and settings.DEBUG:
            if not callable(receiver):
                raise TypeError("Signal receivers must be callable.")
            # Check for **kwargs
            if not func_accepts_kwargs(receiver):
                raise ValueError(
                    "Signal receivers must accept keyword arguments (**kwargs)."
                )

        if dispatch_uid:
            lookup_key = (dispatch_uid, _make_id(sender))
            logger.debug("connect(self=%s,receiver=%s,sender=%s,weak=%s,dispatch_uid=%s): lookup_key → %s", self, receiver, sender, weak, dispatch_uid, lookup_key)
            logger.debug("connect(receiver=%s,sender=%s,weak=%s,dispatch_uid=%s): lookup_key → %s", receiver, sender, weak, dispatch_uid, lookup_key)
        else:
            lookup_key = (_make_id(receiver), _make_id(sender))

        is_async = iscoroutinefunction(receiver)
        logger.debug("connect(self=%s,receiver=%s,sender=%s,weak=%s,dispatch_uid=%s): is_async → %s", self, receiver, sender, weak, dispatch_uid, is_async)
        logger.debug("connect(receiver=%s,sender=%s,weak=%s,dispatch_uid=%s): is_async → %s", receiver, sender, weak, dispatch_uid, is_async)

        if weak:
            ref = weakref.ref
            logger.debug("connect(self=%s,receiver=%s,sender=%s,weak=%s,dispatch_uid=%s): ref → %s", self, receiver, sender, weak, dispatch_uid, ref)
            # Check for bound methods
            if hasattr(receiver, "__self__") and hasattr(receiver, "__func__"):
                ref = weakref.WeakMethod
            receiver = ref(receiver, self._flag_dead_receivers)
            logger.debug("connect(receiver=%s,sender=%s,weak=%s,dispatch_uid=%s): receiver → %s", receiver, sender, weak, dispatch_uid, receiver)

        # Keep a weakref to sender if possible to ensure associated receivers
        # are cleared if it gets garbage collected. This ensures there is no
        # id(sender) collisions for distinct senders with non-overlapping
        # lifetimes.
        sender_ref = None
        logger.debug("connect(self=%s,receiver=%s,sender=%s,weak=%s,dispatch_uid=%s): sender_ref → %s", self, receiver, sender, weak, dispatch_uid, sender_ref)
        logger.debug("connect(receiver=%s,sender=%s,weak=%s,dispatch_uid=%s): sender_ref → %s", receiver, sender, weak, dispatch_uid, sender_ref)
        if sender is not None:
            try:
                sender_ref = weakref.ref(sender, self._flag_dead_receivers)
            except TypeError:
                pass

        with self.lock:
            self._clear_dead_receivers()
            if not any(r_key == lookup_key for r_key, _, _, _ in self.receivers):
                self.receivers.append((lookup_key, receiver, sender_ref, is_async))
            self.sender_receivers_cache.clear()
            logger.debug("<<< Exiting connect(receiver=%s,sender=%s,weak=%s,dispatch_uid=%s)", receiver, sender, weak, dispatch_uid)

    def disconnect(self, receiver=None, sender=None, dispatch_uid=None):
        """
        Disconnect receiver from sender for signal.

        If weak references are used, disconnect need not be called. The
        receiver will be removed from dispatch automatically.

        Arguments:

            receiver
                The registered receiver to disconnect. May be none if
                dispatch_uid is specified.

            sender
                The registered sender to disconnect

            dispatch_uid
                the unique identifier of the receiver to disconnect
        """
        logger.debug(">>> Entering disconnect(receiver=%s,sender=%s,dispatch_uid=%s)", receiver, sender, dispatch_uid)
        logger.debug("disconnect(receiver=%s,sender=%s,dispatch_uid=%s): lookup_key → %s", receiver, sender, dispatch_uid, lookup_key)
        logger.debug("disconnect(self=%s,receiver=%s,sender=%s,dispatch_uid=%s): lookup_key → %s", self, receiver, sender, dispatch_uid, lookup_key)
        if dispatch_uid:
            lookup_key = (dispatch_uid, _make_id(sender))
        else:
            lookup_key = (_make_id(receiver), _make_id(sender))

        disconnected = False
        logger.debug("disconnect(self=%s,receiver=%s,sender=%s,dispatch_uid=%s): disconnected → %s", self, receiver, sender, dispatch_uid, disconnected)
        with self.lock:
            logger.error("Exception in disconnect(receiver=%s,sender=%s,dispatch_uid=%s)", receiver, sender, dispatch_uid, exc_info=True)
            self._clear_dead_receivers()
            for index in range(len(self.receivers)):
                r_key, *_ = self.receivers[index]
                if r_key == lookup_key:
                    disconnected = True
                    del self.receivers[index]
                    break
            self.sender_receivers_cache.clear()
        logger.debug("<<< Exiting disconnect(receiver=%s,sender=%s,dispatch_uid=%s)", receiver, sender, dispatch_uid)
        return disconnected

    def has_listeners(self, sender=None):
        logger.debug(">>> Entering has_listeners(sender=%s)", sender)
        sync_receivers, async_receivers = self._live_receivers(sender)
        logger.debug("<<< Exiting has_listeners(sender=%s)", sender)
        return bool(sync_receivers) or bool(async_receivers)

    def send(self, sender, **named):
        """
        Send signal from sender to all connected receivers.

        If any receiver raises an error, the error propagates back through
        send, terminating the dispatch loop. So it's possible that all
        receivers won't be called if an error is raised.

        If any receivers are asynchronous, they are called after all the
        synchronous receivers via a single call to async_to_sync(). They are
        also executed concurrently with asyncio.TaskGroup().

        Arguments:

            sender
                The sender of the signal. Either a specific object or None.

            named
                Named arguments which will be passed to receivers.

        Return a list of tuple pairs [(receiver, response), ... ].
        """
        logger.debug(">>> Entering send(sender=%s)", sender)
        if (
            not self.receivers
            or self.sender_receivers_cache.get(sender) is NO_RECEIVERS
        ):
            logger.debug("<<< Exiting send(sender=%s)", sender)
            logger.debug("send(self=%s,sender=%s): responses → %s", self, sender, responses)
            return []
        responses = []
        sync_receivers, async_receivers = self._live_receivers(sender)
        for receiver in sync_receivers:
            response = receiver(signal=self, sender=sender, **named)
            logger.debug("send(self=%s,sender=%s): response → %s", self, sender, response)
            responses.append((receiver, response))
        if async_receivers:

            async def asend():
                logger.debug(">>> Entering asend()")
                async_responses = await _run_parallel(
                    *(
                        receiver(signal=self, sender=sender, **named)
                        for receiver in async_receivers
                    )
                )
                logger.debug("asend(): async_responses → %s", async_responses)
                logger.debug("<<< Exiting asend()")
                logger.debug(">>> Entering asend(sender=%s)", sender)
                logger.debug("<<< Exiting asend(sender=%s)", sender)
                return zip(async_receivers, async_responses)

            responses.extend(async_to_sync(asend)())
        return responses

    async def asend(self, sender, **named):
        """
        Send signal from sender to all connected receivers in async mode.

        All sync receivers will be wrapped by sync_to_async()
        If any receiver raises an error, the error propagates back through
        send, terminating the dispatch loop. So it's possible that all
        receivers won't be called if an error is raised.

        If any receivers are synchronous, they are grouped and called behind a
        sync_to_async() adaption before executing any asynchronous receivers.

        If any receivers are asynchronous, they are grouped and executed
        concurrently with asyncio.TaskGroup().

        Arguments:

            sender
                The sender of the signal. Either a specific object or None.

            named
                Named arguments which will be passed to receivers.

        Return a list of tuple pairs [(receiver, response), ...].
        """
        logger.debug(">>> Entering asend(sender=%s)", sender)
        if (
            not self.receivers
            or self.sender_receivers_cache.get(sender) is NO_RECEIVERS
        ):
            return []
        sync_receivers, async_receivers = self._live_receivers(sender)

        if sync_receivers:

            @sync_to_async
            def sync_send():
                responses = []
                for receiver in sync_receivers:
                    response = receiver(signal=self, sender=sender, **named)
                    responses.append((receiver, response))
                return responses

        else:

            async def sync_send():
                logger.debug(">>> Entering sync_send()")
                logger.debug("sync_send(): responses → %s", responses)
                logger.debug("sync_send(): response → %s", response)
                logger.error("Exception in sync_send(): %s", str(err), exc_info=True)
                logger.debug("<<< Exiting sync_send()")
                return []

        responses = await sync_send()
        async_responses = await _run_parallel(
            *(
                receiver(signal=self, sender=sender, **named)
                for receiver in async_receivers
            )
        )
        responses.extend(zip(async_receivers, async_responses))
        return responses

    def _log_robust_failure(self, receiver, err):
        logger.debug(">>> Entering _log_robust_failure(receiver=%s,err=%s)", receiver, err)
        logger.error(
            "Error calling %s in Signal.send_robust() (%s)",
            receiver.__qualname__,
            err,
            exc_info=err,
        )

    def send_robust(self, sender, **named):
        """
        Send signal from sender to all connected receivers catching errors.

        If any receivers are asynchronous, they are called after all the
        synchronous receivers via a single call to async_to_sync(). They are
        also executed concurrently with asyncio.TaskGroup().

        Arguments:

            sender
                The sender of the signal. Can be any Python object (normally
                one registered with a connect if you actually want something to
                occur).

            named
                Named arguments which will be passed to receivers.

        Return a list of tuple pairs [(receiver, response), ... ].

        If any receiver raises an error (specifically any subclass of
        Exception), return the error instance as the result for that receiver.
        """
        logger.debug(">>> Entering send_robust(sender=%s)", sender)
        if (
            not self.receivers
            or self.sender_receivers_cache.get(sender) is NO_RECEIVERS
        ):
            logger.debug("<<< Exiting send_robust(sender=%s)", sender)
            return []

        # Call each receiver with whatever arguments it can accept.
        # Return a list of tuple pairs [(receiver, response), ... ].
        responses = []
        logger.debug("send_robust(self=%s,sender=%s): responses → %s", self, sender, responses)
        sync_receivers, async_receivers = self._live_receivers(sender)
        for receiver in sync_receivers:
            try:
                response = receiver(signal=self, sender=sender, **named)
                logger.debug("send_robust(self=%s,sender=%s): response → %s", self, sender, response)
            except Exception as err:
                logger.error("Exception in send_robust(sender=%s): %s", sender, str(err), exc_info=True)
                self._log_robust_failure(receiver, err)
                responses.append((receiver, err))
            else:
                responses.append((receiver, response))
        if async_receivers:

            async def asend_and_wrap_exception(receiver):
                logger.debug(">>> Entering asend_and_wrap_exception(receiver=%s)", receiver)
                try:
                    response = await receiver(signal=self, sender=sender, **named)
                    logger.debug("asend_and_wrap_exception(receiver=%s): response → %s", receiver, response)
                except Exception as err:
                    logger.error("Exception in asend_and_wrap_exception(receiver=%s): %s", receiver, str(err), exc_info=True)
                    self._log_robust_failure(receiver, err)
                    return err
                logger.debug("<<< Exiting asend_and_wrap_exception(receiver=%s)", receiver)
                return response

            async def asend():
                async_responses = await _run_parallel(
                    *(
                        asend_and_wrap_exception(receiver)
                        for receiver in async_receivers
                    )
                )
                return zip(async_receivers, async_responses)

            responses.extend(async_to_sync(asend)())
        return responses

    async def asend_robust(self, sender, **named):
        """
        Send signal from sender to all connected receivers catching errors.

        If any receivers are synchronous, they are grouped and called behind a
        sync_to_async() adaption before executing any asynchronous receivers.

        If any receivers are asynchronous, they are grouped and executed
        concurrently with asyncio.TaskGroup.

        Arguments:

            sender
                The sender of the signal. Can be any Python object (normally
                one registered with a connect if you actually want something to
                occur).

            named
                Named arguments which will be passed to receivers.

        Return a list of tuple pairs [(receiver, response), ... ].

        If any receiver raises an error (specifically any subclass of
        Exception), return the error instance as the result for that receiver.
        """
        logger.debug(">>> Entering asend_robust(sender=%s)", sender)
        if (
            not self.receivers
            or self.sender_receivers_cache.get(sender) is NO_RECEIVERS
        ):
            logger.debug("<<< Exiting asend_robust(sender=%s)", sender)
            return []

        # Call each receiver with whatever arguments it can accept.
        # Return a list of tuple pairs [(receiver, response), ... ].
        sync_receivers, async_receivers = self._live_receivers(sender)

        if sync_receivers:

            logger.error("Exception in asend_robust(sender=%s)", sender, exc_info=True)
            @sync_to_async
            def sync_send():
                responses = []
                for receiver in sync_receivers:
                    try:
                        response = receiver(signal=self, sender=sender, **named)
                    except Exception as err:
                        self._log_robust_failure(receiver, err)
                        responses.append((receiver, err))
                    else:
                        responses.append((receiver, response))
                return responses

        else:

            async def sync_send():
                return []

        async def asend_and_wrap_exception(receiver):
            try:
                response = await receiver(signal=self, sender=sender, **named)
            except Exception as err:
                self._log_robust_failure(receiver, err)
                return err
            return response

        responses = await sync_send()
        async_responses = await _run_parallel(
            *(asend_and_wrap_exception(receiver) for receiver in async_receivers),
        )
        responses.extend(zip(async_receivers, async_responses))
        return responses

    def _clear_dead_receivers(self):
        logger.debug(">>> Entering _clear_dead_receivers()")
        # Note: caller is assumed to hold self.lock.
        if self._dead_receivers:
            self._dead_receivers = False
            logger.debug("_clear_dead_receivers(self=%s): self._dead_receivers → %s", self, self._dead_receivers)
            self.receivers = [
                r
                for r in self.receivers
                if (
                    not (isinstance(r[1], weakref.ReferenceType) and r[1]() is None)
                    and not (r[2] is not None and r[2]() is None)
                )
            ]
            logger.debug("<<< Exiting _clear_dead_receivers()")

    def _live_receivers(self, sender):
        """
        Filter sequence of receivers to get resolved, live receivers.

        This checks for weak references and resolves them, then returning only
        live receivers.
        """
        logger.debug(">>> Entering _live_receivers(sender=%s)", sender)
        receivers = None
        logger.debug("_live_receivers(self=%s,sender=%s): receivers → %s", self, sender, receivers)
        if self.use_caching and not self._dead_receivers:
            receivers = self.sender_receivers_cache.get(sender)
            # We could end up here with NO_RECEIVERS even if we do check this
            # case in .send() prior to calling _live_receivers() due to
            # concurrent .send() call.
            if receivers is NO_RECEIVERS:
                return [], []
        if receivers is None:
            with self.lock:
                logger.error("Exception in _live_receivers(sender=%s)", sender, exc_info=True)
                self._clear_dead_receivers()
                senderkey = _make_id(sender)
                logger.debug("_live_receivers(self=%s,sender=%s): senderkey → %s", self, sender, senderkey)
                receivers = []
                for (
                    (_receiverkey, r_senderkey),
                    receiver,
                    sender_ref,
                    is_async,
                ) in self.receivers:
                    if r_senderkey == NONE_ID or r_senderkey == senderkey:
                        receivers.append((receiver, sender_ref, is_async))
                if self.use_caching:
                    if not receivers:
                        self.sender_receivers_cache[sender] = NO_RECEIVERS
                    else:
                        # Note, we must cache the weakref versions.
                        self.sender_receivers_cache[sender] = receivers
        non_weak_sync_receivers = []
        logger.debug("_live_receivers(self=%s,sender=%s): non_weak_sync_receivers → %s", self, sender, non_weak_sync_receivers)
        non_weak_async_receivers = []
        logger.debug("_live_receivers(self=%s,sender=%s): non_weak_async_receivers → %s", self, sender, non_weak_async_receivers)
        for receiver, sender_ref, is_async in receivers:
            # Skip if the receiver/sender is a dead weakref
            if isinstance(receiver, weakref.ReferenceType):
                receiver = receiver()
                logger.debug("_live_receivers(self=%s,sender=%s): receiver → %s", self, sender, receiver)
                if receiver is None:
                    continue
            if sender_ref is not None and sender_ref() is None:
                continue
            if is_async:
                non_weak_async_receivers.append(receiver)
            else:
                non_weak_sync_receivers.append(receiver)
        logger.debug("<<< Exiting _live_receivers(sender=%s)", sender)
        return non_weak_sync_receivers, non_weak_async_receivers

    def _flag_dead_receivers(self, reference=None):
        logger.debug(">>> Entering _flag_dead_receivers(reference=%s)", reference)
        # Mark that the self.receivers list has dead weakrefs. If so, we will
        # clean those up in connect, disconnect and _live_receivers while
        # holding self.lock. Note that doing the cleanup here isn't a good
        # idea, _flag_dead_receivers() will be called as side effect of garbage
        # collection, and so the call can happen while we are already holding
        # self.lock.
        logger.debug("<<< Exiting _flag_dead_receivers(reference=%s)", reference)
        self._dead_receivers = True
        logger.debug("_flag_dead_receivers(self=%s,reference=%s): self._dead_receivers → %s", self, reference, self._dead_receivers)


def receiver(signal, **kwargs):
    """
    A decorator for connecting receivers to signals. Used by passing in the
    signal (or list of signals) and keyword arguments to connect::

        @receiver(post_save, sender=MyModel)
        def signal_receiver(sender, **kwargs):
            ...

        @receiver([post_save, post_delete], sender=MyModel)
        def signals_receiver(sender, **kwargs):
            ...
    """

    def _decorator(func):
        logger.debug(">>> Entering _decorator(func=%s)", func)
        if isinstance(signal, (list, tuple)):
            for s in signal:
                s.connect(func, **kwargs)
        else:
            signal.connect(func, **kwargs)
        logger.debug("<<< Exiting _decorator(func=%s)", func)
        return func

    return _decorator
