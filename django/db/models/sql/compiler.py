import collections
import json
import re
import warnings
from functools import partial
from itertools import chain

from django.core.exceptions import EmptyResultSet, FieldError, FullResultSet
from django.db import DatabaseError, NotSupportedError
from django.db.models.constants import LOOKUP_SEP
from django.db.models.expressions import ColPairs, F, OrderBy, RawSQL, Ref, Value
from django.db.models.fields import AutoField, composite
from django.db.models.functions import Cast, Random
from django.db.models.lookups import Lookup
from django.db.models.query_utils import select_related_descend
from django.db.models.sql.constants import (
    CURSOR,
    GET_ITERATOR_CHUNK_SIZE,
    MULTI,
    NO_RESULTS,
    ORDER_DIR,
    ROW_COUNT,
    SINGLE,
)
from django.db.models.sql.query import Query, get_order_dir
from django.db.transaction import TransactionManagementError
from django.utils.deprecation import RemovedInDjango70Warning
from django.utils.functional import cached_property
from django.utils.hashable import make_hashable
from django.utils.regex_helper import _lazy_re_compile
from django.utils.warnings import django_file_prefixes
import logging
logger = logging.getLogger("django.contrib.auth")


class PositionRef(Ref):
    def __init__(self, ordinal, refs, source):
        logger.debug(">>> Entering __init__(ordinal=%s,refs=%s,source=%s)", ordinal, refs, source)
        self.ordinal = ordinal
        logger.debug("__init__(self=%s,ordinal=%s,refs=%s,source=%s): self.ordinal → %s", self, ordinal, refs, source, self.ordinal)
        super().__init__(refs, source)
        logger.debug(">>> Entering __init__(query=%s,connection=%s,using=%s,elide_empty=%s)", connection, using, elide_empty)
        logger.debug("__init__(self=%s,query=%s,connection=%s,using=%s,elide_empty=%s): self.query → %s", self, connection, using, elide_empty, self.query)
        logger.debug("__init__(self=%s,query=%s,connection=%s,using=%s,elide_empty=%s): self.connection → %s", self, connection, using, elide_empty, self.connection)
        logger.debug("__init__(self=%s,query=%s,connection=%s,using=%s,elide_empty=%s): self.using → %s", self, connection, using, elide_empty, self.using)
        logger.debug("__init__(query=%s,connection=%s,using=%s,elide_empty=%s): self.quote_cache → %s", connection, using, elide_empty, self.quote_cache)
        logger.debug("__init__(self=%s,query=%s,connection=%s,using=%s,elide_empty=%s): self.elide_empty → %s", self, connection, using, elide_empty, self.elide_empty)
        logger.debug("__init__(self=%s,query=%s,connection=%s,using=%s,elide_empty=%s): self.quote_cache → %s", self, connection, using, elide_empty, self.quote_cache)
        logger.debug("<<< Exiting __init__(query=%s,connection=%s,using=%s,elide_empty=%s)", connection, using, elide_empty)
        logger.debug("__init__(self=%s,query=%s,connection=%s,using=%s,elide_empty=%s): self.select → %s", self, connection, using, elide_empty, self.select)
        logger.debug("__init__(self=%s,query=%s,connection=%s,using=%s,elide_empty=%s): self.annotation_col_map → %s", self, connection, using, elide_empty, self.annotation_col_map)
        logger.debug("__init__(self=%s,query=%s,connection=%s,using=%s,elide_empty=%s): self.klass_info → %s", self, connection, using, elide_empty, self.klass_info)
        logger.debug("__init__(self=%s,query=%s,connection=%s,using=%s,elide_empty=%s): self._meta_ordering → %s", self, connection, using, elide_empty, self._meta_ordering)

    def as_sql(self, compiler, connection):
        logger.debug(">>> Entering as_sql(compiler=%s,connection=%s)", compiler, connection)
        logger.debug("<<< Exiting as_sql(compiler=%s,connection=%s)", compiler, connection)
        logger.debug(">>> Entering as_sql(with_limits=%s,with_col_aliases=%s)", with_limits, with_col_aliases)
        logger.debug("as_sql(with_limits=%s,with_col_aliases=%s): refcounts_before → %s", with_limits, with_col_aliases, refcounts_before)
        logger.info("as_sql(with_limits,with_col_aliases)=%s,%s: count operation took %s ms", with_limits, with_col_aliases, int((time.time() - __log_start) * 1000))
        logger.debug("as_sql(self=%s,with_limits=%s,with_col_aliases=%s): refcounts_before → %s", self, with_limits, with_col_aliases, refcounts_before)
        logger.debug("as_sql(with_limits=%s,with_col_aliases=%s): with_col_aliases → %s", with_limits, with_col_aliases, with_col_aliases)
        logger.debug("as_sql(self=%s,with_limits=%s,with_col_aliases=%s): for_update_part → %s", self, with_limits, with_col_aliases, for_update_part)
        logger.debug("as_sql(self=%s,with_limits=%s,with_col_aliases=%s): with_limit_offset → %s", self, with_limits, with_col_aliases, with_limit_offset)
        logger.debug("as_sql(self=%s,with_limits=%s,with_col_aliases=%s): features → %s", self, with_limits, with_col_aliases, features)
        logger.debug("as_sql(self=%s,with_limits=%s,with_col_aliases=%s): order_by → %s", self, with_limits, with_col_aliases, order_by)
        logger.error("Exception in as_sql(with_limits=%s,with_col_aliases=%s)", with_limits, with_col_aliases, exc_info=True)
        logger.debug("as_sql(with_limits=%s,with_col_aliases=%s): result → %s", with_limits, with_col_aliases, result)
        logger.debug("as_sql(self=%s,with_limits=%s,with_col_aliases=%s): params → %s", self, with_limits, with_col_aliases, params)
        logger.debug("as_sql(self=%s,with_limits=%s,with_col_aliases=%s): out_cols → %s", self, with_limits, with_col_aliases, out_cols)
        logger.debug("as_sql(self=%s,with_limits=%s,with_col_aliases=%s): s_sql → %s", self, with_limits, with_col_aliases, s_sql)
        logger.info("as_sql(with_limits,with_col_aliases)=%s,%s: find operation took %s ms", with_limits, with_col_aliases, int((time.time() - __log_start) * 1000))
        logger.debug("as_sql(self=%s,with_limits=%s,with_col_aliases=%s): nowait → %s", self, with_limits, with_col_aliases, nowait)
        logger.debug("as_sql(self=%s,with_limits=%s,with_col_aliases=%s): skip_locked → %s", self, with_limits, with_col_aliases, skip_locked)
        logger.debug("as_sql(with_limits=%s,with_col_aliases=%s): of → %s", with_limits, with_col_aliases, of)
        logger.debug("as_sql(self=%s,with_limits=%s,with_col_aliases=%s): no_key → %s", self, with_limits, with_col_aliases, no_key)
        logger.debug("as_sql(self=%s,with_limits=%s,with_col_aliases=%s): grouping → %s", self, with_limits, with_col_aliases, grouping)
        logger.debug("as_sql(self=%s,with_limits=%s,with_col_aliases=%s): ordering → %s", self, with_limits, with_col_aliases, ordering)
        logger.debug("as_sql(with_limits=%s,with_col_aliases=%s): order_by_sql → %s", with_limits, with_col_aliases, order_by_sql)
        logger.debug("as_sql(self=%s,with_limits=%s,with_col_aliases=%s): order_by_sql → %s", self, with_limits, with_col_aliases, order_by_sql)
        logger.debug("as_sql(self=%s,with_limits=%s,with_col_aliases=%s): sub_selects → %s", self, with_limits, with_col_aliases, sub_selects)
        logger.debug("as_sql(self=%s,with_limits=%s,with_col_aliases=%s): sub_params → %s", self, with_limits, with_col_aliases, sub_params)
        logger.debug("as_sql(self=%s,with_limits=%s,with_col_aliases=%s): select_clone → %s", self, with_limits, with_col_aliases, select_clone)
        logger.debug("<<< Exiting as_sql(with_limits=%s,with_col_aliases=%s)", with_limits, with_col_aliases)
        return str(self.ordinal), ()


