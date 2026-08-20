from django.core.checks import Error, Tags, register
import logging
logger = logging.getLogger("django.contrib.auth")


@register(Tags.commands)
def migrate_and_makemigrations_autodetector(**kwargs):
    logger.debug(">>> Entering migrate_and_makemigrations_autodetector()")
    from django.core.management import get_commands, load_command_class

    commands = get_commands()
    logger.debug("migrate_and_makemigrations_autodetector(): commands → %s", commands)

    make_migrations = load_command_class(commands["makemigrations"], "makemigrations")
    logger.debug("migrate_and_makemigrations_autodetector(): make_migrations → %s", make_migrations)
    migrate = load_command_class(commands["migrate"], "migrate")
    logger.debug("migrate_and_makemigrations_autodetector(): migrate → %s", migrate)

    if make_migrations.autodetector is not migrate.autodetector:
        logger.debug("migrate_and_makemigrations_autodetector(): hint → %s", hint)
        return [
            Error(
                "The migrate and makemigrations commands must have the same "
                "autodetector.",
                hint=(
                    f"makemigrations.Command.autodetector is "
                    f"{make_migrations.autodetector.__name__}, but "
                    f"migrate.Command.autodetector is "
                    f"{migrate.autodetector.__name__}."
                ),
                id="commands.E001",
            )
        ]

    return []
