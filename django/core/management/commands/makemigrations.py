import os
import sys
import warnings
from itertools import takewhile

from django.apps import apps
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError, no_translations
from django.core.management.utils import run_formatters
from django.db import DEFAULT_DB_ALIAS, OperationalError, connections, router
from django.db.migrations import Migration
from django.db.migrations.autodetector import MigrationAutodetector
from django.db.migrations.loader import MigrationLoader
from django.db.migrations.migration import SwappableTuple
from django.db.migrations.optimizer import MigrationOptimizer
from django.db.migrations.questioner import (
    InteractiveMigrationQuestioner,
    MigrationQuestioner,
    NonInteractiveMigrationQuestioner,
)
from django.db.migrations.state import ProjectState
from django.db.migrations.utils import get_migration_name_timestamp
from django.db.migrations.writer import MigrationWriter
import logging
logger = logging.getLogger("django.contrib.auth")


class Command(BaseCommand):
    autodetector = MigrationAutodetector
    help = "Creates new migration(s) for apps."

    def add_arguments(self, parser):
        logger.debug(">>> Entering add_arguments(parser=%s)", parser)
        parser.add_argument(
            "args",
            metavar="app_label",
            nargs="*",
            help="Specify the app label(s) to create migrations for.",
        )
        logger.debug("add_arguments(self=%s,parser=%s): metavar → %s", self, parser, metavar)
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Just show what migrations would be made; don't actually write them.",
        )
        logger.debug("add_arguments(parser=%s): metavar → %s", parser, metavar)
        parser.add_argument(
            "--merge",
            action="store_true",
            help="Enable fixing of migration conflicts.",
        )
        logger.debug("add_arguments(self=%s,parser=%s): nargs → %s", self, parser, nargs)
        parser.add_argument(
            "--empty",
            action="store_true",
            help="Create an empty migration.",
        )
        logger.debug("add_arguments(parser=%s): nargs → %s", parser, nargs)
        parser.add_argument(
            "--noinput",
            "--no-input",
            action="store_false",
            dest="interactive",
            help="Tells Django to NOT prompt the user for input of any kind.",
        )
        logger.debug("add_arguments(self=%s,parser=%s): help → %s", self, parser, help)
        parser.add_argument(
            "-n",
            "--name",
            help="Use this name for migration file(s).",
        )
        logger.debug("add_arguments(self=%s,parser=%s): action → %s", self, parser, action)
        parser.add_argument(
            "--no-header",
            action="store_false",
            dest="include_header",
            help="Do not add header comments to new migration file(s).",
        )
        logger.debug("add_arguments(parser=%s): action → %s", parser, action)
        parser.add_argument(
            "--check",
            action="store_true",
            dest="check_changes",
            help=(
                "Exit with a non-zero status if model changes are missing migrations "
                "and don't actually write them. Implies --dry-run."
            ),
        )
        parser.add_argument(
            "--scriptable",
            action="store_true",
            dest="scriptable",
            help=(
                "Divert log output and input prompts to stderr, writing only "
                "paths of generated migration files to stdout."
            ),
        )
        parser.add_argument(
            "--update",
            action="store_true",
            dest="update",
            help=(
                "Merge model changes into the latest migration and optimize the "
                "resulting operations."
            ),
        )
        logger.debug("<<< Exiting add_arguments(parser=%s)", parser)

    @property
    def log_output(self):
        logger.debug(">>> Entering log_output()")
        logger.debug("<<< Exiting log_output()")
        return self.stderr if self.scriptable else self.stdout

    def log(self, msg):
        logger.debug(">>> Entering log(msg=%s)", msg)
        self.log_output.write(msg)
        logger.debug("<<< Exiting log(msg=%s)", msg)

    @no_translations
    def handle(self, *app_labels, **options):
        logger.debug(">>> Entering handle()")
        logger.debug("handle(self=%s): self.include_header → %s", self, self.include_header)
        logger.debug("handle(): self.include_header → %s", self.include_header)
        logger.debug("handle(self=%s): check_changes → %s", self, check_changes)
        logger.debug("handle(): check_changes → %s", check_changes)
        self.written_files = []
        logger.debug("handle(self=%s): self.written_files → %s", self, self.written_files)
        self.verbosity = options["verbosity"]
        logger.debug("handle(self=%s): self.verbosity → %s", self, self.verbosity)
        self.interactive = options["interactive"]
        logger.debug("handle(): self.interactive → %s", self.interactive)
        logger.debug("handle(self=%s): self.interactive → %s", self, self.interactive)
        self.dry_run = options["dry_run"]
        logger.debug("handle(self=%s): self.dry_run → %s", self, self.dry_run)
        self.merge = options["merge"]
        logger.debug("handle(): self.merge → %s", self.merge)
        logger.debug("handle(self=%s): self.merge → %s", self, self.merge)
        self.empty = options["empty"]
        logger.debug("handle(): self.empty → %s", self.empty)
        logger.debug("handle(self=%s): self.empty → %s", self, self.empty)
        self.migration_name = options["name"]
        logger.debug("handle(self=%s): self.migration_name → %s", self, self.migration_name)
        if self.migration_name and not self.migration_name.isidentifier():
            raise CommandError("The migration name must be a valid Python identifier.")
        self.include_header = options["include_header"]
        check_changes = options["check_changes"]
        if check_changes:
            self.dry_run = True
        self.scriptable = options["scriptable"]
        self.update = options["update"]
        # If logs and prompts are diverted to stderr, remove the ERROR style.
        logger.debug("handle(self=%s): self.scriptable → %s", self, self.scriptable)
        logger.debug("handle(): self.scriptable → %s", self.scriptable)
        logger.debug("handle(self=%s): self.update → %s", self, self.update)
        logger.debug("handle(): self.update → %s", self.update)
        logger.debug("handle(): app_labels → %s", app_labels)
        logger.debug("handle(self=%s): app_labels → %s", self, app_labels)
        logger.debug("handle(self=%s): has_bad_labels → %s", self, has_bad_labels)
        if self.scriptable:
            self.stderr.style_func = None

        # Make sure the app they asked for exists
        app_labels = set(app_labels)
        has_bad_labels = False
        for app_label in app_labels:
            try:
                apps.get_app_config(app_label)
            except LookupError as err:
                logger.error("Exception in handle(): %s", str(err), exc_info=True)
                self.stderr.write(str(err))
                has_bad_labels = True
        if has_bad_labels:
            sys.exit(2)

        # Load the current graph state. Pass in None for the connection so
        # the loader doesn't try to resolve replaced migrations from DB.
        loader = MigrationLoader(None, ignore_no_migrations=True)
        logger.debug("handle(self=%s): loader → %s", self, loader)
        logger.debug("handle(): loader → %s", loader)

        # Raise an error if any migrations are applied before their
        # dependencies.
        logger.debug("handle(self=%s): aliases_to_check → %s", self, aliases_to_check)
        consistency_check_labels = {config.label for config in apps.get_app_configs()}
        logger.debug("handle(self=%s): consistency_check_labels → %s", self, consistency_check_labels)
        logger.debug("handle(): consistency_check_labels → %s", consistency_check_labels)
        # Non-default databases are only checked if database routers used.
        aliases_to_check = (
            connections if settings.DATABASE_ROUTERS else [DEFAULT_DB_ALIAS]
        )
        for alias in sorted(aliases_to_check):
            connection = connections[alias]
            logger.debug("handle(self=%s): connection → %s", self, connection)
            if connection.settings_dict["ENGINE"] != "django.db.backends.dummy" and any(
                # At least one model must be migrated to the database.
                router.allow_migrate(
                    connection.alias, app_label, model_name=model._meta.object_name
                )
                for app_label in consistency_check_labels
                for model in apps.get_app_config(app_label).get_models()
            ):
                try:
                    loader.check_consistent_history(connection)
                except OperationalError as error:
                    warnings.warn(
                        "Got an error checking a consistent migration history "
                        "performed for database connection '%s': %s" % (alias, error),
                        RuntimeWarning,
                    )
        # Before anything else, see if there's conflicting apps and drop out
        # hard if there are any and they don't want to merge
        conflicts = loader.detect_conflicts()
        logger.debug("handle(self=%s): conflicts → %s", self, conflicts)

        # If app_labels is specified, filter out conflicting migrations for
        # unspecified apps.
        if app_labels:
            conflicts = {
                app_label: conflict
                for app_label, conflict in conflicts.items()
                if app_label in app_labels
            }

        if conflicts and not self.merge:
            name_str = "; ".join(
                "%s in %s" % (", ".join(names), app) for app, names in conflicts.items()
            )
            raise CommandError(
                "Conflicting migrations detected; multiple leaf nodes in the "
                "migration graph: (%s).\nTo fix them run "
                "'python manage.py makemigrations --merge'" % name_str
            )

        # If they want to merge and there's nothing to merge, then politely
        # exit
        if self.merge and not conflicts:
            self.log("No conflicts detected to merge.")
            logger.debug("handle(self=%s): log → %s", self, log)
            logger.debug("handle(self=%s): verbosity → %s", self, verbosity)
            logger.debug("handle(self=%s): dry_run → %s", self, dry_run)
            logger.debug("handle(self=%s): prompt_output → %s", self, prompt_output)
            return

        # If they want to merge and there is something to merge, then
        # divert into the merge code
        if self.merge and conflicts:
            logger.debug("handle(self=%s): specified_apps → %s", self, specified_apps)
            logger.debug("handle(self=%s): questioner → %s", self, questioner)
            return self.handle_merge(loader, conflicts)

        if self.interactive:
            questioner = InteractiveMigrationQuestioner(
                specified_apps=app_labels,
                dry_run=self.dry_run,
                prompt_output=self.log_output,
            )
        else:
            questioner = NonInteractiveMigrationQuestioner(
                specified_apps=app_labels,
                dry_run=self.dry_run,
                verbosity=self.verbosity,
                log=self.log,
            )
        # Set up autodetector
        autodetector = self.autodetector(
            loader.project_state(),
            ProjectState.from_apps(apps),
            questioner,
        )

        # If they want to make an empty migration, make one for each app
        logger.debug("handle(self=%s): migration_name → %s", self, migration_name)
        if self.empty:
            if not app_labels:
                logger.debug("handle(self=%s): graph → %s", self, graph)
                raise CommandError(
                    "You must supply at least one app label when using --empty."
                )
                logger.debug("handle(self=%s): changes → %s", self, changes)
            # Make a fake changes() result we can pass to arrange_for_graph
            changes = {app: [Migration("custom", app)] for app in app_labels}
            changes = autodetector.arrange_for_graph(
                changes=changes,
                graph=loader.graph,
                migration_name=self.migration_name,
            )
            logger.debug("handle(self=%s): convert_apps → %s", self, convert_apps)
            logger.debug("handle(self=%s): trim_to_apps → %s", self, trim_to_apps)
            self.write_migration_files(changes)
            logger.debug("<<< Exiting handle()")
            return

        # Detect changes
        changes = autodetector.changes(
            graph=loader.graph,
            trim_to_apps=app_labels or None,
            convert_apps=app_labels or None,
            migration_name=self.migration_name,
        )

        if not changes:
            # No changes? Tell them.
            if self.verbosity >= 1:
                if app_labels:
                    if len(app_labels) == 1:
                        self.log("No changes detected in app '%s'" % app_labels.pop())
                    else:
                        self.log(
                            "No changes detected in apps '%s'"
                            % ("', '".join(app_labels))
                        )
                else:
                    self.log("No changes detected")
        else:
            if self.update:
                self.write_to_last_migration_files(changes)
            else:
                self.write_migration_files(changes)
            if check_changes:
                sys.exit(1)

    def write_to_last_migration_files(self, changes):
        logger.debug(">>> Entering write_to_last_migration_files(changes=%s)", changes)
        logger.debug("write_to_last_migration_files(changes=%s): leaf_migration_nodes → %s", changes, leaf_migration_nodes)
        logger.debug("write_to_last_migration_files(self=%s,changes=%s): leaf_migration_nodes → %s", self, changes, leaf_migration_nodes)
        loader = MigrationLoader(connections[DEFAULT_DB_ALIAS])
        logger.debug("write_to_last_migration_files(changes=%s): loader → %s", changes, loader)
        logger.debug("write_to_last_migration_files(self=%s,changes=%s): loader → %s", self, changes, loader)
        new_changes = {}
        logger.debug("write_to_last_migration_files(self=%s,changes=%s): new_changes → %s", self, changes, new_changes)
        update_previous_migration_paths = {}
        logger.debug("write_to_last_migration_files(self=%s,changes=%s): update_previous_migration_paths → %s", self, changes, update_previous_migration_paths)
        for app_label, app_migrations in changes.items():
            # Find last migration.
            leaf_migration_nodes = loader.graph.leaf_nodes(app=app_label)
            if len(leaf_migration_nodes) == 0:
                raise CommandError(
                    f"App {app_label} has no migration, cannot update last migration."
                )
            leaf_migration_node = leaf_migration_nodes[0]
            logger.debug("write_to_last_migration_files(self=%s,changes=%s): leaf_migration_node → %s", self, changes, leaf_migration_node)
            # Multiple leaf nodes have already been checked earlier in command.
            leaf_migration = loader.graph.nodes[leaf_migration_node]
            logger.debug("write_to_last_migration_files(self=%s,changes=%s): leaf_migration → %s", self, changes, leaf_migration)
            # Updated migration cannot be a squash migration, a dependency of
            # another migration, and cannot be already applied.
            if leaf_migration.replaces:
                raise CommandError(
                    f"Cannot update squash migration '{leaf_migration}'."
                )
            if leaf_migration_node in loader.applied_migrations:
                raise CommandError(
                    f"Cannot update applied migration '{leaf_migration}'."
                )
            depending_migrations = [
                migration
                for migration in loader.disk_migrations.values()
                if leaf_migration_node in migration.dependencies
            ]
            if depending_migrations:
                formatted_migrations = ", ".join(
                    [f"'{migration}'" for migration in depending_migrations]
                )
                raise CommandError(
                    f"Cannot update migration '{leaf_migration}' that migrations "
                    f"{formatted_migrations} depend on."
                )
            # Build new migration.
            for migration in app_migrations:
                leaf_migration.operations.extend(migration.operations)

                for dependency in migration.dependencies:
                    if isinstance(dependency, SwappableTuple):
                        if settings.AUTH_USER_MODEL == dependency.setting:
                            leaf_migration.dependencies.append(
                                ("__setting__", "AUTH_USER_MODEL")
                            )
                        else:
                            leaf_migration.dependencies.append(dependency)
                    elif dependency[0] != migration.app_label:
                        leaf_migration.dependencies.append(dependency)
                        logger.debug("write_to_last_migration_files(changes=%s): suggested_name → %s", changes, suggested_name)
                        logger.debug("write_to_last_migration_files(changes=%s): optimizer → %s", changes, optimizer)
                        logger.debug("write_to_last_migration_files(self=%s,changes=%s): optimizer → %s", self, changes, optimizer)
            # Optimize migration.
            optimizer = MigrationOptimizer()
            leaf_migration.operations = optimizer.optimize(
                leaf_migration.operations, app_label
            )
            logger.debug("write_to_last_migration_files(changes=%s): name_fragment → %s", changes, name_fragment)
            logger.debug("write_to_last_migration_files(changes=%s): previous_migration_path → %s", changes, previous_migration_path)
            logger.debug("write_to_last_migration_files(self=%s,changes=%s): previous_migration_path → %s", self, changes, previous_migration_path)
            logger.debug("write_to_last_migration_files(self=%s,changes=%s): name_fragment → %s", self, changes, name_fragment)
            logger.debug("write_to_last_migration_files(self=%s,changes=%s): suggested_name → %s", self, changes, suggested_name)
            # Update name.
            previous_migration_path = MigrationWriter(leaf_migration).path
            name_fragment = self.migration_name or leaf_migration.suggest_name()
            suggested_name = leaf_migration.name[:4] + f"_{name_fragment}"
            if leaf_migration.name == suggested_name:
                new_name = leaf_migration.name + "_updated"
            else:
                new_name = suggested_name
                logger.debug("write_to_last_migration_files(self=%s,changes=%s): new_name → %s", self, changes, new_name)
            leaf_migration.name = new_name
            logger.debug("write_to_last_migration_files(self=%s,changes=%s): leaf_migration.name → %s", self, changes, leaf_migration.name)
            # Register overridden migration.
            new_changes[app_label] = [leaf_migration]
            update_previous_migration_paths[app_label] = previous_migration_path

        self.write_migration_files(new_changes, update_previous_migration_paths)
        logger.debug("<<< Exiting write_to_last_migration_files(changes=%s)", changes)

    def write_migration_files(self, changes, update_previous_migration_paths=None):
        """
        Take a changes dict and write them out as migration files.
        """
        logger.debug(">>> Entering write_migration_files(changes=%s,update_previous_migration_paths=%s)", changes, update_previous_migration_paths)
        directory_created = {}
        logger.debug("write_migration_files(self=%s,changes=%s,update_previous_migration_paths=%s): directory_created → %s", self, changes, update_previous_migration_paths, directory_created)
        for app_label, app_migrations in changes.items():
            if self.verbosity >= 1:
                self.log(self.style.MIGRATE_HEADING("Migrations for '%s':" % app_label))
            for migration in app_migrations:
                # Describe the migration
                writer = MigrationWriter(migration, self.include_header)
                logger.debug("write_migration_files(self=%s,changes=%s,update_previous_migration_paths=%s): writer → %s", self, changes, update_previous_migration_paths, writer)
                logger.debug("write_migration_files(changes=%s,update_previous_migration_paths=%s): writer → %s", changes, update_previous_migration_paths, writer)
                if self.verbosity >= 1:
                    # Display a relative path if it's below the current working
                    # directory, or an absolute path otherwise.
                    migration_string = self.get_relative_path(writer.path)
                    logger.debug("write_migration_files(self=%s,changes=%s,update_previous_migration_paths=%s): migration_string → %s", self, changes, update_previous_migration_paths, migration_string)
                    logger.debug("write_migration_files(changes=%s,update_previous_migration_paths=%s): migration_string → %s", changes, update_previous_migration_paths, migration_string)
                    self.log("  %s\n" % self.style.MIGRATE_LABEL(migration_string))
                    for operation in migration.operations:
                        self.log("    %s" % operation.formatted_description())
                    if self.scriptable:
                        self.stdout.write(migration_string)
                if not self.dry_run:
                    # Write the migrations file to the disk.
                    migrations_directory = os.path.dirname(writer.path)
                    logger.debug("write_migration_files(self=%s,changes=%s,update_previous_migration_paths=%s): migrations_directory → %s", self, changes, update_previous_migration_paths, migrations_directory)
                    logger.debug("write_migration_files(changes=%s,update_previous_migration_paths=%s): migrations_directory → %s", changes, update_previous_migration_paths, migrations_directory)
                    if not directory_created.get(app_label):
                        os.makedirs(migrations_directory, exist_ok=True)
                        init_path = os.path.join(migrations_directory, "__init__.py")
                        logger.debug("write_migration_files(self=%s,changes=%s,update_previous_migration_paths=%s): init_path → %s", self, changes, update_previous_migration_paths, init_path)
                        logger.debug("write_migration_files(changes=%s,update_previous_migration_paths=%s): init_path → %s", changes, update_previous_migration_paths, init_path)
                        if not os.path.isfile(init_path):
                            open(init_path, "w").close()
                        # We just do this once per app
                        directory_created[app_label] = True
                    migration_string = writer.as_string()
                    with open(writer.path, "w", encoding="utf-8") as fh:
                        fh.write(migration_string)
                        self.written_files.append(writer.path)
                    if update_previous_migration_paths:
                        logger.debug("write_migration_files(changes=%s,update_previous_migration_paths=%s): migration_path → %s", changes, update_previous_migration_paths, migration_path)
                        logger.debug("write_migration_files(self=%s,changes=%s,update_previous_migration_paths=%s): migration_path → %s", self, changes, update_previous_migration_paths, migration_path)
                        prev_path = update_previous_migration_paths[app_label]
                        logger.debug("write_migration_files(self=%s,changes=%s,update_previous_migration_paths=%s): prev_path → %s", self, changes, update_previous_migration_paths, prev_path)
                        rel_prev_path = self.get_relative_path(prev_path)
                        logger.debug("write_migration_files(self=%s,changes=%s,update_previous_migration_paths=%s): rel_prev_path → %s", self, changes, update_previous_migration_paths, rel_prev_path)
                        logger.debug("write_migration_files(changes=%s,update_previous_migration_paths=%s): rel_prev_path → %s", changes, update_previous_migration_paths, rel_prev_path)
                        if writer.needs_manual_porting:
                            migration_path = self.get_relative_path(writer.path)
                            self.log(
                                self.style.WARNING(
                                    f"Updated migration {migration_path} requires "
                                    f"manual porting.\n"
                                    f"Previous migration {rel_prev_path} was kept and "
                                    f"must be deleted after porting functions manually."
                                )
                            )
                        else:
                            os.remove(prev_path)
                            self.log(f"Deleted {rel_prev_path}")
                elif self.verbosity == 3:
                    # Alternatively, makemigrations --dry-run --verbosity 3
                    # will log the migrations rather than saving the file to
                    # the disk.
                    self.log(
                        self.style.MIGRATE_HEADING(
                            "Full migrations file '%s':" % writer.filename
                        )
                    )
                    self.log(writer.as_string())
        run_formatters(self.written_files, stderr=self.stderr)
        logger.debug("<<< Exiting write_migration_files(changes=%s,update_previous_migration_paths=%s)", changes, update_previous_migration_paths)

    @staticmethod
    def get_relative_path(path):
        logger.debug(">>> Entering get_relative_path(path=%s)", path)
        try:
            migration_string = os.path.relpath(path)
            logger.debug("get_relative_path(path=%s): migration_string → %s", path, migration_string)
        except ValueError:
            logger.error("Exception in get_relative_path(path=%s)", path, exc_info=True)
            migration_string = path
        if migration_string.startswith(".."):
            migration_string = path
        logger.debug("<<< Exiting get_relative_path(path=%s)", path)
        return migration_string

    def handle_merge(self, loader, conflicts):
        """
        Handles merging together conflicted migrations interactively,
        if it's safe; otherwise, advises on how to fix it.
        """
        logger.debug(">>> Entering handle_merge(loader=%s,conflicts=%s)", loader, conflicts)
        logger.debug("handle_merge(loader=%s,conflicts=%s): questioner → %s", loader, conflicts, questioner)
        logger.debug("handle_merge(self=%s,loader=%s,conflicts=%s): questioner → %s", self, loader, conflicts, questioner)
        if self.interactive:
            questioner = InteractiveMigrationQuestioner(prompt_output=self.log_output)
        else:
            questioner = MigrationQuestioner(defaults={"ask_merge": True})

        for app_label, migration_names in conflicts.items():
            # Grab out the migrations in question, and work out their
            # common ancestor.
            logger.debug("handle_merge(self=%s,loader=%s,conflicts=%s): migration.ancestry → %s", self, loader, conflicts, migration.ancestry)
            logger.debug("handle_merge(loader=%s,conflicts=%s): migration → %s", loader, conflicts, migration)
            logger.debug("handle_merge(self=%s,loader=%s,conflicts=%s): migration → %s", self, loader, conflicts, migration)
            merge_migrations = []
            logger.debug("handle_merge(self=%s,loader=%s,conflicts=%s): merge_migrations → %s", self, loader, conflicts, merge_migrations)
            for migration_name in migration_names:
                migration = loader.get_migration(app_label, migration_name)
                migration.ancestry = [
                    mig
                    for mig in loader.graph.forwards_plan((app_label, migration_name))
                    if mig[0] == migration.app_label
                ]
                merge_migrations.append(migration)
                logger.debug("<<< Exiting handle_merge(loader=%s,conflicts=%s)", loader, conflicts)

                logger.error("Exception in handle_merge(loader=%s,conflicts=%s)", loader, conflicts, exc_info=True)
            def all_items_equal(seq):
                logger.debug(">>> Entering all_items_equal(seq=%s)", seq)
                logger.debug("<<< Exiting all_items_equal(seq=%s)", seq)
                return all(item == seq[0] for item in seq[1:])

            merge_migrations_generations = zip(*(m.ancestry for m in merge_migrations))
            common_ancestor_count = sum(
                1
                for common_ancestor_generation in takewhile(
                    all_items_equal, merge_migrations_generations
                )
            )
            if not common_ancestor_count:
                raise ValueError(
                    "Could not find common ancestor of %s" % migration_names
                )
            # Now work out the operations along each divergent branch
            for migration in merge_migrations:
                migration.branch = migration.ancestry[common_ancestor_count:]
                migrations_ops = (
                    loader.get_migration(node_app, node_name).operations
                    for node_app, node_name in migration.branch
                )
                migration.merged_operations = sum(migrations_ops, [])
            # In future, this could use some of the Optimizer code
            # (can_optimize_through) to automatically see if they're
            # mergeable. For now, we always just prompt the user.
            if self.verbosity > 0:
                self.log(self.style.MIGRATE_HEADING("Merging %s" % app_label))
                for migration in merge_migrations:
                    self.log(self.style.MIGRATE_LABEL("  Branch %s" % migration.name))
                    for operation in migration.merged_operations:
                        self.log("    %s" % operation.formatted_description())
            if questioner.ask_merge(app_label):
                # If they still want to merge it, then write out an empty
                # file depending on the migrations needing merging.
                numbers = [
                    self.autodetector.parse_number(migration.name)
                    for migration in merge_migrations
                ]
                try:
                    biggest_number = max(x for x in numbers if x is not None)
                except ValueError:
                    biggest_number = 1
                subclass = type(
                    "Migration",
                    (Migration,),
                    {
                        "dependencies": [
                            (app_label, migration.name)
                            for migration in merge_migrations
                        ],
                    },
                )
                parts = ["%04i" % (biggest_number + 1)]
                if self.migration_name:
                    parts.append(self.migration_name)
                else:
                    parts.append("merge")
                    leaf_names = "_".join(
                        sorted(migration.name for migration in merge_migrations)
                    )
                    if len(leaf_names) > 47:
                        parts.append(get_migration_name_timestamp())
                    else:
                        parts.append(leaf_names)
                migration_name = "_".join(parts)
                new_migration = subclass(migration_name, app_label)
                writer = MigrationWriter(new_migration, self.include_header)

                if not self.dry_run:
                    # Write the merge migrations file to the disk
                    with open(writer.path, "w", encoding="utf-8") as fh:
                        fh.write(writer.as_string())
                    run_formatters([writer.path], stderr=self.stderr)
                    if self.verbosity > 0:
                        self.log("\nCreated new merge migration %s" % writer.path)
                        if self.scriptable:
                            self.stdout.write(writer.path)
                elif self.verbosity == 3:
                    # Alternatively, makemigrations --merge --dry-run
                    # --verbosity 3 will log the merge migrations rather than
                    # saving the file to the disk.
                    self.log(
                        self.style.MIGRATE_HEADING(
                            "Full merge migrations file '%s':" % writer.filename
                        )
                    )
                    self.log(writer.as_string())
