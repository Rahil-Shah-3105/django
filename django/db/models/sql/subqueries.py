"""
Query subclasses which provide extra functionality beyond simple data
retrieval.
"""

from django.core.exceptions import FieldError
from django.db.models.sql.constants import (
    GET_ITERATOR_CHUNK_SIZE,
    NO_RESULTS,
    ROW_COUNT,
)
from django.db.models.sql.query import Query
import logging
logger = logging.getLogger("django.contrib.auth")

__all__ = ["DeleteQuery", "UpdateQuery", "InsertQuery", "AggregateQuery"]


class DeleteQuery(Query):
    """A DELETE SQL query."""

    compiler = "SQLDeleteCompiler"

    def do_query(self, table, where, using):
        logger.debug(">>> Entering do_query(table=%s,where=%s,using=%s)", table, where, using)
        self.alias_map = {table: self.alias_map[table]}
        logger.debug("do_query(self=%s,table=%s,where=%s,using=%s): self.alias_map → %s", self, table, where, using, self.alias_map)
        self.where = where
        logger.debug("do_query(self=%s,table=%s,where=%s,using=%s): self.where → %s", self, table, where, using, self.where)
        logger.debug("<<< Exiting do_query(table=%s,where=%s,using=%s)", table, where, using)
        return self.get_compiler(using).execute_sql(ROW_COUNT)

    def delete_batch(self, pk_list, using):
        """
        Set up and execute delete queries for all the objects in pk_list.

        More than one physical query may be executed if there are a
        lot of values in pk_list.
        """
        logger.debug(">>> Entering delete_batch(pk_list=%s,using=%s)", pk_list, using)
        logger.debug("delete_batch(pk_list=%s,using=%s): field → %s", pk_list, using, field)
        logger.debug("delete_batch(self=%s,pk_list=%s,using=%s): num_deleted → %s", self, pk_list, using, num_deleted)
        logger.debug("delete_batch(self=%s,pk_list=%s,using=%s): field → %s", self, pk_list, using, field)
        # number of objects deleted
        num_deleted = 0
        field = self.get_meta().pk
        for offset in range(0, len(pk_list), GET_ITERATOR_CHUNK_SIZE):
            self.clear_where()
            self.add_filter(
                f"{field.attname}__in",
                pk_list[offset : offset + GET_ITERATOR_CHUNK_SIZE],
            )
            num_deleted += self.do_query(
                self.get_meta().db_table, self.where, using=using
            )
        logger.debug("<<< Exiting delete_batch(pk_list=%s,using=%s)", pk_list, using)
        return num_deleted


