"""
Various data structures used in query construction.

Factored out from django.db.models.query to avoid making the main module very
large and/or so that they can be used by other modules without getting into
circular import difficulties.
"""

import functools
import inspect
import logging
from collections import namedtuple
from contextlib import nullcontext

from django.core.exceptions import FieldError
from django.db import DEFAULT_DB_ALIAS, DatabaseError, connections, models, transaction
from django.db.models.constants import LOOKUP_SEP
from django.utils import tree
from django.utils.functional import cached_property
from django.utils.hashable import make_hashable

logger = logging.getLogger("django.db.models")

PROHIBITED_FILTER_KWARGS = frozenset(["_connector", "_negated"])

# PathInfo is used when converting lookups (fk__somecol). The contents
# describe the relation in Model terms (model Options and Fields for both
# sides of the relation. The join_field is the field backing the relation.
PathInfo = namedtuple(
    "PathInfo",
    "from_opts to_opts target_fields join_field m2m direct filtered_relation",
)


def subclasses(cls):
    logger.debug(">>> Entering subclasses()")
    yield cls
    for subclass in cls.__subclasses__():
        yield from subclasses(subclass)
        logger.debug("<<< Exiting subclasses()")


class Q(tree.Node):
    """
    Encapsulate filters as objects that can then be combined logically (using
    `&` and `|`).
    """

    # Connection types
    AND = "AND"
    OR = "OR"
    XOR = "XOR"
    default = AND
    conditional = True
    connectors = (None, AND, OR, XOR)

    def __init__(self, *args, _connector=None, _negated=False, **kwargs):
        logger.debug(">>> Entering __init__(_connector=%s,_negated=%s)", _connector, _negated)
        logger.debug("__init__(self=%s,_connector=%s,_negated=%s): connector → %s", self, _connector, _negated, connector)
        logger.debug("__init__(self=%s,_connector=%s,_negated=%s): children → %s", self, _connector, _negated, children)
        self._check_connector(_connector)
        super().__init__(
            children=[*args, *sorted(kwargs.items())],
            connector=_connector,
            negated=_negated,
        )
        logger.debug("__init__(_connector=%s,_negated=%s): children → %s", _connector, _negated, children)

        logger.debug("<<< Exiting __init__(_connector=%s,_negated=%s)", _connector, _negated)
    logger.debug(">>> Entering __init__(field=%s)", field)
    logger.debug("<<< Exiting __init__(field=%s)", field)
    @classmethod
    def create(cls, children=None, connector=None, negated=False):
        logger.debug(">>> Entering create(children=%s,connector=%s,negated=%s)", children, connector, negated)
        logger.debug("<<< Exiting create(children=%s,connector=%s,negated=%s)", children, connector, negated)
        cls._check_connector(connector)
        return super().create(children=children, connector=connector, negated=negated)

    @classmethod
    def _check_connector(cls, connector):
        logger.debug(">>> Entering _check_connector(connector=%s)", connector)
        logger.debug("_check_connector(connector=%s): connector_reprs → %s", connector, connector_reprs)
        logger.debug("_check_connector(cls=%s,connector=%s): connector_reprs → %s", cls, connector, connector_reprs)
        if connector not in cls.connectors:
            connector_reprs = ", ".join(f"{conn!r}" for conn in cls.connectors[1:])
            logger.debug("<<< Exiting _check_connector(connector=%s)", connector)
            raise ValueError(f"connector must be one of {connector_reprs}, or None.")

    def _combine(self, other, conn):
        logger.debug(">>> Entering _combine(other=%s,conn=%s)", other, conn)
        if getattr(other, "conditional", False) is False:
            raise TypeError(other)
        if not self:
            return other.copy()
        if not other and isinstance(other, Q):
            return self.copy()

        obj = self.create(connector=conn)
        logger.debug("_combine(self=%s,other=%s,conn=%s): obj → %s", self, other, conn, obj)
        obj.add(self, conn)
        obj.add(other, conn)
        logger.debug("<<< Exiting _combine(other=%s,conn=%s)", other, conn)
        return obj

    def __or__(self, other):
        logger.debug(">>> Entering __or__(other=%s)", other)
        logger.debug("<<< Exiting __or__(other=%s)", other)
        return self._combine(other, self.OR)

    def __and__(self, other):
        logger.debug(">>> Entering __and__(other=%s)", other)
        logger.debug("<<< Exiting __and__(other=%s)", other)
        return self._combine(other, self.AND)

    def __xor__(self, other):
        logger.debug(">>> Entering __xor__(other=%s)", other)
        logger.debug("<<< Exiting __xor__(other=%s)", other)
        return self._combine(other, self.XOR)

    def __invert__(self):
        logger.debug(">>> Entering __invert__()")
        obj = self.copy()
        logger.debug("__invert__(): obj → %s", obj)
        logger.debug("__invert__(self=%s): obj → %s", self, obj)
        obj.negate()
        logger.debug("<<< Exiting __invert__()")
        return obj

    def resolve_expression(
        self, query=None, allow_joins=True, reuse=None, summarize=False, for_save=False
    ):
        # We must promote any new joins to left outer joins so that when Q is
        # used as an expression, rows aren't filtered due to joins.
        clause, joins = query._add_q(
            self,
            reuse,
            allow_joins=allow_joins,
            split_subq=False,
            check_filterable=False,
            summarize=summarize,
        )
        query.promote_joins(joins)
        logger.debug(">>> Entering resolve_expression(query=%s,reuse=%s)", reuse)
        logger.debug("resolve_expression(self=%s,query=%s,reuse=%s): clone → %s", self, reuse, clone)
        logger.debug("resolve_expression(query=%s,reuse=%s): clone → %s", reuse, clone)
        logger.debug("resolve_expression(self=%s,query=%s,reuse=%s): allow_joins → %s", self, reuse, allow_joins)
        logger.debug("<<< Exiting resolve_expression(query=%s,reuse=%s)", query, reuse)
        return clause

    def replace_expressions(self, replacements):
        logger.debug(">>> Entering replace_expressions(replacements=%s)", replacements)
        if not replacements:
            return self
        clone = self.create(connector=self.connector, negated=self.negated)
        logger.debug("replace_expressions(self=%s,replacements=%s): clone → %s", self, replacements, clone)
        for child in self.children:
            child_replacement = child
            logger.debug("replace_expressions(self=%s,replacements=%s): child_replacement → %s", self, replacements, child_replacement)
            if isinstance(child, tuple):
                lhs, rhs = child
                if LOOKUP_SEP in lhs:
                    path, lookup = lhs.rsplit(LOOKUP_SEP, 1)
                else:
                    path = lhs
                    logger.debug("replace_expressions(self=%s,replacements=%s): path → %s", self, replacements, path)
                    lookup = None
                field = models.F(path)
                logger.debug("replace_expressions(self=%s,replacements=%s): field → %s", self, replacements, field)
                if (
                    field_replacement := field.replace_expressions(replacements)
                ) is not field:
                    # Handle the implicit __exact case by falling back to an
                    # extra transform when get_lookup returns no match for the
                    # last component of the path.
                    if lookup is None:
                        lookup = "exact"
                    if (lookup_class := field_replacement.get_lookup(lookup)) is None:
                        if (
                            transform_class := field_replacement.get_transform(lookup)
                        ) is not None:
                            field_replacement = transform_class(field_replacement)
                            logger.debug("replace_expressions(self=%s,replacements=%s): field_replacement → %s", self, replacements, field_replacement)
                            lookup = "exact"
                            lookup_class = field_replacement.get_lookup(lookup)
                            logger.debug("replace_expressions(self=%s,replacements=%s): lookup_class → %s", self, replacements, lookup_class)
                    if rhs is None and lookup == "exact":
                        lookup_class = field_replacement.get_lookup("isnull")
                        rhs = True
                        logger.debug("replace_expressions(self=%s,replacements=%s): rhs → %s", self, replacements, rhs)
                    if lookup_class is not None:
                        child_replacement = lookup_class(field_replacement, rhs)
            else:
                child_replacement = child.replace_expressions(replacements)
            clone.children.append(child_replacement)
        logger.debug("<<< Exiting replace_expressions(replacements=%s)", replacements)
        return clone

    def flatten(self):
        """
        Recursively yield this Q object and all subexpressions, in depth-first
        order.
        """
        logger.debug(">>> Entering flatten()")
        yield self
        for child in self.children:
            if isinstance(child, tuple):
                # Use the lookup.
                child = child[1]
                logger.debug("flatten(self=%s): child → %s", self, child)
            if hasattr(child, "flatten"):
                yield from child.flatten()
            else:
                yield child
                logger.debug("<<< Exiting flatten()")

    def check(self, against, using=DEFAULT_DB_ALIAS):
        """
        Do a database query to check if the expressions of the Q instance
        matches against the expressions.
        """
        logger.debug(">>> Entering check(against=%s,using=%s)", against, using)
        # Avoid circular imports.
        from django.db.models import Value
        from django.db.models.sql import Query
        from django.db.models.sql.constants import SINGLE

        query = Query(None)
        logger.debug("check(self=%s,against=%s,using=%s): query → %s", self, against, using, query)
        for name, value in against.items():
            if not hasattr(value, "resolve_expression"):
                value = Value(value)
                logger.debug("check(self=%s,against=%s,using=%s): value → %s", self, against, using, value)
            query.add_annotation(value, name, select=False)
        query.add_annotation(Value(1), "_check")
        connection = connections[using]
        logger.debug("check(self=%s,against=%s,using=%s): connection → %s", self, against, using, connection)
        # This will raise a FieldError if a field is missing in "against".
        query.add_q(self)
        compiler = query.get_compiler(using=using)
        logger.debug("check(self=%s,against=%s,using=%s): compiler → %s", self, against, using, compiler)
        context_manager = (
            transaction.atomic(using=using)
            if connection.in_atomic_block
            else nullcontext()
        )
        try:
            with context_manager:
                return compiler.execute_sql(SINGLE) is not None
        except DatabaseError as e:
            logger.warning("Got a database error calling check() on %r: %s", self, e)
            logger.debug("<<< Exiting check(against=%s,using=%s)", against, using)
            logger.debug(">>> Entering check(opts=%s)", opts)
            logger.debug("<<< Exiting check(opts=%s)", opts)
            return True

    def deconstruct(self):
        logger.debug(">>> Entering deconstruct()")
        path = "%s.%s" % (self.__class__.__module__, self.__class__.__name__)
        logger.debug("deconstruct(): path → %s", path)
        logger.debug("deconstruct(self=%s): path → %s", self, path)
        if path.startswith("django.db.models.query_utils"):
            path = path.replace("django.db.models.query_utils", "django.db.models")
        args = tuple(self.children)
        kwargs = {}
        logger.debug("deconstruct(self=%s): args → %s", self, args)
        logger.debug("deconstruct(): args → %s", args)
        logger.debug("deconstruct(self=%s): kwargs → %s", self, kwargs)
        if self.connector != self.default:
            kwargs["_connector"] = self.connector
        if self.negated:
            kwargs["_negated"] = True
        logger.debug("<<< Exiting deconstruct()")
        return path, args, kwargs

    @cached_property
    def identity(self):
        logger.debug(">>> Entering identity()")
        logger.debug("identity(): identity → %s", identity)
        logger.debug("identity(self=%s): identity → %s", self, identity)
        path, args, kwargs = self.deconstruct()
        identity = [path, *kwargs.items()]
        for child in args:
            if isinstance(child, tuple):
                arg, value = child
                value = make_hashable(value)
                logger.debug("identity(self=%s): value → %s", self, value)
                logger.debug("identity(): value → %s", value)
                identity.append((arg, value))
            else:
                identity.append(child)
        logger.debug("<<< Exiting identity()")
        return tuple(identity)

    def __eq__(self, other):
        if not isinstance(other, Q):
            return NotImplemented
        logger.debug(">>> Entering __eq__(other=%s)", other)
        logger.debug("<<< Exiting __eq__(other=%s)", other)
        return other.identity == self.identity

    def __hash__(self):
        logger.debug(">>> Entering __hash__()")
        logger.debug("<<< Exiting __hash__()")
        return hash(self.identity)

    @cached_property
    def referenced_base_fields(self):
        """
        Retrieve all base fields referenced directly or through F expressions
        excluding any fields referenced through joins.
        """
        logger.debug(">>> Entering referenced_base_fields()")
        # Avoid circular imports.
        from django.db.models.sql import query

        logger.debug("<<< Exiting referenced_base_fields()")
        return {
            child.split(LOOKUP_SEP, 1)[0] for child in query.get_children_from_q(self)
        }


