import copy
import itertools
import operator
from functools import wraps
import logging
logger = logging.getLogger("django.contrib.auth")


class cached_property:
    """
    Decorator that converts a method with a single self argument into a
    property cached on the instance.

    A cached property can be made out of an existing method:
    (e.g. ``url = cached_property(get_absolute_url)``).
    """

    name = None

    @staticmethod
    def func(instance):
        logger.debug(">>> Entering func(instance=%s)", instance)
        raise TypeError(
            "Cannot use cached_property instance without calling "
            "__set_name__() on it."
        )
        logger.debug("<<< Exiting func(instance=%s)", instance)

    def __init__(self, func):
        self.real_func = func
        self.__doc__ = getattr(func, "__doc__")
        logger.debug(">>> Entering __init__(method=%s)", method)
        logger.debug("<<< Exiting __init__(method=%s)", method)

    def __set_name__(self, owner, name):
        logger.debug(">>> Entering __set_name__(owner=%s,name=%s)", owner, name)
        logger.debug("__set_name__(owner=%s,name=%s): self.name → %s", owner, name, self.name)
        logger.debug("__set_name__(self=%s,owner=%s,name=%s): self.name → %s", self, owner, name, self.name)
        logger.debug("__set_name__(self=%s,owner=%s,name=%s): self.func → %s", self, owner, name, self.func)
        if self.name is None:
            self.name = name
            self.func = self.real_func
        elif name != self.name:
            raise TypeError(
                "Cannot assign the same cached_property to two different names "
                "(%r and %r)." % (self.name, name)
            )
            logger.debug("<<< Exiting __set_name__(owner=%s,name=%s)", owner, name)

    def __get__(self, instance, cls=None):
        """
        Call the function and put the return value in instance.__dict__ so that
        subsequent attribute access on the instance returns the cached value
        instead of calling cached_property.__get__().
        """
        logger.debug(">>> Entering __get__(instance=%s)", instance)
        if instance is None:
            return self
        res = instance.__dict__[self.name] = self.func(instance)
        logger.debug("__get__(self=%s,instance=%s,cls=%s): res → %s", self, instance, cls, res)
        logger.debug("<<< Exiting __get__(instance=%s)", instance)
        return res


class classproperty:
    """
    Decorator that converts a method with a single cls argument into a property
    that can be accessed directly from the class.
    """

    def __init__(self, method=None):
        self.fget = method
        logger.debug("__init__(self=%s,method=%s): self.fget → %s", self, method, self.fget)
        logger.debug(">>> Entering __init__(args=%s,kw=%s)", args, kw)
        logger.debug("__init__(self=%s,args=%s,kw=%s): self._args → %s", self, args, kw, self._args)
        logger.debug("<<< Exiting __init__(args=%s,kw=%s)", args, kw)

    def __get__(self, instance, cls=None):
        return self.fget(cls)

    def getter(self, method):
        logger.debug(">>> Entering getter(method=%s)", method)
        self.fget = method
        logger.debug("getter(self=%s,method=%s): self.fget → %s", self, method, self.fget)
        logger.debug("<<< Exiting getter(method=%s)", method)
        return self


class Promise:
    """
    Base class for the proxy class created in the closure of the lazy function.
    It's used to recognize promises in code.
    """

    pass