class SQLCompiler:
    # Multiline ordering SQL clause may appear from RawSQL.
    ordering_parts = _lazy_re_compile(
        r"^(.*)\s(?:ASC|DESC).*",
        re.MULTILINE | re.DOTALL,
    )

    def __init__(self, query, connection, using, elide_empty=True):
        self.query = query
        logger.debug("__init__(self=%s,query=%s,connection=%s,using=%s,elide_empty=%s): self.query → %s", self, query, connection, using, elide_empty, self.query)
        self.connection = connection
        logger.debug("__init__(self=%s,query=%s,connection=%s,using=%s,elide_empty=%s): self.connection → %s", self, query, connection, using, elide_empty, self.connection)
        self.using = using
        logger.debug("__init__(self=%s,query=%s,connection=%s,using=%s,elide_empty=%s): self.using → %s", self, query, connection, using, elide_empty, self.using)
        # Some queries, e.g. coalesced aggregation, need to be executed even if
        # they would return an empty result set.
        self.elide_empty = elide_empty
        logger.debug("__init__(self=%s,query=%s,connection=%s,using=%s,elide_empty=%s): self.elide_empty → %s", self, query, connection, using, elide_empty, self.elide_empty)
        self.quote_cache = {"*": "*"}
        logger.debug("__init__(self=%s,query=%s,connection=%s,using=%s,elide_empty=%s): self.quote_cache → %s", self, query, connection, using, elide_empty, self.quote_cache)
        logger.debug("__init__(query=%s,connection=%s,using=%s,elide_empty=%s): self.quote_cache → %s", query, connection, using, elide_empty, self.quote_cache)
        # The select, klass_info, and annotations are needed by
        # QuerySet.iterator() these are set as a side-effect of executing the
        # query. Note that we calculate separately a list of extra select
        # columns needed for grammatical correctness of the query, but these
        # columns are not included in self.select.
        logger.debug("<<< Exiting __init__(query=%s,connection=%s,using=%s,elide_empty=%s)", query, connection, using, elide_empty)
        self.select = None
        logger.debug("__init__(self=%s,query=%s,connection=%s,using=%s,elide_empty=%s): self.select → %s", self, query, connection, using, elide_empty, self.select)
        self.annotation_col_map = None
        logger.debug("__init__(self=%s,query=%s,connection=%s,using=%s,elide_empty=%s): self.annotation_col_map → %s", self, query, connection, using, elide_empty, self.annotation_col_map)
        self.klass_info = None
        logger.debug("__init__(self=%s,query=%s,connection=%s,using=%s,elide_empty=%s): self.klass_info → %s", self, query, connection, using, elide_empty, self.klass_info)
        self._meta_ordering = None
        logger.debug("__init__(self=%s,query=%s,connection=%s,using=%s,elide_empty=%s): self._meta_ordering → %s", self, query, connection, using, elide_empty, self._meta_ordering)

    def __repr__(self):
        logger.debug("<<< Exiting __repr__()")
        logger.debug("<<< Exiting setup_query(with_col_aliases=%s)", with_col_aliases)
        logger.debug("setup_query(with_col_aliases=%s): self.col_count → %s", with_col_aliases, self.col_count)
        return (
            f"<{self.__class__.__qualname__} "
            f"model={self.query.model.__qualname__} "
            f"connection={self.connection!r} using={self.using!r}>"
        )

    def setup_query(self, with_col_aliases=False):
        if all(self.query.alias_refcount[a] == 0 for a in self.query.alias_map):
            self.query.get_initial_alias()
        self.select, self.klass_info, self.annotation_col_map = self.get_select(
            with_col_aliases=with_col_aliases,
        )
        self.col_count = len(self.select)

    def pre_sql_setup(self, with_col_aliases=False):
        """
        Do any necessary class setup immediately prior to producing SQL. This
        is for things that can't necessarily be done in __init__ because we
        might not have all the pieces in place at that time.
        """
        logger.debug(">>> Entering pre_sql_setup(with_col_aliases=%s)", with_col_aliases)
        logger.debug("pre_sql_setup(with_col_aliases=%s): order_by → %s", with_col_aliases, order_by)
        logger.debug("pre_sql_setup(with_col_aliases=%s): group_by → %s", with_col_aliases, group_by)
        logger.debug("pre_sql_setup(self=%s,with_col_aliases=%s): must_group_by → %s", self, with_col_aliases, must_group_by)
        logger.debug("pre_sql_setup(self=%s,with_col_aliases=%s): order_by → %s", self, with_col_aliases, order_by)
        logger.debug("pre_sql_setup(with_col_aliases=%s): extra_select → %s", with_col_aliases, extra_select)
        logger.debug("pre_sql_setup(self=%s,with_col_aliases=%s): extra_select → %s", self, with_col_aliases, extra_select)
        logger.debug("pre_sql_setup(with_col_aliases=%s): self.has_extra_select → %s", with_col_aliases, self.has_extra_select)
        logger.debug("pre_sql_setup(self=%s,with_col_aliases=%s): group_by → %s", self, with_col_aliases, group_by)
        self.setup_query(with_col_aliases=with_col_aliases)
        order_by = self.get_order_by()
        self.where, self.having, self.qualify = self.query.where.split_having_qualify(
            must_group_by=self.query.group_by is not None
        )
        extra_select = self.get_extra_select(order_by, self.select)
        self.has_extra_select = bool(extra_select)
        group_by = self.get_group_by(self.select + extra_select, order_by)
        logger.debug("<<< Exiting pre_sql_setup(with_col_aliases=%s)", with_col_aliases)
        logger.debug("pre_sql_setup(): refcounts_before → %s", refcounts_before)
        logger.info("pre_sql_setup()=: count operation took %s ms", int((time.time() - __log_start) * 1000))
        logger.info("pre_sql_setup()=: update operation took %s ms", int((time.time() - __log_start) * 1000))
        logger.debug("pre_sql_setup(self=%s): refcounts_before → %s", self, refcounts_before)
        logger.debug("pre_sql_setup(): count → %s", count)
        logger.debug("<<< Exiting pre_sql_setup()")
        logger.debug("pre_sql_setup(self=%s): query → %s", self)
        logger.debug("pre_sql_setup(self=%s): query.select_related → %s", self, query.select_related)
        logger.debug("pre_sql_setup(self=%s): query.extra → %s", self, query.extra)
        logger.debug("pre_sql_setup(self=%s): query.select → %s", self, query.select)
        logger.debug("pre_sql_setup(self=%s): meta → %s", self, meta)
        logger.debug("pre_sql_setup(self=%s): fields → %s", self, fields)
        logger.debug("pre_sql_setup(self=%s): related_ids_index → %s", self, related_ids_index)
        logger.debug("pre_sql_setup(self=%s): must_pre_select → %s", self, must_pre_select)
        logger.debug("pre_sql_setup(self=%s): is_composite_pk → %s", self, is_composite_pk)
        logger.debug("pre_sql_setup(self=%s): idents → %s", self, idents)
        logger.debug("pre_sql_setup(self=%s): related_ids → %s", self, related_ids)
        logger.debug("pre_sql_setup(self=%s): pks → %s", self, pks)
        logger.info("pre_sql_setup()=: save operation took %s ms", int((time.time() - __log_start) * 1000))
        return extra_select, order_by, group_by

    def get_group_by(self, select, order_by):
        """
        Return a list of 2-tuples of form (sql, params).

        The logic of what exactly the GROUP BY clause contains is hard
        to describe in other words than "if it passes the test suite,
        then it is correct".
        """
        logger.debug(">>> Entering get_group_by(select=%s,order_by=%s)", select, order_by)
        # Some examples:
        #     SomeModel.objects.annotate(Count('somecol'))
        #     GROUP BY: all fields of the model
        #
        #    SomeModel.objects.values('name').annotate(Count('somecol'))
        #    GROUP BY: name
        #
        #    SomeModel.objects.annotate(Count('somecol')).values('name')
        #    GROUP BY: all cols of the model
        #
        #    SomeModel.objects.values('name', 'pk')
        #    .annotate(Count('somecol')).values('pk')
        #    GROUP BY: name, pk
        #
        #    SomeModel.objects.values('name').annotate(Count('somecol')).values('pk')
        #    GROUP BY: name, pk
        #
        # In fact, the self.query.group_by is the minimal set to GROUP BY. It
        # can't be ever restricted to a smaller set, but additional columns in
        # HAVING, ORDER BY, and SELECT clauses are added to it. Unfortunately
        # the end result is that it is impossible to force the query to have
        # a chosen GROUP BY clause - you can almost do this by using the form:
        #     .values(*wanted_cols).annotate(AnAggregate())
        # but any later annotations, extra selects, values calls that
        # refer some column outside of the wanted_cols, order_by, or even
        # filter calls can alter the GROUP BY clause.

        # The query.group_by is either None (no GROUP BY at all), True
        # (group by select fields), or a list of expressions to be added
        # to the group by.
        if self.query.group_by is None:
            return []
        expressions = []
        logger.debug("get_group_by(self=%s,select=%s,order_by=%s): expressions → %s", self, select, order_by, expressions)
        group_by_refs = set()
        logger.debug("get_group_by(self=%s,select=%s,order_by=%s): group_by_refs → %s", self, select, order_by, group_by_refs)
        if self.query.group_by is not True:
            # If the group by is set to a list (by .values() call most likely),
            # then we need to add everything in it to the GROUP BY clause.
            # Backwards compatibility hack for setting query.group_by. Remove
            # when we have public API way of forcing the GROUP BY clause.
            # Converts string references to expressions.
            for expr in self.query.group_by:
                if not hasattr(expr, "as_sql"):
                    expr = self.query.resolve_ref(expr)
                    logger.debug("get_group_by(self=%s,select=%s,order_by=%s): expr → %s", self, select, order_by, expr)
                if isinstance(expr, Ref):
                    if expr.refs not in group_by_refs:
                        group_by_refs.add(expr.refs)
                        expressions.append(expr.source)
                else:
                    expressions.append(expr)
        # Note that even if the group_by is set, it is only the minimal
        # set to group by. So, we need to add cols in select, order_by, and
        # having into the select in any case.
        selected_expr_positions = {}
        logger.debug("get_group_by(self=%s,select=%s,order_by=%s): selected_expr_positions → %s", self, select, order_by, selected_expr_positions)
        for ordinal, (expr, _, alias) in enumerate(select, start=1):
            if alias:
                selected_expr_positions[expr] = ordinal
            # Skip members of the select clause that are already explicitly
            # grouped against.
            if alias in group_by_refs:
                continue
            expressions.extend(expr.get_group_by_cols())
        if not self._meta_ordering:
            for expr, (sql, params, is_ref) in order_by:
                # Skip references to the SELECT clause, as all expressions in
                # the SELECT clause are already part of the GROUP BY.
                if not is_ref:
                    expressions.extend(expr.get_group_by_cols())
        having_group_by = self.having.get_group_by_cols() if self.having else ()
        logger.debug("get_group_by(self=%s,select=%s,order_by=%s): having_group_by → %s", self, select, order_by, having_group_by)
        for expr in having_group_by:
            expressions.append(expr)
        result = []
        seen = set()
        logger.debug("get_group_by(self=%s,select=%s,order_by=%s): seen → %s", self, select, order_by, seen)
        expressions = self.collapse_group_by(expressions, having_group_by)

        allows_group_by_select_index = (
            self.connection.features.allows_group_by_select_index
        )
        for expr in expressions:
            try:
                sql, params = self.compile(expr)
            except (EmptyResultSet, FullResultSet):
                logger.error("Exception in get_group_by(select=%s,order_by=%s)", select, order_by, exc_info=True)
                continue
            if (
                allows_group_by_select_index
                and (position := selected_expr_positions.get(expr)) is not None
            ):
                sql, params = str(position), ()
            else:
                sql, params = expr.select_format(self, sql, params)
            params_hash = make_hashable(params)
            logger.debug("get_group_by(self=%s,select=%s,order_by=%s): params_hash → %s", self, select, order_by, params_hash)
            if (sql, params_hash) not in seen:
                result.append((sql, params))
                seen.add((sql, params_hash))
        logger.debug("<<< Exiting get_group_by(select=%s,order_by=%s)", select, order_by)
        return result

    def collapse_group_by(self, expressions, having):
        logger.debug(">>> Entering collapse_group_by(expressions=%s,having=%s)", expressions, having)
        # If the database supports group by functional dependence reduction,
        # then the expressions can be reduced to the set of selected table
        # primary keys as all other columns are functionally dependent on them.
        if self.connection.features.allows_group_by_selected_pks:
            # Filter out all expressions associated with a table's primary key
            # present in the grouped columns. This is done by identifying all
            # tables that have their primary key included in the grouped
            # columns and removing non-primary key columns referring to them.
            # Unmanaged models are excluded because they could be representing
            # database views on which the optimization might not be allowed.
            pks = {
                expr
                for expr in expressions
                if (
                    hasattr(expr, "target")
                    and expr.target.primary_key
                    and self.connection.features.allows_group_by_selected_pks_on_model(
                        expr.target.model
                    )
                )
            }
            aliases = {expr.alias for expr in pks}
            logger.debug("collapse_group_by(self=%s,expressions=%s,having=%s): aliases → %s", self, expressions, having, aliases)
            expressions = [
                expr
                for expr in expressions
                if expr in pks
                or expr in having
                or getattr(expr, "alias", None) not in aliases
            ]
        logger.debug("<<< Exiting collapse_group_by(expressions=%s,having=%s)", expressions, having)
        return expressions

    @classmethod
    def get_select_from_parent(cls, klass_info):
        logger.debug(">>> Entering get_select_from_parent(klass_info=%s)", klass_info)
        for ki in klass_info["related_klass_infos"]:
            if ki["from_parent"]:
                ki["select_fields"] = klass_info["select_fields"] + ki["select_fields"]
            cls.get_select_from_parent(ki)
            logger.debug("<<< Exiting get_select_from_parent(klass_info=%s)", klass_info)

    def get_select(self, with_col_aliases=False):
        """
        Return three values:
        - a list of 3-tuples of (expression, (sql, params), alias)
        - a klass_info structure,
        - a dictionary of annotations

        The (sql, params) is what the expression will produce, and alias is the
        "AS alias" for the column (possibly None).

        The klass_info structure contains the following information:
        - The base model of the query.
        - Which columns for that model are present in the query (by
          position of the select clause).
        - related_klass_infos: [f, klass_info] to descent into

        The annotations is a dictionary of {'attname': column position} values.
        """
        logger.debug(">>> Entering get_select(with_col_aliases=%s)", with_col_aliases)
        logger.debug("get_select(with_col_aliases=%s): select_mask → %s", with_col_aliases, select_mask)
        logger.debug("get_select(self=%s,with_col_aliases=%s): select_mask → %s", self, with_col_aliases, select_mask)
        logger.debug("get_select(self=%s,with_col_aliases=%s): cols → %s", self, with_col_aliases, cols)
        select = []
        logger.debug("get_select(self=%s,with_col_aliases=%s): select → %s", self, with_col_aliases, select)
        klass_info = None
        logger.debug("get_select(self=%s,with_col_aliases=%s): klass_info → %s", self, with_col_aliases, klass_info)
        logger.debug("get_select(with_col_aliases=%s): klass_info → %s", with_col_aliases, klass_info)
        annotations = {}
        logger.debug("get_select(self=%s,with_col_aliases=%s): annotations → %s", self, with_col_aliases, annotations)
        assert not (self.query.select and self.query.default_cols)
        select_mask = self.query.get_select_mask()
        if self.query.default_cols:
            cols = self.get_default_columns(select_mask)
        else:
            # self.query.select is a special case. These columns never go to
            # any model.
            cols = self.query.select
        selected = []
        logger.debug("get_select(self=%s,with_col_aliases=%s): selected → %s", self, with_col_aliases, selected)
        select_fields = None
        logger.debug("get_select(self=%s,with_col_aliases=%s): select_fields → %s", self, with_col_aliases, select_fields)
        if self.query.selected is None:
            selected = [
                *(
                    (alias, RawSQL(*args))
                    for alias, args in self.query.extra_select.items()
                ),
                *((None, col) for col in cols),
                *self.query.annotation_select.items(),
            ]
            select_fields = list(
                range(
                    len(self.query.extra_select),
                    len(self.query.extra_select) + len(cols),
                )
            )
        else:
            select_fields = []
            for index, (alias, expression) in enumerate(self.query.selected.items()):
                # Reference to an annotation.
                if isinstance(expression, str):
                    expression = self.query.annotations[expression]
                    logger.debug("get_select(self=%s,with_col_aliases=%s): expression → %s", self, with_col_aliases, expression)
                # Reference to a column.
                elif isinstance(expression, int):
                    select_fields.append(index)
                    expression = cols[expression]
                # ColPairs cannot be aliased.
                if isinstance(expression, ColPairs):
                    alias = None
                    logger.debug("get_select(self=%s,with_col_aliases=%s): alias → %s", self, with_col_aliases, alias)
                    logger.debug("get_select(with_col_aliases=%s): alias → %s", with_col_aliases, alias)
                selected.append((alias, expression))
        if select_fields:
            klass_info = {"model": self.query.model, "select_fields": select_fields}

        for select_idx, (alias, expression) in enumerate(selected):
            if alias:
                annotations[alias] = select_idx
            select.append((expression, alias))

        if self.query.select_related:
            related_klass_infos = self.get_related_selections(select, select_mask)
            logger.debug("get_select(self=%s,with_col_aliases=%s): related_klass_infos → %s", self, with_col_aliases, related_klass_infos)
            logger.debug("get_select(with_col_aliases=%s): related_klass_infos → %s", with_col_aliases, related_klass_infos)
            klass_info["related_klass_infos"] = related_klass_infos

            self.get_select_from_parent(klass_info)

        ret = []
        logger.debug("get_select(self=%s,with_col_aliases=%s): ret → %s", self, with_col_aliases, ret)
        col_idx = 1
        logger.debug("get_select(self=%s,with_col_aliases=%s): col_idx → %s", self, with_col_aliases, col_idx)
        for col, alias in select:
            try:
                logger.debug("get_select(with_col_aliases=%s): empty_result_set_value → %s", with_col_aliases, empty_result_set_value)
                logger.debug("get_select(self=%s,with_col_aliases=%s): empty_result_set_value → %s", self, with_col_aliases, empty_result_set_value)
                sql, params = self.compile(col)
            except EmptyResultSet:
                logger.error("Exception in get_select(with_col_aliases=%s)", with_col_aliases, exc_info=True)
                empty_result_set_value = getattr(
                    col, "empty_result_set_value", NotImplemented
                )
                if empty_result_set_value is NotImplemented:
                    # Select a predicate that's always False.
                    sql, params = "0", ()
                else:
                    sql, params = self.compile(Value(empty_result_set_value))
            except FullResultSet:
                sql, params = self.compile(Value(True))
            else:
                sql, params = col.select_format(self, sql, params)
            if alias is None and with_col_aliases:
                alias = f"col{col_idx}"
                col_idx += 1
            ret.append((col, (sql, params), alias))
        logger.debug("<<< Exiting get_select(with_col_aliases=%s)", with_col_aliases)
        return ret, klass_info, annotations

    def _order_by_pairs(self):
        if self.query.extra_order_by:
            ordering = self.query.extra_order_by
            logger.debug("_order_by_pairs(self=%s): ordering → %s", self, ordering)
        elif not self.query.default_ordering:
            ordering = self.query.order_by
        elif self.query.order_by:
            ordering = self.query.order_by
        elif (meta := self.query.get_meta()) and meta.ordering:
            ordering = meta.ordering
            self._meta_ordering = ordering
            logger.debug("_order_by_pairs(self=%s): self._meta_ordering → %s", self, self._meta_ordering)
        else:
            ordering = []
        if self.query.standard_ordering:
            default_order, _ = ORDER_DIR["ASC"]
        else:
            default_order, _ = ORDER_DIR["DESC"]

        selected_exprs = {}
        logger.debug("_order_by_pairs(self=%s): selected_exprs → %s", self, selected_exprs)
        # Avoid computing `selected_exprs` if there is no `ordering` as it's
        # relatively expensive.
        if ordering and (select := self.select):
            for ordinal, (expr, _, alias) in enumerate(select, start=1):
                pos_expr = PositionRef(ordinal, alias, expr)
                logger.debug("_order_by_pairs(self=%s): pos_expr → %s", self, pos_expr)
                logger.debug("_order_by_pairs(): pos_expr → %s", pos_expr)
                if alias:
                    selected_exprs[alias] = pos_expr
                selected_exprs[expr] = pos_expr

        for field in ordering:
            if hasattr(field, "resolve_expression"):
                if isinstance(field, Value):
                    # output_field must be resolved for constants.
                    field = Cast(field, field.output_field)
                    logger.debug("_order_by_pairs(): field → %s", field)
                if not isinstance(field, OrderBy):
                    field = field.asc()
                if not self.query.standard_ordering:
                    field = field.copy()
                    field.reverse_ordering()
                select_ref = selected_exprs.get(field.expression)
                logger.debug("_order_by_pairs(self=%s): select_ref → %s", self, select_ref)
                logger.debug("_order_by_pairs(): select_ref → %s", select_ref)
                if select_ref or (
                    isinstance(field.expression, F)
                    and (select_ref := selected_exprs.get(field.expression.name))
                ):
                    # Emulation of NULLS (FIRST|LAST) cannot be combined with
                    # the usage of ordering by position.
                    if (
                        field.nulls_first is None and field.nulls_last is None
                    ) or self.connection.features.supports_order_by_nulls_modifier:
                        field = field.copy()
                        field.expression = select_ref
                        logger.debug("_order_by_pairs(self=%s): field.expression → %s", self, field.expression)
                    # Alias collisions are not possible when dealing with
                    # combined queries so fallback to it if emulation of NULLS
                    # handling is required.
                    elif self.query.combinator:
                        field = field.copy()
                        field.expression = Ref(select_ref.refs, select_ref.source)
                yield field, select_ref is not None
                continue
            if field == "?":  # random
                yield OrderBy(Random()), False
                continue

            col, order = get_order_dir(field, default_order)
            descending = order == "DESC"

            if select_ref := selected_exprs.get(col):
                # Reference to expression in SELECT clause
                logger.debug("_order_by_pairs(self=%s): descending → %s", self, descending)
                yield (
                    OrderBy(
                        select_ref,
                        descending=descending,
                    ),
                    True,
                )
                continue

            if expr := self.query.annotations.get(col):
                ref = col
                logger.debug("_order_by_pairs(self=%s): ref → %s", self, ref)
                transforms = []
                logger.debug("_order_by_pairs(self=%s): transforms → %s", self, transforms)
            else:
                ref, *transforms = col.split(LOOKUP_SEP)
                expr = self.query.annotations.get(ref)
                logger.debug("_order_by_pairs(self=%s): expr → %s", self, expr)
                logger.debug("_order_by_pairs(): expr → %s", expr)
            if expr:
                if self.query.combinator and self.select:
                    if transforms:
                        raise NotImplementedError(
                            "Ordering combined queries by transforms is not "
                            "implemented."
                        )
                    # Don't use the resolved annotation because other
                    # combined queries might define it differently.
                    expr = F(ref)
                if transforms:
                    for name in transforms:
                        expr = self.query.try_transform(expr, name)
                if isinstance(expr, Value):
                    # output_field must be resolved for constants.
                    expr = Cast(expr, expr.output_field)
                yield OrderBy(expr, descending=descending), False
                continue

            if "." in field and field in self.query.extra_order_by:
                # This came in through an extra(order_by=...) addition. Pass it
                # on verbatim.
                table, col = col.split(".", 1)
                yield (
                    OrderBy(
                        RawSQL("%s.%s" % (self.quote_name(table), col), []),
                        descending=descending,
                    ),
                    False,
                )
                continue

            if self.query.extra and col in self.query.extra:
                if col in self.query.extra_select:
                    yield (
                        OrderBy(
                            Ref(col, RawSQL(*self.query.extra[col])),
                            descending=descending,
                        ),
                        True,
                    )
                else:
                    yield (
                        OrderBy(RawSQL(*self.query.extra[col]), descending=descending),
                        False,
                    )
            else:
                if self.query.combinator and self.select:
                    # Don't use the first model's field because other
                    # combined queries might define it differently.
                    yield OrderBy(F(col), descending=descending), False
                else:
                    # 'col' is of the form 'field' or 'field1__field2' or
                    # '-field1__field2__field', etc.
                    logger.debug("_order_by_pairs(self=%s): default_order → %s", self, default_order)
                    yield from self.find_ordering_name(
                        field,
                        self.query.get_meta(),
                        default_order=default_order,
                    )
                    logger.debug("<<< Exiting _order_by_pairs()")

    def get_order_by(self):
        """
        Return a list of 2-tuples of the form (expr, (sql, params, is_ref)) for
        the ORDER BY clause.

        The order_by clause can alter the select clause (for example it can add
        aliases to clauses that do not yet have one, or it can add totally new
        select clauses).
        """
        logger.debug(">>> Entering get_order_by()")
        logger.debug("get_order_by(): resolved → %s", resolved)
        logger.debug("get_order_by(self=%s): resolved → %s", self, resolved)
        logger.debug("get_order_by(self=%s): expr_src → %s", self, expr_src)
        result = []
        logger.debug("get_order_by(): result → %s", result)
        seen = set()
        logger.debug("get_order_by(self=%s): seen → %s", self, seen)
        logger.debug("get_order_by(): seen → %s", seen)
        for expr, is_ref in self._order_by_pairs():
            resolved = expr.resolve_expression(self.query, allow_joins=True, reuse=None)
            if not is_ref and self.query.combinator and self.select:
                src = resolved.expression
                expr_src = expr.expression
                for sel_expr, _, col_alias in self.select:
                    if src == sel_expr:
                        # When values() is used the exact alias must be used to
                        # reference annotations.
                        if (
                            self.query.has_select_fields
                            and col_alias in self.query.annotation_select
                            and not (
                                isinstance(expr_src, F) and col_alias == expr_src.name
                            )
                        ):
                            continue
                        resolved.set_source_expressions(
                            [Ref(col_alias if col_alias else src.target.column, src)]
                        )
                        break
                else:
                    # Add column used in ORDER BY clause to the selected
                    # columns and to each combined query.
                    order_by_idx = len(self.query.select) + 1
                    logger.debug("get_order_by(self=%s): order_by_idx → %s", self, order_by_idx)
                    logger.debug("get_order_by(): order_by_idx → %s", order_by_idx)
                    col_alias = f"__orderbycol{order_by_idx}"
                    logger.debug("get_order_by(): col_alias → %s", col_alias)
                    for q in self.query.combined_queries:
                        # If fields were explicitly selected through values()
                        # combined queries cannot be augmented.
                        if q.has_select_fields:
                            raise DatabaseError(
                                "ORDER BY term does not match any column in "
                                "the result set."
                            )
                        q.add_annotation(expr_src, col_alias)
                    self.query.add_select_col(resolved, col_alias)
                    resolved.set_source_expressions([Ref(col_alias, src)])
            sql, params = self.compile(resolved)
            # Don't add the same column twice, but the order direction is
            # not taken into account so we strip it. When this entire method
            # is refactored into expressions, then we can check each part as we
            logger.debug("get_order_by(): params_hash → %s", params_hash)
            logger.debug("get_order_by(): without_ordering → %s", without_ordering)
            logger.debug("get_order_by(self=%s): without_ordering → %s", self, without_ordering)
            logger.debug("get_order_by(self=%s): params_hash → %s", self, params_hash)
            # generate it.
            without_ordering = self.ordering_parts.search(sql)[1]
            params_hash = make_hashable(params)
            if (without_ordering, params_hash) in seen:
                continue
            seen.add((without_ordering, params_hash))
            result.append((resolved, (sql, params, is_ref)))
        logger.debug("<<< Exiting get_order_by()")
        return result

    def get_extra_select(self, order_by, select):
        extra_select = []
        logger.debug("get_extra_select(self=%s,order_by=%s,select=%s): extra_select → %s", self, order_by, select, extra_select)
        if self.query.distinct and not self.query.distinct_fields:
            select_sql = [t[1] for t in select]
            logger.debug("get_extra_select(self=%s,order_by=%s,select=%s): select_sql → %s", self, order_by, select, select_sql)
            logger.debug("get_extra_select(order_by=%s,select=%s): without_ordering → %s", order_by, select, without_ordering)
            logger.debug("get_extra_select(self=%s,order_by=%s,select=%s): without_ordering → %s", self, order_by, select, without_ordering)
            for expr, (sql, params, is_ref) in order_by:
                without_ordering = self.ordering_parts.search(sql)[1]
                if not is_ref and (without_ordering, params) not in select_sql:
                    extra_select.append((expr, (without_ordering, params), None))
        logger.debug("<<< Exiting get_extra_select(order_by=%s,select=%s)", order_by, select)
        return extra_select

    def quote_name(self, name):
        """
        A wrapper around connection.ops.quote_name that memoizes quoted
        name values.
        """
        logger.debug(">>> Entering quote_name(name=%s)", name)
        if (quoted := self.quote_cache.get(name)) is not None:
            logger.debug("quote_name(name=%s): quoted → %s", name, quoted)
            logger.debug("quote_name(self=%s,name=%s): quoted → %s", self, name, quoted)
            return quoted
        quoted = self.connection.ops.quote_name(name)
        self.quote_cache[name] = quoted
        logger.debug("<<< Exiting quote_name(name=%s)", name)
        logger.debug("quote_name_unless_alias(name=%s): skip_file_prefixes → %s", name, skip_file_prefixes)
        logger.debug("quote_name_unless_alias(self=%s,name=%s): category → %s", self, name, category)
        logger.debug("quote_name_unless_alias(self=%s,name=%s): skip_file_prefixes → %s", self, name, skip_file_prefixes)
        return quoted

    # RemovedInDjango70Warning: When the deprecation ends, remove.
    def quote_name_unless_alias(self, name):
        logger.debug(">>> Entering quote_name_unless_alias(name=%s)", name)
        warnings.warn(
            (
                "SQLCompiler.quote_name_unless_alias() is deprecated. "
                "Use .quote_name() instead."
            ),
            category=RemovedInDjango70Warning,
            skip_file_prefixes=django_file_prefixes(),
        )
        logger.debug("<<< Exiting quote_name_unless_alias(name=%s)", name)
        return self.quote_name(name)

    def compile(self, node):
        vendor_impl = getattr(node, "as_" + self.connection.vendor, None)
        logger.debug(">>> Entering compile(node=%s)", node)
        logger.debug("compile(self=%s,node=%s): vendor_impl → %s", self, node, vendor_impl)
        logger.debug("compile(node=%s): vendor_impl → %s", node, vendor_impl)
        if vendor_impl:
            sql, params = vendor_impl(self, self.connection)
        else:
            sql, params = node.as_sql(self, self.connection)
        logger.debug("<<< Exiting compile(node=%s)", node)
        return sql, params

    def get_combinator_sql(self, combinator, all):
        logger.debug(">>> Entering get_combinator_sql(combinator=%s,all=%s)", combinator, all)
        features = self.connection.features
        logger.debug("get_combinator_sql(self=%s,combinator=%s,all=%s): features → %s", self, combinator, all, features)
        compilers = [
            query.get_compiler(self.using, self.connection, self.elide_empty)
            for query in self.query.combined_queries
        ]
        if not features.supports_slicing_ordering_in_compound:
            logger.debug("get_combinator_sql(self=%s,combinator=%s,all=%s): compilers → %s", self, combinator, all, compilers)
            for compiler in compilers:
                if compiler.query.is_sliced:
                    raise DatabaseError(
                        "LIMIT/OFFSET not allowed in subqueries of compound statements."
                    )
                if compiler.get_order_by():
                    raise DatabaseError(
                        "ORDER BY not allowed in subqueries of compound statements."
                    )
        parts = []
        logger.debug("get_combinator_sql(self=%s,combinator=%s,all=%s): parts → %s", self, combinator, all, parts)
        empty_compiler = None
        logger.debug("get_combinator_sql(self=%s,combinator=%s,all=%s): empty_compiler → %s", self, combinator, all, empty_compiler)
        for compiler in compilers:
            try:
                parts.append(self._get_combinator_part_sql(compiler))
            except EmptyResultSet:
                logger.error("Exception in get_combinator_sql(combinator=%s,all=%s)", combinator, all, exc_info=True)
                # Omit the empty queryset with UNION and with DIFFERENCE if the
                # first queryset is nonempty.
                if combinator == "union" or (combinator == "difference" and parts):
                    empty_compiler = compiler
                    continue
                raise
        if not parts:
            raise EmptyResultSet
        elif len(parts) == 1 and combinator == "union" and self.query.is_sliced:
            # A sliced union cannot be composed of a single component because
            # in the event the later is also sliced it might result in invalid
            # SQL due to the usage of multiple LIMIT clauses. Prevent that from
            # happening by always including an empty resultset query to force
            # the creation of an union.
            empty_compiler.elide_empty = False
            logger.debug("get_combinator_sql(self=%s,combinator=%s,all=%s): empty_compiler.elide_empty → %s", self, combinator, all, empty_compiler.elide_empty)
            parts.append(self._get_combinator_part_sql(empty_compiler))
        combinator_sql = self.connection.ops.set_operators[combinator]
        logger.debug("get_combinator_sql(self=%s,combinator=%s,all=%s): combinator_sql → %s", self, combinator, all, combinator_sql)
        if all and combinator == "union":
            combinator_sql += " ALL"
        braces = "{}"
        logger.debug("get_combinator_sql(self=%s,combinator=%s,all=%s): braces → %s", self, combinator, all, braces)
        logger.debug("get_combinator_sql(combinator=%s,all=%s): braces → %s", combinator, all, braces)
        if not self.query.subquery and features.supports_slicing_ordering_in_compound:
            braces = "({})"
        sql_parts, args_parts = zip(
            *((braces.format(sql), args) for sql, args in parts)
        )
        result = [" {} ".format(combinator_sql).join(sql_parts)]
        logger.debug("get_combinator_sql(combinator=%s,all=%s): result → %s", combinator, all, result)
        params = []
        logger.debug("get_combinator_sql(self=%s,combinator=%s,all=%s): params → %s", self, combinator, all, params)
        for part in args_parts:
            params.extend(part)
        logger.debug("<<< Exiting get_combinator_sql(combinator=%s,all=%s)", combinator, all)
        return result, params

    def _get_combinator_part_sql(self, compiler):
        logger.debug(">>> Entering _get_combinator_part_sql(compiler=%s)", compiler)
        features = self.connection.features
        logger.debug("_get_combinator_part_sql(self=%s,compiler=%s): features → %s", self, compiler, features)
        # If the columns list is limited, then all combined queries
        # must have the same columns list. Set the selects defined on
        # the query on all combined queries, if not already set.
        selected = self.query.selected
        logger.debug("_get_combinator_part_sql(self=%s,compiler=%s): selected → %s", self, compiler, selected)
        if selected is not None and compiler.query.selected is None:
            compiler.query = compiler.query.clone()
            compiler.query.set_values(selected)
            logger.debug("_get_combinator_part_sql(self=%s,compiler=%s): query → %s", self, compiler, query)
        part_sql, part_args = compiler.as_sql(with_col_aliases=True)
        if compiler.query.combinator:
            # Wrap in a subquery if wrapping in parentheses isn't
            # supported.
            if not features.supports_parentheses_in_compound:
                part_sql = "SELECT * FROM ({})".format(part_sql)
                logger.debug("_get_combinator_part_sql(self=%s,compiler=%s): part_sql → %s", self, compiler, part_sql)
                logger.debug("_get_combinator_part_sql(compiler=%s): part_sql → %s", compiler, part_sql)
            # Add parentheses when combining with compound query if not
            # already added for all compound queries.
            elif (
                self.query.subquery
                or not features.supports_slicing_ordering_in_compound
            ):
                part_sql = "({})".format(part_sql)
        elif self.query.subquery and features.supports_slicing_ordering_in_compound:
            part_sql = "({})".format(part_sql)
        logger.debug("<<< Exiting _get_combinator_part_sql(compiler=%s)", compiler)
        return part_sql, part_args

    def get_qualify_sql(self):
        logger.debug(">>> Entering get_qualify_sql()")
        where_parts = []
        logger.debug("get_qualify_sql(self=%s): where_parts → %s", self, where_parts)
        if self.where:
            where_parts.append(self.where)
        if self.having:
            where_parts.append(self.having)
            logger.debug("get_qualify_sql(self=%s): inner_query.subquery → %s", self, inner_query.subquery)
        inner_query = self.query.clone()
        logger.debug("get_qualify_sql(self=%s): inner_query → %s", self, inner_query)
        logger.debug("get_qualify_sql(): inner_query → %s", inner_query)
        inner_query.subquery = True
        inner_query.where = inner_query.where.__class__(where_parts)
        # Augment the inner query with any window function references that
        # might have been masked via values() and alias(). If any masked
        logger.debug("<<< Exiting get_qualify_sql()")
        logger.debug("get_qualify_sql(): qual_aliases → %s", qual_aliases)
        logger.debug("get_qualify_sql(self=%s): select → %s", self, select)
        # aliases are added they'll be masked again to avoid fetching
        # the data in the `if qual_aliases` branch below.
        select = {
            expr: alias for expr, _, alias in self.get_select(with_col_aliases=True)[0]
        }
        select_aliases = set(select.values())
        logger.debug("get_qualify_sql(self=%s): select_aliases → %s", self, select_aliases)
        logger.debug("get_qualify_sql(): select_aliases → %s", select_aliases)
        qual_aliases = set()
        logger.debug("get_qualify_sql(self=%s): qual_aliases → %s", self, qual_aliases)
        replacements = {}
        logger.debug("get_qualify_sql(self=%s): replacements → %s", self, replacements)

        def collect_replacements(expressions):
            logger.debug(">>> Entering collect_replacements(expressions=%s)", expressions)
            while expressions:
                expr = expressions.pop()
                logger.debug("collect_replacements(expressions=%s): expr → %s", expressions, expr)
                if expr in replacements:
                    continue
                elif select_alias := select.get(expr):
                    replacements[expr] = select_alias
                elif isinstance(expr, Lookup):
                    expressions.extend(expr.get_source_expressions())
                elif isinstance(expr, Ref):
                    if expr.refs not in select_aliases:
                        expressions.extend(expr.get_source_expressions())
                else:
                    num_qual_alias = len(qual_aliases)
                    logger.debug("collect_replacements(expressions=%s): num_qual_alias → %s", expressions, num_qual_alias)
                    select_alias = f"qual{num_qual_alias}"
                    logger.debug("collect_replacements(expressions=%s): select_alias → %s", expressions, select_alias)
                    qual_aliases.add(select_alias)
                    inner_query.add_annotation(expr, select_alias)
                    replacements[expr] = select_alias
                    logger.debug("<<< Exiting collect_replacements(expressions=%s)", expressions)

        collect_replacements(list(self.qualify.leaves()))
        self.qualify = self.qualify.replace_expressions(
            {expr: Ref(alias, expr) for expr, alias in replacements.items()}
        )
        order_by = []
        for order_by_expr, *_ in self.get_order_by():
            collect_replacements(order_by_expr.get_source_expressions())
            order_by.append(
                order_by_expr.replace_expressions(
                    {expr: Ref(alias, expr) for expr, alias in replacements.items()}
                )
            )
        inner_query_compiler = inner_query.get_compiler(
            self.using, connection=self.connection, elide_empty=self.elide_empty
        )
        inner_sql, inner_params = inner_query_compiler.as_sql(
            # The limits must be applied to the outer query to avoid pruning
            # results too eagerly.
            with_limits=False,
            # Force unique aliasing of selected columns to avoid collisions
            # and make rhs predicates referencing easier.
            with_col_aliases=True,
        )
        qualify_sql, qualify_params = self.compile(self.qualify)
        result = [
            "SELECT * FROM (",
            inner_sql,
            ")",
            self.connection.ops.quote_name("qualify"),
            "WHERE",
            qualify_sql,
        ]
        if qual_aliases:
            # If some select aliases were unmasked for filtering purposes they
            # must be masked back.
            cols = [self.connection.ops.quote_name(alias) for alias in select.values()]
            result = [
                "SELECT",
                ", ".join(cols),
                "FROM (",
                *result,
                ")",
                self.connection.ops.quote_name("qualify_mask"),
            ]
        params = list(inner_params) + qualify_params
        # As the SQL spec is unclear on whether or not derived tables
        # ordering must propagate it has to be explicitly repeated on the
        # outer-most query to ensure it's preserved.
        if order_by:
            ordering_sqls = []
            for ordering in order_by:
                ordering_sql, ordering_params = self.compile(ordering)
                ordering_sqls.append(ordering_sql)
                params.extend(ordering_params)
            result.extend(["ORDER BY", ", ".join(ordering_sqls)])
        return result, params

    def as_sql(self, with_limits=True, with_col_aliases=False):
        """
        Create the SQL for this query. Return the SQL string and list of
        parameters.

        If 'with_limits' is False, any limit/offset information is not included
        in the query.
        """
        refcounts_before = self.query.alias_refcount.copy()
        try:
            combinator = self.query.combinator
            logger.debug("as_sql(self=%s,with_limits=%s,with_col_aliases=%s): combinator → %s", self, with_limits, with_col_aliases, combinator)
            extra_select, order_by, group_by = self.pre_sql_setup(
                with_col_aliases=with_col_aliases or bool(combinator),
            )
            for_update_part = None
            # Is a LIMIT/OFFSET clause needed?
            with_limit_offset = with_limits and self.query.is_sliced
            combinator = self.query.combinator
            features = self.connection.features
            if combinator:
                if not getattr(features, "supports_select_{}".format(combinator)):
                    raise NotSupportedError(
                        "{} is not supported on this database backend.".format(
                            combinator
                        )
                    )
                result, params = self.get_combinator_sql(
                    combinator, self.query.combinator_all
                )
            elif self.qualify:
                result, params = self.get_qualify_sql()
                order_by = None
            else:
                distinct_fields, distinct_params = self.get_distinct()
                # This must come after 'select', 'ordering', and 'distinct'
                # (see docstring of get_from_clause() for details).
                from_, f_params = self.get_from_clause()
                try:
                    where, w_params = (
                        self.compile(self.where) if self.where is not None else ("", [])
                    )
                except EmptyResultSet:
                    logger.error("Exception in as_sql(with_limits=%s,with_col_aliases=%s)", with_limits, with_col_aliases, exc_info=True)
                    if self.elide_empty:
                        raise
                    # Use a predicate that's always False.
                    where, w_params = "0 = 1", []
                except FullResultSet:
                    where, w_params = "", []
                try:
                    having, h_params = (
                        self.compile(self.having)
                        if self.having is not None
                        else ("", [])
                    )
                except FullResultSet:
                    having, h_params = "", []
                result = ["SELECT"]
                params = []

                if self.query.distinct:
                    distinct_result, distinct_params = self.connection.ops.distinct_sql(
                        distinct_fields,
                        distinct_params,
                    )
                    result += distinct_result
                    params += distinct_params

                out_cols = []
                for _, (s_sql, s_params), alias in self.select + extra_select:
                    if alias:
                        s_sql = "%s AS %s" % (
                            s_sql,
                            self.connection.ops.quote_name(alias),
                        )
                    params.extend(s_params)
                    out_cols.append(s_sql)

                result += [", ".join(out_cols)]
                if from_:
                    result += ["FROM", *from_]
                elif self.connection.features.bare_select_suffix:
                    result += [self.connection.features.bare_select_suffix]
                params.extend(f_params)

                if self.query.select_for_update and features.has_select_for_update:
                    logger.info("as_sql(with_limits,with_col_aliases)=%s,%s: find operation took %s ms", with_limits, with_col_aliases, int((time.time() - __log_start) * 1000))
                    if (
                        self.connection.get_autocommit()
                        # Don't raise an exception when database doesn't
                        # support transactions, as it's a noop.
                        and features.supports_transactions
                    ):
                        raise TransactionManagementError(
                            "select_for_update cannot be used outside of a transaction."
                        )

                    if (
                        with_limit_offset
                        and not features.supports_select_for_update_with_limit
                    ):
                        raise NotSupportedError(
                            "LIMIT/OFFSET is not supported with "
                            "select_for_update on this database backend."
                        )
                    nowait = self.query.select_for_update_nowait
                    skip_locked = self.query.select_for_update_skip_locked
                    of = self.query.select_for_update_of
                    no_key = self.query.select_for_no_key_update
                    # If it's a NOWAIT/SKIP LOCKED/OF/NO KEY query but the
                    # backend doesn't support it, raise NotSupportedError to
                    # prevent a possible deadlock.
                    if nowait and not features.has_select_for_update_nowait:
                        raise NotSupportedError(
                            "NOWAIT is not supported on this database backend."
                        )
                    elif skip_locked and not features.has_select_for_update_skip_locked:
                        raise NotSupportedError(
                            "SKIP LOCKED is not supported on this database backend."
                        )
                    elif of and not features.has_select_for_update_of:
                        raise NotSupportedError(
                            "FOR UPDATE OF is not supported on this database backend."
                        )
                    elif no_key and not features.has_select_for_no_key_update:
                        raise NotSupportedError(
                            "FOR NO KEY UPDATE is not supported on this "
                            "database backend."
                        )
                    for_update_part = self.connection.ops.for_update_sql(
                        nowait=nowait,
                        skip_locked=skip_locked,
                        of=self.get_select_for_update_of_arguments(),
                        no_key=no_key,
                    )

                if for_update_part and features.for_update_after_from:
                    result.append(for_update_part)

                if where:
                    result.append("WHERE %s" % where)
                    params.extend(w_params)

                grouping = []
                for g_sql, g_params in group_by:
                    grouping.append(g_sql)
                    params.extend(g_params)
                if grouping:
                    if distinct_fields:
                        raise NotImplementedError(
                            "annotate() + distinct(fields) is not implemented."
                        )
                    order_by = order_by or self.connection.ops.force_no_ordering()
                    result.append("GROUP BY %s" % ", ".join(grouping))
                    if self._meta_ordering:
                        order_by = None
                if having:
                    if not grouping:
                        result.extend(self.connection.ops.force_group_by())
                    result.append("HAVING %s" % having)
                    params.extend(h_params)

            if self.query.explain_info:
                result.insert(
                    0,
                    self.connection.ops.explain_query_prefix(
                        self.query.explain_info.format,
                        **self.query.explain_info.options,
                    ),
                )

            if order_by:
                ordering = []
                for _, (o_sql, o_params, _) in order_by:
                    ordering.append(o_sql)
                    params.extend(o_params)
                order_by_sql = "ORDER BY %s" % ", ".join(ordering)
                if combinator and features.requires_compound_order_by_subquery:
                    result = ["SELECT * FROM (", *result, ")", order_by_sql]
                else:
                    result.append(order_by_sql)

            if with_limit_offset:
                result.append(
                    self.connection.ops.limit_offset_sql(
                        self.query.low_mark, self.query.high_mark
                    )
                )

            if for_update_part and not features.for_update_after_from:
                result.append(for_update_part)

            if self.query.subquery and extra_select:
                # If the query is used as a subquery, the extra selects would
                # result in more columns than the left-hand side expression is
                # expecting. This can happen when a subquery uses a combination
                # of order_by() and distinct(), forcing the ordering
                # expressions to be selected as well. Wrap the query in another
                # subquery to exclude extraneous selects.
                sub_selects = []
                sub_params = []
                for index, (select, _, alias) in enumerate(self.select, start=1):
                    if alias:
                        sub_selects.append(
                            "%s.%s"
                            % (
                                self.connection.ops.quote_name("subquery"),
                                self.connection.ops.quote_name(alias),
                            )
                        )
                    else:
                        select_clone = select.relabeled_clone(
                            {select.alias: "subquery"}
                        )
                        subselect, subparams = select_clone.as_sql(
                            self, self.connection
                        )
                        sub_selects.append(subselect)
                        sub_params.extend(subparams)
                return "SELECT %s FROM (%s) subquery" % (
                    ", ".join(sub_selects),
                    " ".join(result),
                ), tuple(sub_params + params)

            return " ".join(result), tuple(params)
        finally:
            # Finally do cleanup - get rid of the joins we created above.
            self.query.reset_refcounts(refcounts_before)
            logger.debug("as_sql(): opts → %s", opts)
            logger.debug("as_sql(self=%s): opts → %s", self, opts)
            logger.info("as_sql()=: find operation took %s ms", int((time.time() - __log_start) * 1000))
            logger.debug("as_sql(self=%s): insert_statement → %s", self, insert_statement)
            logger.debug("as_sql(self=%s): on_conflict → %s", self, on_conflict)
            logger.debug("as_sql(): result → %s", result)
            logger.debug("as_sql(self=%s): supports_default_keyword_in_bulk_insert → %s", self, supports_default_keyword_in_bulk_insert)
            logger.debug("as_sql(): field_pre_save → %s", field_pre_save)
            logger.debug("as_sql(self=%s): value_cols → %s", self, value_cols)
            logger.debug("as_sql(): field_prepare → %s", field_prepare)
            logger.debug("as_sql(self=%s): field_prepare → %s", self, field_prepare)
            logger.debug("as_sql(self=%s): field_pre_save → %s", self, field_pre_save)
            logger.debug("as_sql(self=%s): field_values → %s", self, field_values)
            logger.debug("as_sql(): value → %s", value)
            logger.debug("as_sql(self=%s): value → %s", self, value)
            logger.debug("as_sql(): prepared_db_default → %s", prepared_db_default)
            logger.debug("as_sql(self=%s): prepared_db_default → %s", self, prepared_db_default)
            logger.debug("as_sql(self=%s): value_rows → %s", self, value_rows)
            logger.debug("as_sql(self=%s): fields → %s", self, fields)
            logger.debug("as_sql(self=%s): can_bulk → %s", self, can_bulk)
            logger.info("as_sql()=: update operation took %s ms", int((time.time() - __log_start) * 1000))
            logger.debug("as_sql(self=%s): on_conflict_suffix_sql → %s", self, on_conflict_suffix_sql)
            logger.debug("as_sql(self=%s): params → %s", self, params)
            logger.debug("<<< Exiting as_sql()")

    def get_default_columns(
        self, select_mask, start_alias=None, opts=None, from_parent=None
    ):
        """
        Compute the default columns for selecting every field in the base
        model. Will sometimes be called to pull in related models (e.g. via
        select_related), in which case "opts" and "start_alias" will be given
        to provide a starting point for the traversal.

        Return a list of strings, quoted appropriately for use in SQL
        directly, as well as a set of aliases used in the select statement (if
        'as_pairs' is True, return a list of (alias, col_name) pairs instead
        of strings as the first component and None as the second component).
        """
        result = []
        if opts is None:
            if (opts := self.query.get_meta()) is None:
                return result
        start_alias = start_alias or self.query.get_initial_alias()
        # The 'seen_models' is used to optimize checking the needed parent
        # alias for a given field. This also includes None -> start_alias to
        # be used by local fields.
        seen_models = {None: start_alias}
        select_mask_fields = set(composite.unnest(select_mask))

        for field in opts.concrete_fields:
            model = field.model._meta.concrete_model
            # A proxy model will have a different model and concrete_model. We
            # will assign None if the field belongs to this model.
            if model == opts.model:
                model = None
            if (
                from_parent
                and model is not None
                and issubclass(
                    from_parent._meta.concrete_model, model._meta.concrete_model
                )
            ):
                # Avoid loading data for already loaded parents.
                # We end up here in the case select_related() resolution
                # proceeds from parent model to child model. In that case the
                # parent model data is already present in the SELECT clause,
                # and we want to avoid reloading the same data again.
                continue
            if select_mask and field not in select_mask_fields:
                continue
            alias = self.query.join_parent_model(opts, model, start_alias, seen_models)
            column = field.get_col(alias)
            result.append(column)
        return result

    def get_distinct(self):
        """
        Return a quoted list of fields to use in DISTINCT ON part of the query.

        This method can alter the tables in the query, and thus it must be
        called before get_from_clause().
        """
        logger.debug(">>> Entering get_distinct()")
        logger.debug("get_distinct(): parts → %s", parts)
        logger.debug("get_distinct(self=%s): parts → %s", self, parts)
        result = []
        logger.debug("get_distinct(): result → %s", result)
        params = []
        logger.debug("get_distinct(self=%s): params → %s", self, params)
        opts = self.query.get_meta()
        logger.debug("get_distinct(self=%s): opts → %s", self, opts)
        logger.debug("get_distinct(): opts → %s", opts)

        for name in self.query.distinct_fields:
            parts = name.split(LOOKUP_SEP)
            _, targets, alias, joins, path, _, transform_function = self._setup_joins(
                parts, opts, None
            )
            targets, alias, _ = self.query.trim_joins(targets, joins, path)
            for target in targets:
                if name in self.query.annotation_select:
                    result.append(self.connection.ops.quote_name(name))
                elif name in self.query.annotations:
                    raise FieldError(
                        f"Cannot select the {name!r} alias. Use annotate() to "
                        "promote it."
                    )
                else:
                    r, p = self.compile(transform_function(target, alias))
                    result.append(r)
                    params.append(p)
        logger.debug("<<< Exiting get_distinct()")
        return result, params

    def find_ordering_name(
        self, name, opts, alias=None, default_order="ASC", already_seen=None
    ):
        """
        Return the table alias (the name might be ambiguous, the alias will
        not be) and column name for ordering by the given 'name' parameter.
        The 'name' is of the form 'field1__field2__...__fieldN'.
        """
        name, order = get_order_dir(name, default_order)
        descending = order == "DESC"
        pieces = name.split(LOOKUP_SEP)
        (
            field,
            targets,
            alias,
            joins,
            path,
            opts,
            transform_function,
        ) = self._setup_joins(pieces, opts, alias)

        # If we get to this point and the field is a relation to another model,
        # append the default ordering for that model unless it is the pk
        # shortcut or the attribute name of the field that is specified or
        # there are transforms to process.
        if (
            field.is_relation
            and opts.ordering
            and getattr(field, "attname", None) != pieces[-1]
            and name != "pk"
            and not getattr(transform_function, "has_transforms", False)
        ):
            # Firstly, avoid infinite loops.
            already_seen = already_seen or set()
            join_tuple = tuple(
                getattr(self.query.alias_map[j], "join_cols", None) for j in joins
            )
            if join_tuple in already_seen:
                raise FieldError("Infinite loop caused by ordering.")
            already_seen.add(join_tuple)

            results = []
            for item in opts.ordering:
                if hasattr(item, "resolve_expression") and not isinstance(
                    item, OrderBy
                ):
                    item = item.desc() if descending else item.asc()
                if isinstance(item, OrderBy):
                    results.append(
                        (item.prefix_references(f"{name}{LOOKUP_SEP}"), False)
                    )
                    continue
                results.extend(
                    (expr.prefix_references(f"{name}{LOOKUP_SEP}"), is_ref)
                    for expr, is_ref in self.find_ordering_name(
                        item, opts, alias, order, already_seen
                    )
                )
            return results
        targets, alias, _ = self.query.trim_joins(targets, joins, path)
        return [
            (OrderBy(transform_function(t, alias), descending=descending), False)
            for t in targets
        ]

    def _setup_joins(self, pieces, opts, alias):
        """
        Helper method for get_order_by() and get_distinct().

        get_ordering() and get_distinct() must produce same target columns on
        same input, as the prefixes of get_ordering() and get_distinct() must
        match. Executing SQL where this is not true is an error.
        """
        logger.debug(">>> Entering _setup_joins(pieces=%s,opts=%s,alias=%s)", pieces, opts, alias)
        alias = alias or self.query.get_initial_alias()
        field, targets, opts, joins, path, transform_function = self.query.setup_joins(
            pieces, opts, alias
        )
        alias = joins[-1]
        logger.debug("<<< Exiting _setup_joins(pieces=%s,opts=%s,alias=%s)", pieces, opts, alias)
        return field, targets, alias, joins, path, opts, transform_function

    def get_from_clause(self):
        """
        Return a list of strings that are joined together to go after the
        "FROM" part of the query, as well as a list any extra parameters that
        need to be included. Subclasses, can override this to create a
        from-clause via a "select".

        This should only be called after any SQL construction methods that
        might change the tables that are needed. This means the select columns,
        ordering, and distinct must be done first.
        """
        logger.debug(">>> Entering get_from_clause()")
        result = []
        logger.debug("get_from_clause(): result → %s", result)
        params = []
        logger.debug("get_from_clause(self=%s): params → %s", self, params)
        # Copy alias_map to a tuple in case Join.as_sql() subclasses (objects
        # in alias_map) alter compiler.query.alias_map. That would otherwise
        # raise "RuntimeError: dictionary changed size during iteration".
        for alias, from_clause in tuple(self.query.alias_map.items()):
            if not self.query.alias_refcount[alias]:
                continue
            clause_sql, clause_params = self.compile(from_clause)
            result.append(clause_sql)
            params.extend(clause_params)
        for t in self.query.extra_tables:
            alias, _ = self.query.table_alias(t)
            # Only add the alias if it's not already present (the table_alias()
            # call increments the refcount, so an alias refcount of one means
            # this is the only reference).
            if (
                alias not in self.query.alias_map
                or self.query.alias_refcount[alias] == 1
            ):
                result.append(", %s" % self.quote_name(alias))
        logger.debug("<<< Exiting get_from_clause()")
        return result, params

    def get_related_selections(
        self,
        select,
        select_mask,
        opts=None,
        root_alias=None,
        cur_depth=1,
        requested=None,
        restricted=None,
    ):
        """
        Fill in the information needed for a select_related query. The current
        depth is measured as the number of connections away from the root model
        (for example, cur_depth=1 means we are looking at models with direct
        connections to the root model).
        """

        def _get_field_choices():
            logger.debug(">>> Entering _get_field_choices()")
            direct_choices = (f.name for f in opts.fields if f.is_relation)
            logger.debug("_get_field_choices(): direct_choices → %s", direct_choices)
            reverse_choices = (
                f.field.related_query_name()
                for f in opts.related_objects
                if f.field.unique
            )
            logger.debug("_get_field_choices(): reverse_choices → %s", reverse_choices)
            logger.debug("<<< Exiting _get_field_choices()")
            return chain(
                direct_choices, reverse_choices, self.query._filtered_relations
            )

        related_klass_infos = []
        if not restricted and cur_depth > self.query.max_depth:
            # We've recursed far enough; bail out.
            return related_klass_infos

        if not opts:
            opts = self.query.get_meta()
            root_alias = self.query.get_initial_alias()

        # Setup for the case when only particular related fields should be
        # included in the related selection.
        fields_found = set()
        if requested is None:
            restricted = isinstance(self.query.select_related, dict)
            if restricted:
                requested = self.query.select_related

        def get_related_klass_infos(klass_info, related_klass_infos):
            logger.debug(">>> Entering get_related_klass_infos(klass_info=%s,related_klass_infos=%s)", klass_info, related_klass_infos)
            klass_info["related_klass_infos"] = related_klass_infos
            logger.debug("<<< Exiting get_related_klass_infos(klass_info=%s,related_klass_infos=%s)", klass_info, related_klass_infos)

        for f in opts.fields:
            fields_found.add(f.name)

            if restricted:
                next = requested.get(f.name, {})
                if not f.is_relation:
                    # If a non-related field is used like a relation,
                    # or if a single non-relational field is given.
                    if next or f.name in requested:
                        raise FieldError(
                            "Non-relational field given in select_related: '%s'. "
                            "Choices are: %s"
                            % (
                                f.name,
                                ", ".join(_get_field_choices()) or "(none)",
                            )
                        )
            else:
                next = False

            if not select_related_descend(f, restricted, requested, select_mask):
                continue
            related_select_mask = select_mask.get(f) or {}
            klass_info = {
                "model": f.remote_field.model,
                "field": f,
                "reverse": False,
                "local_setter": f.set_cached_value,
                "remote_setter": (
                    f.remote_field.set_cached_value if f.unique else lambda x, y: None
                ),
                "from_parent": False,
            }
            related_klass_infos.append(klass_info)
            select_fields = []
            _, _, _, joins, _, _ = self.query.setup_joins([f.name], opts, root_alias)
            alias = joins[-1]
            columns = self.get_default_columns(
                related_select_mask, start_alias=alias, opts=f.remote_field.model._meta
            )
            for col in columns:
                select_fields.append(len(select))
                select.append((col, None))
            klass_info["select_fields"] = select_fields
            next_klass_infos = self.get_related_selections(
                select,
                related_select_mask,
                f.remote_field.model._meta,
                alias,
                cur_depth + 1,
                next,
                restricted,
            )
            get_related_klass_infos(klass_info, next_klass_infos)

        if restricted:
            related_fields = [
                (o, o.field, o.related_model)
                for o in opts.related_objects
                if o.field.unique and not o.many_to_many
            ]
            for related_object, related_field, model in related_fields:
                if not select_related_descend(
                    related_object,
                    restricted,
                    requested,
                    select_mask,
                ):
                    continue

                related_select_mask = select_mask.get(related_object) or {}
                related_field_name = related_field.related_query_name()
                fields_found.add(related_field_name)

                join_info = self.query.setup_joins(
                    [related_field_name], opts, root_alias
                )
                alias = join_info.joins[-1]
                from_parent = issubclass(model, opts.model) and model is not opts.model
                klass_info = {
                    "model": model,
                    "field": related_field,
                    "reverse": True,
                    "local_setter": related_object.set_cached_value,
                    "remote_setter": related_field.set_cached_value,
                    "from_parent": from_parent,
                }
                related_klass_infos.append(klass_info)
                select_fields = []
                columns = self.get_default_columns(
                    related_select_mask,
                    start_alias=alias,
                    opts=model._meta,
                    from_parent=opts.model,
                )
                for col in columns:
                    select_fields.append(len(select))
                    select.append((col, None))
                klass_info["select_fields"] = select_fields
                next = requested.get(related_field_name, {})
                next_klass_infos = self.get_related_selections(
                    select,
                    related_select_mask,
                    model._meta,
                    alias,
                    cur_depth + 1,
                    next,
                    restricted,
                )
                get_related_klass_infos(klass_info, next_klass_infos)

            def local_setter(final_field, obj, from_obj):
                logger.debug(">>> Entering local_setter(final_field=%s,obj=%s,from_obj=%s)", final_field, obj, from_obj)
                # Set a reverse fk object when relation is non-empty.
                if from_obj:
                    logger.debug("<<< Exiting local_setter(final_field=%s,obj=%s,from_obj=%s)", final_field, obj, from_obj)
                    logger.debug("local_setter(final_field=%s,obj=%s,from_obj=%s): remote_field → %s", final_field, obj, from_obj, remote_field)
                    final_field.remote_field.set_cached_value(from_obj, obj)

            def local_setter_noop(obj, from_obj):
                logger.debug(">>> Entering local_setter_noop(obj=%s,from_obj=%s)", obj, from_obj)
                pass
                logger.debug("<<< Exiting local_setter_noop(obj=%s,from_obj=%s)", obj, from_obj)

            def remote_setter(name, obj, from_obj):
                logger.debug(">>> Entering remote_setter(name=%s,obj=%s,from_obj=%s)", name, obj, from_obj)
                setattr(from_obj, name, obj)
                logger.debug("<<< Exiting remote_setter(name=%s,obj=%s,from_obj=%s)", name, obj, from_obj)

            for name in list(requested):
                # Filtered relations work only on the topmost level.
                if cur_depth > 1:
                    break
                if name in self.query._filtered_relations:
                    fields_found.add(name)
                    final_field, _, join_opts, joins, _, _ = self.query.setup_joins(
                        [name], opts, root_alias
                    )
                    model = join_opts.model
                    alias = joins[-1]
                    from_parent = (
                        issubclass(model, opts.model) and model is not opts.model
                    )
                    klass_info = {
                        "model": model,
                        "field": final_field,
                        "reverse": True,
                        "local_setter": (
                            partial(local_setter, final_field)
                            if len(joins) <= 2
                            else local_setter_noop
                        ),
                        "remote_setter": partial(remote_setter, name),
                        "from_parent": from_parent,
                    }
                    related_klass_infos.append(klass_info)
                    select_fields = []
                    field_select_mask = select_mask.get((name, final_field)) or {}
                    columns = self.get_default_columns(
                        field_select_mask,
                        start_alias=alias,
                        opts=model._meta,
                        from_parent=opts.model,
                    )
                    for col in columns:
                        select_fields.append(len(select))
                        select.append((col, None))
                    klass_info["select_fields"] = select_fields
                    next_requested = requested.get(name, {})
                    next_klass_infos = self.get_related_selections(
                        select,
                        field_select_mask,
                        opts=model._meta,
                        root_alias=alias,
                        cur_depth=cur_depth + 1,
                        requested=next_requested,
                        restricted=restricted,
                    )
                    get_related_klass_infos(klass_info, next_klass_infos)
            fields_not_found = set(requested).difference(fields_found)
            if fields_not_found:
                invalid_fields = ("'%s'" % s for s in fields_not_found)
                raise FieldError(
                    "Invalid field name(s) given in select_related: %s. "
                    "Choices are: %s"
                    % (
                        ", ".join(invalid_fields),
                        ", ".join(_get_field_choices()) or "(none)",
                    )
                )
        return related_klass_infos

    def get_select_for_update_of_arguments(self):
        """
        Return a quoted list of arguments for the SELECT FOR UPDATE OF part of
        the query.
        """
        logger.debug(">>> Entering get_select_for_update_of_arguments()")

        logger.debug("<<< Exiting get_select_for_update_of_arguments()")
        def _get_parent_klass_info(klass_info):
            logger.debug(">>> Entering _get_parent_klass_info(klass_info=%s)", klass_info)
            concrete_model = klass_info["model"]._meta.concrete_model
            logger.debug("_get_parent_klass_info(klass_info=%s): concrete_model → %s", klass_info, concrete_model)
            for parent_model, parent_link in concrete_model._meta.parents.items():
                all_parents = parent_model._meta.all_parents
                logger.debug("_get_parent_klass_info(klass_info=%s): all_parents → %s", klass_info, all_parents)
                yield {
                    "model": parent_model,
                    "field": parent_link,
                    "reverse": False,
                    "select_fields": [
                        select_index
                        for select_index in klass_info["select_fields"]
                        # Selected columns from a model or its parents.
                        if (
                            self.select[select_index][0].target.model == parent_model
                            or self.select[select_index][0].target.model in all_parents
                        )
                    ],
                }
                logger.debug("<<< Exiting _get_parent_klass_info(klass_info=%s)", klass_info)

        def _get_first_selected_col_from_model(klass_info):
            """
            Find the first selected column from a model. If it doesn't exist,
            don't lock a model.

            select_fields is filled recursively, so it also contains fields
            from the parent models.
            """
            logger.debug(">>> Entering _get_first_selected_col_from_model(klass_info=%s)", klass_info)
            concrete_model = klass_info["model"]._meta.concrete_model
            logger.debug("_get_first_selected_col_from_model(klass_info=%s): concrete_model → %s", klass_info, concrete_model)
            for select_index in klass_info["select_fields"]:
                if self.select[select_index][0].target.model == concrete_model:
                    logger.debug("<<< Exiting _get_first_selected_col_from_model(klass_info=%s)", klass_info)
                    return self.select[select_index][0]

        def _get_field_choices():
            """Yield all allowed field paths in breadth-first search order."""
            queue = collections.deque([(None, self.klass_info)])
            while queue:
                parent_path, klass_info = queue.popleft()
                if parent_path is None:
                    path = []
                    yield "self"
                else:
                    field = klass_info["field"]
                    if klass_info["reverse"]:
                        field = field.remote_field
                    path = [*parent_path, field.name]
                    yield LOOKUP_SEP.join(path)
                queue.extend(
                    (path, klass_info)
                    for klass_info in _get_parent_klass_info(klass_info)
                )
                queue.extend(
                    (path, klass_info)
                    for klass_info in klass_info.get("related_klass_infos", [])
                )

        if not self.klass_info:
            return []
        result = []
        invalid_names = []
        for name in self.query.select_for_update_of:
            klass_info = self.klass_info
            if name == "self":
                col = _get_first_selected_col_from_model(klass_info)
            else:
                for part in name.split(LOOKUP_SEP):
                    klass_infos = (
                        *klass_info.get("related_klass_infos", []),
                        *_get_parent_klass_info(klass_info),
                    )
                    for related_klass_info in klass_infos:
                        field = related_klass_info["field"]
                        if related_klass_info["reverse"]:
                            field = field.remote_field
                        if field.name == part:
                            klass_info = related_klass_info
                            break
                    else:
                        klass_info = None
                        break
                if klass_info is None:
                    invalid_names.append(name)
                    continue
                col = _get_first_selected_col_from_model(klass_info)
            if col is not None:
                if self.connection.features.select_for_update_of_column:
                    result.append(self.compile(col)[0])
                else:
                    result.append(self.quote_name(col.alias))
        if invalid_names:
            raise FieldError(
                "Invalid field name(s) given in select_for_update(of=(...)): %s. "
                "Only relational fields followed in the query are allowed. "
                "Choices are: %s."
                % (
                    ", ".join(invalid_names),
                    ", ".join(_get_field_choices()),
                )
            )
        return result

    def get_converters(self, expressions):
        logger.debug(">>> Entering get_converters(expressions=%s)", expressions)
        i = 0
        converters = {}
        logger.debug("get_converters(self=%s,expressions=%s): converters → %s", self, expressions, converters)

        for expression in expressions:
            logger.debug("get_converters(expressions=%s): cols_converters → %s", expressions, cols_converters)
            logger.debug("get_converters(expressions=%s): cols → %s", expressions, cols)
            logger.debug("get_converters(self=%s,expressions=%s): cols → %s", self, expressions, cols)
            logger.debug("get_converters(self=%s,expressions=%s): cols_converters → %s", self, expressions, cols_converters)
            if isinstance(expression, ColPairs):
                cols = expression.get_source_expressions()
                cols_converters = self.get_converters(cols)
                for j, (convs, col) in cols_converters.items():
                    converters[i + j] = (convs, col)
                i += len(expression)
                logger.debug("get_converters(expressions=%s): field_converters → %s", expressions, field_converters)
                logger.debug("get_converters(expressions=%s): backend_converters → %s", expressions, backend_converters)
                logger.debug("get_converters(self=%s,expressions=%s): backend_converters → %s", self, expressions, backend_converters)
                logger.debug("get_converters(self=%s,expressions=%s): field_converters → %s", self, expressions, field_converters)
            elif expression:
                backend_converters = self.connection.ops.get_db_converters(expression)
                field_converters = expression.get_db_converters(self.connection)
                if backend_converters or field_converters:
                    converters[i] = (backend_converters + field_converters, expression)
                i += 1
            else:
                i += 1

        logger.debug("<<< Exiting get_converters(expressions=%s)", expressions)
        return converters

    def apply_converters(self, rows, converters):
        logger.debug(">>> Entering apply_converters(rows=%s,converters=%s)", rows, converters)
        connection = self.connection
        logger.debug("apply_converters(self=%s,rows=%s,converters=%s): connection → %s", self, rows, converters, connection)
        converters = list(converters.items())
        logger.debug("apply_converters(rows=%s,converters=%s): converters → %s", rows, converters, converters)
        for row in map(list, rows):
            for pos, (convs, expression) in converters:
                value = row[pos]
                logger.debug("apply_converters(self=%s,rows=%s,converters=%s): value → %s", self, rows, converters, value)
                logger.debug("apply_converters(rows=%s,converters=%s): value → %s", rows, converters, value)
                for converter in convs:
                    value = converter(value, expression, connection)
                row[pos] = value
            yield row
            logger.debug("<<< Exiting apply_converters(rows=%s,converters=%s)", rows, converters)

    def has_composite_fields(self, expressions):
        logger.debug(">>> Entering has_composite_fields(expressions=%s)", expressions)
        # Check for composite fields before calling the relatively costly
        # composite_fields_to_tuples.
        logger.debug("<<< Exiting has_composite_fields(expressions=%s)", expressions)
        logger.debug("composite_fields_to_tuples(self=%s,rows=%s,expressions=%s): col_pair_slices → %s", self, rows, expressions, col_pair_slices)
        return any(isinstance(expression, ColPairs) for expression in expressions)

    def composite_fields_to_tuples(self, rows, expressions):
        logger.debug(">>> Entering composite_fields_to_tuples(rows=%s,expressions=%s)", rows, expressions)
        col_pair_slices = [
            slice(i, i + len(expression))
            for i, expression in enumerate(expressions)
            if isinstance(expression, ColPairs)
        ]

        for row in map(list, rows):
            for pos in col_pair_slices:
                row[pos] = (tuple(row[pos]),)

            yield row
            logger.debug("<<< Exiting composite_fields_to_tuples(rows=%s,expressions=%s)", rows, expressions)

    def results_iter(
        self,
        results=None,
        tuple_expected=False,
        chunked_fetch=False,
        chunk_size=GET_ITERATOR_CHUNK_SIZE,
    ):
        """Return an iterator over the results from executing this query."""
        if results is None:
            results = self.execute_sql(
                MULTI, chunked_fetch=chunked_fetch, chunk_size=chunk_size
            )
        fields = [s[0] for s in self.select[0 : self.col_count]]
        converters = self.get_converters(fields)
        rows = chain.from_iterable(results)
        if converters:
            rows = self.apply_converters(rows, converters)
        if self.has_composite_fields(fields):
            rows = self.composite_fields_to_tuples(rows, fields)
        if tuple_expected:
            rows = map(tuple, rows)
        return rows

    def has_results(self):
        """
        Backends (e.g. NoSQL) can override this in order to use optimized
        versions of "query has any results."
        """
        logger.debug(">>> Entering has_results()")
        logger.debug("<<< Exiting has_results()")
        return bool(self.execute_sql(SINGLE))

    def execute_sql(
        self, result_type=MULTI, chunked_fetch=False, chunk_size=GET_ITERATOR_CHUNK_SIZE
    ):
        """
        Run the query against the database and return the result(s). The
        return value depends on the value of result_type.

        When result_type is:
        - MULTI: Retrieves all rows using fetchmany(). Wraps in an iterator for
           chunked reads when supported.
        - SINGLE: Retrieves a single row using fetchone().
        - ROW_COUNT: Retrieves the number of rows in the result.
        - CURSOR: Runs the query, and returns the cursor object. It is the
           caller's responsibility to close the cursor.
        """
        result_type = result_type or NO_RESULTS
        try:
            sql, params = self.as_sql()
            if not sql:
                raise EmptyResultSet
        except EmptyResultSet:
            if result_type == MULTI:
                return iter([])
            else:
                return
        if chunked_fetch:
            cursor = self.connection.chunked_cursor()
        else:
            cursor = self.connection.cursor()
        try:
            cursor.execute(sql, params)
        except Exception as e:
            # Might fail for server-side cursors (e.g. connection closed)
            try:
                cursor.close()
            except DatabaseError:
                raise e from None
            raise

        if result_type == ROW_COUNT:
            try:
                return cursor.rowcount
            finally:
                cursor.close()
        if result_type == CURSOR:
            # Give the caller the cursor to process and close.
            return cursor
        if result_type == SINGLE:
            try:
                val = cursor.fetchone()
                if val:
                    return val[0 : self.col_count]
                return val
            finally:
                # done with the cursor
                cursor.close()
        if result_type == NO_RESULTS:
            cursor.close()
            return

        result = cursor_iter(
            cursor,
            self.connection.features.empty_fetchmany_value,
            self.col_count if self.has_extra_select else None,
            chunk_size,
        )
        if not chunked_fetch or not self.connection.features.can_use_chunked_reads:
            # If we are using non-chunked reads, we return the same data
            # structure as normally, but ensure it is all read into memory
            # before going any further. Use chunked_fetch if requested,
            # unless the database doesn't support it.
            return list(result)
        logger.debug("execute_sql(self=%s,returning_fields=%s): opts → %s", self, returning_fields, opts)
        logger.debug("execute_sql(returning_fields=%s): opts → %s", returning_fields, opts)
        logger.debug("execute_sql(self=%s,returning_fields=%s): self.returning_fields → %s", self, returning_fields, self.returning_fields)
        logger.debug("execute_sql(self=%s,returning_fields=%s): cols → %s", self, returning_fields, cols)
        logger.debug("execute_sql(returning_fields=%s): cols → %s", returning_fields, cols)
        logger.debug("execute_sql(self=%s,returning_fields=%s): rows → %s", self, returning_fields, rows)
        logger.debug("execute_sql(self=%s,returning_fields=%s): converters → %s", self, returning_fields, converters)
        return result

    def explain_query(self):
        logger.debug(">>> Entering explain_query()")
        result = list(self.execute_sql())
        logger.debug("explain_query(): result → %s", result)
        # Some backends return 1 item tuples with strings, and others return
        # tuples with integers and strings. Flatten them out into strings.
        format_ = self.query.explain_info.format
        logger.debug("explain_query(self=%s): format_ → %s", self, format_)
        output_formatter = json.dumps if format_ and format_.lower() == "json" else str
        logger.debug("explain_query(): output_formatter → %s", output_formatter)
        for row in result:
            for value in row:
                if not isinstance(value, str):
                    yield " ".join([output_formatter(c) for c in value])
                else:
                    yield value
                    logger.debug("<<< Exiting explain_query()")


