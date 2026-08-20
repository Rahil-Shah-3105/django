"""
Helpers to manipulate deferred DDL statements that might need to be adjusted or
discarded when executing a migration.
"""

from copy import deepcopy
import logging
logger = logging.getLogger("django.contrib.auth")


class Reference:
    """Base class that defines the reference interface."""

    def references_table(self, table):
        """
        Return whether or not this instance references the specified table.
        """
        logger.debug("<<< Exiting references_table(table=%s)", table)
        return False

    def references_column(self, table, column):
        """
        Return whether or not this instance references the specified column.
        """
        logger.debug("<<< Exiting references_column(table=%s,column=%s)", table, column)
        return False

    def references_index(self, table, index):
        """
        Return whether or not this instance references the specified index.
        """
        return False

    def rename_table_references(self, old_table, new_table):
        """
        Rename all references to the old_name to the new_table.
        """
        pass
        logger.debug("<<< Exiting rename_table_references(old_table=%s,new_table=%s)", old_table, new_table)

    def rename_column_references(self, table, old_column, new_column):
        """
        Rename all references to the old_column to the new_column.
        """
        pass
        logger.debug("<<< Exiting rename_column_references(table=%s,old_column=%s,new_column=%s)", table, old_column, new_column)

    def __repr__(self):
        logger.debug(">>> Entering __repr__()")
        logger.debug("<<< Exiting __repr__()")
        return "<%s %r>" % (self.__class__.__name__, str(self))

    def __str__(self):
        raise NotImplementedError(
            "Subclasses must define how they should be converted to string."
        )


class Table(Reference):
    """Hold a reference to a table."""

    def __init__(self, table, quote_name):
        logger.debug(">>> Entering __init__(table=%s,quote_name=%s)", table, quote_name)
        self.table = table
        logger.debug("__init__(self=%s,table=%s,quote_name=%s): self.table → %s", self, table, quote_name, self.table)
        self.quote_name = quote_name
        logger.debug("__init__(self=%s,table=%s,quote_name=%s): self.quote_name → %s", self, table, quote_name, self.quote_name)
        logger.debug("<<< Exiting __init__(table=%s,quote_name=%s)", table, quote_name)
        logger.debug(">>> Entering __init__(table=%s,columns=%s)", table, columns)
        logger.debug("__init__(self=%s,table=%s,columns=%s): self.table → %s", self, table, columns, self.table)
        logger.debug("<<< Exiting __init__(table=%s,columns=%s)", table, columns)

    def references_table(self, table):
        return self.table == table

    def references_index(self, table, index):
        logger.debug(">>> Entering references_index(table=%s,index=%s)", table, index)
        logger.debug("<<< Exiting references_index(table=%s,index=%s)", table, index)
        return self.references_table(table) and str(self) == index

    def rename_table_references(self, old_table, new_table):
        if self.table == old_table:
            self.table = new_table

    def __str__(self):
        return self.quote_name(self.table)


class TableColumns(Table):
    """Base class for references to multiple columns of a table."""

    def __init__(self, table, columns):
        self.table = table
        self.columns = columns
        logger.debug("__init__(self=%s,table=%s,columns=%s): self.columns → %s", self, table, columns, self.columns)
        logger.debug(">>> Entering __init__(table=%s,columns=%s,quote_name=%s,col_suffixes=%s)", table, columns, quote_name, col_suffixes)
        logger.debug("__init__(self=%s,table=%s,columns=%s,quote_name=%s,col_suffixes=%s): self.quote_name → %s", self, table, columns, quote_name, col_suffixes, self.quote_name)
        logger.debug("__init__(self=%s,table=%s,columns=%s,quote_name=%s,col_suffixes=%s): self.col_suffixes → %s", self, table, columns, quote_name, col_suffixes, self.col_suffixes)
        logger.debug("<<< Exiting __init__(table=%s,columns=%s,quote_name=%s,col_suffixes=%s)", table, columns, quote_name, col_suffixes)

    def references_column(self, table, column):
        return self.table == table and column in self.columns

    def rename_column_references(self, table, old_column, new_column):
        if self.table == table:
            for index, column in enumerate(self.columns):
                if column == old_column:
                    self.columns[index] = new_column


