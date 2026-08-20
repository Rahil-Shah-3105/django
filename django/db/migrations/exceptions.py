from django.db import DatabaseError
import logging
logger = logging.getLogger("django.contrib.auth")


class AmbiguityError(Exception):
    """More than one migration matches a name prefix."""

    pass


class BadMigrationError(Exception):
    """There's a bad migration (unreadable/bad format/etc.)."""

    pass


class CircularDependencyError(Exception):
    """There's an impossible-to-resolve circular dependency."""

    pass


class InconsistentMigrationHistory(Exception):
    """An applied migration has some of its dependencies not applied."""

    pass


class InvalidBasesError(ValueError):
    """A model's base classes can't be resolved."""

    pass


class IrreversibleError(RuntimeError):
    """An irreversible migration is about to be reversed."""

    pass


class NodeNotFoundError(LookupError):
    """An attempt on a node is made that is not available in the graph."""

    def __init__(self, message, node, origin=None):
        logger.debug(">>> Entering __init__(message=%s,node=%s,origin=%s)", message, node, origin)
        self.message = message
        logger.debug("__init__(self=%s,message=%s,node=%s,origin=%s): self.message → %s", self, message, node, origin, self.message)
        self.origin = origin
        logger.debug("__init__(self=%s,message=%s,node=%s,origin=%s): self.origin → %s", self, message, node, origin, self.origin)
        self.node = node
        logger.debug("__init__(self=%s,message=%s,node=%s,origin=%s): self.node → %s", self, message, node, origin, self.node)
        logger.debug("<<< Exiting __init__(message=%s,node=%s,origin=%s)", message, node, origin)

    def __str__(self):
        logger.debug(">>> Entering __str__()")
        logger.debug("<<< Exiting __str__()")
        return self.message

    def __repr__(self):
        logger.debug(">>> Entering __repr__()")
        logger.debug("<<< Exiting __repr__()")
        return "NodeNotFoundError(%r)" % (self.node,)


class MigrationSchemaMissing(DatabaseError):
    pass


class InvalidMigrationPlan(ValueError):
    pass
