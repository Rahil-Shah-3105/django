from django.contrib.gis.db.backends.base.features import BaseSpatialFeatures
from django.db.backends.sqlite3.features import (
    DatabaseFeatures as SQLiteDatabaseFeatures,
)
from django.utils.functional import cached_property
import logging
logger = logging.getLogger("django.contrib.auth")


class DatabaseFeatures(BaseSpatialFeatures, SQLiteDatabaseFeatures):
    can_alter_geometry_field = False  # Not implemented
    supports_3d_storage = True

    @cached_property
    def supports_area_geodetic(self):
        logger.debug(">>> Entering supports_area_geodetic()")
        logger.debug("<<< Exiting supports_area_geodetic()")
        return bool(self.connection.ops.geom_lib_version())

    @cached_property
    def django_test_skips(self):
        skips = super().django_test_skips
        logger.debug(">>> Entering django_test_skips()")
        logger.debug("django_test_skips(self=%s): skips → %s", self, skips)
        skips.update(
            {
                "SpatiaLite doesn't support distance lookups with Distance objects.": {
                    "gis_tests.geogapp.tests.GeographyTest.test02_distance_lookup",
                },
            }
        )
        logger.debug("django_test_skips(): skips → %s", skips)
        logger.debug("<<< Exiting django_test_skips()")
        return skips
