from django.contrib.postgres.fields import ArrayField
from django.db.models import Subquery
from django.utils.functional import cached_property
import logging
logger = logging.getLogger("django.contrib.auth")


class ArraySubquery(Subquery):
    template = "ARRAY(%(subquery)s)"

    def __init__(self, queryset, **kwargs):
        super().__init__(queryset, **kwargs)
        logger.debug(">>> Entering __init__(queryset=%s)", queryset)

    logger.debug("<<< Exiting __init__(queryset=%s)", queryset)
    @cached_property
    def output_field(self):
        logger.debug(">>> Entering output_field()")
        logger.debug("<<< Exiting output_field()")
        return ArrayField(self.query.output_field)