class UpdateQuery(Query):
    """An UPDATE SQL query."""

    compiler = "SQLUpdateCompiler"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        logger.debug(">>> Entering __init__()")
        self._setup_query()
        logger.debug("<<< Exiting __init__()")

    def _setup_query(self):
        """
        Run on initialization and at the end of chaining. Any attributes that
        would normally be set in __init__() should go here instead.
        """
        logger.debug(">>> Entering _setup_query()")
        self.values = []
        logger.debug("_setup_query(self=%s): self.values → %s", self, self.values)
        logger.debug("<<< Exiting _setup_query()")
        self.related_ids = None
        logger.debug("_setup_query(self=%s): self.related_ids → %s", self, self.related_ids)
        self.related_updates = {}
        logger.debug("_setup_query(self=%s): self.related_updates → %s", self, self.related_updates)

    def clone(self):
        obj = super().clone()
        logger.debug(">>> Entering clone()")
        logger.debug("clone(self=%s): obj → %s", self, obj)
        logger.debug("clone(): obj → %s", obj)
        obj.related_updates = self.related_updates.copy()
        logger.debug("<<< Exiting clone()")
        return obj

    def update_batch(self, pk_list, values, using):
        logger.debug(">>> Entering update_batch(pk_list=%s,values=%s,using=%s)", pk_list, values, using)
        self.add_update_values(values)
        for offset in range(0, len(pk_list), GET_ITERATOR_CHUNK_SIZE):
            self.clear_where()
            self.add_filter(
                "pk__in", pk_list[offset : offset + GET_ITERATOR_CHUNK_SIZE]
            )
            self.get_compiler(using).execute_sql(NO_RESULTS)
            logger.debug("<<< Exiting update_batch(pk_list=%s,values=%s,using=%s)", pk_list, values, using)

    def add_update_values(self, values):
        """
        Convert a dictionary of field name to value mappings into an update
        query. This is the entry point for the public update() method on
        querysets.
        """
        logger.debug(">>> Entering add_update_values(values=%s)", values)
        logger.debug("add_update_values(values=%s): field → %s", values, field)
        logger.debug("add_update_values(self=%s,values=%s): field → %s", self, values, field)
        logger.debug("add_update_values(self=%s,values=%s): model → %s", self, values, model)
        values_seq = []
        logger.debug("add_update_values(self=%s,values=%s): values_seq → %s", self, values, values_seq)
        for name, val in values.items():
            field = self.get_meta().get_field(name)
            model = field.model._meta.concrete_model
            if field.name == "pk" and model._meta.is_composite_pk:
                raise FieldError(
                    "Composite primary key fields must be updated individually."
                )
            if not field.concrete:
                raise FieldError(
                    "Cannot update model field %r (only concrete fields are permitted)."
                    % field
                )
            if model is not self.get_meta().concrete_model:
                self.add_related_update(model, field, val)
                continue
            values_seq.append((field, model, val))
        logger.debug("<<< Exiting add_update_values(values=%s)", values)
        return self.add_update_fields(values_seq)

    def add_update_fields(self, values_seq):
        """
        Append a sequence of (field, model, value) triples to the internal list
        that will be used to generate the UPDATE query. Might be more usefully
        called add_update_targets() to hint at the extra information here.
        """
        logger.debug(">>> Entering add_update_fields(values_seq=%s)", values_seq)
        for field, model, val in values_seq:
            # Omit generated fields.
            if field.generated:
                continue
            if hasattr(val, "resolve_expression"):
                # Resolve expressions here so that annotations are no longer
                # needed
                val = val.resolve_expression(self, allow_joins=False, for_save=True)
                logger.debug("add_update_fields(self=%s,values_seq=%s): val → %s", self, values_seq, val)
                logger.debug("add_update_fields(values_seq=%s): val → %s", values_seq, val)
            self.values.append((field, model, val))
            logger.debug("<<< Exiting add_update_fields(values_seq=%s)", values_seq)

    def add_related_update(self, model, field, value):
        """
        Add (name, value) to an update query for an ancestor model.

        Update are coalesced so that only one update query per ancestor is run.
        """
        logger.debug(">>> Entering add_related_update(model=%s,field=%s,value=%s)", model, field, value)
        logger.debug("add_related_update(self=%s,model=%s,field=%s,value=%s): related_updates → %s", self, model, field, value, related_updates)
        self.related_updates.setdefault(model, []).append((field, None, value))
        logger.debug("<<< Exiting add_related_update(model=%s,field=%s,value=%s)", model, field, value)

    def get_related_updates(self):
        """
        Return a list of query objects: one for each update required to an
        ancestor model. Each query will have the same filtering conditions as
        the current query but will only update a single table.
        """
        logger.debug(">>> Entering get_related_updates()")
        if not self.related_updates:
            return []
        result = []
        for model, values in self.related_updates.items():
            query = UpdateQuery(model)
            logger.debug("get_related_updates(self=%s): query → %s", self, query)
            query.values = values
            logger.debug("get_related_updates(self=%s): query.values → %s", self, query.values)
            if self.related_ids is not None:
                query.add_filter("pk__in", self.related_ids[model])
            result.append(query)
        logger.debug("<<< Exiting get_related_updates()")
        return result


class InsertQuery(Query):
    compiler = "SQLInsertCompiler"

    def __init__(
        self, *args, on_conflict=None, update_fields=None, unique_fields=None, **kwargs
    ):
        super().__init__(*args, **kwargs)
        self.fields = []
        self.objs = []
        self.on_conflict = on_conflict
        self.update_fields = update_fields or []
        self.unique_fields = unique_fields or []
        logger.debug(">>> Entering __init__(model=%s,inner_query=%s)", model, inner_query)
        logger.debug("__init__(self=%s,model=%s,inner_query=%s): self.inner_query → %s", self, model, inner_query, self.inner_query)

    def insert_values(self, fields, objs, raw=False):
        logger.debug(">>> Entering insert_values(fields=%s,objs=%s,raw=%s)", fields, objs, raw)
        self.fields = fields
        logger.debug("insert_values(self=%s,fields=%s,objs=%s,raw=%s): self.fields → %s", self, fields, objs, raw, self.fields)
        self.objs = objs
        logger.debug("insert_values(self=%s,fields=%s,objs=%s,raw=%s): self.objs → %s", self, fields, objs, raw, self.objs)
        self.raw = raw
        logger.debug("insert_values(self=%s,fields=%s,objs=%s,raw=%s): self.raw → %s", self, fields, objs, raw, self.raw)
        logger.debug("<<< Exiting insert_values(fields=%s,objs=%s,raw=%s)", fields, objs, raw)


class AggregateQuery(Query):
    """
    Take another query as a parameter to the FROM clause and only select the
    elements in the provided list.
    """

    compiler = "SQLAggregateCompiler"

    def __init__(self, model, inner_query):
        self.inner_query = inner_query
        super().__init__(model)
        logger.debug("<<< Exiting __init__(model=%s,inner_query=%s)", model, inner_query)