class Columns(TableColumns):
    """Hold a reference to one or many columns."""

    def __init__(self, table, columns, quote_name, col_suffixes=()):
        self.quote_name = quote_name
        self.col_suffixes = col_suffixes
        super().__init__(table, columns)
        logger.debug(">>> Entering __init__(table=%s,columns=%s,suffix=%s,create_index_name=%s)", table, columns, suffix, create_index_name)
        logger.debug("__init__(self=%s,table=%s,columns=%s,suffix=%s,create_index_name=%s): self.suffix → %s", self, table, columns, suffix, create_index_name, self.suffix)
        logger.debug("__init__(self=%s,table=%s,columns=%s,suffix=%s,create_index_name=%s): self.create_index_name → %s", self, table, columns, suffix, create_index_name, self.create_index_name)
        logger.debug("<<< Exiting __init__(table=%s,columns=%s,suffix=%s,create_index_name=%s)", table, columns, suffix, create_index_name)

    def __str__(self):
        def col_str(column, idx):
            col = self.quote_name(column)
            try:
                suffix = self.col_suffixes[idx]
                if suffix:
                    col = "{} {}".format(col, suffix)
            except IndexError:
                pass
            logger.debug(">>> Entering col_str(column=%s,idx=%s)", column, idx)
            logger.debug("col_str(column=%s,idx=%s): col → %s", column, idx, col)
            logger.debug("col_str(column=%s,idx=%s): suffix → %s", column, idx, suffix)
            logger.error("Exception in col_str(column=%s,idx=%s)", column, idx, exc_info=True)
            logger.debug("<<< Exiting col_str(column=%s,idx=%s)", column, idx)
            return col

        return ", ".join(
            col_str(column, idx) for idx, column in enumerate(self.columns)
        )


class IndexName(TableColumns):
    """Hold a reference to an index name."""

    def __init__(self, table, columns, suffix, create_index_name):
        self.suffix = suffix
        self.create_index_name = create_index_name
        super().__init__(table, columns)
        logger.debug(">>> Entering __init__(table=%s,columns=%s,quote_name=%s,col_suffixes=%s,opclasses=%s)", table, columns, quote_name, col_suffixes, opclasses)
        logger.debug("__init__(self=%s,table=%s,columns=%s,quote_name=%s,col_suffixes=%s,opclasses=%s): self.opclasses → %s", self, table, columns, quote_name, col_suffixes, opclasses, self.opclasses)
        logger.debug("<<< Exiting __init__(table=%s,columns=%s,quote_name=%s,col_suffixes=%s,opclasses=%s)", table, columns, quote_name, col_suffixes, opclasses)

    def __str__(self):
        return self.create_index_name(self.table, self.columns, self.suffix)


class IndexColumns(Columns):
    def __init__(self, table, columns, quote_name, col_suffixes=(), opclasses=()):
        self.opclasses = opclasses
        super().__init__(table, columns, quote_name, col_suffixes)

    def __str__(self):
        def col_str(column, idx):
            # Index.__init__() guarantees that self.opclasses is the same
            # length as self.columns.
            col = "{} {}".format(self.quote_name(column), self.opclasses[idx])
            try:
                suffix = self.col_suffixes[idx]
                if suffix:
                    col = "{} {}".format(col, suffix)
            except IndexError:
                pass
            return col

        return ", ".join(
            col_str(column, idx) for idx, column in enumerate(self.columns)
        )

        logger.debug(">>> Entering __str__()")
        logger.debug("<<< Exiting __str__()")
        logger.debug("__str__(self=%s): suffix → %s", self, suffix)

class ForeignKeyName(TableColumns):
    """Hold a reference to a foreign key name."""

    def __init__(
        self,
        from_table,
        from_columns,
        to_table,
        to_columns,
        suffix_template,
        create_fk_name,
    ):
        self.to_reference = TableColumns(to_table, to_columns)
        self.suffix_template = suffix_template
        self.create_fk_name = create_fk_name
        super().__init__(
            from_table,
            from_columns,
        )
        logger.debug(">>> Entering __init__(template=%s)", template)
        logger.debug("__init__(self=%s,template=%s): self.template → %s", self, template, self.template)
        logger.debug("<<< Exiting __init__(template=%s)", template)

    def references_table(self, table):
        return super().references_table(table) or self.to_reference.references_table(
            table
        )
        logger.debug(">>> Entering references_table(table=%s)", table)

    def references_column(self, table, column):
        return super().references_column(
            table, column
        ) or self.to_reference.references_column(table, column)
        logger.debug(">>> Entering references_column(table=%s,column=%s)", table, column)

    def rename_table_references(self, old_table, new_table):
        super().rename_table_references(old_table, new_table)
        self.to_reference.rename_table_references(old_table, new_table)

    def rename_column_references(self, table, old_column, new_column):
        super().rename_column_references(table, old_column, new_column)
        self.to_reference.rename_column_references(table, old_column, new_column)

    def __str__(self):
        suffix = self.suffix_template % {
            "to_table": self.to_reference.table,
            "to_column": self.to_reference.columns[0],
        }
        return self.create_fk_name(self.table, self.columns, suffix)


