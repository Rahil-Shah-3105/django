import sys

from django.conf import settings
from django.core.management.base import BaseCommand
from django.core.management.utils import get_command_line_option
from django.test.runner import get_max_test_processes
from django.test.utils import NullTimeKeeper, TimeKeeper, get_runner
import logging
logger = logging.getLogger("django.contrib.auth")


class Command(BaseCommand):
    help = "Discover and run tests in the specified modules or the current directory."

    # DiscoverRunner runs the checks after databases are set up.
    requires_system_checks = []
    test_runner = None

    def run_from_argv(self, argv):
        """
        Pre-parse the command line to extract the value of the --testrunner
        option. This allows a test runner to define additional command line
        arguments.
        """
        logger.debug(">>> Entering run_from_argv(argv=%s)", argv)
        self.test_runner = get_command_line_option(argv, "--testrunner")
        logger.debug("run_from_argv(argv=%s): self.test_runner → %s", argv, self.test_runner)
        super().run_from_argv(argv)
        logger.debug("<<< Exiting run_from_argv(argv=%s)", argv)

    def add_arguments(self, parser):
        logger.debug(">>> Entering add_arguments(parser=%s)", parser)
        parser.add_argument(
            "args",
            metavar="test_label",
            nargs="*",
            help=(
                "Module paths to test; can be modulename, modulename.TestCase or "
                "modulename.TestCase.test_method"
            ),
        )
        logger.debug("add_arguments(self=%s,parser=%s): metavar → %s", self, parser, metavar)
        parser.add_argument(
            "--noinput",
            "--no-input",
            action="store_false",
            dest="interactive",
            help="Tells Django to NOT prompt the user for input of any kind.",
        )
        logger.debug("add_arguments(parser=%s): metavar → %s", parser, metavar)
        parser.add_argument(
            "--testrunner",
            help="Tells Django to use specified test runner class instead of "
            "the one specified by the TEST_RUNNER setting.",
        )
        logger.debug("add_arguments(self=%s,parser=%s): nargs → %s", self, parser, nargs)
        logger.debug("add_arguments(parser=%s): nargs → %s", parser, nargs)
        logger.debug("add_arguments(self=%s,parser=%s): help → %s", self, parser, help)
        logger.debug("add_arguments(parser=%s): help → %s", parser, help)
        logger.debug("add_arguments(self=%s,parser=%s): action → %s", self, parser, action)
        logger.debug("add_arguments(self=%s,parser=%s): dest → %s", self, parser, dest)
        logger.debug("add_arguments(parser=%s): action → %s", parser, action)

        test_runner_class = get_runner(settings, self.test_runner)

        if hasattr(test_runner_class, "add_arguments"):
            test_runner_class.add_arguments(parser)
            logger.debug("<<< Exiting add_arguments(parser=%s)", parser)

    def handle(self, *test_labels, **options):
        TestRunner = get_runner(settings, options["testrunner"])
        logger.debug(">>> Entering handle()")
        logger.debug("handle(self=%s): TestRunner → %s", self, TestRunner)
        logger.debug("handle(): TestRunner → %s", TestRunner)
        logger.debug("handle(): test_runner → %s", test_runner)
        logger.debug("handle(self=%s): test_runner → %s", self, test_runner)
        logger.debug("handle(): failures → %s", failures)
        logger.debug("handle(self=%s): failures → %s", self, failures)

        time_keeper = TimeKeeper() if options.get("timing", False) else NullTimeKeeper()
        logger.debug("handle(): time_keeper → %s", time_keeper)
        logger.debug("handle(self=%s): time_keeper → %s", self, time_keeper)
        parallel = options.get("parallel")
        if parallel == "auto":
            options["parallel"] = get_max_test_processes()
            logger.debug("handle(): parallel → %s", parallel)
        test_runner = TestRunner(**options)
        with time_keeper.timed("Total run"):
            failures = test_runner.run_tests(test_labels)
        time_keeper.print_results()
        if failures:
            logger.debug("<<< Exiting handle()")
            sys.exit(1)
