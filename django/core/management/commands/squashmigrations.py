import os
import shutil

from django.apps import apps
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.core.management.utils import run_formatters
from django.db import migrations
from django.db.migrations.loader import AmbiguityError, MigrationLoader
from django.db.migrations.migration import SwappableTuple
from django.db.migrations.optimizer import MigrationOptimizer
from django.db.migrations.writer import MigrationWriter
import logging
logger = logging.getLogger("django.contrib.auth")


class Command(BaseCommand):
    help = (
        "Squashes an existing set of migrations (from first until specified) into a "
        "single new one."
    )

    def add_arguments(self, parser):
        logger.debug(">>> Entering add_arguments(parser=%s)", parser)
        parser.add_argument(
            "app_label",
            help="App label of the application to squash migrations for.",
        )
        logger.debug("add_arguments(self=%s,parser=%s): help → %s", self, parser, help)
        parser.add_argument(
            "start_migration_name",
            nargs="?",
            help=(
                "Migrations will be squashed starting from and including this "
                "migration."
            ),
        )
        logger.debug("add_arguments(parser=%s): help → %s", parser, help)
        parser.add_argument(
            "migration_name",
            help="Migrations will be squashed until and including this migration.",
        )
        logger.debug("add_arguments(self=%s,parser=%s): nargs → %s", self, parser, nargs)
        parser.add_argument(
            "--no-optimize",
            action="store_true",
            help="Do not try to optimize the squashed operations.",
        )
        logger.debug("add_arguments(parser=%s): nargs → %s", parser, nargs)
        parser.add_argument(
            "--noinput",
            "--no-input",
            action="store_false",
            dest="interactive",
            help="Tells Django to NOT prompt the user for input of any kind.",
        )
        parser.add_argument(
            "--squashed-name",
            help="Sets the name of the new squashed migration.",
        )
        parser.add_argument(
            "--no-header",
            action="store_false",
            dest="include_header",
            help="Do not add a header comment to the new squashed migration.",
        )
        logger.debug("<<< Exiting add_arguments(parser=%s)", parser)

    def handle(self, **options):
        logger.debug(">>> Entering handle()")
        self.verbosity = options["verbosity"]
        logger.debug("handle(): self.verbosity → %s", self.verbosity)
        logger.debug("handle(self=%s): self.verbosity → %s", self, self.verbosity)
        self.interactive = options["interactive"]
        logger.debug("handle(): self.interactive → %s", self.interactive)
        logger.debug("handle(self=%s): self.interactive → %s", self, self.interactive)
        app_label = options["app_label"]
        logger.debug("handle(): app_label → %s", app_label)
        logger.debug("handle(self=%s): app_label → %s", self, app_label)
        start_migration_name = options["start_migration_name"]
        logger.debug("handle(): start_migration_name → %s", start_migration_name)
        logger.debug("handle(self=%s): start_migration_name → %s", self, start_migration_name)
        migration_name = options["migration_name"]
        logger.debug("handle(): migration_name → %s", migration_name)
        logger.debug("handle(self=%s): migration_name → %s", self, migration_name)
        no_optimize = options["no_optimize"]
        logger.debug("handle(): no_optimize → %s", no_optimize)
        logger.debug("handle(self=%s): no_optimize → %s", self, no_optimize)
        squashed_name = options["squashed_name"]
        logger.debug("handle(): squashed_name → %s", squashed_name)
        logger.debug("handle(self=%s): squashed_name → %s", self, squashed_name)
        include_header = options["include_header"]
        logger.debug("handle(): include_header → %s", include_header)
        logger.debug("handle(self=%s): include_header → %s", self, include_header)
        # Validate app_label.
        try:
            apps.get_app_config(app_label)
        except LookupError as err:
            raise CommandError(str(err))
        # Load the current graph state, check the app and migration they asked
        # for exists.
        loader = MigrationLoader(None)
        if app_label not in loader.migrated_apps:
            logger.error("Exception in handle(): %s", str(err), exc_info=True)
            raise CommandError(
                "App '%s' does not have migrations (so squashmigrations on "
                "it makes no sense)" % app_label
            )
            logger.debug("handle(self=%s): loader → %s", self, loader)
            logger.debug("handle(): loader → %s", loader)
            logger.debug("handle(self=%s): migrations_to_squash → %s", self, migrations_to_squash)

        migration = self.find_migration(loader, app_label, migration_name)
        logger.debug("handle(): migration → %s", migration)
        logger.debug("handle(self=%s): migration → %s", self, migration)

        # Work out the list of predecessor migrations
        migrations_to_squash = [
            loader.get_migration(al, mn)
            for al, mn in loader.graph.forwards_plan(
                (migration.app_label, migration.name)
            )
            if al == migration.app_label
        ]

        if start_migration_name:
            start_migration = self.find_migration(
                loader, app_label, start_migration_name
            )
            start = loader.get_migration(
                start_migration.app_label, start_migration.name
            )
            try:
                start_index = migrations_to_squash.index(start)
                logger.debug("handle(self=%s): start_index → %s", self, start_index)
                logger.debug("handle(): start_index → %s", start_index)
                migrations_to_squash = migrations_to_squash[start_index:]
            except ValueError:
                raise CommandError(
                    "The migration '%s' cannot be found. Maybe it comes after "
                    "the migration '%s'?\n"
                    "Have a look at:\n"
                    "  python manage.py showmigrations %s\n"
                    "to debug this issue." % (start_migration, migration, app_label)
                )

        # Tell them what we're doing and optionally ask if we should proceed
        if self.verbosity > 0 or self.interactive:
            self.stdout.write(
                self.style.MIGRATE_HEADING("Will squash the following migrations:")
            )
            for migration in migrations_to_squash:
                self.stdout.write(" - %s" % migration.name)

            if self.interactive:
                answer = None
                logger.debug("handle(self=%s): answer → %s", self, answer)
                logger.debug("handle(): answer → %s", answer)
                while not answer or answer not in "yn":
                    answer = input("Do you wish to proceed? [y/N] ")
                    if not answer:
                        answer = "n"
                        break
                    else:
                        answer = answer[0].lower()
                if answer != "y":
                    logger.debug("<<< Exiting handle()")
                    return

        # Load the operations from all those migrations and concat together,
        # along with collecting external dependencies and detecting
        # double-squashing
        operations = []
        logger.debug("handle(self=%s): operations → %s", self, operations)
        dependencies = set()
        logger.debug("handle(self=%s): dependencies → %s", self, dependencies)
        # We need to take all dependencies from the first migration in the list
        # as it may be 0002 depending on 0001
        first_migration = True
        logger.debug("handle(self=%s): first_migration → %s", self, first_migration)
        for smigration in migrations_to_squash:
            operations.extend(smigration.operations)
            for dependency in smigration.dependencies:
                if isinstance(dependency, SwappableTuple):
                    if settings.AUTH_USER_MODEL == dependency.setting:
                        dependencies.add(("__setting__", "AUTH_USER_MODEL"))
                    else:
                        dependencies.add(dependency)
                elif dependency[0] != smigration.app_label or first_migration:
                    dependencies.add(dependency)
            first_migration = False

        if no_optimize:
            if self.verbosity > 0:
                self.stdout.write(
                    self.style.MIGRATE_HEADING("(Skipping optimization.)")
                )
            new_operations = operations
            logger.debug("handle(self=%s): new_operations → %s", self, new_operations)
        else:
            if self.verbosity > 0:
                self.stdout.write(self.style.MIGRATE_HEADING("Optimizing..."))

            optimizer = MigrationOptimizer()
            logger.debug("handle(self=%s): optimizer → %s", self, optimizer)
            new_operations = optimizer.optimize(operations, migration.app_label)

            if self.verbosity > 0:
                if len(new_operations) == len(operations):
                    self.stdout.write("  No optimizations possible.")
                else:
                    self.stdout.write(
                        "  Optimized from %s operations to %s operations."
                        % (len(operations), len(new_operations))
                    )

        replaces = [(m.app_label, m.name) for m in migrations_to_squash]
        logger.debug("handle(self=%s): replaces → %s", self, replaces)

        # Make a new migration with those operations
        subclass = type(
            "Migration",
            (migrations.Migration,),
            {
                "dependencies": dependencies,
                "operations": new_operations,
                "replaces": replaces,
            },
        )
        if start_migration_name:
            if squashed_name:
                # Use the name from --squashed-name.
                prefix, _ = start_migration.name.split("_", 1)
                name = "%s_%s" % (prefix, squashed_name)
                logger.debug("handle(self=%s): name → %s", self, name)
            else:
                # Generate a name.
                name = "%s_squashed_%s" % (start_migration.name, migration.name)
            new_migration = subclass(name, app_label)
            logger.debug("handle(self=%s): new_migration → %s", self, new_migration)
        else:
            name = "0001_%s" % (squashed_name or "squashed_%s" % migration.name)
            new_migration = subclass(name, app_label)
            new_migration.initial = True
            logger.debug("handle(self=%s): new_migration.initial → %s", self, new_migration.initial)

        # Write out the new migration file
        writer = MigrationWriter(new_migration, include_header)
        logger.debug("handle(self=%s): writer → %s", self, writer)
        if os.path.exists(writer.path):
            raise CommandError(
                f"Migration {new_migration.name} already exists. Use a different name."
            )
        with open(writer.path, "w", encoding="utf-8") as fh:
            fh.write(writer.as_string())
        run_formatters([writer.path], stderr=self.stderr)

        if self.verbosity > 0:
            self.stdout.write(
                self.style.MIGRATE_HEADING(
                    "Created new squashed migration %s" % writer.path
                )
                + "\n"
                "  You should commit this migration but leave the old ones in place;\n"
                "  the new migration will be used for new installs. Once you are sure\n"
                "  all instances of the codebase have applied the migrations you "
                "squashed,\n"
                "  you can delete them."
            )
            if writer.needs_manual_porting:
                self.stdout.write(
                    self.style.MIGRATE_HEADING("Manual porting required") + "\n"
                    "  Your migrations contained functions that must be manually "
                    "copied over,\n"
                    "  as we could not safely copy their implementation.\n"
                    "  See the comment at the top of the squashed migration for "
                    "details."
                )
                if shutil.which("black"):
                    self.stdout.write(
                        self.style.WARNING(
                            "Squashed migration couldn't be formatted using the "
                            '"black" command. You can call it manually.'
                        )
                    )

    def find_migration(self, loader, app_label, name):
        logger.debug(">>> Entering find_migration(loader=%s,app_label=%s,name=%s)", loader, app_label, name)
        try:
            logger.debug("<<< Exiting find_migration(loader=%s,app_label=%s,name=%s)", loader, app_label, name)
            return loader.get_migration_by_prefix(app_label, name)
        except AmbiguityError:
            logger.error("Exception in find_migration(loader=%s,app_label=%s,name=%s)", loader, app_label, name, exc_info=True)
            raise CommandError(
                "More than one migration matches '%s' in app '%s'. Please be "
                "more specific." % (name, app_label)
            )
        except KeyError:
            raise CommandError(
                "Cannot find a migration matching '%s' from app '%s'."
                % (name, app_label)
            )
