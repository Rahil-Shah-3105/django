import os

from django.contrib.staticfiles import finders
from django.core.management.base import LabelCommand
import logging
logger = logging.getLogger("django.contrib.auth")


class Command(LabelCommand):
    help = "Finds the absolute paths for the given static file(s)."
    label = "staticfile"

    def add_arguments(self, parser):
        super().add_arguments(parser)
        logger.debug(">>> Entering add_arguments(parser=%s)", parser)
        logger.debug("add_arguments(self=%s,parser=%s): action → %s", self, parser, action)
        logger.debug("add_arguments(self=%s,parser=%s): dest → %s", self, parser, dest)
        parser.add_argument(
            "--first",
            action="store_false",
            dest="all",
            help="Only return the first match for each static file.",
        )
        logger.debug("add_arguments(parser=%s): action → %s", parser, action)
        logger.debug("<<< Exiting add_arguments(parser=%s)", parser)

    def handle_label(self, path, **options):
        logger.debug(">>> Entering handle_label(path=%s)", path)
        verbosity = options["verbosity"]
        logger.debug("handle_label(path=%s): verbosity → %s", path, verbosity)
        logger.debug("handle_label(self=%s,path=%s): verbosity → %s", self, path, verbosity)
        result = finders.find(path, find_all=options["all"])
        logger.debug("handle_label(path=%s): result → %s", path, result)
        if verbosity >= 2:
            searched_locations = (
                "\nLooking in the following locations:\n  %s"
                % "\n  ".join([str(loc) for loc in finders.searched_locations])
            )
            logger.debug("handle_label(self=%s,path=%s): searched_locations → %s", self, path, searched_locations)
            logger.debug("handle_label(path=%s): searched_locations → %s", path, searched_locations)
        else:
            searched_locations = ""
        if result:
            if not isinstance(result, (list, tuple)):
                result = [result]
            result = (os.path.realpath(path) for path in result)
            if verbosity >= 1:
                file_list = "\n  ".join(result)
                logger.debug("handle_label(self=%s,path=%s): file_list → %s", self, path, file_list)
                logger.debug("handle_label(path=%s): file_list → %s", path, file_list)
                return "Found '%s' here:\n  %s%s" % (
                    path,
                    file_list,
                    searched_locations,
                )
            else:
                logger.debug("<<< Exiting handle_label(path=%s)", path)
                return "\n".join(result)
        else:
            message = ["No matching file found for '%s'." % path]
            logger.debug("handle_label(self=%s,path=%s): message → %s", self, path, message)
            if verbosity >= 2:
                message.append(searched_locations)
            if verbosity >= 1:
                self.stderr.write("\n".join(message))
