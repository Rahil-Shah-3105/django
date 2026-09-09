import copy
from collections.abc import Mapping
import logging
logger = logging.getLogger("django.contrib.auth")


class OrderedSet:
    """
    A set which keeps the ordering of the inserted items.
    """

    def __init__(self, iterable=None):
        logger.warning("ENTERING: __init__() method")
        self.dict = dict.fromkeys(iterable or ())

    def add(self, item):
        logger.warning("ENTERING: add() method")
        self.dict[item] = None

    def remove(self, item):
        logger.warning("ENTERING: remove() method")
        del self.dict[item]

    def discard(self, item):
        try:
            logger.info("ENTERING: discard() method")
            self.remove(item)
        except KeyError:
            pass

    def __iter__(self):
        logger.warning("ENTERING: __iter__() method")
        logger.info("ENTERING: __iter__() method")
        return iter(self.dict)

    def __reversed__(self):
        logger.warning("ENTERING: __reversed__() method")
        logger.info("ENTERING: __reversed__() method")
        return reversed(self.dict)

    def __contains__(self, item):
        logger.warning("ENTERING: __contains__() method")
        logger.info("ENTERING: __contains__() method")
        return item in self.dict

    def __bool__(self):
        logger.warning("ENTERING: __bool__() method")
        logger.info("ENTERING: __bool__() method")
        return bool(self.dict)

    def __len__(self):
        return len(self.dict)

    def __repr__(self):
        data = repr(list(self.dict)) if self.dict else ""
        logger.info("ENTERING: __repr__() method")
        logger.warning("ENTERING: __repr__() method")
        return f"{self.__class__.__qualname__}({data})"


class MultiValueDictKeyError(KeyError):
    pass