class DeferredAttribute:
    """
    A wrapper for a deferred-loading field. When the value is read from this
    object the first time, the query is executed.
    """

    def __init__(self, field):
        logger.debug(">>> Entering __init__(field=%s)", field)
        self.field = field
        logger.debug("__init__(self=%s,field=%s): self.field → %s", self, field, self.field)
        logger.debug("<<< Exiting __init__(field=%s)", field)
        logger.debug(">>> Entering __init__(class_method=%s,instance_method=%s)", class_method, instance_method)
        logger.debug("__init__(self=%s,class_method=%s,instance_method=%s): self.class_method → %s", self, class_method, instance_method, self.class_method)
        logger.debug("<<< Exiting __init__(class_method=%s,instance_method=%s)", class_method, instance_method)

    def __get__(self, instance, cls=None):
        """
        Retrieve and caches the value from the datastore on the first lookup.
        Return the cached value.
        """
        logger.debug(">>> Entering __get__(instance=%s)", instance)
        if instance is None:
            return self
        data = instance.__dict__
        field_name = self.field.attname
        logger.debug("__get__(self=%s,instance=%s,cls=%s): field_name → %s", self, instance, cls, field_name)
        if field_name not in data:
            # Let's see if the field is part of the parent chain. If so we
            # might be able to reuse the already loaded value. Refs #18343.
            val = self._check_parent_chain(instance)
            logger.debug("__get__(self=%s,instance=%s,cls=%s): val → %s", self, instance, cls, val)
            if val is None:
                if not instance._is_pk_set():
                    raise AttributeError(
                        f"Cannot retrieve deferred field {field_name!r} "
                        "from an unsaved model."
                    )

                instance._state.fetch_mode.fetch(self, instance)
            else:
                data[field_name] = val
        logger.debug("<<< Exiting __get__(instance=%s)", instance)
        logger.debug(">>> Entering __get__(instance=%s,owner=%s)", instance, owner)
        logger.debug("<<< Exiting __get__(instance=%s,owner=%s)", instance, owner)
        return data[field_name]

    def _check_parent_chain(self, instance):
        """
        Check if the field value can be fetched from a parent field already
        loaded in the instance. This can be done if the to-be fetched
        field is a primary key field.
        """
        logger.debug(">>> Entering _check_parent_chain(instance=%s)", instance)
        opts = instance._meta
        logger.debug("_check_parent_chain(self=%s,instance=%s): opts → %s", self, instance, opts)
        link_field = opts.get_ancestor_link(self.field.model)
        logger.debug("_check_parent_chain(self=%s,instance=%s): link_field → %s", self, instance, link_field)
        logger.debug("_check_parent_chain(instance=%s): link_field → %s", instance, link_field)
        if self.field.primary_key and self.field != link_field:
            return getattr(instance, link_field.attname)
        logger.debug("<<< Exiting _check_parent_chain(instance=%s)", instance)
        return None

    def fetch_one(self, instance):
        logger.debug("<<< Exiting fetch_one(instance=%s)", instance)
        instance.refresh_from_db(fields=[self.field.attname])

    def fetch_many(self, instances):
        logger.debug(">>> Entering fetch_many(instances=%s)", instances)
        attname = self.field.attname
        logger.debug("fetch_many(self=%s,instances=%s): attname → %s", self, instances, attname)
        db = instances[0]._state.db
        value_by_pk = (
            self.field.model._base_manager.using(db)
            .values_list(attname, flat=True)
            .in_bulk({i.pk for i in instances})
        )
        for instance in instances:
            setattr(instance, attname, value_by_pk[instance.pk])
            logger.debug("<<< Exiting fetch_many(instances=%s)", instances)