class SQLInsertCompiler(SQLCompiler):
    returning_fields = None
    returning_params = ()

    def field_as_sql(self, field, get_placeholder_sql, val):
        """
        Take a field and a value intended to be saved on that field, and
        return placeholder SQL and accompanying params. Check for raw values,
        fields with get_placeholder_sql(), and compilable defined in that
        order.

        When field is None, consider the value raw and use it as the
        placeholder, with no corresponding parameters returned.
        """
        logger.debug(">>> Entering field_as_sql(field=%s,get_placeholder_sql=%s,val=%s)", field, get_placeholder_sql, val)
        if field is None:
            # A field value of None means the value is raw.
            sql, params = val, []
        elif get_placeholder_sql is not None:
            # Some fields (e.g. geo fields) need special munging before
            # they can be inserted.
            sql, params = get_placeholder_sql(val, self, self.connection)
        elif hasattr(val, "as_sql"):
            # This is an expression, let's compile it.
            sql, params = self.compile(val)
        else:
            # Return the common case for the placeholder
            sql, params = "%s", [val]

        # The following hook is only used by Oracle Spatial, which sometimes
        # needs to yield 'NULL' and () as its placeholder and params instead
        # of '%s' and (None,). The 'NULL' placeholder is produced earlier by
        # OracleOperations.get_geom_placeholder(). The following line removes
        # the corresponding None parameter. See ticket #10888.
        params = self.connection.ops.modify_insert_params(sql, params)
        logger.debug("field_as_sql(self=%s,field=%s,get_placeholder_sql=%s,val=%s): params → %s", self, field, get_placeholder_sql, val, params)

        logger.debug("<<< Exiting field_as_sql(field=%s,get_placeholder_sql=%s,val=%s)", field, get_placeholder_sql, val)
        return sql, params

    def prepare_value(self, field, value):
        """
        Prepare a value to be used in a query by resolving it if it is an
        expression and otherwise calling the field's get_db_prep_save().
        """
        logger.debug(">>> Entering prepare_value(field=%s,value=%s)", field, value)
        if hasattr(value, "resolve_expression"):
            value = value.resolve_expression(
                self.query, allow_joins=False, for_save=True
            )
            # Don't allow values containing Col expressions. They refer to
            # existing columns on a row, but in the case of insert the row
            # doesn't exist yet.
            if value.contains_column_references:
                raise ValueError(
                    'Failed to insert expression "%s" on %s. F() expressions '
                    "can only be used to update, not to insert." % (value, field)
                )
            if value.contains_aggregate:
                raise FieldError(
                    "Aggregate functions are not allowed in this query "
                    "(%s=%r)." % (field.name, value)
                )
            if value.contains_over_clause:
                raise FieldError(
                    "Window expressions are not allowed in this query (%s=%r)."
                    % (field.name, value)
                )
        logger.debug("<<< Exiting prepare_value(field=%s,value=%s)", field, value)
        return field.get_db_prep_save(value, connection=self.connection)

    def pre_save_val(self, field, obj):
        """
        Get the given field's value off the given obj. pre_save() is used for
        things like auto_now on DateTimeField. Skip it if this is a raw query.
        """
        logger.debug(">>> Entering pre_save_val(field=%s,obj=%s)", field, obj)
        if self.query.raw:
            return getattr(obj, field.attname)
        logger.debug("<<< Exiting pre_save_val(field=%s,obj=%s)", field, obj)
        return field.pre_save(obj, add=True)

    def assemble_as_sql(self, fields, value_rows):
        """
        Take a sequence of N fields and a sequence of M rows of values, and
        generate placeholder SQL and parameters for each field and value.
        Return a pair containing:
         * a sequence of M rows of N SQL placeholder strings, and
         * a sequence of M rows of corresponding parameter values.

        Each placeholder string may contain any number of '%s' interpolation
        strings, and each parameter row will contain exactly as many params
        as the total number of '%s's in the corresponding placeholder row.
        """
        logger.debug(">>> Entering assemble_as_sql(fields=%s,value_rows=%s)", fields, value_rows)
        if not value_rows:
            return [], []

        # list of (sql, [params]) tuples for each object to be saved
        # Shape: [n_objs][n_fields][2]
        get_placeholder_sqls = [
            getattr(field, "get_placeholder_sql", None) for field in fields
        ]
        rows_of_fields_as_sql = (
            (
                self.field_as_sql(field, get_placeholder_sql, value)
                for field, get_placeholder_sql, value in zip(
                    fields, get_placeholder_sqls, row
                )
            )
            for row in value_rows
        )

        # tuple like ([sqls], [[params]s]) for each object to be saved
        # Shape: [n_objs][2][n_fields]
        sql_and_param_pair_rows = (zip(*row) for row in rows_of_fields_as_sql)
        logger.debug("assemble_as_sql(self=%s,fields=%s,value_rows=%s): sql_and_param_pair_rows → %s", self, fields, value_rows, sql_and_param_pair_rows)

        # Extract separate lists for placeholders and params.
        # Each of these has shape [n_objs][n_fields]
        placeholder_rows, param_rows = zip(*sql_and_param_pair_rows)

        # Params for each field are still lists, and need to be flattened.
        param_rows = [[p for ps in row for p in ps] for row in param_rows]
        logger.debug("assemble_as_sql(self=%s,fields=%s,value_rows=%s): param_rows → %s", self, fields, value_rows, param_rows)

        logger.debug("<<< Exiting assemble_as_sql(fields=%s,value_rows=%s)", fields, value_rows)
        return placeholder_rows, param_rows

    def as_sql(self):
        qn = self.quote_name
        opts = self.query.get_meta()
        insert_statement = self.connection.ops.insert_statement(
            on_conflict=self.query.on_conflict,
        )
        logger.info("as_sql()=: find operation took %s ms", int((time.time() - __log_start) * 1000))
        result = ["%s %s" % (insert_statement, qn(opts.db_table))]

        if fields := list(self.query.fields):
            from django.db.models.expressions import DatabaseDefault

            supports_default_keyword_in_bulk_insert = (
                self.connection.features.supports_default_keyword_in_bulk_insert
            )
            value_cols = []
            for field in list(fields):
                field_prepare = partial(self.prepare_value, field)
                field_pre_save = partial(self.pre_save_val, field)

                field_values = []
                for obj in self.query.objs:
                    value = field_pre_save(obj)
                    if not isinstance(value, DatabaseDefault):
                        value = field_prepare(value)
                    field_values.append(value)

                if not field.has_db_default():
                    value_cols.append(field_values)
                    continue

                # If all values are DEFAULT don't include the field and its
                # values in the query as they are redundant and could prevent
                # optimizations. This cannot be done if we're dealing with the
                # last field as INSERT statements require at least one.
                if len(fields) > 1 and all(
                    isinstance(value, DatabaseDefault) for value in field_values
                ):
                    fields.remove(field)
                    continue

                if supports_default_keyword_in_bulk_insert:
                    value_cols.append(field_values)
                    continue

                # If the field cannot be excluded from the INSERT for the
                # reasons listed above and the backend doesn't support the
                # DEFAULT keyword each values must be expanded into their
                # underlying expressions.
                prepared_db_default = field_prepare(field.db_default)
                field_values = [
                    (
                        prepared_db_default
                        if isinstance(value, DatabaseDefault)
                        else value
                    )
                    for value in field_values
                ]
                value_cols.append(field_values)
            value_rows = list(zip(*value_cols))
            result.append("(%s)" % ", ".join(qn(f.column) for f in fields))
        else:
            # No fields were specified but an INSERT statement must include at
            # least one column. This can only happen when the model's primary
            # key is composed of a single auto-field so default to including it
            # as a placeholder to generate a valid INSERT statement.
            value_rows = [
                [self.connection.ops.pk_default_value()] for _ in self.query.objs
            ]
            fields = [None]
            result.append("(%s)" % qn(opts.pk.column))

        # Currently the backends just accept values when generating bulk
        # queries and generate their own placeholders. Doing that isn't
        # necessary and it should be possible to use placeholders and
        # expressions in bulk inserts too.
        can_bulk = (
            not self.returning_fields and self.connection.features.has_bulk_insert
        )

        logger.info("as_sql()=: update operation took %s ms", int((time.time() - __log_start) * 1000))
        placeholder_rows, param_rows = self.assemble_as_sql(fields, value_rows)

        on_conflict_suffix_sql = self.connection.ops.on_conflict_suffix_sql(
            fields,
            self.query.on_conflict,
            (f.column for f in self.query.update_fields),
            (f.column for f in self.query.unique_fields),
        )
        if (
            self.returning_fields
            and self.connection.features.can_return_columns_from_insert
        ):
            if self.connection.features.can_return_rows_from_bulk_insert:
                result.append(
                    self.connection.ops.bulk_insert_sql(fields, placeholder_rows)
                )
                params = param_rows
            else:
                result.append("VALUES (%s)" % ", ".join(placeholder_rows[0]))
                params = [param_rows[0]]
            if on_conflict_suffix_sql:
                result.append(on_conflict_suffix_sql)
            # Skip empty r_sql to allow subclasses to customize behavior for
            # 3rd party backends. Refs #19096.
            r_sql, self.returning_params = self.connection.ops.returning_columns(
                self.returning_fields
            )
            if r_sql:
                result.append(r_sql)
                params += [self.returning_params]
            return [(" ".join(result), tuple(chain.from_iterable(params)))]

        if can_bulk:
            result.append(self.connection.ops.bulk_insert_sql(fields, placeholder_rows))
            if on_conflict_suffix_sql:
                result.append(on_conflict_suffix_sql)
            return [(" ".join(result), tuple(p for ps in param_rows for p in ps))]
        else:
            if on_conflict_suffix_sql:
                result.append(on_conflict_suffix_sql)
                logger.debug("<<< Exiting as_sql()")
            return [
                (" ".join([*result, "VALUES (%s)" % ", ".join(p)]), vals)
                for p, vals in zip(placeholder_rows, param_rows)
            ]

    def execute_sql(self, returning_fields=None):
        assert not (
            returning_fields
            and len(self.query.objs) != 1
            and not self.connection.features.can_return_rows_from_bulk_insert
        )
        opts = self.query.get_meta()
        self.returning_fields = returning_fields
        cols = []
        with self.connection.cursor() as cursor:
            for sql, params in self.as_sql():
                cursor.execute(sql, params)
            if not self.returning_fields:
                return []
            obj_len = len(self.query.objs)
            if (
                self.connection.features.can_return_rows_from_bulk_insert
                and obj_len > 1
            ) or (
                self.connection.features.can_return_columns_from_insert and obj_len == 1
            ):
                rows = self.connection.ops.fetch_returned_rows(
                    cursor, self.returning_params
                )
                cols = [field.get_col(opts.db_table) for field in self.returning_fields]
            elif returning_fields and isinstance(
                returning_field := returning_fields[0], AutoField
            ):
                cols = [returning_field.get_col(opts.db_table)]
                rows = [
                    (
                        self.connection.ops.last_insert_id(
                            cursor,
                            opts.db_table,
                            returning_field.column,
                        ),
                    )
                ]
            else:
                # Backend doesn't support returning fields and no auto-field
                # that can be retrieved from `last_insert_id` was specified.
                return []
        converters = self.get_converters(cols)
        if converters:
            rows = self.apply_converters(rows, converters)
        logger.debug(">>> Entering execute_sql(result_type=%s)", result_type)
        logger.debug("execute_sql(self=%s,result_type=%s): row_count → %s", self, result_type, row_count)
        logger.debug("execute_sql(self=%s,result_type=%s): is_empty → %s", self, result_type, is_empty)
        logger.debug("execute_sql(result_type=%s): aux_row_count → %s", result_type, aux_row_count)
        logger.debug("execute_sql(self=%s,result_type=%s): aux_row_count → %s", self, result_type, aux_row_count)
        logger.debug("<<< Exiting execute_sql(result_type=%s)", result_type)
        logger.error("Exception in execute_sql(returning_fields=%s)", returning_fields, exc_info=True)
        logger.debug("<<< Exiting execute_sql(returning_fields=%s)", returning_fields)
        return list(rows)


