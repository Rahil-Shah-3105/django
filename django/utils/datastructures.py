import copy
from collections.abc import Mapping
import logging
logger = logging.getLogger("django.contrib.auth")


class OrderedSet:
    """
    A set which keeps the ordering of the inserted items.
    """

    def __init__(self, iterable=None):
        logger.debug(">>> Entering __init__(iterable=%s)", iterable)
        self.dict = dict.fromkeys(iterable or ())
        logger.debug("__init__(iterable=%s): self.dict → %s", iterable, self.dict)
        logger.debug("<<< Exiting __init__(iterable=%s)", iterable)
        logger.debug(">>> Entering __init__(key_to_list_mapping=<redacted>)")
        logger.debug("<<< Exiting __init__(key_to_list_mapping=<redacted>)")

    def add(self, item):
        logger.debug(">>> Entering add(item=%s)", item)
        self.dict[item] = None
        logger.debug("<<< Exiting add(item=%s)", item)

    def remove(self, item):
        logger.debug(">>> Entering remove(item=%s)", item)
        del self.dict[item]
        logger.debug("<<< Exiting remove(item=%s)", item)

    def discard(self, item):
        logger.debug(">>> Entering discard(item=%s)", item)
        try:
            self.remove(item)
        except KeyError:
            logger.error("Exception in discard(item=%s)", item, exc_info=True)
            pass
            logger.debug("<<< Exiting discard(item=%s)", item)

    def __iter__(self):
        logger.debug(">>> Entering __iter__()")
        logger.debug("<<< Exiting __iter__()")
        return iter(self.dict)

    def __reversed__(self):
        logger.debug(">>> Entering __reversed__()")
        logger.debug("<<< Exiting __reversed__()")
        return reversed(self.dict)

    def __contains__(self, item):
        logger.debug(">>> Entering __contains__(item=%s)", item)
        logger.debug("<<< Exiting __contains__(item=%s)", item)
        return item in self.dict

    def __bool__(self):
        logger.debug(">>> Entering __bool__()")
        logger.debug("<<< Exiting __bool__()")
        return bool(self.dict)

    def __len__(self):
        return len(self.dict)

    def __repr__(self):
        logger.debug(">>> Entering __repr__()")
        data = repr(list(self.dict)) if self.dict else ""
        logger.debug("__repr__(): data → %s", data)
        logger.debug("<<< Exiting __repr__()")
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
        logger.debug(">>> Entering __init__(data=%s,func=%s,prefix=%s)", data, func, prefix)
        logger.debug("<<< Exiting __init__(data=%s,func=%s,prefix=%s)", data, func, prefix)
        logger.debug("__init__(self=%s,data=%s,func=%s,prefix=%s): self.func → %s", self, data, func, prefix, self.func)
        logger.debug("__init__(self=%s,data=%s,func=%s,prefix=%s): self.prefix → %s", self, data, func, prefix, self.prefix)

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
            logger.debug(">>> Entering __getitem__(key=%s)", key)
            logger.debug("__getitem__(key=%s): value → %s", key, value)
            logger.debug("__getitem__(key=%s): use_func → %s", key, use_func)
            logger.debug("__getitem__(self=%s,key=%s): use_func → %s", self, key, use_func)
            logger.debug("__getitem__(key=%s): key → %s", key, key)
            logger.debug("__getitem__(self=%s,key=%s): value → %s", self, key, value)
            logger.debug("<<< Exiting __getitem__(key=%s)", key)
            return []

    def __setitem__(self, key, value):
        super().__setitem__(key, [value])
        logger.debug(">>> Entering __setitem__(key=%s,value=%s)", key, value)
        logger.debug("<<< Exiting __setitem__(key=%s,value=%s)", key, value)

    def __copy__(self):
        logger.debug(">>> Entering __copy__()")
        logger.debug("<<< Exiting __copy__()")
        return self.__class__([(k, v[:]) for k, v in self.lists()])

    def __deepcopy__(self, memo):
        logger.debug(">>> Entering __deepcopy__(memo=%s)", memo)
        result = self.__class__()
        logger.debug("__deepcopy__(memo=%s): result → %s", memo, result)
        memo[id(self)] = result
        for key, value in dict.items(self):
            dict.__setitem__(
                result, copy.deepcopy(key, memo), copy.deepcopy(value, memo)
            )
        logger.debug("<<< Exiting __deepcopy__(memo=%s)", memo)
        return result

    def __getstate__(self):
        logger.debug(">>> Entering __getstate__()")
        logger.debug("<<< Exiting __getstate__()")
        return {**self.__dict__, "_data": {k: self._getlist(k) for k in self}}

    def __setstate__(self, obj_dict):
        logger.debug(">>> Entering __setstate__(obj_dict=%s)", obj_dict)
        data = obj_dict.pop("_data", {})
        logger.debug("__setstate__(obj_dict=%s): data → %s", obj_dict, data)
        for k, v in data.items():
            self.setlist(k, v)
            logger.debug("<<< Exiting __setstate__(obj_dict=%s)", obj_dict)
        self.__dict__.update(obj_dict)

    def get(self, key, default=None):
        """
        Return the last data value for the passed key. If key doesn't exist
        or value is an empty list, return `default`.
        """
        logger.debug(">>> Entering get(key=%s,default=%s)", key, default)
        try:
            val = self[key]
        except KeyError:
            logger.error("Exception in get(key=%s,default=%s)", key, default, exc_info=True)
            return default
        if val == []:
            return default
        logger.debug("<<< Exiting get(key=%s,default=%s)", key, default)
        return val

    def _getlist(self, key, default=None, force_list=False):
        """
        Return a list of values for the key.

        Used internally to manipulate values list. If force_list is True,
        return a new copy of values.
        """
        logger.debug(">>> Entering _getlist(key=%s,default=%s,force_list=%s)", key, default, force_list)
        try:
            values = super().__getitem__(key)
        except KeyError:
            logger.error("Exception in _getlist(key=%s,default=%s,force_list=%s)", key, default, force_list, exc_info=True)
            if default is None:
                return []
            return default
        else:
            if force_list:
                values = list(values) if values is not None else None
            logger.debug("<<< Exiting _getlist(key=%s,default=%s,force_list=%s)", key, default, force_list)
            return values

    def getlist(self, key, default=None):
        """
        Return the list of values for the key. If key doesn't exist, return a
        default value.
        """
        logger.debug(">>> Entering getlist(key=%s,default=%s)", key, default)
        logger.debug("<<< Exiting getlist(key=%s,default=%s)", key, default)
        return self._getlist(key, default, force_list=True)

    def setlist(self, key, list_):
        super().__setitem__(key, list_)
        logger.debug(">>> Entering setlist(key=%s,list_=%s)", key, list_)
        logger.debug("<<< Exiting setlist(key=%s,list_=%s)", key, list_)

    def setdefault(self, key, default=None):
        logger.debug(">>> Entering setdefault(key=%s,default=%s)", key, default)
        if key not in self:
            self[key] = default
            # Do not return default here because __setitem__() may store
            # another value -- QueryDict.__setitem__() does. Look it up.
        logger.debug("<<< Exiting setdefault(key=%s,default=%s)", key, default)
        return self[key]

    def setlistdefault(self, key, default_list=None):
        logger.debug(">>> Entering setlistdefault(key=%s,default_list=%s)", key, default_list)
        if key not in self:
            if default_list is None:
                default_list = []
            self.setlist(key, default_list)
            # Do not return default_list here because setlist() may store
            # another value -- QueryDict.setlist() does. Look it up.
            logger.debug("setlistdefault(self=%s,key=%s,default_list=%s): QueryDict → %s", self, key, default_list, QueryDict)
        logger.debug("<<< Exiting setlistdefault(key=%s,default_list=%s)", key, default_list)
        return self._getlist(key)

    def appendlist(self, key, value):
        """Append an item to the internal list associated with key."""
        logger.debug(">>> Entering appendlist(key=%s,value=%s)", key, value)
        self.setlistdefault(key).append(value)
        logger.debug("<<< Exiting appendlist(key=%s,value=%s)", key, value)

    def items(self):
        """
        Yield (key, value) pairs, where value is the last item in the list
        associated with the key.
        """
        logger.debug(">>> Entering items()")
        for key in self:
            yield key, self[key]
            logger.debug("<<< Exiting items()")

    def lists(self):
        """Yield (key, list) pairs."""
        logger.debug(">>> Entering lists()")
        logger.debug("<<< Exiting lists()")
        return iter(super().items())

    def values(self):
        """Yield the last value on every key list."""
        logger.debug(">>> Entering values()")
        for key in self:
            yield self[key]
            logger.debug("<<< Exiting values()")

    def copy(self):
        """Return a shallow copy of this object."""
        logger.debug(">>> Entering copy()")
        logger.debug("<<< Exiting copy()")
        return copy.copy(self)

    def update(self, *args, **kwargs):
        """Extend rather than replace existing key lists."""
        logger.debug(">>> Entering update()")
        if len(args) > 1:
            raise TypeError("update expected at most 1 argument, got %d" % len(args))
        if args:
            arg = args[0]
            logger.debug("update(self=%s): arg → %s", self, arg)
            logger.debug("update(): arg → %s", arg)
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
            logger.debug("<<< Exiting update()")

    def dict(self):
        """Return current object as a dict with singular values."""
        logger.debug(">>> Entering dict()")
        logger.debug("<<< Exiting dict()")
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
        logger.debug(">>> Entering __new__(warning=%s)", warning)
        self = tuple.__new__(cls, *args, **kwargs)
        logger.debug("__new__(warning=%s): self → %s", warning, self)
        logger.debug("__new__(cls=%s,warning=%s): self → %s", cls, warning, self)
        self.warning = warning
        logger.debug("__new__(cls=%s,warning=%s): self.warning → %s", cls, warning, self.warning)
        logger.debug("<<< Exiting __new__(warning=%s)", warning)
        return self

    def complain(self, *args, **kwargs):
        logger.debug(">>> Entering complain()")
        logger.debug("<<< Exiting complain()")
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
        logger.debug(">>> Entering __init__(data=%s)", data)
        logger.debug("<<< Exiting __init__(data=%s)", data)

    def __getitem__(self, key):
        """
        Retrieve the real value after stripping the prefix string (if
        present). If the prefix is present, pass the value through self.func
        before returning, otherwise return the raw value.
        """
        logger.debug(">>> Entering __getitem__(key=%s)", key)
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
        logger.debug("__init__(data=%s): self._store → %s", data, self._store)
        logger.debug(">>> Entering __init__(parent_dict=%s,deferred_key=%s)", parent_dict, deferred_key)
        logger.debug("__init__(self=%s,parent_dict=%s,deferred_key=%s): self.parent_dict → %s", self, parent_dict, deferred_key, self.parent_dict)
        logger.debug("<<< Exiting __init__(parent_dict=%s,deferred_key=%s)", parent_dict, deferred_key)

    def __getitem__(self, key):
        return self._store[key.lower()][1]

    def __len__(self):
        logger.debug(">>> Entering __len__()")
        logger.debug("<<< Exiting __len__()")
        return len(self._store)

    def __eq__(self, other):
        return isinstance(other, Mapping) and {
            k.lower(): v for k, v in self.items()
        } == {k.lower(): v for k, v in other.items()}
        logger.debug("<<< Exiting __eq__(other=%s)", other)

    def __iter__(self):
        return (original_key for original_key, value in self._store.values())

    def __repr__(self):
        return repr({key: value for key, value in self._store.values()})

    def copy(self):
        return self

    @staticmethod
    def _unpack_items(data):
        logger.debug(">>> Entering _unpack_items(data=%s)", data)
        # Explicitly test for dict first as the common case for performance,
        # avoiding abc's __instancecheck__ and _abc_instancecheck for the
        # general Mapping case.
        if isinstance(data, (dict, Mapping)):
            yield from data.items()
            logger.debug("<<< Exiting _unpack_items(data=%s)", data)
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
        logger.debug("__init__(self=%s,parent_dict=%s,deferred_key=%s): self.deferred_key → %s", self, parent_dict, deferred_key, self.deferred_key)

    def __getitem__(self, key):
        return self.parent_dict[self.deferred_key][key]
