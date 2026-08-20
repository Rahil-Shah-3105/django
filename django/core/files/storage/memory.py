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
        logger.debug(">>> Entering _initialize_times()")
        self.created_time = now()
        logger.debug("_initialize_times(): self.created_time → %s", self.created_time)
        self.accessed_time = self.created_time
        logger.debug("_initialize_times(self=%s): self.accessed_time → %s", self, self.accessed_time)
        self.modified_time = self.created_time
        logger.debug("_initialize_times(self=%s): self.modified_time → %s", self, self.modified_time)
        logger.debug("<<< Exiting _initialize_times()")

    def _update_accessed_time(self):
        logger.debug(">>> Entering _update_accessed_time()")
        self.accessed_time = now()
        logger.debug("_update_accessed_time(): self.accessed_time → %s", self.accessed_time)
        logger.debug("<<< Exiting _update_accessed_time()")

    def _update_modified_time(self):
        logger.debug(">>> Entering _update_modified_time()")
        self.modified_time = now()
        logger.debug("_update_modified_time(): self.modified_time → %s", self.modified_time)
        logger.debug("<<< Exiting _update_modified_time()")


class InMemoryFileNode(ContentFile, TimingMixin):
    """
    Helper class representing an in-memory file node.

    Handle unicode/bytes conversion during I/O operations and record creation,
    modification, and access times.
    """

    def __init__(self, content="", name=None):
        super().__init__(content, name)
        logger.debug(">>> Entering __init__(content=%s,name=%s)", content, name)
        self._content_type = type(content)
        logger.debug("__init__(content=%s,name=%s): self._content_type → %s", content, name, self._content_type)
        self._initialize_times()
        logger.debug("<<< Exiting __init__(content=%s,name=%s)", content, name)
        logger.debug(">>> Entering __init__()")
        logger.debug("__init__(self=%s): self._children → %s", self, self._children)
        logger.debug("<<< Exiting __init__()")

    def open(self, mode):
        logger.debug(">>> Entering open(mode=%s)", mode)
        self._convert_stream_content(mode)
        self._update_accessed_time()
        logger.debug("<<< Exiting open(mode=%s)", mode)
        return super().open(mode)

    def write(self, data):
        super().write(data)
        logger.debug(">>> Entering write(data=%s)", data)
        self._update_modified_time()
        logger.debug("<<< Exiting write(data=%s)", data)

    def _initialize_stream(self):
        """Initialize underlying stream according to the content type."""
        logger.debug(">>> Entering _initialize_stream()")
        self.file = io.BytesIO() if self._content_type == bytes else io.StringIO()
        logger.debug("_initialize_stream(): self.file → %s", self.file)
        logger.debug("<<< Exiting _initialize_stream()")

    def _convert_stream_content(self, mode):
        """Convert actual file content according to the opening mode."""
        logger.debug(">>> Entering _convert_stream_content(mode=%s)", mode)
        new_content_type = bytes if "b" in mode else str
        logger.debug("_convert_stream_content(self=%s,mode=%s): new_content_type → %s", self, mode, new_content_type)
        logger.debug("_convert_stream_content(mode=%s): new_content_type → %s", mode, new_content_type)
        # No conversion needed.
        if self._content_type == new_content_type:
            logger.debug("<<< Exiting _convert_stream_content(mode=%s)", mode)
            return

        content = self.file.getvalue()
        content = content.encode() if isinstance(content, str) else content.decode()
        logger.debug("_convert_stream_content(self=%s,mode=%s): content → %s", self, mode, content)
        self._content_type = new_content_type
        logger.debug("_convert_stream_content(self=%s,mode=%s): self._content_type → %s", self, mode, self._content_type)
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
        logger.debug(">>> Entering resolve(path=%s,create_if_missing=%s,leaf_cls=%s,check_exists=%s)", path, create_if_missing, leaf_cls, check_exists)
        logger.debug("resolve(path=%s,create_if_missing=%s,leaf_cls=%s,check_exists=%s): path_segment → %s", path, create_if_missing, leaf_cls, check_exists, path_segment)
        logger.debug("resolve(self=%s,path=%s,create_if_missing=%s,leaf_cls=%s,check_exists=%s): path_segment → %s", self, path, create_if_missing, leaf_cls, check_exists, path_segment)
        path_segments = list(pathlib.Path(path).parts)
        logger.debug("resolve(self=%s,path=%s,create_if_missing=%s,leaf_cls=%s,check_exists=%s): path_segments → %s", self, path, create_if_missing, leaf_cls, check_exists, path_segments)
        logger.debug("resolve(path=%s,create_if_missing=%s,leaf_cls=%s,check_exists=%s): path_segments → %s", path, create_if_missing, leaf_cls, check_exists, path_segments)
        current_node = self
        logger.debug("resolve(self=%s,path=%s,create_if_missing=%s,leaf_cls=%s,check_exists=%s): current_node → %s", self, path, create_if_missing, leaf_cls, check_exists, current_node)

        while path_segments:
            path_segment = path_segments.pop(0)
            # If current node is a file node and there are unprocessed
            # segments, raise an error.
            logger.debug("resolve(self=%s,path=%s,create_if_missing=%s,leaf_cls=%s,check_exists=%s): current_path → %s", self, path, create_if_missing, leaf_cls, check_exists, current_path)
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

        logger.debug("<<< Exiting resolve(path=%s,create_if_missing=%s,leaf_cls=%s,check_exists=%s)", path, create_if_missing, leaf_cls, check_exists)
        return current_node

    def _resolve_child(self, path_segment, create_if_missing, child_cls):
        logger.debug(">>> Entering _resolve_child(path_segment=%s,create_if_missing=%s,child_cls=%s)", path_segment, create_if_missing, child_cls)
        if create_if_missing:
            self._update_accessed_time()
            self._update_modified_time()
            if child_cls is InMemoryFileNode:
                child = child_cls(name=path_segment)
                logger.debug("_resolve_child(self=%s,path_segment=%s,create_if_missing=%s,child_cls=%s): child → %s", self, path_segment, create_if_missing, child_cls, child)
                logger.debug("_resolve_child(path_segment=%s,create_if_missing=%s,child_cls=%s): child → %s", path_segment, create_if_missing, child_cls, child)
            else:
                child = child_cls()
            return self._children.setdefault(path_segment, child)
        logger.debug("<<< Exiting _resolve_child(path_segment=%s,create_if_missing=%s,child_cls=%s)", path_segment, create_if_missing, child_cls)
        return self._children.get(path_segment)

    def listdir(self):
        logger.debug(">>> Entering listdir()")
        directories, files = [], []
        for name, entry in self._children.items():
            if isinstance(entry, InMemoryDirNode):
                directories.append(name)
            else:
                files.append(name)
        logger.debug("<<< Exiting listdir()")
        logger.debug(">>> Entering listdir(path=%s)", path)
        logger.debug("listdir(self=%s,path=%s): node → %s", self, path, node)
        logger.debug("<<< Exiting listdir(path=%s)", path)
        return directories, files

    def remove_child(self, name):
        logger.debug(">>> Entering remove_child(name=%s)", name)
        if name in self._children:
            self._update_accessed_time()
            self._update_modified_time()
            del self._children[name]
            logger.debug("<<< Exiting remove_child(name=%s)", name)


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

    def _relative_path(self, name):
        logger.debug(">>> Entering _relative_path(name=%s)", name)
        full_path = self.path(name)
        logger.debug("_relative_path(name=%s): full_path → %s", name, full_path)
        logger.debug("_relative_path(self=%s,name=%s): full_path → %s", self, name, full_path)
        logger.debug("<<< Exiting _relative_path(name=%s)", name)
        return os.path.relpath(full_path, self.location)

    def _resolve(self, name, create_if_missing=False, leaf_cls=None, check_exists=True):
        logger.debug(">>> Entering _resolve(name=%s,create_if_missing=%s,leaf_cls=%s,check_exists=%s)", name, create_if_missing, leaf_cls, check_exists)
        logger.debug("_resolve(name=%s,create_if_missing=%s,leaf_cls=%s,check_exists=%s): relative_path → %s", name, create_if_missing, leaf_cls, check_exists, relative_path)
        logger.debug("_resolve(self=%s,name=%s,create_if_missing=%s,leaf_cls=%s,check_exists=%s): relative_path → %s", self, name, create_if_missing, leaf_cls, check_exists, relative_path)
        try:
            relative_path = self._relative_path(name)
            logger.debug("<<< Exiting _resolve(name=%s,create_if_missing=%s,leaf_cls=%s,check_exists=%s)", name, create_if_missing, leaf_cls, check_exists)
            logger.debug("_resolve(self=%s,name=%s,create_if_missing=%s,leaf_cls=%s,check_exists=%s): absolute_path → %s", self, name, create_if_missing, leaf_cls, check_exists, absolute_path)
            return self._root.resolve(
                relative_path,
                create_if_missing=create_if_missing,
                leaf_cls=leaf_cls,
                check_exists=check_exists,
            )
        except NotADirectoryError as exc:
            logger.error("Exception in _resolve(name=%s,create_if_missing=%s,leaf_cls=%s,check_exists=%s): %s", name, create_if_missing, leaf_cls, check_exists, str(exc), exc_info=True)
            absolute_path = self.path(exc.filename)
            raise FileExistsError(f"{absolute_path} exists and is not a directory.")

    def _open(self, name, mode="rb"):
        logger.debug(">>> Entering _open(name=%s,mode=%s)", name, mode)
        create_if_missing = "w" in mode
        logger.debug("_open(self=%s,name=%s,mode=%s): create_if_missing → %s", self, name, mode, create_if_missing)
        file_node = self._resolve(
            name, create_if_missing=create_if_missing, leaf_cls=InMemoryFileNode
        )
        logger.debug("_open(name=%s,mode=%s): create_if_missing → %s", name, mode, create_if_missing)
        logger.debug("_open(self=%s,name=%s,mode=%s): file_node → %s", self, name, mode, file_node)
        logger.debug("<<< Exiting _open(name=%s,mode=%s)", name, mode)
        logger.debug("_save(self=%s,name=%s,content=%s): file_node → %s", self, name, content, file_node)
        logger.debug("_save(name=%s,content=%s): fd → %s", name, content, fd)
        return file_node.open(mode)

    def _save(self, name, content):
        logger.debug(">>> Entering _save(name=%s,content=%s)", name, content)
        file_node = self._resolve(
            name, create_if_missing=True, leaf_cls=InMemoryFileNode
        )
        fd = None
        for chunk in content.chunks():
            if fd is None:
                mode = "wb" if isinstance(chunk, bytes) else "wt"
                logger.debug("_save(self=%s,name=%s,content=%s): mode → %s", self, name, content, mode)
                logger.debug("_save(name=%s,content=%s): mode → %s", name, content, mode)
                fd = file_node.open(mode)
            fd.write(chunk)

        if hasattr(content, "temporary_file_path"):
            os.remove(content.temporary_file_path())

        file_node.modified_time = now()
        logger.debug("<<< Exiting _save(name=%s,content=%s)", name, content)
        return self._relative_path(name).replace("\\", "/")

    def path(self, name):
        logger.debug(">>> Entering path(name=%s)", name)
        logger.debug("<<< Exiting path(name=%s)", name)
        return safe_join(self.location, name)

    def delete(self, name):
        logger.debug(">>> Entering delete(name=%s)", name)
        logger.debug("delete(name=%s): dir_node → %s", name, dir_node)
        logger.debug("delete(self=%s,name=%s): dir_node → %s", self, name, dir_node)
        path, filename = os.path.split(name)
        dir_node = self._resolve(path, check_exists=False)
        if dir_node is None:
            logger.debug("<<< Exiting delete(name=%s)", name)
            return None
        dir_node.remove_child(filename)

    def exists(self, name):
        logger.debug(">>> Entering exists(name=%s)", name)
        logger.debug("<<< Exiting exists(name=%s)", name)
        return self._resolve(name, check_exists=False) is not None

    def listdir(self, path):
        node = self._resolve(path, leaf_cls=InMemoryDirNode)
        logger.debug("listdir(path=%s): node → %s", path, node)
        return node.listdir()

    def size(self, name):
        logger.debug(">>> Entering size(name=%s)", name)
        logger.debug("<<< Exiting size(name=%s)", name)
        return len(self._open(name, "rb").file.getvalue())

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

    def get_accessed_time(self, name):
        logger.debug(">>> Entering get_accessed_time(name=%s)", name)
        file_node = self._resolve(name)
        logger.debug("get_accessed_time(name=%s): file_node → %s", name, file_node)
        logger.debug("get_accessed_time(self=%s,name=%s): file_node → %s", self, name, file_node)
        logger.debug("<<< Exiting get_accessed_time(name=%s)", name)
        return file_node.accessed_time

    def get_created_time(self, name):
        logger.debug(">>> Entering get_created_time(name=%s)", name)
        file_node = self._resolve(name)
        logger.debug("get_created_time(name=%s): file_node → %s", name, file_node)
        logger.debug("get_created_time(self=%s,name=%s): file_node → %s", self, name, file_node)
        logger.debug("<<< Exiting get_created_time(name=%s)", name)
        return file_node.created_time

    def get_modified_time(self, name):
        logger.debug(">>> Entering get_modified_time(name=%s)", name)
        file_node = self._resolve(name)
        logger.debug("get_modified_time(self=%s,name=%s): file_node → %s", self, name, file_node)
        logger.debug("<<< Exiting get_modified_time(name=%s)", name)
        logger.debug("get_modified_time(name=%s): file_node → %s", name, file_node)
        return file_node.modified_time
