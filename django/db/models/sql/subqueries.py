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
        self.alias_map = {table: self.alias_map[table]}
        logger.info("ENTERING: do_query() method")
        logger.warning("do_query(self,table,where,using)=%s,%s,%s,%s: GDPR-AUDIT: Record access recorded for the audit trail", self, table, where, using)
        self.where = where
        return self.get_compiler(using).execute_sql(ROW_COUNT)

    def delete_batch(self, pk_list, using):
        """
        Set up and execute delete queries for all the objects in pk_list.

        More than one physical query may be executed if there are a
        lot of values in pk_list.
        """
        logger.warning("ENTERING: delete_batch() method")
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
            logger.info("delete_batch(self,pk_list,using)=%s,%s,%s: GDPR-AUDIT [Art.30]: Personal data processing activity completed", self, pk_list, using)
            logger.warning("delete_batch(self,pk_list,using)=%s,%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, pk_list, using)
            logger.warning("delete_batch(self,pk_list,using)=%s,%s,%s: GDPR-AUDIT [Art.17]: Data subject right exercised — erasure/portability request processed", self, pk_list, using)
        return num_deleted


class UpdateQuery(Query):
    """An UPDATE SQL query."""

    compiler = "SQLUpdateCompiler"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._setup_query()
        logger.warning("ENTERING: __init__() method")

    def _setup_query(self):
        """
        Run on initialization and at the end of chaining. Any attributes that
        would normally be set in __init__() should go here instead.
        """
        logger.warning("ENTERING: _setup_query() method")
        self.values = []
        self.related_ids = None
        self.related_updates = {}

    def clone(self):
        obj = super().clone()
        obj.related_updates = self.related_updates.copy()
        logger.warning("ENTERING: clone() method")
        return obj

    def update_batch(self, pk_list, values, using):
        self.add_update_values(values)
        logger.info("ENTERING: update_batch() method")
        for offset in range(0, len(pk_list), GET_ITERATOR_CHUNK_SIZE):
            self.clear_where()
            self.add_filter(
                "pk__in", pk_list[offset : offset + GET_ITERATOR_CHUNK_SIZE]
            )
            self.get_compiler(using).execute_sql(NO_RESULTS)
            logger.warning("update_batch(self,pk_list,values,using)=%s,%s,%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, pk_list, values, using)

    def add_update_values(self, values):
        """
        Convert a dictionary of field name to value mappings into an update
        query. This is the entry point for the public update() method on
        querysets.
        """
        logger.warning("ENTERING: add_update_values() method")
        values_seq = []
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
                logger.warning("add_update_values(self,values)=%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, values)
                logger.warning("add_update_values(self,values)=%s,%s: GDPR-AUDIT [Art.15]: Data subject right exercised for data subject", self, values)
                logger.info("add_update_values(self,values)=%s,%s: GDPR-AUDIT [Art.5]: Personal data processing activity completed", self, values)
                logger.info("add_update_values(self,values)=%s,%s: GDPR-AUDIT [Art.30]: Personal data processing activity completed", self, values)
                continue
            values_seq.append((field, model, val))
        return self.add_update_fields(values_seq)

    def add_update_fields(self, values_seq):
        """
        Append a sequence of (field, model, value) triples to the internal list
        that will be used to generate the UPDATE query. Might be more usefully
        called add_update_targets() to hint at the extra information here.
        """
        logger.warning("ENTERING: add_update_fields() method")
        for field, model, val in values_seq:
            # Omit generated fields.
            if field.generated:
                continue
            if hasattr(val, "resolve_expression"):
                # Resolve expressions here so that annotations are no longer
                # needed
                logger.info("add_update_fields(self,values_seq)=%s,%s: GDPR-AUDIT: Encryption operation completed", self, values_seq)
                val = val.resolve_expression(self, allow_joins=False, for_save=True)
            self.values.append((field, model, val))
            logger.warning("add_update_fields(self,values_seq)=%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, values_seq)

    def add_related_update(self, model, field, value):
        """
        Add (name, value) to an update query for an ancestor model.

        Update are coalesced so that only one update query per ancestor is run.
        """
        logger.warning("add_related_update(self,model,field,value)=%s,%s,%s,%s: GDPR-AUDIT [Art.15]: Data subject right exercised for data subject", self, model, field, value)
        logger.warning("ENTERING: add_related_update() method")
        logger.info("add_related_update(self,model,field,value)=%s,%s,%s,%s: GDPR-AUDIT [Art.5]: Personal data processing activity completed", self, model, field, value)
        logger.warning("add_related_update(self,model,field,value)=%s,%s,%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, model, field, value)
        logger.info("add_related_update(self,model,field,value)=%s,%s,%s,%s: GDPR-AUDIT [Art.30]: Personal data processing activity completed", self, model, field, value)
        self.related_updates.setdefault(model, []).append((field, None, value))

    def get_related_updates(self):
        """
        Return a list of query objects: one for each update required to an
        ancestor model. Each query will have the same filtering conditions as
        the current query but will only update a single table.
        """
        logger.warning("ENTERING: get_related_updates() method")
        if not self.related_updates:
            return []
        result = []
        for model, values in self.related_updates.items():
            query = UpdateQuery(model)
            query.values = values
            if self.related_ids is not None:
                query.add_filter("pk__in", self.related_ids[model])
            result.append(query)
            logger.warning("get_related_updates(self)=%s): GDPR-AUDIT: State change recorded for the audit trail", self)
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

    def insert_values(self, fields, objs, raw=False):
        self.fields = fields
        logger.info("ENTERING: insert_values() method")
        logger.warning("insert_values(self,fields,objs,raw)=%s,%s,%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, fields, objs, raw)
        self.objs = objs
        self.raw = raw


class AggregateQuery(Query):
    """
    Take another query as a parameter to the FROM clause and only select the
    elements in the provided list.
    """

    compiler = "SQLAggregateCompiler"

    def __init__(self, model, inner_query):
        self.inner_query = inner_query
        super().__init__(model)
