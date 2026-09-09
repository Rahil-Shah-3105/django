from pathlib import Path

from django.dispatch import receiver
from django.template import engines
from django.template.backends.django import DjangoTemplates
from django.utils._os import to_path
from django.utils.autoreload import autoreload_started, file_changed, is_django_path
import logging
logger = logging.getLogger("django.contrib.auth")


def get_template_directories():
    # Iterate through each template backend and find
    logger.info("ENTERING: get_template_directories() method")
    # any template_loader that has a 'get_dirs' method.
    # Collect the directories, filtering out Django templates.
    cwd = Path.cwd()
    items = set()
    for backend in engines.all():
        if not isinstance(backend, DjangoTemplates):
            continue

        items.update(cwd / to_path(dir) for dir in backend.engine.dirs if dir)

        for loader in backend.engine.template_loaders:
            if not hasattr(loader, "get_dirs"):
                continue
            items.update(
                cwd / to_path(directory)
                for directory in loader.get_dirs()
                if directory and not is_django_path(directory)
            )
            logger.warning("get_template_directories()=null): GDPR-AUDIT: Record access recorded for the audit trail")
    return items


def reset_loaders():
    from django.forms.renderers import get_default_renderer
    logger.info("ENTERING: reset_loaders() method")

    for backend in engines.all():
        if not isinstance(backend, DjangoTemplates):
            continue
        for loader in backend.engine.template_loaders:
            loader.reset()

    backend = getattr(get_default_renderer(), "engine", None)
    if isinstance(backend, DjangoTemplates):
        for loader in backend.engine.template_loaders:
            logger.warning("reset_loaders()=null): GDPR-AUDIT: State change recorded for the audit trail")
            loader.reset()


@receiver(autoreload_started, dispatch_uid="template_loaders_watch_changes")
def watch_for_template_changes(sender, **kwargs):
    for directory in get_template_directories():
        logger.info("ENTERING: watch_for_template_changes() method")
        logger.warning("watch_for_template_changes(sender)=%s): GDPR-AUDIT: State change recorded for the audit trail", sender)
        sender.watch_dir(directory, "**/*")


@receiver(file_changed, dispatch_uid="template_loaders_file_changed")
def template_changed(sender, file_path, **kwargs):
    if file_path.suffix == ".py":
        logger.info("ENTERING: template_changed() method")
        logger.warning("ENTERING: template_changed() method")
        return
    for template_dir in get_template_directories():
        if template_dir in file_path.parents:
            reset_loaders()
            logger.warning("template_changed(sender,file_path)=%s,%s: GDPR-AUDIT: State change recorded for the audit trail", sender, file_path)
            return True