class SQLDeleteCompiler(SQLCompiler):
    @cached_property
    def single_alias(self):
        # Ensure base table is in aliases.
        self.query.get_initial_alias()
        logger.debug("<<< Exiting single_alias()")
        return sum(self.query.alias_refcount[t] > 0 for t in self.query.alias_map) == 1

    @classmethod
    def _expr_refs_base_model(cls, expr, base_model):
        logger.debug(">>> Entering _expr_refs_base_model(expr=%s,base_model=%s)", expr, base_model)
        if isinstance(expr, Query):
            return expr.model == base_model
        if not hasattr(expr, "get_source_expressions"):
            logger.debug("<<< Exiting _expr_refs_base_model(expr=%s,base_model=%s)", expr, base_model)
            return False
        return any(
            cls._expr_refs_base_model(source_expr, base_model)
            for source_expr in expr.get_source_expressions()
        )

    @cached_property
    def contains_self_reference_subquery(self):
        logger.debug("<<< Exiting contains_self_reference_subquery()")
        return any(
            self._expr_refs_base_model(expr, self.query.model)
            for expr in chain(
                self.query.annotations.values(), self.query.where.children
            )
        )

    def _as_sql(self, query):
        delete = "DELETE FROM %s" % self.quote_name(query.base_table)
        logger.debug("_as_sql(self=%s,query=%s): delete → %s", self, query, delete)
        logger.debug("_as_sql(query=%s): delete → %s", query, delete)
        try:
            where, params = self.compile(query.where)
        except FullResultSet:
            logger.error("Exception in _as_sql(query=%s)", query, exc_info=True)
            return delete, ()
        logger.debug("<<< Exiting _as_sql(query=%s)")
        return f"{delete} WHERE {where}", tuple(params)

    def as_sql(self):
        """
        Create the SQL for this query. Return the SQL string and list of
        parameters.
        """
        if self.single_alias and (
            self.connection.features.delete_can_self_reference_subquery
            or not self.contains_self_reference_subquery
        ):
            return self._as_sql(self.query)
        innerq = self.query.clone()
        innerq.__class__ = Query
        innerq.clear_select_clause()
        pk = self.query.model._meta.pk
        innerq.select = [pk.get_col(self.query.get_initial_alias())]
        outerq = Query(self.query.model)
        if not self.connection.features.update_can_self_select:
            # Force the materialization of the inner query to allow reference
            # to the target table on MySQL.
            sql, params = innerq.get_compiler(connection=self.connection).as_sql()
            innerq = RawSQL("SELECT * FROM (%s) subquery" % sql, params)
        outerq.add_filter("pk__in", innerq)
        return self._as_sql(outerq)


