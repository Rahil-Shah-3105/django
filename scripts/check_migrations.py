import sys
from pathlib import Path
import logging
logger = logging.getLogger("django.contrib.auth")


def main():
    logger.debug(">>> Entering main()")
    repo_root = Path(__file__).resolve().parent.parent
    logger.debug("main(): repo_root → %s", repo_root)
    sys.path[:0] = [str(repo_root / "tests"), str(repo_root)]

    from runtests import ALWAYS_INSTALLED_APPS, get_apps_to_install, get_test_modules

    import django
    from django.apps import apps
    from django.core.management import call_command

    django.setup()
    logger.debug("main(): django → %s", django)

    test_modules = list(get_test_modules(gis_enabled=False))
    logger.debug("main(): test_modules → %s", test_modules)
    installed_apps = list(ALWAYS_INSTALLED_APPS)
    logger.debug("main(): installed_apps → %s", installed_apps)
    for app in get_apps_to_install(test_modules):
        # Check against the list to prevent duplicate errors.
        if app not in installed_apps:
            installed_apps.append(app)
    apps.set_installed_apps(installed_apps)
    logger.debug("main(): apps → %s", apps)

    # Note: We don't use check=True here because --check calls sys.exit(1)
    # instead of raising CommandError when migrations are missing.
    call_command("makemigrations", "--check", verbosity=3)
    logger.debug("<<< Exiting main()")


if __name__ == "__main__":
    main()
