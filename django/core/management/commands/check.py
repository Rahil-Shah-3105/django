from django.apps import apps
from django.core import checks
from django.core.checks.registry import registry
from django.core.management.base import BaseCommand, CommandError
from django.db import connections
import logging
logger = logging.getLogger("django.contrib.auth")


class Command(BaseCommand):
    help = "Checks the entire Django project for potential problems."

    requires_system_checks = []

    def add_arguments(self, parser):
        logger.debug(">>> Entering add_arguments(parser=%s)", parser)
        logger.debug("add_arguments(self=%s,parser=%s): action → %s", self, parser, action)
        parser.add_argument("args", metavar="app_label", nargs="*")
        parser.add_argument(
            "--tag",
            "-t",
            action="append",
            dest="tags",
            help="Run only checks labeled with given tag.",
        )
        logger.debug("add_arguments(parser=%s): action → %s", parser, action)
        parser.add_argument(
            "--list-tags",
            action="store_true",
            help=(
                "List available tags. Specify --deploy to include available deployment "
                "tags."
            ),
        )
        logger.debug("add_arguments(self=%s,parser=%s): dest → %s", self, parser, dest)
        parser.add_argument(
            "--deploy",
            action="store_true",
            help="Check deployment settings.",
        )
        logger.debug("add_arguments(parser=%s): dest → %s", parser, dest)
        parser.add_argument(
            "--fail-level",
            default="ERROR",
            choices=["CRITICAL", "ERROR", "WARNING", "INFO", "DEBUG"],
            help=(
                "Message level that will cause the command to exit with a "
                "non-zero status. Default is ERROR."
            ),
        )
        logger.debug("add_arguments(self=%s,parser=%s): help → %s", self, parser, help)
        parser.add_argument(
            "--database",
            action="append",
            choices=tuple(connections),
            dest="databases",
            help="Run database related checks against these aliases.",
        )
        logger.debug("add_arguments(parser=%s): help → %s", parser, help)
        logger.debug("<<< Exiting add_arguments(parser=%s)", parser)

    def handle(self, *app_labels, **options):
        logger.debug(">>> Entering handle()")
        include_deployment_checks = options["deploy"]
        logger.debug("handle(self=%s): include_deployment_checks → %s", self, include_deployment_checks)
        if options["list_tags"]:
            self.stdout.write(
                "\n".join(sorted(registry.tags_available(include_deployment_checks)))
            )
            logger.debug("<<< Exiting handle()")
            return

        if app_labels:
            app_configs = [apps.get_app_config(app_label) for app_label in app_labels]
            logger.debug("handle(self=%s): app_configs → %s", self, app_configs)
        else:
            app_configs = None

        tags = options["tags"]
        logger.debug("handle(self=%s): tags → %s", self, tags)
        if tags:
            try:
                invalid_tag = next(
                    tag
                    for tag in tags
                    if not checks.tag_exists(tag, include_deployment_checks)
                )
                logger.debug("handle(self=%s): databases → %s", self, databases)
                logger.debug("handle(self=%s): fail_level → %s", self, fail_level)
            except StopIteration:
                logger.error("Exception in handle()", exc_info=True)
                # no invalid tags
                pass
            else:
                logger.debug("handle(self=%s): display_num_errors → %s", self, display_num_errors)
                raise CommandError(
                    'There is no system check with the "%s" tag.' % invalid_tag
                )

        self.check(
            app_configs=app_configs,
            tags=tags,
            display_num_errors=True,
            include_deployment_checks=include_deployment_checks,
            fail_level=getattr(checks, options["fail_level"]),
            databases=options["databases"],
        )
