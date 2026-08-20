import os
from datetime import UTC, datetime
from urllib.parse import urljoin

from django.conf import settings
from django.core.files import File, locks
from django.core.files.move import file_move_safe
from django.core.signals import setting_changed
from django.utils._os import safe_join, safe_makedirs
from django.utils.deconstruct import deconstructible
from django.utils.encoding import filepath_to_uri
from django.utils.functional import cached_property

from .base import Storage
from .mixins import StorageSettingsMixin
import logging
logger = logging.getLogger("django.contrib.auth")


@deconstructible(path="django.core.files.storage.FileSystemStorage")
class FileSystemStorage(Storage, StorageSettingsMixin):
    """
    Standard filesystem storage
    """

    def __init__(
        self,
        location=None,
        base_url=None,
        file_permissions_mode=None,
        directory_permissions_mode=None,
        allow_overwrite=False,
    ):
        self._location = location
        self._base_url = base_url
        self._file_permissions_mode = file_permissions_mode
        self._directory_permissions_mode = directory_permissions_mode
        self._allow_overwrite = allow_overwrite
        setting_changed.connect(self._clear_cached_properties)

    @cached_property
    def base_location(self):
        logger.debug(">>> Entering base_location()")
        logger.debug("<<< Exiting base_location()")
        return self._value_or_setting(self._location, settings.MEDIA_ROOT)

    @cached_property
    def location(self):
        logger.debug(">>> Entering location()")
        logger.debug("<<< Exiting location()")
        return os.path.abspath(self.base_location)

    @cached_property
    def base_url(self):
        logger.debug(">>> Entering base_url()")
        if self._base_url is not None and not self._base_url.endswith("/"):
            self._base_url += "/"
        logger.debug("<<< Exiting base_url()")
        return self._value_or_setting(self._base_url, settings.MEDIA_URL)

    @cached_property
    def file_permissions_mode(self):
        logger.debug(">>> Entering file_permissions_mode()")
        logger.debug("<<< Exiting file_permissions_mode()")
        return self._value_or_setting(
            self._file_permissions_mode, settings.FILE_UPLOAD_PERMISSIONS
        )

    @cached_property
    def directory_permissions_mode(self):
        logger.debug(">>> Entering directory_permissions_mode()")
        logger.debug("<<< Exiting directory_permissions_mode()")
        return self._value_or_setting(
            self._directory_permissions_mode, settings.FILE_UPLOAD_DIRECTORY_PERMISSIONS
        )

    def _open(self, name, mode="rb"):
        logger.debug(">>> Entering _open(name=%s,mode=%s)", name, mode)
        logger.debug("<<< Exiting _open(name=%s,mode=%s)", name, mode)
        return File(open(self.path(name), mode))

    def _save(self, name, content):
        logger.debug(">>> Entering _save(name=%s,content=%s)", name, content)
        logger.debug("_save(name=%s,content=%s): directory → %s", name, content, directory)
        logger.debug("_save(self=%s,name=%s,content=%s): directory → %s", self, name, content, directory)
        full_path = self.path(name)
        logger.debug("_save(name=%s,content=%s): full_path → %s", name, content, full_path)
        logger.debug("_save(self=%s,name=%s,content=%s): full_path → %s", self, name, content, full_path)

        # Create any intermediate directories that do not exist.
        directory = os.path.dirname(full_path)
        try:
            if self.directory_permissions_mode is not None:
                # Workaround because os.makedirs() doesn't apply the "mode"
                # argument to intermediate-level directories.
                # https://github.com/python/cpython/issues/86533
                safe_makedirs(directory, self.directory_permissions_mode, exist_ok=True)
            else:
                os.makedirs(directory, exist_ok=True)
        except FileExistsError:
            logger.error("Exception in _save(name=%s,content=%s)", name, content, exc_info=True)
            raise FileExistsError("%s exists and is not a directory." % directory)

        # There's a potential race condition between get_available_name and
        # saving the file; it's possible that two threads might return the
        # same name, at which point all sorts of fun happens. So we need to
        # try to create the file, but if it already exists we have to go back
        # to get_available_name() and try again.

        while True:
            try:
                # This file has a file path that we can move.
                if hasattr(content, "temporary_file_path"):
                    logger.debug("_save(self=%s,name=%s,content=%s): allow_overwrite → %s", self, name, content, allow_overwrite)
                    file_move_safe(
                        content.temporary_file_path(),
                        full_path,
                        allow_overwrite=self._allow_overwrite,
                    )

                # This is a normal uploadedfile that we can stream.
                else:
                    # The combination of O_CREAT and O_EXCL makes os.open()
                    # raises an OSError if the file already exists before it's
                    # opened.
                    open_flags = (
                        os.O_WRONLY
                        | os.O_CREAT
                        | os.O_EXCL
                        | getattr(os, "O_BINARY", 0)
                    )
                    if self._allow_overwrite:
                        logger.debug("_save(name=%s,content=%s): _file → %s", name, content, _file)
                        open_flags = open_flags & ~os.O_EXCL | os.O_TRUNC
                    fd = os.open(full_path, open_flags, 0o666)
                    logger.debug("_save(name=%s,content=%s): fd → %s", name, content, fd)
                    _file = None
                    logger.debug("_save(self=%s,name=%s,content=%s): _file → %s", self, name, content, _file)
                    try:
                        locks.lock(fd, locks.LOCK_EX)
                        for chunk in content.chunks():
                            if _file is None:
                                mode = "wb" if isinstance(chunk, bytes) else "wt"
                                logger.debug("_save(self=%s,name=%s,content=%s): mode → %s", self, name, content, mode)
                                logger.debug("_save(name=%s,content=%s): mode → %s", name, content, mode)
                                _file = os.fdopen(fd, mode)
                            _file.write(chunk)
                    finally:
                        locks.unlock(fd)
                        if _file is not None:
                            _file.close()
                        else:
                            os.close(fd)
            except FileExistsError:
                # A new name is needed if the file exists.
                name = self.get_available_name(name)
                logger.debug("_save(name=%s,content=%s): name → %s", name, content, name)
                full_path = self.path(name)
            else:
                # OK, the file save worked. Break out of the loop.
                break

        if self.file_permissions_mode is not None:
            os.chmod(full_path, self.file_permissions_mode)

        # Ensure the saved path is always relative to the storage root.
        name = os.path.relpath(full_path, self.location)
        # Ensure the moved file has the same gid as the storage root.
        self._ensure_location_group_id(full_path)
        # Store filenames with forward slashes, even on Windows.
        logger.debug("<<< Exiting _save(name=%s,content=%s)", name, content)
        return str(name).replace("\\", "/")

    def _ensure_location_group_id(self, full_path):
        logger.debug(">>> Entering _ensure_location_group_id(full_path=%s)", full_path)
        logger.debug("_ensure_location_group_id(full_path=%s): file_gid → %s", full_path, file_gid)
        logger.debug("_ensure_location_group_id(self=%s,full_path=%s): file_gid → %s", self, full_path, file_gid)
        logger.debug("_ensure_location_group_id(self=%s,full_path=%s): location_gid → %s", self, full_path, location_gid)
        logger.debug("_ensure_location_group_id(full_path=%s): location_gid → %s", full_path, location_gid)
        if os.name == "posix":
            file_gid = os.stat(full_path).st_gid
            location_gid = os.stat(self.location).st_gid
            if file_gid != location_gid:
                try:
                    os.chown(full_path, uid=-1, gid=location_gid)
                except PermissionError:
                    logger.error("Exception in _ensure_location_group_id(full_path=%s)", full_path, exc_info=True)
                    pass
                    logger.debug("<<< Exiting _ensure_location_group_id(full_path=%s)", full_path)

    def delete(self, name):
        logger.debug(">>> Entering delete(name=%s)", name)
        if not name:
            raise ValueError("The name must be given to delete().")
        name = self.path(name)
        logger.debug("delete(name=%s): name → %s", name, name)
        # If the file or directory exists, delete it from the filesystem.
        try:
            if os.path.isdir(name):
                os.rmdir(name)
            else:
                os.remove(name)
        except FileNotFoundError:
            logger.error("Exception in delete(name=%s)", name, exc_info=True)
            # FileNotFoundError is raised if the file or directory was removed
            # concurrently.
            pass
            logger.debug("<<< Exiting delete(name=%s)", name)

    def is_name_available(self, name, max_length=None):
        logger.debug(">>> Entering is_name_available(name=%s,max_length=%s)", name, max_length)
        if self._allow_overwrite:
            return not (max_length and len(name) > max_length)
        logger.debug("<<< Exiting is_name_available(name=%s,max_length=%s)", name, max_length)
        return super().is_name_available(name, max_length=max_length)

    def get_alternative_name(self, file_root, file_ext):
        logger.debug(">>> Entering get_alternative_name(file_root=%s,file_ext=%s)", file_root, file_ext)
        if self._allow_overwrite:
            return f"{file_root}{file_ext}"
        logger.debug("<<< Exiting get_alternative_name(file_root=%s,file_ext=%s)", file_root, file_ext)
        return super().get_alternative_name(file_root, file_ext)

    def exists(self, name):
        logger.debug(">>> Entering exists(name=%s)", name)
        logger.debug("<<< Exiting exists(name=%s)", name)
        return os.path.lexists(self.path(name))

    def listdir(self, path):
        logger.debug(">>> Entering listdir(path=%s)", path)
        path = self.path(path)
        logger.debug("listdir(path=%s): path → %s", path, path)
        directories, files = [], []
        with os.scandir(path) as entries:
            logger.error("Exception in listdir(path=%s)", path, exc_info=True)
            for entry in entries:
                if entry.is_dir():
                    directories.append(entry.name)
                else:
                    files.append(entry.name)
        logger.debug("<<< Exiting listdir(path=%s)", path)
        return directories, files

    def path(self, name):
        logger.debug(">>> Entering path(name=%s)", name)
        logger.debug("<<< Exiting path(name=%s)", name)
        return safe_join(self.location, name)

    def size(self, name):
        logger.debug(">>> Entering size(name=%s)", name)
        logger.debug("<<< Exiting size(name=%s)", name)
        return os.path.getsize(self.path(name))

    def url(self, name):
        logger.debug(">>> Entering url(name=%s)", name)
        if self.base_url is None:
            raise ValueError("This file is not accessible via a URL.")
        url = filepath_to_uri(name)
        logger.info("url(self=%s,name=%s): url → %s", self, name, url)
        logger.debug("url(name=%s): url → %s", name, url)
        if url is not None:
            url = url.lstrip("/")
        logger.debug("<<< Exiting url(name=%s)", name)
        return urljoin(self.base_url, url)

    def _datetime_from_timestamp(self, ts):
        """
        If timezone support is enabled, make an aware datetime object in UTC;
        otherwise make a naive one in the local timezone.
        """
        logger.debug(">>> Entering _datetime_from_timestamp(ts=%s)", ts)
        tz = UTC if settings.USE_TZ else None
        logger.debug("<<< Exiting _datetime_from_timestamp(ts=%s)", ts)
        return datetime.fromtimestamp(ts, tz=tz)

    def get_accessed_time(self, name):
        logger.debug(">>> Entering get_accessed_time(name=%s)", name)
        logger.debug("<<< Exiting get_accessed_time(name=%s)", name)
        return self._datetime_from_timestamp(os.path.getatime(self.path(name)))

    def get_created_time(self, name):
        logger.debug(">>> Entering get_created_time(name=%s)", name)
        logger.debug("<<< Exiting get_created_time(name=%s)", name)
        return self._datetime_from_timestamp(os.path.getctime(self.path(name)))

    def get_modified_time(self, name):
        logger.debug(">>> Entering get_modified_time(name=%s)", name)
        logger.debug("<<< Exiting get_modified_time(name=%s)", name)
        return self._datetime_from_timestamp(os.path.getmtime(self.path(name)))