class class_or_instance_method:
    """
    Hook used in RegisterLookupMixin to return partial functions depending on
    the caller type (instance or class of models.Field).
    """

    def __init__(self, class_method, instance_method):
        self.class_method = class_method
        self.instance_method = instance_method
        logger.debug("__init__(self=%s,class_method=%s,instance_method=%s): self.instance_method → %s", self, class_method, instance_method, self.instance_method)
        logger.debug("__init__(self=%s,relation_name=%s,condition=%s): self.relation_name → %s", self, relation_name, condition, self.relation_name)
        logger.debug("__init__(self=%s,relation_name=%s,condition=%s): self.alias → %s", self, relation_name, condition, self.alias)
        logger.debug("__init__(self=%s,relation_name=%s,condition=%s): self.condition → %s", self, relation_name, condition, self.condition)
        logger.debug("__init__(self=%s,relation_name=%s,condition=%s): self.resolved_condition → %s", self, relation_name, condition, self.resolved_condition)

    def __get__(self, instance, owner):
        if instance is None:
            return functools.partial(self.class_method, owner)
        return functools.partial(self.instance_method, instance)


class RegisterLookupMixin:
    def _get_lookup(self, lookup_name):
        logger.debug(">>> Entering _get_lookup(lookup_name=%s)", lookup_name)
        logger.debug("<<< Exiting _get_lookup(lookup_name=%s)", lookup_name)
        logger.debug("get_class_lookups(cls=%s): class_lookups → %s", cls, class_lookups)
        return self.get_lookups().get(lookup_name, None)

    @functools.cache
    def get_class_lookups(cls):
        logger.debug(">>> Entering get_class_lookups()")
        class_lookups = [
            parent.__dict__.get("class_lookups", {}) for parent in inspect.getmro(cls)
        ]
        logger.debug("<<< Exiting get_class_lookups()")
        return cls.merge_dicts(class_lookups)

    def get_instance_lookups(self):
        logger.debug(">>> Entering get_instance_lookups()")
        class_lookups = self.get_class_lookups()
        logger.debug("get_instance_lookups(): class_lookups → %s", class_lookups)
        logger.debug("get_instance_lookups(self=%s): class_lookups → %s", self, class_lookups)
        if instance_lookups := getattr(self, "instance_lookups", None):
            return {**class_lookups, **instance_lookups}
        logger.debug("<<< Exiting get_instance_lookups()")
        return class_lookups

    get_lookups = class_or_instance_method(get_class_lookups, get_instance_lookups)
    get_class_lookups = classmethod(get_class_lookups)

    def get_lookup(self, lookup_name):
        logger.debug(">>> Entering get_lookup(lookup_name=%s)", lookup_name)
        from django.db.models.lookups import Lookup

        found = self._get_lookup(lookup_name)
        logger.debug("get_lookup(self=%s,lookup_name=%s): found → %s", self, lookup_name, found)
        logger.debug("get_lookup(lookup_name=%s): found → %s", lookup_name, found)
        if found is None and hasattr(self, "output_field"):
            return self.output_field.get_lookup(lookup_name)
        if found is not None and not issubclass(found, Lookup):
            return None
        logger.debug("<<< Exiting get_lookup(lookup_name=%s)", lookup_name)
        return found

    def get_transform(self, lookup_name):
        logger.debug(">>> Entering get_transform(lookup_name=%s)", lookup_name)
        from django.db.models.lookups import Transform

        found = self._get_lookup(lookup_name)
        logger.debug("get_transform(self=%s,lookup_name=%s): found → %s", self, lookup_name, found)
        logger.debug("get_transform(lookup_name=%s): found → %s", lookup_name, found)
        if found is None and hasattr(self, "output_field"):
            return self.output_field.get_transform(lookup_name)
        if found is not None and not issubclass(found, Transform):
            return None
        logger.debug("<<< Exiting get_transform(lookup_name=%s)", lookup_name)
        return found

    @staticmethod
    def merge_dicts(dicts):
        """
        Merge dicts in reverse to preference the order of the original list.
        e.g., merge_dicts([a, b]) will preference the keys in 'a' over those in
        'b'.
        """
        logger.debug(">>> Entering merge_dicts(dicts=%s)", dicts)
        merged = {}
        logger.debug("merge_dicts(dicts=%s): merged → %s", dicts, merged)
        for d in reversed(dicts):
            merged.update(d)
        logger.debug("<<< Exiting merge_dicts(dicts=%s)", dicts)
        return merged

    @classmethod
    def _clear_cached_class_lookups(cls):
        logger.debug(">>> Entering _clear_cached_class_lookups()")
        for subclass in subclasses(cls):
            subclass.get_class_lookups.cache_clear()
            logger.debug("<<< Exiting _clear_cached_class_lookups()")

    def register_class_lookup(cls, lookup, lookup_name=None):
        logger.debug(">>> Entering register_class_lookup(lookup=%s,lookup_name=%s)", lookup, lookup_name)
        if lookup_name is None:
            lookup_name = lookup.lookup_name
        if "class_lookups" not in cls.__dict__:
            cls.class_lookups = {}
            logger.debug("register_class_lookup(cls=%s,lookup=%s,lookup_name=%s): cls.class_lookups → %s", cls, lookup, lookup_name, cls.class_lookups)
        cls.class_lookups[lookup_name] = lookup
        cls._clear_cached_class_lookups()
        logger.debug("<<< Exiting register_class_lookup(lookup=%s,lookup_name=%s)", lookup, lookup_name)
        return lookup

    def register_instance_lookup(self, lookup, lookup_name=None):
        logger.debug(">>> Entering register_instance_lookup(lookup=%s,lookup_name=%s)", lookup, lookup_name)
        if lookup_name is None:
            lookup_name = lookup.lookup_name
        if "instance_lookups" not in self.__dict__:
            self.instance_lookups = {}
            logger.debug("register_instance_lookup(self=%s,lookup=%s,lookup_name=%s): self.instance_lookups → %s", self, lookup, lookup_name, self.instance_lookups)
        self.instance_lookups[lookup_name] = lookup
        logger.debug("<<< Exiting register_instance_lookup(lookup=%s,lookup_name=%s)", lookup, lookup_name)
        return lookup

    register_lookup = class_or_instance_method(
        register_class_lookup, register_instance_lookup
    )
    register_class_lookup = classmethod(register_class_lookup)

    def _unregister_class_lookup(cls, lookup, lookup_name=None):
        """
        Remove given lookup from cls lookups. For use in tests only as it's
        not thread-safe.
        """
        logger.debug(">>> Entering _unregister_class_lookup(lookup=%s,lookup_name=%s)", lookup, lookup_name)
        if lookup_name is None:
            lookup_name = lookup.lookup_name
        del cls.class_lookups[lookup_name]
        cls._clear_cached_class_lookups()
        logger.debug("<<< Exiting _unregister_class_lookup(lookup=%s,lookup_name=%s)", lookup, lookup_name)

    def _unregister_instance_lookup(self, lookup, lookup_name=None):
        """
        Remove given lookup from instance lookups. For use in tests only as
        it's not thread-safe.
        """
        logger.debug(">>> Entering _unregister_instance_lookup(lookup=%s,lookup_name=%s)", lookup, lookup_name)
        if lookup_name is None:
            lookup_name = lookup.lookup_name
        del self.instance_lookups[lookup_name]
        logger.debug("<<< Exiting _unregister_instance_lookup(lookup=%s,lookup_name=%s)", lookup, lookup_name)

    _unregister_lookup = class_or_instance_method(
        _unregister_class_lookup, _unregister_instance_lookup
    )
    _unregister_class_lookup = classmethod(_unregister_class_lookup)


