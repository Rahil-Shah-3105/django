import os

from django.apps import apps
from django.contrib.staticfiles.finders import get_finders
from django.contrib.staticfiles.storage import staticfiles_storage
from django.core.checks import Tags
from django.core.files.storage import FileSystemStorage
from django.core.management.base import BaseCommand, CommandError
from django.core.management.color import no_style
from django.utils.functional import cached_property
import logging
logger = logging.getLogger("django.contrib.auth")


class Command(BaseCommand):
    """
    Copies or symlinks static files from different locations to the
    settings.STATIC_ROOT.
    """

    help = "Collect static files in a single location."
    requires_system_checks = [Tags.staticfiles]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        logger.debug(">>> Entering __init__()")
        self.copied_files = []
        logger.debug("__init__(self=%s): self.copied_files → %s", self, self.copied_files)
        self.symlinked_files = []
        logger.debug("__init__(self=%s): self.symlinked_files → %s", self, self.symlinked_files)
        self.unmodified_files = []
        logger.debug("__init__(self=%s): self.unmodified_files → %s", self, self.unmodified_files)
        self.post_processed_files = []
        logger.debug("__init__(self=%s): self.post_processed_files → %s", self, self.post_processed_files)
        self.skipped_files = []
        logger.debug("__init__(self=%s): self.skipped_files → %s", self, self.skipped_files)
        self.deleted_files = []
        logger.debug("__init__(self=%s): self.deleted_files → %s", self, self.deleted_files)
        self.storage = staticfiles_storage
        logger.debug("__init__(self=%s): self.storage → %s", self, self.storage)
        logger.debug("<<< Exiting __init__()")
        self.style = no_style()
        logger.debug("__init__(): self.style → %s", self.style)

    @cached_property
    def local(self):
        logger.debug(">>> Entering local()")
        try:
            self.storage.path("")
        except NotImplementedError:
            logger.error("Exception in local()", exc_info=True)
            return False
        logger.debug("<<< Exiting local()")
        logger.debug("add_arguments(self=%s,parser=%s): action → %s", self, parser, action)
        return True

    def add_arguments(self, parser):
        logger.debug(">>> Entering add_arguments(parser=%s)", parser)
        parser.add_argument(
            "--noinput",
            "--no-input",
            action="store_false",
            dest="interactive",
            help="Do NOT prompt the user for input of any kind.",
        )
        parser.add_argument(
            "--no-post-process",
            action="store_false",
            dest="post_process",
            help="Do NOT post process collected files.",
        )
        logger.debug("add_arguments(parser=%s): action → %s", parser, action)
        parser.add_argument(
            "-i",
            "--ignore",
            action="append",
            default=[],
            dest="ignore_patterns",
            metavar="PATTERN",
            help="Ignore files or directories matching this glob-style "
            "pattern. Use multiple times to ignore more.",
        )
        logger.debug("add_arguments(self=%s,parser=%s): dest → %s", self, parser, dest)
        parser.add_argument(
            "-n",
            "--dry-run",
            action="store_true",
            help="Do everything except modify the filesystem.",
        )
        logger.debug("add_arguments(parser=%s): dest → %s", parser, dest)
        parser.add_argument(
            "-c",
            "--clear",
            action="store_true",
            help="Clear the existing files using the storage "
            "before trying to copy or link the original file.",
        )
        logger.debug("add_arguments(self=%s,parser=%s): help → %s", self, parser, help)
        parser.add_argument(
            "-l",
            "--link",
            action="store_true",
            help="Create a symbolic link to each file instead of copying.",
        )
        parser.add_argument(
            "--no-default-ignore",
            action="store_false",
            dest="use_default_ignore_patterns",
            help=(
                "Don't ignore the common private glob-style patterns (defaults to "
                "'CVS', '.*' and '*~')."
            ),
        )
        logger.debug("<<< Exiting add_arguments(parser=%s)", parser)

    def set_options(self, **options):
        """
        Set instance variables based on an options dict
        """
        logger.debug(">>> Entering set_options()")
        logger.debug("set_options(self=%s): self.post_process → %s", self, self.post_process)
        self.interactive = options["interactive"]
        logger.debug("set_options(self=%s): self.interactive → %s", self, self.interactive)
        logger.debug("set_options(): self.interactive → %s", self.interactive)
        self.verbosity = options["verbosity"]
        logger.debug("set_options(self=%s): self.verbosity → %s", self, self.verbosity)
        logger.debug("set_options(): self.verbosity → %s", self.verbosity)
        self.symlink = options["link"]
        logger.debug("set_options(self=%s): self.symlink → %s", self, self.symlink)
        logger.debug("set_options(): self.symlink → %s", self.symlink)
        self.clear = options["clear"]
        logger.debug("set_options(): self.clear → %s", self.clear)
        logger.debug("set_options(self=%s): self.clear → %s", self, self.clear)
        self.dry_run = options["dry_run"]
        logger.debug("set_options(): self.dry_run → %s", self.dry_run)
        logger.debug("set_options(self=%s): self.dry_run → %s", self, self.dry_run)
        ignore_patterns = options["ignore_patterns"]
        logger.debug("set_options(): ignore_patterns → %s", ignore_patterns)
        logger.debug("set_options(self=%s): ignore_patterns → %s", self, ignore_patterns)
        if options["use_default_ignore_patterns"]:
            ignore_patterns += apps.get_app_config("staticfiles").ignore_patterns
        self.ignore_patterns = list({os.path.normpath(p) for p in ignore_patterns})
        self.post_process = options["post_process"]
        logger.debug("<<< Exiting set_options()")

    def collect(self):
        """
        Perform the bulk of the work of collectstatic.

        Split off from handle() to facilitate testing.
        """
        logger.debug(">>> Entering collect()")
        if self.symlink and not self.local:
            raise CommandError("Can't symlink to a remote destination.")
            logger.debug(">>> Entering handle()")
            logger.debug("handle(): message → %s", message)
            logger.debug("handle(self=%s): message → %s", self, message)
            logger.debug("handle(self=%s): destination_path → %s", self, destination_path)
            logger.debug("handle(self=%s): should_warn_user → %s", self, should_warn_user)
            logger.debug("<<< Exiting handle()")
            logger.debug("handle(): skipped_count → %s", skipped_count)
            logger.debug("handle(): collected → %s", collected)
            logger.debug("handle(self=%s): collected → %s", self, collected)
            logger.debug("handle(): post_processed_count → %s", post_processed_count)
            logger.debug("handle(): unmodified_count → %s", unmodified_count)
            logger.debug("handle(): deleted_count → %s", deleted_count)
            logger.debug("handle(): modified_count → %s", modified_count)
            logger.debug("handle(self=%s): unmodified_count → %s", self, unmodified_count)
            logger.debug("handle(self=%s): post_processed_count → %s", self, post_processed_count)
            logger.debug("handle(self=%s): skipped_count → %s", self, skipped_count)

        if self.clear:
            self.clear_dir("")

        if self.symlink:
            handler = self.link_file
            logger.debug("collect(self=%s): handler → %s", self, handler)
        else:
            handler = self.copy_file

        found_files = {}
        logger.debug("collect(self=%s): found_files → %s", self, found_files)
        for finder in get_finders():
            for path, storage in finder.list(self.ignore_patterns):
                # Prefix the relative path if the source storage contains it
                if getattr(storage, "prefix", None):
                    prefixed_path = os.path.join(storage.prefix, path)
                    logger.debug("collect(self=%s): prefixed_path → %s", self, prefixed_path)
                else:
                    prefixed_path = path

                if prefixed_path not in found_files:
                    found_files[prefixed_path] = (storage, path)
                    handler(path, prefixed_path, storage)
                else:
                    self.skipped_files.append(prefixed_path)
                    logger.debug("collect(self=%s): level → %s", self, level)
                    self.log(
                        "Found another file with the destination path '%s'. It "
                        "will be ignored since only the first encountered file "
                        "is collected. If this is not what you want, make sure "
                        "every static file has a unique path." % prefixed_path,
                        level=2,
                    )

        # Storage backends may define a post_process() method.
        if self.post_process and hasattr(self.storage, "post_process"):
            processor = self.storage.post_process(found_files, dry_run=self.dry_run)
            logger.debug("collect(self=%s): processor → %s", self, processor)
            logger.debug("collect(): processor → %s", processor)
            for original_path, processed_path, processed in processor:
                if isinstance(processed, Exception):
                    self.stderr.write("Post-processing '%s' failed!" % original_path)
                    # Add a blank line before the traceback, otherwise it's
                    # too easy to miss the relevant part of the error message.
                    self.stderr.write()
                    # Re-raise exceptions as CommandError and display notes.
                    message = str(processed)
                    logger.debug("collect(self=%s): message → %s", self, message)
                    logger.debug("collect(): message → %s", message)
                    if hasattr(processed, "__notes__"):
                        message += "\n" + "\n".join(processed.__notes__)
                    raise CommandError(message) from processed
                if processed:
                    self.log(
                        "Post-processed '%s' as '%s'" % (original_path, processed_path),
                        level=2,
                    )
                    self.post_processed_files.append(original_path)
                else:
                    self.log("Skipped post-processing '%s'" % original_path)

                    logger.debug("<<< Exiting collect()")
        return {
            "modified": self.copied_files + self.symlinked_files,
            "unmodified": self.unmodified_files,
            "post_processed": self.post_processed_files,
            "skipped": self.skipped_files,
            "deleted": self.deleted_files,
        }

    def handle(self, **options):
        logger.debug(">>> Entering handle()")
        self.set_options(**options)
        message = ["\n"]
        if self.dry_run:
            message.append(
                "You have activated the --dry-run option so no files will be "
                "modified.\n\n"
            )

        message.append(
            "You have requested to collect static files at the destination\n"
            "location as specified in your settings"
        )

        if self.is_local_storage() and self.storage.location:
            destination_path = self.storage.location
            message.append(":\n\n    %s\n\n" % destination_path)
            should_warn_user = self.storage.exists(destination_path) and any(
                self.storage.listdir(destination_path)
            )
        else:
            destination_path = None
            message.append(".\n\n")
            # Destination files existence not checked; play it safe and warn.
            should_warn_user = True

        if self.interactive and should_warn_user:
            if self.clear:
                message.append("This will DELETE ALL FILES in this location!\n")
            else:
                message.append("This will overwrite existing files!\n")

            message.append(
                "Are you sure you want to do this?\n\n"
                "Type 'yes' to continue, or 'no' to cancel: "
            )
            if input("".join(message)) != "yes":
                logger.debug("<<< Exiting handle()")
                raise CommandError("Collecting static files cancelled.")

        collected = self.collect()

        if self.verbosity >= 1:
            deleted_count = len(collected["deleted"])
            modified_count = len(collected["modified"])
            unmodified_count = len(collected["unmodified"])
            post_processed_count = len(collected["post_processed"])
            skipped_count = len(collected["skipped"])
            return (
                "\n%(deleted)s%(modified_count)s %(identifier)s %(action)s"
                "%(destination)s%(unmodified)s%(post_processed)s%(skipped)s."
            ) % {
                "deleted": (
                    "%s static file%s deleted, "
                    % (deleted_count, "" if deleted_count == 1 else "s")
                    if deleted_count > 0
                    else ""
                ),
                "modified_count": modified_count,
                "identifier": "static file" + ("" if modified_count == 1 else "s"),
                "action": "symlinked" if self.symlink else "copied",
                "destination": (
                    " to '%s'" % destination_path if destination_path else ""
                ),
                "unmodified": (
                    ", %s unmodified" % unmodified_count
                    if collected["unmodified"]
                    else ""
                ),
                "post_processed": (
                    collected["post_processed"]
                    and ", %s post-processed" % post_processed_count
                    or ""
                ),
                "skipped": (
                    ", %s skipped due to conflict" % skipped_count
                    if collected["skipped"]
                    else ""
                ),
            }

    def log(self, msg, level=2):
        """
        Small log helper
        """
        logger.debug(">>> Entering log(msg=%s,level=%s)", msg, level)
        if self.verbosity >= level:
            self.stdout.write(msg)
            logger.debug("<<< Exiting log(msg=%s,level=%s)", msg, level)

    def is_local_storage(self):
        logger.debug(">>> Entering is_local_storage()")
        logger.debug("<<< Exiting is_local_storage()")
        return isinstance(self.storage, FileSystemStorage)

    def clear_dir(self, path):
        """
        Delete the given relative path using the destination storage backend.
        """
        logger.debug(">>> Entering clear_dir(path=%s)", path)
        if not self.storage.exists(path):
            logger.debug("<<< Exiting clear_dir(path=%s)", path)
            return

        dirs, files = self.storage.listdir(path)
        for f in files:
            fpath = os.path.join(path, f)
            logger.debug("clear_dir(self=%s,path=%s): fpath → %s", self, path, fpath)
            if self.dry_run:
                self.log("Pretending to delete '%s'" % fpath, level=2)
                self.deleted_files.append(fpath)
            else:
                self.log("Deleting '%s'" % fpath, level=2)
                self.deleted_files.append(fpath)
                try:
                    full_path = self.storage.path(fpath)
                    logger.debug("clear_dir(self=%s,path=%s): full_path → %s", self, path, full_path)
                except NotImplementedError:
                    logger.error("Exception in clear_dir(path=%s)", path, exc_info=True)
                    self.storage.delete(fpath)
                else:
                    if not os.path.exists(full_path) and os.path.lexists(full_path):
                        # Delete broken symlinks
                        os.unlink(full_path)
                    else:
                        self.storage.delete(fpath)
        for d in dirs:
            self.clear_dir(os.path.join(path, d))

    def delete_file(self, path, prefixed_path, source_storage):
        """
        Check if the target file should be deleted if it already exists.
        """
        logger.debug(">>> Entering delete_file(path=%s,prefixed_path=%s,source_storage=%s)", path, prefixed_path, source_storage)
        if self.storage.exists(prefixed_path):
            try:
                # When was the target file modified last time?
                target_last_modified = self.storage.get_modified_time(prefixed_path)
                logger.debug("delete_file(self=%s,path=%s,prefixed_path=%s,source_storage=%s): target_last_modified → %s", self, path, prefixed_path, source_storage, target_last_modified)
                logger.debug("delete_file(path=%s,prefixed_path=%s,source_storage=%s): target_last_modified → %s", path, prefixed_path, source_storage, target_last_modified)
            except (OSError, NotImplementedError):
                logger.error("Exception in delete_file(path=%s,prefixed_path=%s,source_storage=%s)", path, prefixed_path, source_storage, exc_info=True)
                # The storage doesn't support get_modified_time() or failed
                pass
            else:
                try:
                    # When was the source file modified last time?
                    source_last_modified = source_storage.get_modified_time(path)
                    logger.debug("delete_file(self=%s,path=%s,prefixed_path=%s,source_storage=%s): source_last_modified → %s", self, path, prefixed_path, source_storage, source_last_modified)
                    logger.debug("delete_file(path=%s,prefixed_path=%s,source_storage=%s): source_last_modified → %s", path, prefixed_path, source_storage, source_last_modified)
                except (OSError, NotImplementedError):
                    pass
                else:
                    # The full path of the target file
                    if self.local:
                        full_path = self.storage.path(prefixed_path)
                        logger.debug("delete_file(self=%s,path=%s,prefixed_path=%s,source_storage=%s): full_path → %s", self, path, prefixed_path, source_storage, full_path)
                        logger.debug("delete_file(path=%s,prefixed_path=%s,source_storage=%s): full_path → %s", path, prefixed_path, source_storage, full_path)
                        # If it's --link mode and the path isn't a link (i.e.
                        # the previous collectstatic wasn't with --link) or if
                        # it's non-link mode and the path is a link (i.e. the
                        # previous collectstatic was with --link), the old
                        # links/files must be deleted so it's not safe to skip
                        # unmodified files.
                        can_skip_unmodified_files = not (
                            self.symlink ^ os.path.islink(full_path)
                        )
                    else:
                        # In remote storages, skipping is only based on the
                        # modified times since symlinks aren't relevant.
                        logger.debug("delete_file(self=%s,path=%s,prefixed_path=%s,source_storage=%s): microsecond → %s", self, path, prefixed_path, source_storage, microsecond)
                        can_skip_unmodified_files = True
                    # Avoid sub-second precision (see #14665, #19540)
                    file_is_unmodified = target_last_modified.replace(
                        microsecond=0
                    ) >= source_last_modified.replace(microsecond=0)
                    if file_is_unmodified and can_skip_unmodified_files:
                        if prefixed_path not in self.unmodified_files:
                            self.unmodified_files.append(prefixed_path)
                        self.log("Skipping '%s' (not modified)" % path)
                        return False
            # Then delete the existing file if really needed
            if self.dry_run:
                self.log("Pretending to delete '%s'" % path)
            else:
                self.log("Deleting '%s'" % path)
                self.storage.delete(prefixed_path)
        logger.debug("<<< Exiting delete_file(path=%s,prefixed_path=%s,source_storage=%s)", path, prefixed_path, source_storage)
        return True

    def link_file(self, path, prefixed_path, source_storage):
        """
        Attempt to link ``path``
        """
        logger.debug(">>> Entering link_file(path=%s,prefixed_path=%s,source_storage=%s)", path, prefixed_path, source_storage)
        # Skip this file if it was already copied earlier
        if prefixed_path in self.symlinked_files:
            return self.log("Skipping '%s' (already linked earlier)" % path)
        # Delete the target file if needed or break
        if not self.delete_file(path, prefixed_path, source_storage):
            logger.debug("<<< Exiting link_file(path=%s,prefixed_path=%s,source_storage=%s)", path, prefixed_path, source_storage)
            return
        # The full path of the source file
        source_path = source_storage.path(path)
        logger.debug("link_file(self=%s,path=%s,prefixed_path=%s,source_storage=%s): source_path → %s", self, path, prefixed_path, source_storage, source_path)
        # Finally link the file
        if self.dry_run:
            self.log("Pretending to link '%s'" % source_path, level=1)
        else:
            self.log("Linking '%s'" % source_path, level=2)
            full_path = self.storage.path(prefixed_path)
            logger.debug("link_file(self=%s,path=%s,prefixed_path=%s,source_storage=%s): full_path → %s", self, path, prefixed_path, source_storage, full_path)
            os.makedirs(os.path.dirname(full_path), exist_ok=True)
            try:
                if os.path.lexists(full_path):
                    os.unlink(full_path)
                os.symlink(source_path, full_path)
            except NotImplementedError:
                logger.error("Exception in link_file(path=%s,prefixed_path=%s,source_storage=%s): %s", path, prefixed_path, source_storage, str(e), exc_info=True)
                import platform

                raise CommandError(
                    "Symlinking is not supported in this "
                    "platform (%s)." % platform.platform()
                )
            except OSError as e:
                raise CommandError(e)
        if prefixed_path not in self.symlinked_files:
            self.symlinked_files.append(prefixed_path)

    def copy_file(self, path, prefixed_path, source_storage):
        """
        Attempt to copy ``path`` with storage
        """
        logger.debug(">>> Entering copy_file(path=%s,prefixed_path=%s,source_storage=%s)", path, prefixed_path, source_storage)
        # Skip this file if it was already copied earlier
        if prefixed_path in self.copied_files:
            return self.log("Skipping '%s' (already copied earlier)" % path)
        # Delete the target file if needed or break
        if not self.delete_file(path, prefixed_path, source_storage):
            logger.debug("<<< Exiting copy_file(path=%s,prefixed_path=%s,source_storage=%s)", path, prefixed_path, source_storage)
            return
        # The full path of the source file
        source_path = source_storage.path(path)
        logger.debug("copy_file(self=%s,path=%s,prefixed_path=%s,source_storage=%s): source_path → %s", self, path, prefixed_path, source_storage, source_path)
        # Finally start copying
        if self.dry_run:
            self.log("Pretending to copy '%s'" % source_path, level=1)
        else:
            self.log("Copying '%s'" % source_path, level=2)
            with source_storage.open(path) as source_file:
                logger.error("Exception in copy_file(path=%s,prefixed_path=%s,source_storage=%s)", path, prefixed_path, source_storage, exc_info=True)
                self.storage.save(prefixed_path, source_file)
        self.copied_files.append(prefixed_path)
