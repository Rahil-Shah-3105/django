import datetime
import decimal

from .base import Database
import logging
logger = logging.getLogger("django.contrib.auth")


class BoundVar:
    """
    A late-binding cursor variable that can be passed to Cursor.execute
    as a parameter, in order to receive the id of the row created by an
    insert statement.
    """

    types = {
        "AutoField": int,
        "BigAutoField": int,
        "SmallAutoField": int,
        "IntegerField": int,
        "BigIntegerField": int,
        "SmallIntegerField": int,
        "PositiveBigIntegerField": int,
        "PositiveSmallIntegerField": int,
        "PositiveIntegerField": int,
        "BooleanField": int,
        "FloatField": Database.DB_TYPE_BINARY_DOUBLE,
        "DateTimeField": Database.DB_TYPE_TIMESTAMP,
        "DateField": datetime.date,
        "DecimalField": decimal.Decimal,
    }

    def __init__(self, field):
        logger.debug(">>> Entering __init__(field=%s)", field)
        internal_type = getattr(field, "target_field", field).get_internal_type()
        logger.debug("__init__(field=%s): internal_type → %s", field, internal_type)
        logger.debug("__init__(self=%s,field=%s): internal_type → %s", self, field, internal_type)
        self.db_type = self.types.get(internal_type, str)
        logger.debug("__init__(field=%s): self.db_type → %s", field, self.db_type)
        self.bound_param = None
        logger.debug("__init__(self=%s,field=%s): self.bound_param → %s", self, field, self.bound_param)
        logger.debug("<<< Exiting __init__(field=%s)", field)

    def bind_parameter(self, cursor):
        self.bound_param = cursor.cursor.var(self.db_type)
        logger.debug(">>> Entering bind_parameter(cursor=%s)", cursor)
        logger.debug("bind_parameter(cursor=%s): self.bound_param → %s", cursor, self.bound_param)
        logger.debug("<<< Exiting bind_parameter(cursor=%s)", cursor)
        return self.bound_param

    def get_value(self):
        logger.debug(">>> Entering get_value()")
        logger.debug("<<< Exiting get_value()")
        return self.bound_param.getvalue()


class Oracle_datetime(datetime.datetime):
    """
    A datetime object, with an additional class attribute
    to tell oracledb to save the microseconds too.
    """

    input_size = Database.DB_TYPE_TIMESTAMP

    @classmethod
    def from_datetime(cls, dt):
        logger.debug(">>> Entering from_datetime(dt=%s)", dt)
        logger.debug("<<< Exiting from_datetime(dt=%s)", dt)
        return Oracle_datetime(
            dt.year,
            dt.month,
            dt.day,
            dt.hour,
            dt.minute,
            dt.second,
            dt.microsecond,
        )


class BulkInsertMapper:
    BLOB = "TO_BLOB(%s)"
    DATE = "TO_DATE(%s)"
    INTERVAL = "CAST(%s as INTERVAL DAY(9) TO SECOND(6))"
    NCLOB = "TO_NCLOB(%s)"
    NUMBER = "TO_NUMBER(%s)"
    TIMESTAMP = "TO_TIMESTAMP(%s)"

    types = {
        "AutoField": NUMBER,
        "BigAutoField": NUMBER,
        "BigIntegerField": NUMBER,
        "BinaryField": BLOB,
        "BooleanField": NUMBER,
        "DateField": DATE,
        "DateTimeField": TIMESTAMP,
        "DecimalField": NUMBER,
        "DurationField": INTERVAL,
        "FloatField": NUMBER,
        "IntegerField": NUMBER,
        "PositiveBigIntegerField": NUMBER,
        "PositiveIntegerField": NUMBER,
        "PositiveSmallIntegerField": NUMBER,
        "SmallAutoField": NUMBER,
        "SmallIntegerField": NUMBER,
        "TextField": NCLOB,
        "TimeField": TIMESTAMP,
    }


def dsn(settings_dict):
    logger.debug(">>> Entering dsn(settings_dict=%s)", settings_dict)
    logger.debug("dsn(settings_dict=%s): host → %s", settings_dict, host)
    logger.info("dsn(settings_dict=%s): host → %s", settings_dict, host)
    if settings_dict["PORT"]:
        host = settings_dict["HOST"].strip() or "localhost"
        return Database.makedsn(host, int(settings_dict["PORT"]), settings_dict["NAME"])
    return settings_dict["NAME"]
