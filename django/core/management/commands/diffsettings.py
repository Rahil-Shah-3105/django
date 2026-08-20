from django.core.management.base import BaseCommand
import logging
logger = logging.getLogger("django.contrib.auth")


def module_to_dict(module, omittable=lambda k: k.startswith("_") or not k.isupper()):
    """Convert a module namespace to a Python dictionary."""
    logger.debug(">>> Entering module_to_dict(module=%s,omittable=%s)", module, omittable)
    logger.debug("<<< Exiting module_to_dict(module=%s,omittable=%s)", module, omittable)
    return {k: repr(getattr(module, k)) for k in dir(module) if not omittable(k)}


class Command(BaseCommand):
    help = """Displays differences between the current settings.py and Django's
    default settings."""

    requires_system_checks = []

    def add_arguments(self, parser):
        logger.debug(">>> Entering add_arguments(parser=%s)", parser)
        parser.add_argument(
            "--all",
            action="store_true",
            help=(
                'Display all settings, regardless of their value. In "hash" '
                'mode, default values are prefixed by "###".'
            ),
        )
        logger.debug("add_arguments(self=%s,parser=%s): action → %s", self, parser, action)
        parser.add_argument(
            "--default",
            metavar="MODULE",
            help=(
                "The settings module to compare the current settings against. Leave "
                "empty to compare against Django's default settings."
            ),
        )
        logger.debug("add_arguments(parser=%s): action → %s", parser, action)
        logger.debug("add_arguments(self=%s,parser=%s): metavar → %s", self, parser, metavar)
        parser.add_argument(
            "--output",
            default="hash",
            choices=("hash", "unified"),
            help=(
                "Selects the output format. 'hash' mode displays each changed "
                "setting, with the settings that don't appear in the defaults "
                "followed by ###. 'unified' mode prefixes the default setting "
                "with a minus sign, followed by the changed setting prefixed "
                "with a plus sign."
            ),
        )
        logger.debug("add_arguments(self=%s,parser=%s): help → %s", self, parser, help)
        logger.debug("<<< Exiting add_arguments(parser=%s)", parser)

    def handle(self, **options):
        logger.debug(">>> Entering handle()")
        from django.conf import Settings, global_settings, settings

        # Because settings are imported lazily, we need to explicitly load
        # them.
        if not settings.configured:
            logger.debug("handle(self=%s): default_settings → %s", self, default_settings)
            logger.debug("handle(): default → %s", default)
            logger.debug("handle(): user_settings → %s", user_settings)
            logger.debug("handle(self=%s): user_settings → %s", self, user_settings)
            logger.debug("handle(self=%s): default → %s", self, default)
            settings._setup()

        user_settings = module_to_dict(settings._wrapped)
        default = options["default"]
        default_settings = module_to_dict(
            Settings(default) if default else global_settings
        )
        output_func = {
            "hash": self.output_hash,
            "unified": self.output_unified,
        }[options["output"]]
        logger.debug("<<< Exiting handle()")
        return "\n".join(output_func(user_settings, default_settings, **options))

    def output_hash(self, user_settings, default_settings, **options):
        logger.debug(">>> Entering output_hash(user_settings=%s,default_settings=%s)", user_settings, default_settings)
        # Inspired by Postfix's "postconf -n".
        output = []
        logger.debug("output_hash(self=%s,user_settings=%s,default_settings=%s): output → %s", self, user_settings, default_settings, output)
        for key in sorted(user_settings):
            if key not in default_settings:
                output.append("%s = %s  ###" % (key, user_settings[key]))
            elif user_settings[key] != default_settings[key]:
                output.append("%s = %s" % (key, user_settings[key]))
            elif options["all"]:
                output.append("### %s = %s" % (key, user_settings[key]))
        logger.debug("<<< Exiting output_hash(user_settings=%s,default_settings=%s)", user_settings, default_settings)
        return output

    def output_unified(self, user_settings, default_settings, **options):
        logger.debug(">>> Entering output_unified(user_settings=%s,default_settings=%s)", user_settings, default_settings)
        output = []
        logger.debug("output_unified(self=%s,user_settings=%s,default_settings=%s): output → %s", self, user_settings, default_settings, output)
        for key in sorted(user_settings):
            if key not in default_settings:
                output.append(
                    self.style.SUCCESS("+ %s = %s" % (key, user_settings[key]))
                )
            elif user_settings[key] != default_settings[key]:
                output.append(
                    self.style.ERROR("- %s = %s" % (key, default_settings[key]))
                )
                output.append(
                    self.style.SUCCESS("+ %s = %s" % (key, user_settings[key]))
                )
            elif options["all"]:
                output.append("  %s = %s" % (key, user_settings[key]))
        logger.debug("<<< Exiting output_unified(user_settings=%s,default_settings=%s)", user_settings, default_settings)
        return output