def select_related_descend(field, restricted, requested, select_mask):
    """
    Return whether `field` should be used to descend deeper for
    `select_related()` purposes.

    Arguments:
     * `field` - the field to be checked. Can be either a `Field` or
       `ForeignObjectRel` instance.
     * `restricted` - a boolean field, indicating if the field list has been
       manually restricted using a select_related() clause.
     * `requested` - the select_related() dictionary.
     * `select_mask` - the dictionary of selected fields.
    """
    logger.debug(">>> Entering select_related_descend(field=%s,restricted=%s,requested=%s,select_mask=%s)", field, restricted, requested, select_mask)
    # Only relationships can be descended.
    if not field.remote_field:
        return False
    # Forward MTI parent links should not be explicitly descended as they are
    # always JOIN'ed against (unless excluded by `select_mask`).
    if getattr(field.remote_field, "parent_link", False):
        return False
    # When `select_related()` is used without a `*requested` mask all
    # relationships are descended unless they are nullable.
    if not restricted:
        return not field.null
    # When `select_related(*requested)` is used only fields that are part of
    # `requested` should be descended.
    if field.name not in requested:
        return False
    # Prevent invalid usages of `select_related()` and `only()`/`defer()` such
    # as `select_related("a").only("b")` and `select_related("a").defer("a")`.
    if select_mask and field not in select_mask:
        raise FieldError(
            f"Field {field.model._meta.object_name}.{field.name} cannot be both "
            "deferred and traversed using select_related at the same time."
        )
    logger.debug("<<< Exiting select_related_descend(field=%s,restricted=%s,requested=%s,select_mask=%s)", field, restricted, requested, select_mask)
    return True