def lazy(func, *resultclasses):
    """
    Turn any callable into a lazy evaluated callable. result classes or types
    is required -- at least one is needed so that the automatic forcing of
    the lazy evaluation code is triggered. Results are not memoized; the
    function is evaluated on every access.
    """
    logger.debug(">>> Entering lazy(func=%s)", func)

    class __proxy__(Promise):
        """
        Encapsulate a function call and act as a proxy for methods that are
        called on the result of that function. The function is not evaluated
        until one of the methods on the result is called.
        """
        logger.debug("<<< Exiting lazy(func=%s)", func)

        def __init__(self, args, kw):
            logger.debug(">>> Entering __init__(args=%s,kw=%s)", args, kw)
            self._args = args
            self._kw = kw
            logger.debug("__init__(self=%s,args=%s,kw=%s): self._kw → %s", self, args, kw, self._kw)
            logger.debug("<<< Exiting __init__(args=%s,kw=%s)", args, kw)
            logger.debug(">>> Entering __init__()")
            logger.debug("<<< Exiting __init__()")
            logger.debug("__init__(self=%s): self._wrapped → %s", self, self._wrapped)

        def __reduce__(self):
            logger.debug(">>> Entering __reduce__()")
            logger.debug("<<< Exiting __reduce__()")
            return (
                _lazy_proxy_unpickle,
                (func, self._args, self._kw, *resultclasses),
            )

        def __deepcopy__(self, memo):
            # Instances of this class are effectively immutable. It's just a
            # collection of functions. So we don't need to do anything
            # complicated for copying.
            memo[id(self)] = self
            return self

        def __cast(self):
            logger.debug(">>> Entering __cast()")
            logger.debug("<<< Exiting __cast()")
            return func(*self._args, **self._kw)

        # Explicitly wrap methods which are defined on object and hence would
        # not have been overloaded by the loop over resultclasses below.

        def __repr__(self):
            logger.debug(">>> Entering __repr__()")
            logger.debug("__repr__(self=%s): repr_attr → %s", self, repr_attr)
            logger.debug("<<< Exiting __repr__()")
            return repr(self.__cast())

        def __str__(self):
            logger.debug(">>> Entering __str__()")
            logger.debug("<<< Exiting __str__()")
            return str(self.__cast())

        def __eq__(self, other):
            logger.debug(">>> Entering __eq__(other=%s)", other)
            if isinstance(other, Promise):
                other = other.__cast()
                logger.debug("__eq__(other=%s): other → %s", other, other)
            logger.debug("<<< Exiting __eq__(other=%s)", other)
            return self.__cast() == other

        def __ne__(self, other):
            logger.debug(">>> Entering __ne__(other=%s)", other)
            if isinstance(other, Promise):
                other = other.__cast()
                logger.debug("__ne__(other=%s): other → %s", other, other)
            logger.debug("<<< Exiting __ne__(other=%s)", other)
            return self.__cast() != other

        def __lt__(self, other):
            logger.debug(">>> Entering __lt__(other=%s)", other)
            if isinstance(other, Promise):
                other = other.__cast()
                logger.debug("__lt__(other=%s): other → %s", other, other)
            logger.debug("<<< Exiting __lt__(other=%s)", other)
            return self.__cast() < other

        def __le__(self, other):
            logger.debug(">>> Entering __le__(other=%s)", other)
            if isinstance(other, Promise):
                other = other.__cast()
                logger.debug("__le__(other=%s): other → %s", other, other)
            logger.debug("<<< Exiting __le__(other=%s)", other)
            return self.__cast() <= other

        def __gt__(self, other):
            logger.debug(">>> Entering __gt__(other=%s)", other)
            if isinstance(other, Promise):
                other = other.__cast()
                logger.debug("__gt__(other=%s): other → %s", other, other)
            logger.debug("<<< Exiting __gt__(other=%s)", other)
            return self.__cast() > other

        def __ge__(self, other):
            logger.debug(">>> Entering __ge__(other=%s)", other)
            if isinstance(other, Promise):
                other = other.__cast()
                logger.debug("__ge__(other=%s): other → %s", other, other)
            logger.debug("<<< Exiting __ge__(other=%s)", other)
            return self.__cast() >= other

        def __hash__(self):
            logger.debug(">>> Entering __hash__()")
            logger.debug("<<< Exiting __hash__()")
            return hash(self.__cast())

        def __format__(self, format_spec):
            logger.debug(">>> Entering __format__(format_spec=%s)", format_spec)
            logger.debug("<<< Exiting __format__(format_spec=%s)", format_spec)
            return format(self.__cast(), format_spec)

        # Explicitly wrap methods which are required for certain operations on
        # int/str objects to function correctly.

        def __add__(self, other):
            logger.debug(">>> Entering __add__(other=%s)", other)
            logger.debug("<<< Exiting __add__(other=%s)", other)
            return self.__cast() + other

        def __radd__(self, other):
            logger.debug(">>> Entering __radd__(other=%s)", other)
            logger.debug("<<< Exiting __radd__(other=%s)", other)
            return other + self.__cast()

        def __mod__(self, other):
            logger.debug(">>> Entering __mod__(other=%s)", other)
            logger.debug("<<< Exiting __mod__(other=%s)", other)
            return self.__cast() % other

        def __mul__(self, other):
            logger.debug(">>> Entering __mul__(other=%s)", other)
            logger.debug("<<< Exiting __mul__(other=%s)", other)
            return self.__cast() * other

    # Add wrappers for all methods from resultclasses which haven't been
    # wrapped explicitly above.
    for resultclass in resultclasses:
        for type_ in resultclass.mro():
            for method_name in type_.__dict__:
                # All __promise__ return the same wrapper method, they look up
                # the correct implementation when called.
                if hasattr(__proxy__, method_name):
                    continue

                # Builds a wrapper around some method. Pass method_name to
                # avoid issues due to late binding.
                def __wrapper__(self, *args, __method_name=method_name, **kw):
                    logger.debug(">>> Entering __wrapper__(__method_name=%s)", __method_name)
                    # Automatically triggers the evaluation of a lazy value and
                    # applies the given method of the result type.
                    result = func(*self._args, **self._kw)
                    logger.debug("__wrapper__(__method_name=%s): result → %s", __method_name, result)
                    logger.debug("<<< Exiting __wrapper__(__method_name=%s)", __method_name)
                    logger.debug(">>> Entering __wrapper__()")
                    logger.debug("<<< Exiting __wrapper__()")
                    return getattr(result, __method_name)(*args, **kw)

                setattr(__proxy__, method_name, __wrapper__)

    @wraps(func)
    def __wrapper__(*args, **kw):
        # Creates the proxy object, instead of the actual value.
        return __proxy__(args, kw)

    return __wrapper__