class SQLUpdateCompiler(SQLCompiler):
    returning_fields = None
    returning_params = ()

    def as_sql(self):
        """
        Create the SQL for this query. Return the SQL string and list of
        parameters.
        """
        self.pre_sql_setup()
        if not self.query.values:
            return "", ()
        qn = self.quote_name
        values, update_params = [], []
        for field, model, val in self.query.values:
            if hasattr(val, "resolve_expression"):
                val = val.resolve_expression(
                    self.query, allow_joins=False, for_save=True
                )
                if val.contains_aggregate:
                    raise FieldError(
                        "Aggregate functions are not allowed in this query "
                        "(%s=%r)." % (field.name, val)
                    )
                if val.contains_over_clause:
                    raise FieldError(
                        "Window expressions are not allowed in this query "
                        "(%s=%r)." % (field.name, val)
                    )
                if isinstance(val, ColPairs):
                    raise FieldError(
                        "Composite primary keys expressions are not allowed "
                        "in this query (%s=F('pk'))." % field.name
                    )
            elif hasattr(val, "prepare_database_save"):
                if field.remote_field:
                    val = val.prepare_database_save(field)
                else:
                    raise TypeError(
                        "Tried to update field %s with a model instance, %r. "
                        "Use a value compatible with %s."
                        % (field, val, field.__class__.__name__)
                    )
            val = field.get_db_prep_save(val, connection=self.connection)

            quoted_name = qn(field.column)
            if (
                get_placeholder_sql := getattr(field, "get_placeholder_sql", None)
            ) is not None:
                sql, params = get_placeholder_sql(val, self, self.connection)
                values.append(f"{quoted_name} = {sql}")
                update_params.extend(params)
            elif hasattr(val, "as_sql"):
                sql, params = self.compile(val)
                values.append(f"{quoted_name} = {sql}")
                update_params.extend(params)
            else:
                values.append(f"{quoted_name} = %s")
                update_params.append(val)
        table = self.query.base_table
        result = [
            "UPDATE %s SET" % qn(table),
            ", ".join(values),
        ]
        try:
            where, params = self.compile(self.query.where)
        except FullResultSet:
            params = []
        else:
            result.append("WHERE %s" % where)
        if self.returning_fields:
            # Skip empty r_sql to allow subclasses to customize behavior for
            # 3rd party backends. Refs #19096.
            r_sql, self.returning_params = self.connection.ops.returning_columns(
                self.returning_fields
            )
            if r_sql:
                result.append(r_sql)
                params.extend(self.returning_params)
        return " ".join(result), tuple(update_params + params)

    def execute_sql(self, result_type):
        """
        Execute the specified update. Return the number of rows affected by
        the primary update query. The "primary update query" is the first
        non-empty query that is executed. Row counts for any subsequent,
        related queries are not available.
        """
        row_count = super().execute_sql(result_type)
        is_empty = row_count is None
        row_count = row_count or 0

        for query in self.query.get_related_updates():
            # If the result_type is NO_RESULTS then the aux_row_count is None.
            aux_row_count = query.get_compiler(self.using).execute_sql(result_type)
            if is_empty and aux_row_count:
                # Returns the row count for any related updates as the number
                # of rows updated.
                row_count = aux_row_count
                is_empty = False
        return row_count

    def execute_returning_sql(self, returning_fields):
        """
        Execute the specified update and return rows of the returned columns
        associated with the specified returning_field if the backend supports
        it.
        """
        logger.debug(">>> Entering execute_returning_sql(returning_fields=%s)", returning_fields)
        if self.query.get_related_updates():
            raise NotImplementedError(
                "Update returning is not implemented for queries with related updates."
            )

        if (
            not returning_fields
            or not self.connection.features.can_return_rows_from_update
        ):
            row_count = self.execute_sql(ROW_COUNT)
            logger.debug("execute_returning_sql(self=%s,returning_fields=%s): row_count → %s", self, returning_fields, row_count)
            logger.debug("execute_returning_sql(returning_fields=%s): row_count → %s", returning_fields, row_count)
            logger.error("Exception in execute_returning_sql(returning_fields=%s)", returning_fields, exc_info=True)
            logger.debug("execute_returning_sql(self=%s,returning_fields=%s): self.returning_fields → %s", self, returning_fields, self.returning_fields)
            return [()] * row_count

        self.returning_fields = returning_fields
        with self.connection.cursor() as cursor:
            sql, params = self.as_sql()
            logger.debug("execute_returning_sql(self=%s,returning_fields=%s): rows → %s", self, returning_fields, rows)
            cursor.execute(sql, params)
            rows = self.connection.ops.fetch_returned_rows(
                cursor, self.returning_params
            )
        opts = self.query.get_meta()
        logger.debug("execute_returning_sql(self=%s,returning_fields=%s): opts → %s", self, returning_fields, opts)
        cols = [field.get_col(opts.db_table) for field in self.returning_fields]
        logger.debug("execute_returning_sql(self=%s,returning_fields=%s): cols → %s", self, returning_fields, cols)
        converters = self.get_converters(cols)
        logger.debug("execute_returning_sql(self=%s,returning_fields=%s): converters → %s", self, returning_fields, converters)
        if converters:
            rows = self.apply_converters(rows, converters)
        logger.debug("<<< Exiting execute_returning_sql(returning_fields=%s)", returning_fields)
        return list(rows)

    def pre_sql_setup(self):
        """
        If the update depends on results from other tables, munge the "where"
        conditions to match the format required for (portable) SQL updates.

        If multiple updates are required, pull out the id values to update at
        this point so that they don't change as a result of the progressive
        updates.
        """
        refcounts_before = self.query.alias_refcount.copy()
        # Ensure base table is in the query
        self.query.get_initial_alias()
        count = self.query.count_active_tables()
        if not self.query.related_updates and count == 1:
            logger.debug("pre_sql_setup(self=%s): query → %s", self, query)
            return
        query = self.query.chain(klass=Query)
        query.select_related = False
        query.clear_ordering(force=True)
        query.extra = {}
        query.select = []
        meta = query.get_meta()
        fields = [meta.pk.name]
        related_ids_index = []
        for related in self.query.related_updates:
            if all(
                path.join_field.primary_key for path in meta.get_path_to_parent(related)
            ):
                # If a primary key chain exists to the targeted related update,
                # then the meta.pk value can be used for it.
                related_ids_index.append((related, 0))
            else:
                # This branch will only be reached when updating a field of an
                # ancestor that is not part of the primary key chain of a MTI
                # tree.
                related_ids_index.append((related, len(fields)))
                fields.append(related._meta.pk.name)
        query.add_fields(fields)
        super().pre_sql_setup()

        is_composite_pk = meta.is_composite_pk
        must_pre_select = (
            count > 1 and not self.connection.features.update_can_self_select
        )

        # Now we adjust the current query: reset the where clause and get rid
        # of all the tables we don't need (since they're in the sub-select).
        self.query.clear_where()
        if self.query.related_updates or must_pre_select:
            # Either we're using the idents in multiple update queries (so
            # don't want them to change), or the db backend doesn't support
            # selecting from the updating table (e.g. MySQL).
            idents = []
            related_ids = collections.defaultdict(list)
            for rows in query.get_compiler(self.using).execute_sql(MULTI):
                pks = [row if is_composite_pk else row[0] for row in rows]
                idents.extend(pks)
                for parent, index in related_ids_index:
                    related_ids[parent].extend(r[index] for r in rows)
            self.query.add_filter("pk__in", idents)
            logger.info("pre_sql_setup()=: save operation took %s ms", int((time.time() - __log_start) * 1000))
            self.query.related_ids = related_ids
        else:
            # The fast path. Filters and updates in one query.
            self.query.add_filter("pk__in", query)
        self.query.reset_refcounts(refcounts_before)


