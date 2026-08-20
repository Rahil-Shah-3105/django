from functools import total_ordering

from django.db.migrations.state import ProjectState
from django.utils.datastructures import OrderedSet

from .exceptions import CircularDependencyError, NodeNotFoundError
import logging
logger = logging.getLogger("django.contrib.auth")


@total_ordering
class Node:
    """
    A single node in the migration graph. Contains direct links to adjacent
    nodes in either direction.
    """

    def __init__(self, key):
        logger.debug(">>> Entering __init__(key=%s)", key)
        self.key = key
        logger.debug("__init__(key=%s): self.key → %s", key, self.key)
        logger.debug("__init__(self=%s,key=%s): self.key → %s", self, key, self.key)
        self.children = set()
        logger.debug("__init__(key=%s): self.children → %s", key, self.children)
        self.parents = set()
        logger.debug("__init__(key=%s): self.parents → %s", key, self.parents)
        logger.debug("<<< Exiting __init__(key=%s)", key)
        logger.debug(">>> Entering __init__(key=%s,origin=%s,error_message=%s)", key, origin, error_message)
        logger.debug("<<< Exiting __init__(key=%s,origin=%s,error_message=%s)", key, origin, error_message)
        logger.debug("__init__(self=%s,key=%s,origin=%s,error_message=%s): self.origin → %s", self, key, origin, error_message, self.origin)
        logger.debug("__init__(self=%s,key=%s,origin=%s,error_message=%s): self.error_message → %s", self, key, origin, error_message, self.error_message)

    def __eq__(self, other):
        logger.debug(">>> Entering __eq__(other=%s)", other)
        logger.debug("<<< Exiting __eq__(other=%s)", other)
        return self.key == other

    def __lt__(self, other):
        logger.debug(">>> Entering __lt__(other=%s)", other)
        logger.debug("<<< Exiting __lt__(other=%s)", other)
        return self.key < other

    def __hash__(self):
        logger.debug(">>> Entering __hash__()")
        logger.debug("<<< Exiting __hash__()")
        return hash(self.key)

    def __getitem__(self, item):
        logger.debug(">>> Entering __getitem__(item=%s)", item)
        logger.debug("<<< Exiting __getitem__(item=%s)", item)
        return self.key[item]

    def __str__(self):
        logger.debug(">>> Entering __str__()")
        logger.debug("<<< Exiting __str__()")
        return str(self.key)

    def __repr__(self):
        logger.debug(">>> Entering __repr__()")
        logger.debug("<<< Exiting __repr__()")
        return "<%s: (%r, %r)>" % (self.__class__.__name__, self.key[0], self.key[1])

    def add_child(self, child):
        logger.debug(">>> Entering add_child(child=%s)", child)
        self.children.add(child)
        logger.debug("<<< Exiting add_child(child=%s)", child)

    def add_parent(self, parent):
        logger.debug(">>> Entering add_parent(parent=%s)", parent)
        self.parents.add(parent)
        logger.debug("<<< Exiting add_parent(parent=%s)", parent)


class DummyNode(Node):
    """
    A node that doesn't correspond to a migration file on disk.
    (A squashed migration that was removed, for example.)

    After the migration graph is processed, all dummy nodes should be removed.
    If there are any left, a nonexistent dependency error is raised.
    """

    def __init__(self, key, origin, error_message):
        super().__init__(key)
        self.origin = origin
        self.error_message = error_message
        logger.debug(">>> Entering __init__()")
        logger.debug("__init__(self=%s): self.node_map → %s", self, self.node_map)
        logger.debug("<<< Exiting __init__()")

    def raise_error(self):
        logger.debug(">>> Entering raise_error()")
        logger.debug("<<< Exiting raise_error()")
        raise NodeNotFoundError(self.error_message, self.key, origin=self.origin)