def _lazy_proxy_unpickle(func, args, kwargs, *resultclasses):
    logger.debug(">>> Entering _lazy_proxy_unpickle(func=%s,args=%s,kwargs=%s)", func, args, kwargs)
    logger.debug("<<< Exiting _lazy_proxy_unpickle(func=%s,args=%s,kwargs=%s)", func, args, kwargs)
    return lazy(func, *resultclasses)(*args, **kwargs)


def lazystr(text):
    """
    Shortcut for the common case of a lazy callable that returns str.
    """
    logger.debug(">>> Entering lazystr(text=%s)", text)
    logger.debug("<<< Exiting lazystr(text=%s)", text)
    return lazy(str, str)(text)


def keep_lazy(*resultclasses):
    """
    A decorator that allows a function to be called with one or more lazy
    arguments. If none of the args are lazy, the function is evaluated
    immediately, otherwise a __proxy__ is returned that will evaluate the
    function when needed.
    """
    logger.debug(">>> Entering keep_lazy()")
    if not resultclasses:
        raise TypeError("You must pass at least one argument to keep_lazy().")
        logger.debug("<<< Exiting keep_lazy()")

    def decorator(func):
        logger.debug(">>> Entering decorator(func=%s)", func)
        lazy_func = lazy(func, *resultclasses)
        logger.debug("decorator(func=%s): lazy_func → %s", func, lazy_func)

        @wraps(func)
        def wrapper(*args, **kwargs):
            logger.debug(">>> Entering wrapper()")
            if any(
                isinstance(arg, Promise)
                for arg in itertools.chain(args, kwargs.values())
            ):
                return lazy_func(*args, **kwargs)
            logger.debug("<<< Exiting wrapper()")
            return func(*args, **kwargs)

        return wrapper

    return decorator


def keep_lazy_text(func):
    """
    A decorator for functions that accept lazy arguments and return text.
    """
    logger.debug(">>> Entering keep_lazy_text(func=%s)", func)
    logger.debug("<<< Exiting keep_lazy_text(func=%s)", func)
    return keep_lazy(str)(func)


empty = object()


def new_method_proxy(func):
    logger.debug(">>> Entering new_method_proxy(func=%s)", func)
    def inner(self, *args):
        logger.debug(">>> Entering inner()")
        if (_wrapped := self._wrapped) is empty:
            self._setup()
            _wrapped = self._wrapped
            logger.debug("inner(self=%s): _wrapped → %s", self, _wrapped)
        logger.debug("<<< Exiting inner()")
        return func(_wrapped, *args)

    inner._mask_wrapped = False
    return inner