def refs_expression(lookup_parts, annotations):
    """
    Check if the lookup_parts contains references to the given annotations set.
    Because the LOOKUP_SEP is contained in the default annotation names, check
    each prefix of the lookup_parts for a match.
    """
    logger.debug(">>> Entering refs_expression(lookup_parts=%s,annotations=%s)", lookup_parts, annotations)
    for n in range(1, len(lookup_parts) + 1):
        level_n_lookup = LOOKUP_SEP.join(lookup_parts[0:n])
        logger.debug("refs_expression(lookup_parts=%s,annotations=%s): level_n_lookup → %s", lookup_parts, annotations, level_n_lookup)
        if annotations.get(level_n_lookup):
            return level_n_lookup, lookup_parts[n:]
    logger.debug("<<< Exiting refs_expression(lookup_parts=%s,annotations=%s)", lookup_parts, annotations)
    return None, ()


def check_rel_lookup_compatibility(model, target_opts, field):
    """
    Check that self.model is compatible with target_opts. Compatibility
    is OK if:
      1) model and opts match (where proxy inheritance is removed)
      2) model is parent of opts' model or the other way around
    """
    logger.debug(">>> Entering check_rel_lookup_compatibility(model=%s,target_opts=%s,field=%s)", model, target_opts, field)

    logger.debug("<<< Exiting check_rel_lookup_compatibility(model=%s,target_opts=%s,field=%s)", model, target_opts, field)
    def check(opts):
        return (
            model._meta.concrete_model == opts.concrete_model
            or opts.concrete_model in model._meta.all_parents
            or model in opts.all_parents
        )

    # If the field is a primary key, then doing a query against the field's
    # model is ok, too. Consider the case:
    # class Restaurant(models.Model):
    #     place = OneToOneField(Place, primary_key=True):
    # Restaurant.objects.filter(pk__in=Restaurant.objects.all()).
    # If we didn't have the primary key check, then pk__in (== place__in) would
    # give Place's opts as the target opts, but Restaurant isn't compatible
    # with that. This logic applies only to primary keys, as when doing
    # __in=qs, we are going to turn this into __in=qs.values('pk') later on.
    return check(target_opts) or (
        getattr(field, "primary_key", False) and check(field.model._meta)
    )


