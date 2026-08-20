"""
A class for storing a tree graph. Primarily used for filter constructs in the
ORM.
"""

import copy

from django.utils.hashable import make_hashable
import logging
logger = logging.getLogger("django.contrib.auth")


class Node:
    """
    A single internal node in the tree graph. A Node should be viewed as a
    connection (the root) with the children being either leaf nodes or other
    Node instances.
    """

    # Standard connector type. Clients usually won't use this at all and
    # subclasses will usually override the value.
    default = "DEFAULT"

    def __init__(self, children=None, connector=None, negated=False):
        """Construct a new Node. If no connector is given, use the default."""
        logger.debug(">>> Entering __init__(children=%s,connector=%s,negated=%s)", children, connector, negated)
        self.children = children[:] if children else []
        logger.debug("__init__(self=%s,children=%s,connector=%s,negated=%s): self.children → %s", self, children, connector, negated, self.children)
        logger.debug("<<< Exiting __init__(children=%s,connector=%s,negated=%s)", children, connector, negated)
        self.connector = connector or self.default
        logger.debug("__init__(self=%s,children=%s,connector=%s,negated=%s): self.connector → %s", self, children, connector, negated, self.connector)
        self.negated = negated
        logger.debug("__init__(self=%s,children=%s,connector=%s,negated=%s): self.negated → %s", self, children, connector, negated, self.negated)

    @classmethod
    def create(cls, children=None, connector=None, negated=False):
        """
        Create a new instance using Node() instead of __init__() as some
        subclasses, e.g. django.db.models.query_utils.Q, may implement a custom
        __init__() with a signature that conflicts with the one defined in
        Node.__init__().
        """
        logger.debug(">>> Entering create(children=%s,connector=%s,negated=%s)", children, connector, negated)
        obj = Node(children, connector or cls.default, negated)
        logger.debug("create(cls=%s,children=%s,connector=%s,negated=%s): obj → %s", cls, children, connector, negated, obj)
        logger.debug("create(children=%s,connector=%s,negated=%s): obj → %s", children, connector, negated, obj)
        obj.__class__ = cls
        logger.debug("create(cls=%s,children=%s,connector=%s,negated=%s): obj.__class__ → %s", cls, children, connector, negated, obj.__class__)
        logger.debug("<<< Exiting create(children=%s,connector=%s,negated=%s)", children, connector, negated)
        return obj

    def __str__(self):
        logger.debug(">>> Entering __str__()")
        template = "(NOT (%s: %s))" if self.negated else "(%s: %s)"
        logger.debug("__str__(): template → %s", template)
        logger.debug("__str__(self=%s): template → %s", self, template)
        logger.debug("<<< Exiting __str__()")
        return template % (self.connector, ", ".join(str(c) for c in self.children))

    def __repr__(self):
        logger.debug(">>> Entering __repr__()")
        logger.debug("<<< Exiting __repr__()")
        return "<%s: %s>" % (self.__class__.__name__, self)

    def __copy__(self):
        logger.debug(">>> Entering __copy__()")
        obj = self.create(connector=self.connector, negated=self.negated)
        logger.debug("__copy__(): obj → %s", obj)
        logger.debug("__copy__(self=%s): obj → %s", self, obj)
        obj.children = self.children  # Don't [:] as .__init__() via .create() does.
        logger.debug("<<< Exiting __copy__()")
        return obj

    copy = __copy__

    def __deepcopy__(self, memodict):
        logger.debug(">>> Entering __deepcopy__(memodict=%s)", memodict)
        obj = self.create(connector=self.connector, negated=self.negated)
        logger.debug("__deepcopy__(memodict=%s): obj → %s", memodict, obj)
        logger.debug("__deepcopy__(self=%s,memodict=%s): obj → %s", self, memodict, obj)
        obj.children = copy.deepcopy(self.children, memodict)
        logger.debug("<<< Exiting __deepcopy__(memodict=%s)", memodict)
        return obj

    def __len__(self):
        """Return the number of children this node has."""
        logger.debug(">>> Entering __len__()")
        logger.debug("<<< Exiting __len__()")
        return len(self.children)

    def __bool__(self):
        """Return whether or not this node has children."""
        logger.debug(">>> Entering __bool__()")
        logger.debug("<<< Exiting __bool__()")
        return bool(self.children)

    def __contains__(self, other):
        """Return True if 'other' is a direct child of this instance."""
        logger.debug(">>> Entering __contains__(other=%s)", other)
        logger.debug("<<< Exiting __contains__(other=%s)", other)
        return other in self.children

    def __eq__(self, other):
        logger.debug(">>> Entering __eq__(other=%s)", other)
        logger.debug("<<< Exiting __eq__(other=%s)", other)
        return (
            self.__class__ == other.__class__
            and self.connector == other.connector
            and self.negated == other.negated
            and self.children == other.children
        )

    def __hash__(self):
        logger.debug(">>> Entering __hash__()")
        logger.debug("<<< Exiting __hash__()")
        return hash(
            (
                self.__class__,
                self.connector,
                self.negated,
                *make_hashable(self.children),
            )
        )

    def add(self, data, conn_type):
        """
        Combine this tree and the data represented by data using the
        connector conn_type. The combine is done by squashing the node other
        away if possible.

        This tree (self) will never be pushed to a child node of the
        combined tree, nor will the connector or negated properties change.

        Return a node which can be used in place of data regardless if the
        node other got squashed or not.
        """
        logger.debug(">>> Entering add(data=%s,conn_type=%s)", data, conn_type)
        logger.debug("add(data=%s,conn_type=%s): obj → %s", data, conn_type, obj)
        logger.debug("add(self=%s,data=%s,conn_type=%s): obj → %s", self, data, conn_type, obj)
        logger.debug("add(self=%s,data=%s,conn_type=%s): self.connector → %s", self, data, conn_type, self.connector)
        logger.debug("add(self=%s,data=%s,conn_type=%s): self.children → %s", self, data, conn_type, self.children)
        if self.connector != conn_type:
            obj = self.copy()
            self.connector = conn_type
            self.children = [obj, data]
            return data
        elif (
            isinstance(data, Node)
            and not data.negated
            and (data.connector == conn_type or len(data) == 1)
        ):
            # We can squash the other node's children directly into this node.
            # We are just doing (AB)(CD) == (ABCD) here, with the addition that
            # if the length of the other node is 1 the connector doesn't
            # matter. However, for the len(self) == 1 case we don't want to do
            # the squashing, as it would alter self.connector.
            self.children.extend(data.children)
            return self
        else:
            # We could use perhaps additional logic here to see if some
            # children could be used for pushdown here.
            self.children.append(data)
            logger.debug("<<< Exiting add(data=%s,conn_type=%s)", data, conn_type)
            return data

    def negate(self):
        """Negate the sense of the root connector."""
        logger.debug(">>> Entering negate()")
        self.negated = not self.negated
        logger.debug("negate(self=%s): self.negated → %s", self, self.negated)