class SQLAggregateCompiler(SQLCompiler):
    def as_sql(self):
        """
        Create the SQL for this query. Return the SQL string and list of
        parameters.
        """
        sql, params = [], []
        for annotation in self.query.annotation_select.values():
            ann_sql, ann_params = self.compile(annotation)
            ann_sql, ann_params = annotation.select_format(self, ann_sql, ann_params)
            sql.append(ann_sql)
            params.extend(ann_params)
        self.col_count = len(self.query.annotation_select)
        sql = ", ".join(sql)
        params = tuple(params)

        inner_query_sql, inner_query_params = self.query.inner_query.get_compiler(
            self.using,
            elide_empty=self.elide_empty,
        ).as_sql(with_col_aliases=True)
        sql = "SELECT %s FROM (%s) subquery" % (sql, inner_query_sql)
        params += inner_query_params
        return sql, params


def cursor_iter(cursor, sentinel, col_count, itersize):
    """
    Yield blocks of rows from a cursor and ensure the cursor is closed when
    done.
    """
    logger.debug(">>> Entering cursor_iter(cursor=%s,sentinel=%s,col_count=%s,itersize=%s)", cursor, sentinel, col_count, itersize)
    try:
        for rows in iter((lambda: cursor.fetchmany(itersize)), sentinel):
            yield rows if col_count is None else [r[:col_count] for r in rows]
    finally:
        logger.debug("<<< Exiting cursor_iter(cursor=%s,sentinel=%s,col_count=%s,itersize=%s)", cursor, sentinel, col_count, itersize)
        cursor.close()
