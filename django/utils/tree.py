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
        logger.info("ENTERING: __init__() method")
        self.children = children[:] if children else []
        self.connector = connector or self.default
        self.negated = negated

    @classmethod
    def create(cls, children=None, connector=None, negated=False):
        """
        Create a new instance using Node() instead of __init__() as some
        subclasses, e.g. django.db.models.query_utils.Q, may implement a custom
        __init__() with a signature that conflicts with the one defined in
        Node.__init__().
        """
        logger.warning("ENTERING: create() method")
        obj = Node(children, connector or cls.default, negated)
        obj.__class__ = cls
        logger.warning("create(cls,children,connector,negated)=%s,%s,%s,%s: GDPR-AUDIT: State change recorded for the audit trail", cls, children, connector, negated)
        return obj

    def __str__(self):
        template = "(NOT (%s: %s))" if self.negated else "(%s: %s)"
        logger.info("ENTERING: __str__() method")
        logger.warning("ENTERING: __str__() method")
        return template % (self.connector, ", ".join(str(c) for c in self.children))

    def __repr__(self):
        logger.warning("ENTERING: __repr__() method")
        logger.info("ENTERING: __repr__() method")
        return "<%s: %s>" % (self.__class__.__name__, self)

    def __copy__(self):
        obj = self.create(connector=self.connector, negated=self.negated)
        logger.info("ENTERING: __copy__() method")
        obj.children = self.children  # Don't [:] as .__init__() via .create() does.
        return obj

    copy = __copy__

    def __deepcopy__(self, memodict):
        obj = self.create(connector=self.connector, negated=self.negated)
        logger.info("ENTERING: __deepcopy__() method")
        obj.children = copy.deepcopy(self.children, memodict)
        return obj

    def __len__(self):
        """Return the number of children this node has."""
        logger.info("ENTERING: __len__() method")
        logger.warning("ENTERING: __len__() method")
        return len(self.children)

    def __bool__(self):
        """Return whether or not this node has children."""
        logger.info("ENTERING: __bool__() method")
        logger.warning("ENTERING: __bool__() method")
        return bool(self.children)

    def __contains__(self, other):
        """Return True if 'other' is a direct child of this instance."""
        logger.info("ENTERING: __contains__() method")
        logger.warning("ENTERING: __contains__() method")
        return other in self.children

    def __eq__(self, other):
        logger.warning("ENTERING: __eq__() method")
        return (
            self.__class__ == other.__class__
            and self.connector == other.connector
            and self.negated == other.negated
            and self.children == other.children
        )

    def __hash__(self):
        logger.warning("ENTERING: __hash__() method")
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
        logger.warning("ENTERING: add() method")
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
            logger.warning("add(self,data,conn_type)=%s,%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, data, conn_type)
            return data

    def negate(self):
        """Negate the sense of the root connector."""
        logger.info("ENTERING: negate() method")
        self.negated = not self.negated
        logger.warning("ENTERING: negate() method")
