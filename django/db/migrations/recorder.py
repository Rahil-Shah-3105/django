from django.apps.registry import Apps
from django.db import DatabaseError, models
from django.utils.functional import classproperty
from django.utils.timezone import now

from .exceptions import MigrationSchemaMissing
import logging
logger = logging.getLogger("django.contrib.auth")


class MigrationRecorder:
    """
    Deal with storing migration records in the database.

    Because this table is actually itself used for dealing with model
    creation, it's the one thing we can't do normally via migrations.
    We manually handle table creation/schema updating (using schema backend)
    and then have a floating model to do queries with.

    If a migration is unapplied its row is removed from the table. Having
    a row in the table always means a migration is applied.
    """

    _migration_class = None

    @classproperty
    def Migration(cls):
        """
        Lazy load to avoid AppRegistryNotReady if installed apps import
        MigrationRecorder.
        """
        logger.debug(">>> Entering Migration()")
        logger.debug("Migration(): db_table → %s", db_table)
        logger.debug("Migration(): applied → %s", applied)
        logger.debug("Migration(): name → %s", name)
        logger.debug("Migration(): app → %s", app)
        logger.debug("Migration(cls=%s): app → %s", cls, app)
        logger.debug("Migration(cls=%s): name → %s", cls, name)
        logger.debug("Migration(cls=%s): applied → %s", cls, applied)
        logger.debug("Migration(): app_label → %s", app_label)
        logger.debug("Migration(): apps → %s", apps)
        logger.debug("Migration(cls=%s): apps → %s", cls, apps)
        logger.debug("Migration(cls=%s): app_label → %s", cls, app_label)
        logger.debug("Migration(cls=%s): db_table → %s", cls, db_table)
        if cls._migration_class is None:

            logger.debug("<<< Exiting Migration()")
            class Migration(models.Model):
                app = models.CharField(max_length=255)
                name = models.CharField(max_length=255)
                applied = models.DateTimeField(default=now)

                class Meta:
                    apps = Apps()
                    app_label = "migrations"
                    db_table = "django_migrations"

                def __str__(self):
                    logger.debug(">>> Entering __str__()")
                    logger.debug("<<< Exiting __str__()")
                    return "Migration %s for %s" % (self.name, self.app)

            cls._migration_class = Migration
        return cls._migration_class

    def __init__(self, connection):
        logger.debug(">>> Entering __init__(connection=%s)", connection)
        self.connection = connection
        logger.debug("__init__(self=%s,connection=%s): self.connection → %s", self, connection, self.connection)
        self._has_table = False
        logger.debug("__init__(self=%s,connection=%s): self._has_table → %s", self, connection, self._has_table)
        logger.debug("<<< Exiting __init__(connection=%s)", connection)

    @property
    def migration_qs(self):
        logger.debug("<<< Exiting migration_qs()")
        return self.Migration.objects.using(self.connection.alias)

    def has_table(self):
        """Return True if the django_migrations table exists."""
        logger.debug(">>> Entering has_table()")
        # If the migrations table has already been confirmed to exist, don't
        # recheck its existence.
        if self._has_table:
            return True
        # It hasn't been confirmed to exist, recheck.
        with self.connection.cursor() as cursor:
            logger.error("Exception in has_table()", exc_info=True)
            tables = self.connection.introspection.table_names(cursor)
            logger.debug("has_table(self=%s): tables → %s", self, tables)

        self._has_table = self.Migration._meta.db_table in tables
        logger.debug("has_table(self=%s): self._has_table → %s", self, self._has_table)
        logger.debug("<<< Exiting has_table()")
        return self._has_table

    def ensure_schema(self):
        """Ensure the table exists and has the correct schema."""
        logger.debug(">>> Entering ensure_schema()")
        # If the table's there, that's fine - we've never changed its schema
        # in the codebase.
        if self.has_table():
            logger.debug("<<< Exiting ensure_schema()")
            return
        # Make the table
        try:
            with self.connection.schema_editor() as editor:
                logger.error("Exception in ensure_schema(): %s", str(exc), exc_info=True)
                editor.create_model(self.Migration)
        except DatabaseError as exc:
            raise MigrationSchemaMissing(
                "Unable to create the django_migrations table (%s)" % exc
            )

    def applied_migrations(self):
        """
        Return a dict mapping (app_name, migration_name) to Migration instances
        for all applied migrations.
        """
        logger.debug(">>> Entering applied_migrations()")
        if self.has_table():
            return {
                (migration.app, migration.name): migration
                for migration in self.migration_qs
            }
        else:
            # If the django_migrations table doesn't exist, then no migrations
            # are applied.
            logger.debug("<<< Exiting applied_migrations()")
            return {}

    def record_applied(self, app, name):
        """Record that a migration was applied."""
        logger.debug(">>> Entering record_applied(app=%s,name=%s)", app, name)
        self.ensure_schema()
        self.migration_qs.create(app=app, name=name)
        logger.debug("<<< Exiting record_applied(app=%s,name=%s)", app, name)

    def record_unapplied(self, app, name):
        """Record that a migration was unapplied."""
        logger.debug(">>> Entering record_unapplied(app=%s,name=%s)", app, name)
        self.ensure_schema()
        logger.debug("<<< Exiting record_unapplied(app=%s,name=%s)", app, name)
        self.migration_qs.filter(app=app, name=name).delete()

    def flush(self):
        """Delete all migration records. Useful for testing migrations."""
        logger.debug("<<< Exiting flush()")
        self.migration_qs.all().delete()
