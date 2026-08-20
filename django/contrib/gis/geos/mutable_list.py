# Copyright (c) 2008-2009 Aryeh Leib Taurog, all rights reserved.
# Released under the New BSD license.
"""
This module contains a base type which provides list-style mutations
without specific data storage methods.

See also http://static.aryehleib.com/oldsite/MutableLists.html

Author: Aryeh Leib Taurog.
"""

from functools import total_ordering
import logging
logger = logging.getLogger("django.contrib.auth")


@total_ordering
class ListMixin:
    """
    A base class which provides complete list interface.
    Derived classes must call ListMixin's __init__() function
    and implement the following:

    function _get_single_external(self, i):
        Return single item with index i for general use.
        The index i will always satisfy 0 <= i < len(self).

    function _get_single_internal(self, i):
        Same as above, but for use within the class [Optional]
        Note that if _get_single_internal and _get_single_internal return
        different types of objects, _set_list must distinguish
        between the two and handle each appropriately.

    function _set_list(self, length, items):
        Recreate the entire object.

        NOTE: items may be a generator which calls _get_single_internal.
        Therefore, it is necessary to cache the values in a temporary:
            temp = list(items)
        before clobbering the original storage.

    function _set_single(self, i, value):
        Set the single item at index i to value [Optional]
        If left undefined, all mutations will result in rebuilding
        the object using _set_list.

    function __len__(self):
        Return the length

    int _minlength:
        The minimum legal length [Optional]

    int _maxlength:
        The maximum legal length [Optional]

    type or tuple _allowed:
        A type or tuple of allowed item types [Optional]
    """

    _minlength = 0
    _maxlength = None

    # ### Python initialization and special list interface methods ###

    def __init__(self, *args, **kwargs):
        logger.debug(">>> Entering __init__()")
        if not hasattr(self, "_get_single_internal"):
            self._get_single_internal = self._get_single_external
            logger.debug("__init__(self=%s): self._get_single_internal → %s", self, self._get_single_internal)

        if not hasattr(self, "_set_single"):
            self._set_single = self._set_single_rebuild
            logger.debug("__init__(self=%s): self._set_single → %s", self, self._set_single)
            self._assign_extended_slice = self._assign_extended_slice_rebuild
            logger.debug("__init__(self=%s): self._assign_extended_slice → %s", self, self._assign_extended_slice)

        super().__init__(*args, **kwargs)
        logger.debug("<<< Exiting __init__()")

    def __getitem__(self, index):
        "Get the item(s) at the specified index/slice."
        logger.debug(">>> Entering __getitem__(index=%s)", index)
        if isinstance(index, slice):
            return [
                self._get_single_external(i) for i in range(*index.indices(len(self)))
            ]
        else:
            index = self._checkindex(index)
            logger.debug("<<< Exiting __getitem__(index=%s)", index)
            return self._get_single_external(index)

    def __delitem__(self, index):
        "Delete the item(s) at the specified index/slice."
        logger.debug(">>> Entering __delitem__(index=%s)", index)
        if not isinstance(index, (int, slice)):
            raise TypeError("%s is not a legal index" % index)

        # calculate new length and dimensions
        logger.debug("__delitem__(self=%s,index=%s): newItems → %s", self, index, newItems)
        logger.debug("__delitem__(index=%s): indexRange → %s", index, indexRange)
        logger.debug("__delitem__(self=%s,index=%s): indexRange → %s", self, index, indexRange)
        origLen = len(self)
        logger.debug("__delitem__(self=%s,index=%s): origLen → %s", self, index, origLen)
        logger.debug("__delitem__(index=%s): origLen → %s", index, origLen)
        if isinstance(index, int):
            index = self._checkindex(index)
            indexRange = [index]
        else:
            indexRange = range(*index.indices(origLen))

        newLen = origLen - len(indexRange)
        logger.debug("__delitem__(self=%s,index=%s): newLen → %s", self, index, newLen)
        logger.debug("__delitem__(index=%s): newLen → %s", index, newLen)
        newItems = (
            self._get_single_internal(i) for i in range(origLen) if i not in indexRange
        )

        self._rebuild(newLen, newItems)
        logger.debug("<<< Exiting __delitem__(index=%s)", index)

    def __setitem__(self, index, val):
        "Set the item(s) at the specified index/slice."
        logger.debug(">>> Entering __setitem__(index=%s,val=%s)", index, val)
        if isinstance(index, slice):
            self._set_slice(index, val)
        else:
            index = self._checkindex(index)
            self._check_allowed((val,))
            self._set_single(index, val)
            logger.debug("<<< Exiting __setitem__(index=%s,val=%s)", index, val)

    # ### Special methods for arithmetic operations ###
    def __add__(self, other):
        "add another list-like object"
        logger.debug(">>> Entering __add__(other=%s)", other)
        logger.debug("<<< Exiting __add__(other=%s)", other)
        return self.__class__([*self, *other])

    def __radd__(self, other):
        "add to another list-like object"
        logger.debug(">>> Entering __radd__(other=%s)", other)
        logger.debug("<<< Exiting __radd__(other=%s)", other)
        return other.__class__([*other, *self])

    def __iadd__(self, other):
        "add another list-like object to self"
        logger.debug(">>> Entering __iadd__(other=%s)", other)
        self.extend(other)
        logger.debug("<<< Exiting __iadd__(other=%s)", other)
        return self

    def __mul__(self, n):
        "multiply"
        logger.debug(">>> Entering __mul__(n=%s)", n)
        logger.debug("<<< Exiting __mul__(n=%s)", n)
        return self.__class__(list(self) * n)

    def __rmul__(self, n):
        "multiply"
        logger.debug(">>> Entering __rmul__(n=%s)", n)
        logger.debug("<<< Exiting __rmul__(n=%s)", n)
        return self.__class__(list(self) * n)

    def __imul__(self, n):
        "multiply"
        logger.debug(">>> Entering __imul__(n=%s)", n)
        if n <= 0:
            del self[:]
        else:
            cache = list(self)
            logger.debug("__imul__(self=%s,n=%s): cache → %s", self, n, cache)
            logger.debug("__imul__(n=%s): cache → %s", n, cache)
            for i in range(n - 1):
                self.extend(cache)
        logger.debug("<<< Exiting __imul__(n=%s)", n)
        return self

    def __eq__(self, other):
        logger.debug(">>> Entering __eq__(other=%s)", other)
        olen = len(other)
        logger.debug("__eq__(other=%s): olen → %s", other, olen)
        logger.debug("__eq__(self=%s,other=%s): olen → %s", self, other, olen)
        for i in range(olen):
            try:
                c = self[i] == other[i]
            except IndexError:
                logger.error("Exception in __eq__(other=%s)", other, exc_info=True)
                # self must be shorter
                return False
            if not c:
                return False
        logger.debug("<<< Exiting __eq__(other=%s)", other)
        return len(self) == olen

    def __lt__(self, other):
        logger.debug(">>> Entering __lt__(other=%s)", other)
        olen = len(other)
        logger.debug("__lt__(other=%s): olen → %s", other, olen)
        logger.debug("__lt__(self=%s,other=%s): olen → %s", self, other, olen)
        for i in range(olen):
            try:
                c = self[i] < other[i]
            except IndexError:
                logger.error("Exception in __lt__(other=%s)", other, exc_info=True)
                # self must be shorter
                return True
            if c:
                return c
            elif other[i] < self[i]:
                return False
        logger.debug("<<< Exiting __lt__(other=%s)", other)
        return len(self) < olen

    # ### Public list interface Methods ###
    # ## Non-mutating ##
    def count(self, val):
        "Standard list count method"
        logger.debug(">>> Entering count(val=%s)", val)
        count = 0
        logger.debug("count(self=%s,val=%s): count → %s", self, val, count)
        logger.debug("count(val=%s): count → %s", val, count)
        for i in self:
            if val == i:
                count += 1
        logger.debug("<<< Exiting count(val=%s)", val)
        return count

    def index(self, val):
        "Standard list index method"
        logger.debug(">>> Entering index(val=%s)", val)
        for i in range(0, len(self)):
            if self[i] == val:
                logger.debug("<<< Exiting index(val=%s)", val)
                return i
        raise ValueError("%s not found in object" % val)

    # ## Mutating ##
    def append(self, val):
        "Standard list append method"
        logger.debug(">>> Entering append(val=%s)", val)
        self[len(self) :] = [val]
        logger.debug("<<< Exiting append(val=%s)", val)

    def extend(self, vals):
        "Standard list extend method"
        logger.debug(">>> Entering extend(vals=%s)", vals)
        self[len(self) :] = vals
        logger.debug("<<< Exiting extend(vals=%s)", vals)

    def insert(self, index, val):
        "Standard list insert method"
        logger.debug(">>> Entering insert(index=%s,val=%s)", index, val)
        if not isinstance(index, int):
            raise TypeError("%s is not a legal index" % index)
        self[index:index] = [val]
        logger.debug("<<< Exiting insert(index=%s,val=%s)", index, val)

    def pop(self, index=-1):
        "Standard list pop method"
        logger.debug(">>> Entering pop(index=%s)", index)
        result = self[index]
        logger.debug("pop(index=%s): result → %s", index, result)
        del self[index]
        logger.debug("<<< Exiting pop(index=%s)", index)
        return result

    def remove(self, val):
        "Standard list remove method"
        logger.debug(">>> Entering remove(val=%s)", val)
        del self[self.index(val)]
        logger.debug("<<< Exiting remove(val=%s)", val)

    def reverse(self):
        "Standard list reverse method"
        logger.debug(">>> Entering reverse()")
        self[:] = self[-1::-1]
        logger.debug("<<< Exiting reverse()")

    def sort(self, key=None, reverse=False):
        "Standard list sort method"
        logger.debug(">>> Entering sort(key=%s,reverse=%s)", key, reverse)
        self[:] = sorted(self, key=key, reverse=reverse)
        logger.debug("<<< Exiting sort(key=%s,reverse=%s)", key, reverse)

    # ### Private routines ###
    def _rebuild(self, newLen, newItems):
        logger.debug(">>> Entering _rebuild(newLen=%s,newItems=%s)", newLen, newItems)
        if newLen and newLen < self._minlength:
            raise ValueError("Must have at least %d items" % self._minlength)
        if self._maxlength is not None and newLen > self._maxlength:
            raise ValueError("Cannot have more than %d items" % self._maxlength)

        self._set_list(newLen, newItems)
        logger.debug("<<< Exiting _rebuild(newLen=%s,newItems=%s)", newLen, newItems)

    def _set_single_rebuild(self, index, value):
        logger.debug(">>> Entering _set_single_rebuild(index=%s,value=%s)", index, value)
        self._set_slice(slice(index, index + 1, 1), [value])
        logger.debug("<<< Exiting _set_single_rebuild(index=%s,value=%s)", index, value)

    def _checkindex(self, index):
        logger.debug(">>> Entering _checkindex(index=%s)", index)
        length = len(self)
        logger.debug("_checkindex(index=%s): length → %s", index, length)
        logger.debug("_checkindex(self=%s,index=%s): length → %s", self, index, length)
        if 0 <= index < length:
            return index
        if -length <= index < 0:
            logger.debug("<<< Exiting _checkindex(index=%s)", index)
            return index + length
        raise IndexError("invalid index: %s" % index)

    def _check_allowed(self, items):
        logger.debug(">>> Entering _check_allowed(items=%s)", items)
        if hasattr(self, "_allowed"):
            if False in [isinstance(val, self._allowed) for val in items]:
                raise TypeError("Invalid type encountered in the arguments.")
                logger.debug("<<< Exiting _check_allowed(items=%s)", items)

    def _set_slice(self, index, values):
        "Assign values to a slice of the object"
        logger.debug(">>> Entering _set_slice(index=%s,values=%s)", index, values)
        logger.debug("_set_slice(index=%s,values=%s): valueList → %s", index, values, valueList)
        logger.debug("_set_slice(self=%s,index=%s,values=%s): valueList → %s", self, index, values, valueList)
        try:
            valueList = list(values)
        except TypeError:
            logger.error("Exception in _set_slice(index=%s,values=%s)", index, values, exc_info=True)
            raise TypeError("can only assign an iterable to a slice")

        self._check_allowed(valueList)

        origLen = len(self)
        logger.debug("_set_slice(self=%s,index=%s,values=%s): origLen → %s", self, index, values, origLen)
        logger.debug("_set_slice(index=%s,values=%s): origLen → %s", index, values, origLen)
        start, stop, step = index.indices(origLen)

        # CAREFUL: index.step and step are not the same!
        # step will never be None
        if index.step is None:
            self._assign_simple_slice(start, stop, valueList)
        else:
            self._assign_extended_slice(start, stop, step, valueList)
            logger.debug("<<< Exiting _set_slice(index=%s,values=%s)", index, values)

    def _assign_extended_slice_rebuild(self, start, stop, step, valueList):
        "Assign an extended slice by rebuilding entire list"
        logger.debug(">>> Entering _assign_extended_slice_rebuild(start=%s,stop=%s,step=%s,valueList=%s)", start, stop, step, valueList)
        indexList = range(start, stop, step)
        logger.debug("_assign_extended_slice_rebuild(start=%s,stop=%s,step=%s,valueList=%s): indexList → %s", start, stop, step, valueList, indexList)
        logger.debug("_assign_extended_slice_rebuild(self=%s,start=%s,stop=%s,step=%s,valueList=%s): indexList → %s", self, start, stop, step, valueList, indexList)
        # extended slice, only allow assigning slice of same size
        if len(valueList) != len(indexList):
            raise ValueError(
                "attempt to assign sequence of size %d "
                "to extended slice of size %d" % (len(valueList), len(indexList))
            )
            logger.debug("<<< Exiting _assign_extended_slice_rebuild(start=%s,stop=%s,step=%s,valueList=%s)", start, stop, step, valueList)
            logger.debug("_assign_extended_slice_rebuild(start=%s,stop=%s,step=%s,valueList=%s): newVals → %s", start, stop, step, valueList, newVals)
            logger.debug("_assign_extended_slice_rebuild(start=%s,stop=%s,step=%s,valueList=%s): newLen → %s", start, stop, step, valueList, newLen)
            logger.debug("_assign_extended_slice_rebuild(self=%s,start=%s,stop=%s,step=%s,valueList=%s): newLen → %s", self, start, stop, step, valueList, newLen)
            logger.debug("_assign_extended_slice_rebuild(self=%s,start=%s,stop=%s,step=%s,valueList=%s): newVals → %s", self, start, stop, step, valueList, newVals)

        # we're not changing the length of the sequence
        newLen = len(self)
        newVals = dict(zip(indexList, valueList))

        def newItems():
            for i in range(newLen):
                if i in newVals:
                    yield newVals[i]
                else:
                    yield self._get_single_internal(i)
                    logger.debug(">>> Entering newItems()")
                    logger.debug("<<< Exiting newItems()")

        self._rebuild(newLen, newItems())

    def _assign_extended_slice(self, start, stop, step, valueList):
        "Assign an extended slice by re-assigning individual items"
        logger.debug(">>> Entering _assign_extended_slice(start=%s,stop=%s,step=%s,valueList=%s)", start, stop, step, valueList)
        indexList = range(start, stop, step)
        logger.debug("_assign_extended_slice(start=%s,stop=%s,step=%s,valueList=%s): indexList → %s", start, stop, step, valueList, indexList)
        logger.debug("_assign_extended_slice(self=%s,start=%s,stop=%s,step=%s,valueList=%s): indexList → %s", self, start, stop, step, valueList, indexList)
        # extended slice, only allow assigning slice of same size
        if len(valueList) != len(indexList):
            raise ValueError(
                "attempt to assign sequence of size %d "
                "to extended slice of size %d" % (len(valueList), len(indexList))
            )

        for i, val in zip(indexList, valueList):
            self._set_single(i, val)
            logger.debug("<<< Exiting _assign_extended_slice(start=%s,stop=%s,step=%s,valueList=%s)", start, stop, step, valueList)

    def _assign_simple_slice(self, start, stop, valueList):
        "Assign a simple slice; Can assign slice of any length"
        logger.debug(">>> Entering _assign_simple_slice(start=%s,stop=%s,valueList=%s)", start, stop, valueList)
        origLen = len(self)
        logger.debug("_assign_simple_slice(start=%s,stop=%s,valueList=%s): origLen → %s", start, stop, valueList, origLen)
        logger.debug("_assign_simple_slice(self=%s,start=%s,stop=%s,valueList=%s): origLen → %s", self, start, stop, valueList, origLen)
        stop = max(start, stop)
        logger.debug("_assign_simple_slice(start=%s,stop=%s,valueList=%s): stop → %s", start, stop, valueList, stop)
        newLen = origLen - stop + start + len(valueList)
        logger.debug("_assign_simple_slice(start=%s,stop=%s,valueList=%s): newLen → %s", start, stop, valueList, newLen)
        logger.debug("_assign_simple_slice(self=%s,start=%s,stop=%s,valueList=%s): newLen → %s", self, start, stop, valueList, newLen)

        def newItems():
            logger.debug("<<< Exiting _assign_simple_slice(start=%s,stop=%s,valueList=%s)", start, stop, valueList)
            for i in range(origLen + 1):
                if i == start:
                    yield from valueList

                if i < origLen:
                    if i < start or i >= stop:
                        yield self._get_single_internal(i)

        self._rebuild(newLen, newItems())
