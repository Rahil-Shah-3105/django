import itertools

from django.apps import apps
from django.contrib.contenttypes.models import ContentType
from django.core.management import BaseCommand
from django.db import DEFAULT_DB_ALIAS, connections, router
from django.db.models.deletion import Collector
import logging
logger = logging.getLogger("django.contrib.auth")


class Command(BaseCommand):
    help = "Deletes stale content types in the database."

    def add_arguments(self, parser):
        logger.debug(">>> Entering add_arguments(parser=%s)", parser)
        parser.add_argument(
            "--noinput",
            "--no-input",
            action="store_false",
            dest="interactive",
            help="Tells Django to NOT prompt the user for input of any kind.",
        )
        logger.debug("add_arguments(self=%s,parser=%s): action → %s", self, parser, action)
        parser.add_argument(
            "--database",
            default=DEFAULT_DB_ALIAS,
            choices=tuple(connections),
            help='Nominates the database to use. Defaults to the "default" database.',
        )
        logger.debug("add_arguments(parser=%s): action → %s", parser, action)
        logger.debug("add_arguments(parser=%s): dest → %s", parser, dest)
        parser.add_argument(
            "--include-stale-apps",
            action="store_true",
            default=False,
            help=(
                "Deletes stale content types including ones from previously "
                "installed apps that have been removed from INSTALLED_APPS."
            ),
        )
        logger.debug("add_arguments(self=%s,parser=%s): dest → %s", self, parser, dest)
        logger.debug("<<< Exiting add_arguments(parser=%s)", parser)

    def handle(self, **options):
        logger.debug(">>> Entering handle()")
        import time; __log_start = time.time()
        db = options["database"]
        logger.debug("handle(): db → %s", db)
        include_stale_apps = options["include_stale_apps"]
        logger.debug("handle(): include_stale_apps → %s", include_stale_apps)
        logger.debug("handle(self=%s): include_stale_apps → %s", self, include_stale_apps)
        interactive = options["interactive"]
        logger.debug("handle(): interactive → %s", interactive)
        logger.debug("handle(self=%s): interactive → %s", self, interactive)
        verbosity = options["verbosity"]
        logger.debug("handle(): verbosity → %s", verbosity)
        logger.debug("handle(self=%s): verbosity → %s", self, verbosity)

        if not router.allow_migrate_model(db, ContentType):
            return
        ContentType.objects.clear_cache()

        logger.debug("<<< Exiting handle()")
        apps_content_types = itertools.groupby(
            ContentType.objects.using(db).order_by("app_label", "model"),
            lambda obj: obj.app_label,
        )
        logger.info("handle()=: database operation took %s ms", int((time.time() - __log_start) * 1000))
        logger.debug("handle(self=%s): apps_content_types → %s", self, apps_content_types)
        for app_label, content_types in apps_content_types:
            if not include_stale_apps and app_label not in apps.app_configs:
                continue
            to_remove = [ct for ct in content_types if ct.model_class() is None]
            logger.debug("handle(self=%s): to_remove → %s", self, to_remove)
            # Confirm that the content type is stale before deletion.
            using = router.db_for_write(ContentType)
            logger.debug("handle(self=%s): using → %s", self, using)
            if to_remove:
                if interactive:
                    ct_info = []
                    logger.debug("handle(self=%s): ct_info → %s", self, ct_info)
                    for ct in to_remove:
                        ct_info.append(
                            "    - Content type for %s.%s" % (ct.app_label, ct.model)
                        )
                        collector = Collector(
                            using=using, origin=ct, force_collection=True
                        )
                        collector.collect([ct])

                        for obj_type, objs in collector.data.items():
                            if objs != {ct}:
                                ct_info.append(
                                    "    - %s %s object(s)"
                                    % (
                                        len(objs),
                                        obj_type._meta.label,
                                    )
                                )
                    content_type_display = "\n".join(ct_info)
                    logger.debug("handle(self=%s): content_type_display → %s", self, content_type_display)
                    self.stdout.write(
                        "Some content types in your database are stale and can be "
                        "deleted.\n"
                        "Any objects that depend on these content types will also be "
                        "deleted.\n"
                        "The content types and dependent objects that would be deleted "
                        "are:\n\n"
                        f"{content_type_display}\n\n"
                        "This list doesn't include any cascade deletions to data "
                        "outside of Django\n"
                        "models (uncommon).\n\n"
                        "Are you sure you want to delete these content types?\n"
                        "If you're unsure, answer 'no'."
                    )
                    ok_to_delete = input("Type 'yes' to continue, or 'no' to cancel: ")
                else:
                    ok_to_delete = "yes"

                if ok_to_delete == "yes":
                    for ct in to_remove:
                        if verbosity >= 2:
                            self.stdout.write(
                                "Deleting stale content type '%s | %s'"
                                % (ct.app_label, ct.model)
                            )
                        ct.delete()
                        logger.info("handle()=: delete operation took %s ms", int((time.time() - __log_start) * 1000))
                else:
                    if verbosity >= 2:
                        self.stdout.write("Stale content types remain.")
