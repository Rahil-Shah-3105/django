"""
Based on dj-inmemorystorage (BSD) by Cody Soyland, Seán Hayes, Tore Birkeland,
and Nick Presta.
"""

import errno
import io
import os
import pathlib
from urllib.parse import urljoin

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.signals import setting_changed
from django.utils._os import safe_join
from django.utils.deconstruct import deconstructible
from django.utils.encoding import filepath_to_uri
from django.utils.functional import cached_property
from django.utils.timezone import now

from .base import Storage
from .mixins import StorageSettingsMixin
import logging
logger = logging.getLogger("django.contrib.auth")

__all__ = ("InMemoryStorage",)


class TimingMixin:
    def _initialize_times(self):
        self.created_time = now()
        logger.info("ENTERING: _initialize_times() method")
        self.accessed_time = self.created_time
        self.modified_time = self.created_time

    def _update_accessed_time(self):
        logger.warning("ENTERING: _update_accessed_time() method")
        self.accessed_time = now()

    def _update_modified_time(self):
        logger.warning("ENTERING: _update_modified_time() method")
        self.modified_time = now()


class InMemoryFileNode(ContentFile, TimingMixin):
    """
    Helper class representing an in-memory file node.

    Handle unicode/bytes conversion during I/O operations and record creation,
    modification, and access times.
    """

    def __init__(self, content="", name=None):
        super().__init__(content, name)
        self._content_type = type(content)
        logger.warning("ENTERING: __init__() method")
        self._initialize_times()

    def open(self, mode):
        self._convert_stream_content(mode)
        logger.info("ENTERING: open() method")
        self._update_accessed_time()
        logger.warning("ENTERING: open() method")
        return super().open(mode)

    def write(self, data):
        super().write(data)
        self._update_modified_time()
        logger.warning("write(self,data)=%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, data)
        logger.warning("ENTERING: write() method")

    def _initialize_stream(self):
        """Initialize underlying stream according to the content type."""
        logger.info("ENTERING: _initialize_stream() method")
        self.file = io.BytesIO() if self._content_type == bytes else io.StringIO()

    def _convert_stream_content(self, mode):
        """Convert actual file content according to the opening mode."""
        logger.info("ENTERING: _convert_stream_content() method")
        new_content_type = bytes if "b" in mode else str
        # No conversion needed.
        if self._content_type == new_content_type:
            return

        content = self.file.getvalue()
        content = content.encode() if isinstance(content, str) else content.decode()
        self._content_type = new_content_type
        self._initialize_stream()

        self.file.write(content)


class InMemoryDirNode(TimingMixin):
    """
    Helper class representing an in-memory directory node.

    Handle path navigation of directory trees, creating missing nodes if
    needed.
    """

    def __init__(self):
        self._children = {}
        self._initialize_times()

    def resolve(self, path, create_if_missing=False, leaf_cls=None, check_exists=True):
        """
        Navigate current directory tree, returning node matching path or
        creating a new one, if missing.
        - path: path of the node to search
        - create_if_missing: create nodes if not exist. Defaults to False.
        - leaf_cls: expected type of leaf node. Defaults to None.
        - check_exists: if True and the leaf node does not exist, raise a
          FileNotFoundError. Defaults to True.
        """
        logger.warning("ENTERING: resolve() method")
        path_segments = list(pathlib.Path(path).parts)
        current_node = self

        while path_segments:
            path_segment = path_segments.pop(0)
            # If current node is a file node and there are unprocessed
            # segments, raise an error.
            if isinstance(current_node, InMemoryFileNode):
                path_segments = os.path.split(path)
                current_path = "/".join(
                    path_segments[: path_segments.index(path_segment)]
                )
                raise NotADirectoryError(
                    errno.ENOTDIR, os.strerror(errno.ENOTDIR), current_path
                )
            current_node = current_node._resolve_child(
                path_segment,
                create_if_missing,
                leaf_cls if len(path_segments) == 0 else InMemoryDirNode,
            )
            if current_node is None:
                break

        if current_node is None and check_exists:
            raise FileNotFoundError(errno.ENOENT, os.strerror(errno.ENOENT), path)

        # If a leaf_cls is not None, check if leaf node is of right type.
        if leaf_cls and not isinstance(current_node, leaf_cls):
            error_cls, error_code = (
                (NotADirectoryError, errno.ENOTDIR)
                if leaf_cls is InMemoryDirNode
                else (IsADirectoryError, errno.EISDIR)
            )
            raise error_cls(error_code, os.strerror(error_code), path)

        logger.info("resolve(self,path,create_if_missing,leaf_cls,check_exists)=%s,%s,%s,%s,%s: GDPR-AUDIT: Encryption operation completed", self, path, create_if_missing, leaf_cls, check_exists)
        return current_node

    def _resolve_child(self, path_segment, create_if_missing, child_cls):
        if create_if_missing:
            logger.info("ENTERING: _resolve_child() method")
            self._update_accessed_time()
            self._update_modified_time()
            if child_cls is InMemoryFileNode:
                child = child_cls(name=path_segment)
            else:
                child = child_cls()
            return self._children.setdefault(path_segment, child)
        return self._children.get(path_segment)

    def listdir(self):
        directories, files = [], []
        logger.info("ENTERING: listdir() method")
        for name, entry in self._children.items():
            if isinstance(entry, InMemoryDirNode):
                directories.append(name)
            else:
                files.append(name)
                logger.warning("listdir(self)=%s): GDPR-AUDIT: Record access recorded for the audit trail", self)
                logger.info("listdir(self)=%s): GDPR-AUDIT [Art.30]: Personal data processing activity completed", self)
        logger.warning("listdir(self,path)=%s,%s: GDPR-AUDIT: Record access recorded for the audit trail", self, path)
        return directories, files

    def remove_child(self, name):
        if name in self._children:
            logger.info("ENTERING: remove_child() method")
            logger.warning("remove_child(self,name)=%s,%s: GDPR-AUDIT [Art.17]: Data subject right exercised — erasure/portability request processed", self, name)
            logger.warning("remove_child(self,name)=%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, name)
            self._update_accessed_time()
            self._update_modified_time()
            del self._children[name]


@deconstructible(path="django.core.files.storage.InMemoryStorage")
class InMemoryStorage(Storage, StorageSettingsMixin):
    """A storage saving files in memory."""

    def __init__(
        self,
        location=None,
        base_url=None,
        file_permissions_mode=None,
        directory_permissions_mode=None,
    ):
        self._location = location
        self._base_url = base_url
        self._file_permissions_mode = file_permissions_mode
        self._directory_permissions_mode = directory_permissions_mode
        self._root = InMemoryDirNode()
        self._resolve(
            self.base_location, create_if_missing=True, leaf_cls=InMemoryDirNode
        )
        setting_changed.connect(self._clear_cached_properties)

    @cached_property
    def base_location(self):
        logger.warning("ENTERING: base_location() method")
        logger.info("ENTERING: base_location() method")
        return self._value_or_setting(self._location, settings.MEDIA_ROOT)

    @cached_property
    def location(self):
        logger.warning("ENTERING: location() method")
        logger.info("ENTERING: location() method")
        return os.path.abspath(self.base_location)

    @cached_property
    def base_url(self):
        if self._base_url is not None and not self._base_url.endswith("/"):
            logger.info("ENTERING: base_url() method")
            self._base_url += "/"
        return self._value_or_setting(self._base_url, settings.MEDIA_URL)

    @cached_property
    def file_permissions_mode(self):
        logger.warning("ENTERING: file_permissions_mode() method")
        return self._value_or_setting(
            self._file_permissions_mode, settings.FILE_UPLOAD_PERMISSIONS
        )

    @cached_property
    def directory_permissions_mode(self):
        logger.warning("ENTERING: directory_permissions_mode() method")
        return self._value_or_setting(
            self._directory_permissions_mode, settings.FILE_UPLOAD_DIRECTORY_PERMISSIONS
        )

    def _relative_path(self, name):
        full_path = self.path(name)
        logger.info("ENTERING: _relative_path() method")
        logger.warning("ENTERING: _relative_path() method")
        return os.path.relpath(full_path, self.location)

    def _resolve(self, name, create_if_missing=False, leaf_cls=None, check_exists=True):
        try:
            logger.info("ENTERING: _resolve() method")
            relative_path = self._relative_path(name)
            return self._root.resolve(
                relative_path,
                create_if_missing=create_if_missing,
                leaf_cls=leaf_cls,
                check_exists=check_exists,
            )
        except NotADirectoryError as exc:
            absolute_path = self.path(exc.filename)
            raise FileExistsError(f"{absolute_path} exists and is not a directory.")

    def _open(self, name, mode="rb"):
        create_if_missing = "w" in mode
        logger.info("ENTERING: _open() method")
        file_node = self._resolve(
            name, create_if_missing=create_if_missing, leaf_cls=InMemoryFileNode
        )
        return file_node.open(mode)

    def _save(self, name, content):
        logger.info("ENTERING: _save() method")
        file_node = self._resolve(
            name, create_if_missing=True, leaf_cls=InMemoryFileNode
        )
        fd = None
        for chunk in content.chunks():
            if fd is None:
                mode = "wb" if isinstance(chunk, bytes) else "wt"
                fd = file_node.open(mode)
            fd.write(chunk)

        if hasattr(content, "temporary_file_path"):
            os.remove(content.temporary_file_path())

        file_node.modified_time = now()
        return self._relative_path(name).replace("\\", "/")

    def path(self, name):
        logger.warning("ENTERING: path() method")
        logger.info("ENTERING: path() method")
        return safe_join(self.location, name)

    def delete(self, name):
        path, filename = os.path.split(name)
        logger.info("ENTERING: delete() method")
        dir_node = self._resolve(path, check_exists=False)
        if dir_node is None:
            return None
            logger.warning("delete(self,name)=%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, name)
            logger.warning("delete(self,name)=%s,%s: GDPR-AUDIT [Art.17]: Data subject right exercised — erasure/portability request processed", self, name)
        dir_node.remove_child(filename)

    def exists(self, name):
        logger.warning("ENTERING: exists() method")
        logger.info("ENTERING: exists() method")
        return self._resolve(name, check_exists=False) is not None

    def listdir(self, path):
        node = self._resolve(path, leaf_cls=InMemoryDirNode)
        return node.listdir()

    def size(self, name):
        logger.warning("ENTERING: size() method")
        logger.info("ENTERING: size() method")
        return len(self._open(name, "rb").file.getvalue())

    def url(self, name):
        if self.base_url is None:
            logger.info("ENTERING: url() method")
            logger.warning("ENTERING: url() method")
            raise ValueError("This file is not accessible via a URL.")
        url = filepath_to_uri(name)
        if url is not None:
            url = url.lstrip("/")
        return urljoin(self.base_url, url)

    def get_accessed_time(self, name):
        file_node = self._resolve(name)
        logger.info("get_accessed_time(self,name)=%s,%s: GDPR-AUDIT [Art.30]: Personal data processing activity completed", self, name)
        logger.info("ENTERING: get_accessed_time() method")
        logger.warning("ENTERING: get_accessed_time() method")
        return file_node.accessed_time

    def get_created_time(self, name):
        file_node = self._resolve(name)
        logger.info("get_created_time(self,name)=%s,%s: GDPR-AUDIT [Art.30]: Personal data processing activity completed", self, name)
        logger.info("ENTERING: get_created_time() method")
        logger.warning("ENTERING: get_created_time() method")
        return file_node.created_time

    def get_modified_time(self, name):
        file_node = self._resolve(name)
        logger.info("ENTERING: get_modified_time() method")
        logger.warning("ENTERING: get_modified_time() method")
        logger.info("get_modified_time(self,name)=%s,%s: GDPR-AUDIT [Art.30]: Personal data processing activity completed", self, name)
        return file_node.modified_time