class LazyObject:
    """
    A wrapper for another class that can be used to delay instantiation of the
    wrapped class.

    By subclassing, you have the opportunity to intercept and alter the
    instantiation. If you don't need to do that, use SimpleLazyObject.
    """

    # Avoid infinite recursion when tracing __init__ (#19456).
    _wrapped = None

    def __init__(self):
        logger.debug(">>> Entering __init__()")
        # Note: if a subclass overrides __init__(), it will likely need to
        # override __copy__() and __deepcopy__() as well.
        logger.debug("<<< Exiting __init__()")
        self._wrapped = empty

    def __getattribute__(self, name):
        logger.debug(">>> Entering __getattribute__(name=%s)", name)
        if name == "_wrapped":
            # Avoid recursion when getting wrapped object.
            return super().__getattribute__(name)
        value = super().__getattribute__(name)
        logger.debug("__getattribute__(self=%s,name=%s): value → %s", self, name, value)
        # If attribute is a proxy method, raise an AttributeError to call
        # __getattr__() and use the wrapped object method.
        if not getattr(value, "_mask_wrapped", True):
            raise AttributeError
        logger.debug("<<< Exiting __getattribute__(name=%s)", name)
        return value

    __getattr__ = new_method_proxy(getattr)

    def __setattr__(self, name, value):
        logger.debug(">>> Entering __setattr__(name=%s,value=%s)", name, value)
        if name == "_wrapped":
            # Assign to __dict__ to avoid infinite __setattr__ loops.
            self.__dict__["_wrapped"] = value
        else:
            if self._wrapped is empty:
                self._setup()
            setattr(self._wrapped, name, value)
            logger.debug("<<< Exiting __setattr__(name=%s,value=%s)", name, value)

    def __delattr__(self, name):
        logger.debug(">>> Entering __delattr__(name=%s)", name)
        if name == "_wrapped":
            raise TypeError("can't delete _wrapped.")
        if self._wrapped is empty:
            self._setup()
        delattr(self._wrapped, name)
        logger.debug("<<< Exiting __delattr__(name=%s)", name)

    def _setup(self):
        """
        Must be implemented by subclasses to initialize the wrapped object.
        """
        logger.debug(">>> Entering _setup()")
        raise NotImplementedError(
            "subclasses of LazyObject must provide a _setup() method"
        )
        logger.debug("<<< Exiting _setup()")

    # Because we have messed with __class__ below, we confuse pickle as to what
    # class we are pickling. We're going to have to initialize the wrapped
    # object to successfully pickle it, so we might as well just pickle the
    # wrapped object since they're supposed to act the same way.
    #
    # Unfortunately, if we try to simply act like the wrapped object, the ruse
    # will break down when pickle gets our id(). Thus we end up with pickle
    # thinking, in effect, that we are a distinct object from the wrapped
    # object, but with the same __dict__. This can cause problems (see #25389).
    #
    # So instead, we define our own __reduce__ method and custom unpickler. We
    # pickle the wrapped object as the unpickler's argument, so that pickle
    # will pickle it normally, and then the unpickler simply returns its
    # argument.
    def __reduce__(self):
        if self._wrapped is empty:
            self._setup()
        return (unpickle_lazyobject, (self._wrapped,))

    def __copy__(self):
        if self._wrapped is empty:
            # If uninitialized, copy the wrapper. Use type(self), not
            # self.__class__, because the latter is proxied.
            return type(self)()
        else:
            # If initialized, return a copy of the wrapped object.
            logger.debug(">>> Entering __copy__()")
            logger.debug("<<< Exiting __copy__()")
            return copy.copy(self._wrapped)

    def __deepcopy__(self, memo):
        if self._wrapped is empty:
            # We have to use type(self), not self.__class__, because the
            # latter is proxied.
            result = type(self)()
            memo[id(self)] = result
            return result
        logger.debug(">>> Entering __deepcopy__(memo=%s)", memo)
        logger.debug("__deepcopy__(memo=%s): result → %s", memo, result)
        logger.debug("<<< Exiting __deepcopy__(memo=%s)", memo)
        return copy.deepcopy(self._wrapped, memo)

    __bytes__ = new_method_proxy(bytes)
    __str__ = new_method_proxy(str)
    __bool__ = new_method_proxy(bool)

    # Introspection support
    __dir__ = new_method_proxy(dir)

    # Need to pretend to be the wrapped class, for the sake of objects that
    # care about this (especially in equality tests)
    __class__ = property(new_method_proxy(operator.attrgetter("__class__")))
    __eq__ = new_method_proxy(operator.eq)
    __lt__ = new_method_proxy(operator.lt)
    __gt__ = new_method_proxy(operator.gt)
    __ne__ = new_method_proxy(operator.ne)
    __hash__ = new_method_proxy(hash)

    # List/Tuple/Dictionary methods support
    __getitem__ = new_method_proxy(operator.getitem)
    __setitem__ = new_method_proxy(operator.setitem)
    __delitem__ = new_method_proxy(operator.delitem)
    __iter__ = new_method_proxy(iter)
    __len__ = new_method_proxy(len)
    __contains__ = new_method_proxy(operator.contains)