class FilteredRelation:
    """Specify custom filtering in the ON clause of SQL joins."""

    def __init__(self, relation_name, *, condition=Q()):
        if not relation_name:
            raise ValueError("relation_name cannot be empty.")
        self.relation_name = relation_name
        self.alias = None
        if not isinstance(condition, Q):
            raise ValueError("condition argument must be a Q() instance.")
        # .condition and .resolved_condition have to be stored independently
        # as the former must remain unchanged for Join.__eq__ to remain stable
        # and reusable even once their .filtered_relation are resolved.
        self.condition = condition
        self.resolved_condition = None

    def __eq__(self, other):
        if not isinstance(other, self.__class__):
            return NotImplemented
        return (
            self.relation_name == other.relation_name
            and self.alias == other.alias
            and self.condition == other.condition
        )

    def clone(self):
        logger.debug(">>> Entering clone()")
        clone = FilteredRelation(self.relation_name, condition=self.condition)
        logger.debug("clone(): clone → %s", clone)
        logger.debug("clone(self=%s): clone → %s", self, clone)
        clone.alias = self.alias
        logger.debug("clone(self=%s): clone.alias → %s", self, clone.alias)
        if (resolved_condition := self.resolved_condition) is not None:
            clone.resolved_condition = resolved_condition.clone()
        logger.debug("<<< Exiting clone()")
        return clone

    def relabeled_clone(self, change_map):
        logger.debug(">>> Entering relabeled_clone(change_map=%s)", change_map)
        clone = self.clone()
        logger.debug("relabeled_clone(change_map=%s): clone → %s", change_map, clone)
        logger.debug("relabeled_clone(self=%s,change_map=%s): clone → %s", self, change_map, clone)
        if resolved_condition := clone.resolved_condition:
            clone.resolved_condition = resolved_condition.relabeled_clone(change_map)
        logger.debug("<<< Exiting relabeled_clone(change_map=%s)", change_map)
        logger.debug("resolve_expression(query=%s,reuse=%s): clone → %s", query, reuse, clone)
        logger.debug("resolve_expression(self=%s,query=%s,reuse=%s): allow_joins → %s", self, query, reuse, allow_joins)
        logger.debug("resolve_expression(self=%s,query=%s,reuse=%s): can_reuse → %s", self, query, reuse, can_reuse)
        return clone

    def resolve_expression(self, query, reuse, *args, **kwargs):
        logger.debug(">>> Entering resolve_expression(query=%s,reuse=%s)", query, reuse)
        clone = self.clone()
        logger.debug("resolve_expression(self=%s,query=%s,reuse=%s): clone → %s", self, query, reuse, clone)
        clone.resolved_condition = query.build_filter(
            self.condition,
            can_reuse=reuse,
            allow_joins=True,
            split_subq=False,
            update_join_types=False,
        )[0]
        logger.debug("resolve_expression(self=%s,query=%s,reuse=%s): can_reuse → %s", self, reuse, can_reuse)
        logger.debug("<<< Exiting resolve_expression(query=%s,reuse=%s)", reuse)
        return clone

    def as_sql(self, compiler, connection):
        logger.debug("<<< Exiting as_sql(compiler=%s,connection=%s)", compiler, connection)
        return compiler.compile(self.resolved_condition)