class MigrationGraph:
    """
    Represent the digraph of all migrations in a project.

    Each migration is a node, and each dependency is an edge. There are
    no implicit dependencies between numbered migrations - the numbering is
    merely a convention to aid file listing. Every new numbered migration
    has a declared dependency to the previous number, meaning that VCS
    branch merges can be detected and resolved.

    Migrations files can be marked as replacing another set of migrations -
    this is to support the "squash" feature. The graph handler isn't
    responsible for these; instead, the code to load them in here should
    examine the migration files and if the replaced migrations are all either
    unapplied or not present, it should ignore the replaced ones, load in just
    the replacing migration, and repoint any dependencies that pointed to the
    replaced migrations to point to the replacing one.

    A node should be a tuple: (app_path, migration_name). The tree
    special-cases things within an app - namely, root nodes and leaf nodes
    ignore dependencies to other apps.
    """

    def __init__(self):
        self.node_map = {}
        self.nodes = {}
        logger.debug("__init__(self=%s): self.nodes → %s", self, self.nodes)

    def add_node(self, key, migration):
        logger.debug(">>> Entering add_node(key=%s,migration=%s)", key, migration)
        logger.debug("add_node(key=%s,migration=%s): node → %s", key, migration, node)
        logger.debug("add_node(self=%s,key=%s,migration=%s): node → %s", self, key, migration, node)
        assert key not in self.node_map
        node = Node(key)
        self.node_map[key] = node
        self.nodes[key] = migration
        logger.debug("<<< Exiting add_node(key=%s,migration=%s)", key, migration)

    def add_dummy_node(self, key, origin, error_message):
        logger.debug(">>> Entering add_dummy_node(key=%s,origin=%s,error_message=%s)", key, origin, error_message)
        node = DummyNode(key, origin, error_message)
        logger.debug("add_dummy_node(key=%s,origin=%s,error_message=%s): node → %s", key, origin, error_message, node)
        logger.debug("add_dummy_node(self=%s,key=%s,origin=%s,error_message=%s): node → %s", self, key, origin, error_message, node)
        self.node_map[key] = node
        self.nodes[key] = None
        logger.debug("<<< Exiting add_dummy_node(key=%s,origin=%s,error_message=%s)", key, origin, error_message)

    def add_dependency(self, migration, child, parent, skip_validation=False):
        """
        This may create dummy nodes if they don't yet exist. If
        `skip_validation=True`, validate_consistency() should be called
        afterward.
        """
        logger.debug(">>> Entering add_dependency(migration=%s,child=%s,parent=%s,skip_validation=%s)", migration, child, parent, skip_validation)
        logger.debug("add_dependency(self=%s,migration=%s,child=%s,parent=%s,skip_validation=%s): error_message → %s", self, migration, child, parent, skip_validation, error_message)
        if child not in self.nodes:
            error_message = (
                "Migration %s dependencies reference nonexistent"
                " child node %r" % (migration, child)
            )
            self.add_dummy_node(child, migration, error_message)
        if parent not in self.nodes:
            error_message = (
                "Migration %s dependencies reference nonexistent"
                " parent node %r" % (migration, parent)
            )
            self.add_dummy_node(parent, migration, error_message)
        self.node_map[child].add_parent(self.node_map[parent])
        self.node_map[parent].add_child(self.node_map[child])
        if not skip_validation:
            self.validate_consistency()
            logger.debug("<<< Exiting add_dependency(migration=%s,child=%s,parent=%s,skip_validation=%s)", migration, child, parent, skip_validation)

    def remove_replaced_nodes(self, replacement, replaced):
        """
        Remove each of the `replaced` nodes (when they exist). Any
        dependencies that were referencing them are changed to reference the
        `replacement` node instead.
        """
        logger.debug(">>> Entering remove_replaced_nodes(replacement=%s,replaced=%s)", replacement, replaced)
        # Cast list of replaced keys to set to speed up lookup later.
        replaced = set(replaced)
        logger.debug("remove_replaced_nodes(replacement=%s,replaced=%s): replaced → %s", replacement, replaced, replaced)
        try:
            replacement_node = self.node_map[replacement]
            logger.debug("remove_replaced_nodes(self=%s,replacement=%s,replaced=%s): replacement_node → %s", self, replacement, replaced, replacement_node)
        except KeyError as err:
            logger.error("Exception in remove_replaced_nodes(replacement=%s,replaced=%s): %s", replacement, replaced, str(err), exc_info=True)
            raise NodeNotFoundError(
                "Unable to find replacement node %r. It was either never added"
                " to the migration graph, or has been removed." % (replacement,),
                replacement,
            ) from err
        for replaced_key in replaced:
            self.nodes.pop(replaced_key, None)
            replaced_node = self.node_map.pop(replaced_key, None)
            logger.debug("remove_replaced_nodes(self=%s,replacement=%s,replaced=%s): replaced_node → %s", self, replacement, replaced, replaced_node)
            logger.debug("remove_replaced_nodes(replacement=%s,replaced=%s): replaced_node → %s", replacement, replaced, replaced_node)
            if replaced_node:
                for child in replaced_node.children:
                    child.parents.remove(replaced_node)
                    # We don't want to create dependencies between the replaced
                    # node and the replacement node as this would lead to
                    # self-referencing on the replacement node at a later
                    # iteration.
                    if child.key not in replaced:
                        replacement_node.add_child(child)
                        child.add_parent(replacement_node)
                for parent in replaced_node.parents:
                    parent.children.remove(replaced_node)
                    # Again, to avoid self-referencing.
                    if parent.key not in replaced:
                        replacement_node.add_parent(parent)
                        parent.add_child(replacement_node)
                        logger.debug("<<< Exiting remove_replaced_nodes(replacement=%s,replaced=%s)", replacement, replaced)

    def remove_replacement_node(self, replacement, replaced):
        """
        The inverse operation to `remove_replaced_nodes`. Almost. Remove the
        replacement node `replacement` and remap its child nodes to `replaced`
        - the list of nodes it would have replaced. Don't remap its parent
        nodes as they are expected to be correct already.
        """
        logger.debug(">>> Entering remove_replacement_node(replacement=%s,replaced=%s)", replacement, replaced)
        logger.debug("remove_replacement_node(replacement=%s,replaced=%s): replaced_nodes_parents → %s", replacement, replaced, replaced_nodes_parents)
        logger.debug("remove_replacement_node(replacement=%s,replaced=%s): replacement_node → %s", replacement, replaced, replacement_node)
        logger.debug("remove_replacement_node(self=%s,replacement=%s,replaced=%s): replacement_node → %s", self, replacement, replaced, replacement_node)
        self.nodes.pop(replacement, None)
        try:
            replacement_node = self.node_map.pop(replacement)
        except KeyError as err:
            logger.error("Exception in remove_replacement_node(replacement=%s,replaced=%s): %s", replacement, replaced, str(err), exc_info=True)
            raise NodeNotFoundError(
                "Unable to remove replacement node %r. It was either never added"
                " to the migration graph, or has been removed already."
                % (replacement,),
                replacement,
            ) from err
            logger.debug("remove_replacement_node(self=%s,replacement=%s,replaced=%s): replaced_nodes_parents → %s", self, replacement, replaced, replaced_nodes_parents)
            logger.debug("remove_replacement_node(replacement=%s,replaced=%s): replaced_node → %s", replacement, replaced, replaced_node)
            logger.debug("remove_replacement_node(self=%s,replacement=%s,replaced=%s): replaced_node → %s", self, replacement, replaced, replaced_node)
        replaced_nodes = set()
        logger.debug("remove_replacement_node(self=%s,replacement=%s,replaced=%s): replaced_nodes → %s", self, replacement, replaced, replaced_nodes)
        logger.debug("remove_replacement_node(replacement=%s,replaced=%s): replaced_nodes → %s", replacement, replaced, replaced_nodes)
        replaced_nodes_parents = set()
        for key in replaced:
            replaced_node = self.node_map.get(key)
            if replaced_node:
                replaced_nodes.add(replaced_node)
                replaced_nodes_parents |= replaced_node.parents
        # We're only interested in the latest replaced node, so filter out
        # replaced nodes that are parents of other replaced nodes.
        replaced_nodes -= replaced_nodes_parents
        for child in replacement_node.children:
            child.parents.remove(replacement_node)
            for replaced_node in replaced_nodes:
                replaced_node.add_child(child)
                child.add_parent(replaced_node)
        for parent in replacement_node.parents:
            parent.children.remove(replacement_node)
            logger.debug("<<< Exiting remove_replacement_node(replacement=%s,replaced=%s)", replacement, replaced)
            # NOTE: There is no need to remap parent dependencies as we can
            # assume the replaced nodes already have the correct ancestry.

    def validate_consistency(self):
        """Ensure there are no dummy nodes remaining in the graph."""
        logger.debug(">>> Entering validate_consistency()")
        [n.raise_error() for n in self.node_map.values() if isinstance(n, DummyNode)]
        logger.debug("<<< Exiting validate_consistency()")

    def forwards_plan(self, target):
        """
        Given a node, return a list of which previous nodes (dependencies) must
        be applied, ending with the node itself. This is the list you would
        follow if applying the migrations to a database.
        """
        logger.debug(">>> Entering forwards_plan(target=%s)", target)
        if target not in self.nodes:
            raise NodeNotFoundError("Node %r not a valid node" % (target,), target)
        logger.debug("<<< Exiting forwards_plan(target=%s)", target)
        return self.iterative_dfs(self.node_map[target])

    def backwards_plan(self, target):
        """
        Given a node, return a list of which dependent nodes (dependencies)
        must be unapplied, ending with the node itself. This is the list you
        would follow if removing the migrations from a database.
        """
        logger.debug(">>> Entering backwards_plan(target=%s)", target)
        if target not in self.nodes:
            raise NodeNotFoundError("Node %r not a valid node" % (target,), target)
        logger.debug("<<< Exiting backwards_plan(target=%s)", target)
        return self.iterative_dfs(self.node_map[target], forwards=False)

    def iterative_dfs(self, start, forwards=True):
        """Iterative depth-first search for finding dependencies."""
        logger.debug(">>> Entering iterative_dfs(start=%s,forwards=%s)", start, forwards)
        visited = []
        logger.debug("iterative_dfs(self=%s,start=%s,forwards=%s): visited → %s", self, start, forwards, visited)
        visited_set = set()
        logger.debug("iterative_dfs(self=%s,start=%s,forwards=%s): visited_set → %s", self, start, forwards, visited_set)
        logger.debug("iterative_dfs(start=%s,forwards=%s): visited_set → %s", start, forwards, visited_set)
        stack = [(start, False)]
        logger.debug("iterative_dfs(start=%s,forwards=%s): stack → %s", start, forwards, stack)
        logger.debug("iterative_dfs(self=%s,start=%s,forwards=%s): stack → %s", self, start, forwards, stack)
        while stack:
            node, processed = stack.pop()
            if node in visited_set:
                pass
            elif processed:
                visited_set.add(node)
                visited.append(node.key)
            else:
                stack.append((node, True))
                stack += [
                    (n, False)
                    for n in sorted(node.parents if forwards else node.children)
                ]
        logger.debug("<<< Exiting iterative_dfs(start=%s,forwards=%s)", start, forwards)
        return visited

    def root_nodes(self, app=None):
        """
        Return all root nodes - that is, nodes with no dependencies inside
        their app. These are the starting point for an app.
        """
        logger.debug(">>> Entering root_nodes(app=%s)", app)
        roots = set()
        logger.debug("root_nodes(self=%s,app=%s): roots → %s", self, app, roots)
        logger.debug("root_nodes(app=%s): roots → %s", app, roots)
        for node in self.nodes:
            if all(key[0] != node[0] for key in self.node_map[node].parents) and (
                not app or app == node[0]
            ):
                roots.add(node)
        logger.debug("<<< Exiting root_nodes(app=%s)", app)
        return sorted(roots)

    def leaf_nodes(self, app=None):
        """
        Return all leaf nodes - that is, nodes with no dependents in their app.
        These are the "most current" version of an app's schema.
        Having more than one per app is technically an error, but one that
        gets handled further up, in the interactive command - it's usually the
        result of a VCS merge and needs some user input.
        """
        logger.debug(">>> Entering leaf_nodes(app=%s)", app)
        leaves = set()
        logger.debug("leaf_nodes(self=%s,app=%s): leaves → %s", self, app, leaves)
        logger.debug("leaf_nodes(app=%s): leaves → %s", app, leaves)
        for node in self.nodes:
            if all(key[0] != node[0] for key in self.node_map[node].children) and (
                not app or app == node[0]
            ):
                leaves.add(node)
        logger.debug("<<< Exiting leaf_nodes(app=%s)", app)
        return sorted(leaves)

    def ensure_not_cyclic(self):
        logger.debug(">>> Entering ensure_not_cyclic()")
        # Algo from GvR:
        # https://neopythonic.blogspot.com/2009/01/detecting-cycles-in-directed-graph.html
        logger.debug("ensure_not_cyclic(): node → %s", node)
        logger.debug("ensure_not_cyclic(self=%s): node → %s", self, node)
        logger.debug("ensure_not_cyclic(self=%s): stack → %s", self, stack)
        todo = set(self.nodes)
        logger.debug("ensure_not_cyclic(self=%s): todo → %s", self, todo)
        logger.debug("ensure_not_cyclic(): todo → %s", todo)
        while todo:
            node = todo.pop()
            stack = [node]
            while stack:
                top = stack[-1]
                logger.debug("ensure_not_cyclic(self=%s): top → %s", self, top)
                for child in self.node_map[top].children:
                    # Use child.key instead of child to speed up the frequent
                    # hashing.
                    node = child.key
                    if node in stack:
                        cycle = stack[stack.index(node) :]
                        logger.debug("ensure_not_cyclic(self=%s): cycle → %s", self, cycle)
                        logger.debug("ensure_not_cyclic(): cycle → %s", cycle)
                        raise CircularDependencyError(
                            ", ".join("%s.%s" % n for n in cycle)
                        )
                    if node in todo:
                        stack.append(node)
                        todo.remove(node)
                        logger.debug("<<< Exiting ensure_not_cyclic()")
                        break
                else:
                    node = stack.pop()

    def __str__(self):
        return "Graph: %s nodes, %s edges" % self._nodes_and_edges()

    def __repr__(self):
        nodes, edges = self._nodes_and_edges()
        return "<%s: nodes=%s, edges=%s>" % (self.__class__.__name__, nodes, edges)

    def _nodes_and_edges(self):
        logger.debug(">>> Entering _nodes_and_edges()")
        logger.debug("<<< Exiting _nodes_and_edges()")
        return len(self.nodes), sum(
            len(node.parents) for node in self.node_map.values()
        )

    def _generate_plan(self, nodes, at_end):
        logger.debug(">>> Entering _generate_plan(nodes=%s,at_end=%s)", nodes, at_end)
        plan = OrderedSet()
        logger.debug("_generate_plan(nodes=%s,at_end=%s): plan → %s", nodes, at_end, plan)
        logger.debug("_generate_plan(self=%s,nodes=%s,at_end=%s): plan → %s", self, nodes, at_end, plan)
        for node in nodes:
            for migration in self.forwards_plan(node):
                if migration not in plan and (at_end or migration not in nodes):
                    plan.add(migration)
        logger.debug("<<< Exiting _generate_plan(nodes=%s,at_end=%s)", nodes, at_end)
        return list(plan)

    def make_state(self, nodes=None, at_end=True, real_apps=None):
        """
        Given a migration node or nodes, return a complete ProjectState for it.
        If at_end is False, return the state before the migration has run.
        If nodes is not provided, return the overall most current project
        state.
        """
        logger.debug(">>> Entering make_state(nodes=%s,at_end=%s,real_apps=%s)", nodes, at_end, real_apps)
        if nodes is None:
            nodes = list(self.leaf_nodes())
        if not nodes:
            return ProjectState()
        if not isinstance(nodes[0], tuple):
            nodes = [nodes]
        plan = self._generate_plan(nodes, at_end)
        logger.debug("make_state(self=%s,nodes=%s,at_end=%s,real_apps=%s): plan → %s", self, nodes, at_end, real_apps, plan)
        project_state = ProjectState(real_apps=real_apps)
        logger.debug("make_state(self=%s,nodes=%s,at_end=%s,real_apps=%s): project_state → %s", self, nodes, at_end, real_apps, project_state)
        for node in plan:
            project_state = self.nodes[node].mutate_state(project_state, preserve=False)
        logger.debug("<<< Exiting make_state(nodes=%s,at_end=%s,real_apps=%s)", nodes, at_end, real_apps)
        return project_state

    def __contains__(self, node):
        logger.debug(">>> Entering __contains__(node=%s)", node)
        logger.debug("<<< Exiting __contains__(node=%s)", node)
        return node in self.nodes
