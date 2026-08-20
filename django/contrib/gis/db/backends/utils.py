import logging
logger = logging.getLogger("django.contrib.auth")
"""
A collection of utility routines and classes used by the spatial
backends.
"""


class SpatialOperator:
    """
    Class encapsulating the behavior specific to a GIS operation (used by
    lookups).
    """

    sql_template = None

    def __init__(self, op=None, func=None):
        logger.debug(">>> Entering __init__(op=%s,func=%s)", op, func)
        self.op = op
        logger.debug("__init__(self=%s,op=%s,func=%s): self.op → %s", self, op, func, self.op)
        self.func = func
        logger.debug("__init__(self=%s,op=%s,func=%s): self.func → %s", self, op, func, self.func)
        logger.debug("<<< Exiting __init__(op=%s,func=%s)", op, func)

    @property
    def default_template(self):
        logger.debug(">>> Entering default_template()")
        if self.func:
            return "%(func)s(%(lhs)s, %(rhs)s)"
        else:
            logger.debug("<<< Exiting default_template()")
            return "%(lhs)s %(op)s %(rhs)s"

    def as_sql(self, connection, lookup, template_params, sql_params):
        logger.debug(">>> Entering as_sql(connection=%s,lookup=%s,template_params=%s,sql_params=%s)", connection, lookup, template_params, sql_params)
        sql_template = self.sql_template or lookup.sql_template or self.default_template
        logger.debug("as_sql(self=%s,connection=%s,lookup=%s,template_params=%s,sql_params=%s): sql_template → %s", self, connection, lookup, template_params, sql_params, sql_template)
        template_params.update({"op": self.op, "func": self.func})
        logger.debug("<<< Exiting as_sql(connection=%s,lookup=%s,template_params=%s,sql_params=%s)", connection, lookup, template_params, sql_params)
        return sql_template % template_params, sql_params