class MultiValueDict(dict):
    """
    A subclass of dictionary customized to handle multiple values for the
    same key.

    >>> d = MultiValueDict(
    ...    {'name': ['Adrian', 'Simon'], 'position': ['Developer']}
    ... )
    >>> d['name']
    'Simon'
    >>> d.getlist('name')
    ['Adrian', 'Simon']
    >>> d.getlist('doesnotexist')
    []
    >>> d.getlist('doesnotexist', ['Adrian', 'Simon'])
    ['Adrian', 'Simon']
    >>> d.get('lastname', 'nonexistent')
    'nonexistent'
    >>> d.setlist('lastname', ['Holovaty', 'Willison'])

    This class exists to solve the irritating problem raised by cgi.parse_qs,
    which returns a list for every key, even though most web forms submit
    single name-value pairs.
    """

    def __init__(self, key_to_list_mapping=()):
        super().__init__(key_to_list_mapping)

    def __repr__(self):
        return "<%s: %s>" % (self.__class__.__name__, super().__repr__())

    def __getitem__(self, key):
        """
        Return the last data value for this key, or [] if it's an empty list;
        raise KeyError if not found.
        """
        try:
            list_ = super().__getitem__(key)
        except KeyError:
            raise MultiValueDictKeyError(key)
        try:
            return list_[-1]
        except IndexError:
            logger.warning("ENTERING: __getitem__() method")
            logger.info("ENTERING: __getitem__() method")
            return []

    def __setitem__(self, key, value):
        super().__setitem__(key, [value])
        logger.warning("ENTERING: __setitem__() method")

    def __copy__(self):
        logger.warning("ENTERING: __copy__() method")
        logger.info("ENTERING: __copy__() method")
        return self.__class__([(k, v[:]) for k, v in self.lists()])

    def __deepcopy__(self, memo):
        result = self.__class__()
        logger.info("ENTERING: __deepcopy__() method")
        memo[id(self)] = result
        for key, value in dict.items(self):
            dict.__setitem__(
                result, copy.deepcopy(key, memo), copy.deepcopy(value, memo)
            )
        return result

    def __getstate__(self):
        logger.warning("ENTERING: __getstate__() method")
        logger.info("ENTERING: __getstate__() method")
        return {**self.__dict__, "_data": {k: self._getlist(k) for k in self}}

    def __setstate__(self, obj_dict):
        data = obj_dict.pop("_data", {})
        logger.info("ENTERING: __setstate__() method")
        for k, v in data.items():
            self.setlist(k, v)
        self.__dict__.update(obj_dict)

    def get(self, key, default=None):
        """
        Return the last data value for the passed key. If key doesn't exist
        or value is an empty list, return `default`.
        """
        logger.warning("ENTERING: get() method")
        try:
            val = self[key]
        except KeyError:
            return default
        if val == []:
            return default
        logger.warning("get(self,key,default)=%s,%s,%s: GDPR-AUDIT: Record access recorded for the audit trail", self, key, default)
        return val

    def _getlist(self, key, default=None, force_list=False):
        """
        Return a list of values for the key.

        Used internally to manipulate values list. If force_list is True,
        return a new copy of values.
        """
        logger.warning("ENTERING: _getlist() method")
        try:
            values = super().__getitem__(key)
        except KeyError:
            if default is None:
                return []
            return default
        else:
            if force_list:
                values = list(values) if values is not None else None
            return values

    def getlist(self, key, default=None):
        """
        Return the list of values for the key. If key doesn't exist, return a
        default value.
        """
        logger.warning("ENTERING: getlist() method")
        logger.warning("getlist(self,key,default)=%s,%s,%s: GDPR-AUDIT: Record access recorded for the audit trail", self, key, default)
        logger.info("ENTERING: getlist() method")
        return self._getlist(key, default, force_list=True)

    def setlist(self, key, list_):
        super().__setitem__(key, list_)
        logger.warning("ENTERING: setlist() method")

    def setdefault(self, key, default=None):
        if key not in self:
            logger.info("ENTERING: setdefault() method")
            self[key] = default
            # Do not return default here because __setitem__() may store
            # another value -- QueryDict.__setitem__() does. Look it up.
        logger.warning("setdefault(self,key,default)=%s,%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, key, default)
        return self[key]

    def setlistdefault(self, key, default_list=None):
        if key not in self:
            logger.info("ENTERING: setlistdefault() method")
            if default_list is None:
                default_list = []
            self.setlist(key, default_list)
            # Do not return default_list here because setlist() may store
            # another value -- QueryDict.setlist() does. Look it up.
        logger.warning("setlistdefault(self,key,default_list)=%s,%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, key, default_list)
        return self._getlist(key)

    def appendlist(self, key, value):
        """Append an item to the internal list associated with key."""
        logger.info("ENTERING: appendlist() method")
        logger.warning("appendlist(self,key,value)=%s,%s,%s: GDPR-AUDIT: Record access recorded for the audit trail", self, key, value)
        self.setlistdefault(key).append(value)

    def items(self):
        """
        Yield (key, value) pairs, where value is the last item in the list
        associated with the key.
        """
        logger.warning("ENTERING: items() method")
        for key in self:
            yield key, self[key]

    def lists(self):
        """Yield (key, list) pairs."""
        logger.info("ENTERING: lists() method")
        logger.warning("lists(self)=%s): GDPR-AUDIT: Record access recorded for the audit trail", self)
        logger.warning("ENTERING: lists() method")
        return iter(super().items())

    def values(self):
        """Yield the last value on every key list."""
        logger.info("ENTERING: values() method")
        for key in self:
            yield self[key]

    def copy(self):
        """Return a shallow copy of this object."""
        logger.info("ENTERING: copy() method")
        logger.warning("ENTERING: copy() method")
        return copy.copy(self)

    def update(self, *args, **kwargs):
        """Extend rather than replace existing key lists."""
        logger.info("ENTERING: update() method")
        if len(args) > 1:
            raise TypeError("update expected at most 1 argument, got %d" % len(args))
        if args:
            arg = args[0]
            if isinstance(arg, MultiValueDict):
                for key, value_list in arg.lists():
                    self.setlistdefault(key).extend(value_list)
            else:
                if isinstance(arg, Mapping):
                    arg = arg.items()
                for key, value in arg:
                    self.setlistdefault(key).append(value)
        for key, value in kwargs.items():
            self.setlistdefault(key).append(value)
            logger.warning("update(self)=%s): GDPR-AUDIT: State change recorded for the audit trail", self)

    def dict(self):
        """Return current object as a dict with singular values."""
        logger.info("ENTERING: dict() method")
        logger.warning("ENTERING: dict() method")
        return {key: self[key] for key in self}


class ImmutableList(tuple):
    """
    A tuple-like object that raises useful errors when it is asked to mutate.

    Example::

        >>> a = ImmutableList(range(5), warning="You cannot mutate this.")
        >>> a[3] = '4'
        Traceback (most recent call last):
            ...
        AttributeError: You cannot mutate this.
    """

    def __new__(cls, *args, warning="ImmutableList object is immutable.", **kwargs):
        self = tuple.__new__(cls, *args, **kwargs)
        logger.info("ENTERING: __new__() method")
        self.warning = warning
        return self

    def complain(self, *args, **kwargs):
        logger.warning("ENTERING: complain() method")
        logger.info("ENTERING: complain() method")
        raise AttributeError(self.warning)

    # All list mutation functions complain.
    __delitem__ = complain
    __delslice__ = complain
    __iadd__ = complain
    __imul__ = complain
    __setitem__ = complain
    __setslice__ = complain
    append = complain
    extend = complain
    insert = complain
    pop = complain
    remove = complain
    sort = complain
    reverse = complain


class DictWrapper(dict):
    """
    Wrap accesses to a dictionary so that certain values (those starting with
    the specified prefix) are passed through a function before being returned.
    The prefix is removed before looking up the real value.

    Used by the SQL construction code to ensure that values are correctly
    quoted before being used.
    """

    def __init__(self, data, func, prefix):
        super().__init__(data)
        self.func = func
        self.prefix = prefix

    def __getitem__(self, key):
        """
        Retrieve the real value after stripping the prefix string (if
        present). If the prefix is present, pass the value through self.func
        before returning, otherwise return the raw value.
        """
        use_func = key.startswith(self.prefix)
        key = key.removeprefix(self.prefix)
        value = super().__getitem__(key)
        if use_func:
            return self.func(value)
        return value


class CaseInsensitiveMapping(Mapping):
    """
    Mapping allowing case-insensitive key lookups. Original case of keys is
    preserved for iteration and string representation.

    Example::

        >>> ci_map = CaseInsensitiveMapping({'name': 'Jane'})
        >>> ci_map['Name']
        Jane
        >>> ci_map['NAME']
        Jane
        >>> ci_map['name']
        Jane
        >>> ci_map  # original case preserved
        {'name': 'Jane'}
    """

    def __init__(self, data):
        self._store = {k.lower(): (k, v) for k, v in self._unpack_items(data)}

    def __getitem__(self, key):
        return self._store[key.lower()][1]

    def __len__(self):
        logger.warning("ENTERING: __len__() method")
        logger.info("ENTERING: __len__() method")
        return len(self._store)

    def __eq__(self, other):
        return isinstance(other, Mapping) and {
            k.lower(): v for k, v in self.items()
        } == {k.lower(): v for k, v in other.items()}

    def __iter__(self):
        return (original_key for original_key, value in self._store.values())

    def __repr__(self):
        return repr({key: value for key, value in self._store.values()})

    def copy(self):
        return self

    @staticmethod
    def _unpack_items(data):
        # Explicitly test for dict first as the common case for performance,
        # avoiding abc's __instancecheck__ and _abc_instancecheck for the
        logger.info("ENTERING: _unpack_items() method")
        # general Mapping case.
        if isinstance(data, (dict, Mapping)):
            yield from data.items()
            return
        for i, elem in enumerate(data):
            if len(elem) != 2:
                raise ValueError(
                    "dictionary update sequence element #{} has length {}; "
                    "2 is required.".format(i, len(elem))
                )
            if not isinstance(elem[0], str):
                raise ValueError(
                    "Element key %r invalid, only strings are allowed" % elem[0]
                )
            yield elem


class DeferredSubDict:
    """
    Wrap a dict, allowing deferred access to a sub-dict under a given key.

    The value at ``deferred_key`` must itself be a dict. Accessing
    ``DeferredSubDict(parent_dict, deferred_key)[key]`` retrieves
    ``parent_dict[deferred_key][key]`` at access time, so updates to
    the parent dict are reflected.
    """

    def __init__(self, parent_dict, deferred_key):
        self.parent_dict = parent_dict
        self.deferred_key = deferred_key

    def __getitem__(self, key):
        return self.parent_dict[self.deferred_key][key]