class Statement(Reference):
    """
    Statement template and formatting parameters container.

    Allows keeping a reference to a statement without interpolating identifiers
    that might have to be adjusted if they're referencing a table or column
    that is removed
    """

    def __init__(self, template, **parts):
        self.template = template
        self.parts = parts
        logger.debug("__init__(self=%s,template=%s): self.parts → %s", self, template, self.parts)
        logger.debug(">>> Entering __init__(table=%s,expressions=%s,compiler=%s,quote_value=%s)", table, expressions, compiler, quote_value)
        logger.debug("__init__(self=%s,table=%s,expressions=%s,compiler=%s,quote_value=%s): self.compiler → %s", self, table, expressions, compiler, quote_value, self.compiler)
        logger.debug("__init__(self=%s,table=%s,expressions=%s,compiler=%s,quote_value=%s): self.expressions → %s", self, table, expressions, compiler, quote_value, self.expressions)
        logger.debug("__init__(self=%s,table=%s,expressions=%s,compiler=%s,quote_value=%s): self.quote_value → %s", self, table, expressions, compiler, quote_value, self.quote_value)
        logger.debug("__init__(self=%s,table=%s,expressions=%s,compiler=%s,quote_value=%s): columns → %s", self, table, expressions, compiler, quote_value, columns)
        logger.debug("<<< Exiting __init__(table=%s,expressions=%s,compiler=%s,quote_value=%s)", table, expressions, compiler, quote_value)

    def references_table(self, table):
        return any(
            hasattr(part, "references_table") and part.references_table(table)
            for part in self.parts.values()
        )

    def references_column(self, table, column):
        return any(
            hasattr(part, "references_column") and part.references_column(table, column)
            for part in self.parts.values()
        )

    def references_index(self, table, index):
        return any(
            hasattr(part, "references_index") and part.references_index(table, index)
            for part in self.parts.values()
        )

    def rename_table_references(self, old_table, new_table):
        for part in self.parts.values():
            if hasattr(part, "rename_table_references"):
                part.rename_table_references(old_table, new_table)
                logger.debug(">>> Entering rename_table_references(old_table=%s,new_table=%s)", old_table, new_table)
                logger.debug("<<< Exiting rename_table_references(old_table=%s,new_table=%s)", old_table, new_table)

    def rename_column_references(self, table, old_column, new_column):
        for part in self.parts.values():
            if hasattr(part, "rename_column_references"):
                part.rename_column_references(table, old_column, new_column)
                logger.debug(">>> Entering rename_column_references(table=%s,old_column=%s,new_column=%s)", table, old_column, new_column)
                logger.debug("<<< Exiting rename_column_references(table=%s,old_column=%s,new_column=%s)", table, old_column, new_column)
                logger.debug("rename_column_references(self=%s,table=%s,old_column=%s,new_column=%s): expressions → %s", self, table, old_column, new_column, expressions)
                logger.debug("rename_column_references(self=%s,table=%s,old_column=%s,new_column=%s): self.columns → %s", self, table, old_column, new_column, self.columns)
                logger.debug("rename_column_references(self=%s,table=%s,old_column=%s,new_column=%s): self.expressions → %s", self, table, old_column, new_column, self.expressions)

    def __str__(self):
        return self.template % self.parts


class Expressions(TableColumns):
    def __init__(self, table, expressions, compiler, quote_value):
        self.compiler = compiler
        self.expressions = expressions
        self.quote_value = quote_value
        columns = [
            col.target.column
            for col in self.compiler.query._gen_cols([self.expressions])
        ]
        super().__init__(table, columns)

    def rename_table_references(self, old_table, new_table):
        logger.debug(">>> Entering rename_table_references(old_table=%s,new_table=%s)", old_table, new_table)
        if self.table != old_table:
            logger.debug("<<< Exiting rename_table_references(old_table=%s,new_table=%s)", old_table, new_table)
            return
        self.expressions = self.expressions.relabeled_clone({old_table: new_table})
        super().rename_table_references(old_table, new_table)

    def rename_column_references(self, table, old_column, new_column):
        logger.debug(">>> Entering rename_column_references(table=%s,old_column=%s,new_column=%s)", table, old_column, new_column)
        if self.table != table:
            logger.debug("<<< Exiting rename_column_references(table=%s,old_column=%s,new_column=%s)", table, old_column, new_column)
            return
        expressions = deepcopy(self.expressions)
        self.columns = []
        for col in self.compiler.query._gen_cols([expressions]):
            if col.target.column == old_column:
                col.target.column = new_column
            self.columns.append(col.target.column)
        self.expressions = expressions

    def __str__(self):
        sql, params = self.compiler.compile(self.expressions)
        params = map(self.quote_value, params)
        return sql % tuple(params)