def unpickle_lazyobject(wrapped):
    """
    Used to unpickle lazy objects. Just return its argument, which will be the
    wrapped object.
    """
    logger.debug(">>> Entering unpickle_lazyobject(wrapped=%s)", wrapped)
    logger.debug("<<< Exiting unpickle_lazyobject(wrapped=%s)", wrapped)
    return wrapped


class SimpleLazyObject(LazyObject):
    """
    A lazy object initialized from any function.

    Designed for compound objects of unknown type. For builtins or objects of
    known type, use django.utils.functional.lazy.
    """

    def __init__(self, func):
        """
        Pass in a callable that returns the object to be wrapped.

        If copies are made of the resulting SimpleLazyObject, which can happen
        in various circumstances within Django, then you must ensure that the
        callable can be safely run more than once and will return the same
        value.
        """
        self.__dict__["_setupfunc"] = func
        super().__init__()

    def _setup(self):
        self._wrapped = self._setupfunc()

    # Return a meaningful representation of the lazy object for debugging
    # without evaluating the wrapped object.
    def __repr__(self):
        logger.debug(">>> Entering __repr__()")
        if self._wrapped is empty:
            # Avoid recursion if setupfunc is a bound method of this instance.
            if getattr(self._setupfunc, "__self__", None) is self:
                repr_attr = f"<bound method {self._setupfunc.__name__}>"
            else:
                repr_attr = self._setupfunc
        else:
            repr_attr = self._wrapped
        return "<%s: %r>" % (type(self).__name__, repr_attr)

    def __copy__(self):
        logger.debug(">>> Entering __copy__()")
        if self._wrapped is empty:
            # If uninitialized, copy the wrapper. Use SimpleLazyObject, not
            # self.__class__, because the latter is proxied.
            return SimpleLazyObject(self._setupfunc)
        else:
            # If initialized, return a copy of the wrapped object.
            return copy.copy(self._wrapped)

    def __deepcopy__(self, memo):
        if self._wrapped is empty:
            # We have to use SimpleLazyObject, not self.__class__, because the
            # latter is proxied.
            result = SimpleLazyObject(self._setupfunc)
            memo[id(self)] = result
            return result
        return copy.deepcopy(self._wrapped, memo)

    __add__ = new_method_proxy(operator.add)

    @new_method_proxy
    def __radd__(self, other):
        return other + self


def partition(predicate, values):
    """
    Split the values into two sets, based on the return value of the function
    (True/False). e.g.:

        >>> partition(lambda x: x > 3, range(5))
        [0, 1, 2, 3], [4]
    """
    logger.debug(">>> Entering partition(predicate=%s,values=%s)", predicate, values)
    results = ([], [])
    logger.debug("partition(predicate=%s,values=%s): results → %s", predicate, values, results)
    for item in values:
        results[predicate(item)].append(item)
    logger.debug("<<< Exiting partition(predicate=%s,values=%s)", predicate, values)
    return results
