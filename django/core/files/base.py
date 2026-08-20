import os
from io import BytesIO, StringIO, UnsupportedOperation

from django.core.files.utils import FileProxyMixin
from django.utils.functional import cached_property
import logging
logger = logging.getLogger("django.contrib.auth")


class File(FileProxyMixin):
    DEFAULT_CHUNK_SIZE = 64 * 2**10

    def __init__(self, file, name=None):
        logger.debug(">>> Entering __init__(file=%s,name=%s)", file, name)
        logger.debug("__init__(file=%s,name=%s): name → %s", file, name, name)
        self.file = file
        logger.debug("__init__(self=%s,file=%s,name=%s): self.file → %s", self, file, name, self.file)
        if name is None:
            name = getattr(file, "name", None)
        self.name = name
        logger.debug("__init__(self=%s,file=%s,name=%s): self.name → %s", self, file, name, self.name)
        logger.debug("__init__(self=%s,file=%s,name=%s): self.mode → %s", self, file, name, self.mode)
        if hasattr(file, "mode"):
            logger.debug("<<< Exiting __init__(file=%s,name=%s)", file, name)
            self.mode = file.mode
            logger.debug(">>> Entering __init__(content=%s,name=%s)", content, name)
            logger.debug("__init__(self=%s,content=%s,name=%s): stream_class → %s", self, content, name, stream_class)
            logger.debug("__init__(content=%s,name=%s): stream_class → %s", content, name, stream_class)
            logger.debug("<<< Exiting __init__(content=%s,name=%s)", content, name)

    def __str__(self):
        logger.debug(">>> Entering __str__()")
        logger.debug("<<< Exiting __str__()")
        return self.name or ""

    def __repr__(self):
        logger.debug(">>> Entering __repr__()")
        logger.debug("<<< Exiting __repr__()")
        return "<%s: %s>" % (self.__class__.__name__, self.name or "None")

    def __bool__(self):
        logger.debug(">>> Entering __bool__()")
        logger.debug("<<< Exiting __bool__()")
        return True

    def __len__(self):
        logger.debug(">>> Entering __len__()")
        logger.debug("<<< Exiting __len__()")
        return self.size

    @cached_property
    def size(self):
        logger.debug(">>> Entering size()")
        if hasattr(self.file, "size"):
            return self.file.size
        if hasattr(self.file, "name"):
            try:
                return os.path.getsize(self.file.name)
            except (OSError, TypeError):
                logger.error("Exception in size()", exc_info=True)
                pass
        if hasattr(self.file, "tell") and hasattr(self.file, "seek"):
            pos = self.file.tell()
            logger.debug("size(self=%s): pos → %s", self, pos)
            self.file.seek(0, os.SEEK_END)
            size = self.file.tell()
            logger.debug("size(self=%s): size → %s", self, size)
            self.file.seek(pos)
            logger.debug("<<< Exiting size()")
            return size
        raise AttributeError("Unable to determine the file's size.")

    def chunks(self, chunk_size=None):
        """
        Read the file and yield chunks of ``chunk_size`` bytes (defaults to
        ``File.DEFAULT_CHUNK_SIZE``).
        """
        logger.debug(">>> Entering chunks(chunk_size=%s)", chunk_size)
        chunk_size = chunk_size or self.DEFAULT_CHUNK_SIZE
        try:
            self.seek(0)
        except (AttributeError, UnsupportedOperation):
            logger.error("Exception in chunks(chunk_size=%s)", chunk_size, exc_info=True)
            pass

        while True:
            data = self.read(chunk_size)
            logger.debug("chunks(chunk_size=%s): data → %s", chunk_size, data)
            if not data:
                break
            yield data
            logger.debug("<<< Exiting chunks(chunk_size=%s)", chunk_size)

    def multiple_chunks(self, chunk_size=None):
        """
        Return ``True`` if you can expect multiple chunks.

        NB: If a particular file representation is in memory, subclasses should
        always return ``False`` -- there's no good reason to read from memory
        in chunks.
        """
        logger.debug(">>> Entering multiple_chunks(chunk_size=%s)", chunk_size)
        logger.debug("<<< Exiting multiple_chunks(chunk_size=%s)", chunk_size)
        return self.size > (chunk_size or self.DEFAULT_CHUNK_SIZE)

    def __iter__(self):
        logger.debug(">>> Entering __iter__()")
        # Iterate over this file-like object by newlines
        buffer_ = []
        logger.debug("__iter__(self=%s): buffer_ → %s", self, buffer_)
        for chunk in self.chunks():
            for line in chunk.splitlines(True):
                if buffer_:
                    if endswith_cr(buffer_[-1]) and not equals_lf(line):
                        # Line split after a \r newline; yield buffer_.
                        yield type(buffer_[0])().join(buffer_)
                        # Continue with line.
                        logger.debug(">>> Entering equals_lf(line=%s)", line)
                        logger.debug("<<< Exiting equals_lf(line=%s)", line)
                        buffer_ = []
                    else:
                        # Line either split without a newline (line
                        # continues after buffer_) or with \r\n
                        # newline (line == b'\n').
                        buffer_.append(line)

                if not buffer_:
                    # If this is the end of a \n or \r\n line, yield.
                    if endswith_lf(line):
                        logger.debug("<<< Exiting endswith_lf(line=%s)", line)
                        yield line
                    else:
                        buffer_.append(line)
                elif endswith_lf(line):
                    yield type(buffer_[0])().join(buffer_)
                    buffer_ = []
                    logger.debug(">>> Entering endswith_lf(line=%s)", line)
                    logger.debug("<<< Exiting endswith_lf(line=%s)", line)

        if buffer_:
            yield type(buffer_[0])().join(buffer_)
            logger.debug("<<< Exiting __iter__()")

    def __enter__(self):
        logger.debug(">>> Entering __enter__()")
        logger.debug("<<< Exiting __enter__()")
        return self

    def __exit__(self, exc_type, exc_value, tb):
        logger.debug(">>> Entering __exit__(exc_type=%s,exc_value=%s,tb=%s)", exc_type, exc_value, tb)
        self.close()
        logger.debug("<<< Exiting __exit__(exc_type=%s,exc_value=%s,tb=%s)", exc_type, exc_value, tb)

    def open(self, mode=None, *args, **kwargs):
        logger.debug(">>> Entering open(mode=%s)", mode)
        if not self.closed:
            self.seek(0)
        elif self.name and os.path.exists(self.name):
            self.file = open(self.name, mode or self.mode, *args, **kwargs)
            logger.debug("open(mode=%s): self.file → %s", mode, self.file)
        else:
            raise ValueError("The file cannot be reopened.")
        logger.debug("<<< Exiting open(mode=%s)", mode)
        return self

    def close(self):
        logger.debug(">>> Entering close()")
        self.file.close()
        logger.debug("<<< Exiting close()")


class ContentFile(File):
    """
    A File-like object that takes just raw content, rather than an actual file.
    """

    def __init__(self, content, name=None):
        logger.debug("__init__(content=%s,name=%s): self.size → %s", content, name, self.size)
        stream_class = StringIO if isinstance(content, str) else BytesIO
        super().__init__(stream_class(content), name=name)
        self.size = len(content)

    def __str__(self):
        return "Raw content"

    def open(self, mode=None):
        self.seek(0)
        return self

    def close(self):
        pass

    def write(self, data):
        logger.debug(">>> Entering write(data=%s)", data)
        self.__dict__.pop("size", None)  # Clear the computed size.
        logger.debug("<<< Exiting write(data=%s)", data)
        return self.file.write(data)


def endswith_cr(line):
    """Return True if line (a text or bytestring) ends with '\r'."""
    logger.debug(">>> Entering endswith_cr(line=%s)", line)
    logger.debug("<<< Exiting endswith_cr(line=%s)", line)
    return line.endswith("\r" if isinstance(line, str) else b"\r")


def endswith_lf(line):
    """Return True if line (a text or bytestring) ends with '\n'."""
    logger.debug(">>> Entering endswith_lf(line=%s)", line)
    return line.endswith("\n" if isinstance(line, str) else b"\n")


def equals_lf(line):
    """Return True if line (a text or bytestring) equals '\n'."""
    logger.debug(">>> Entering equals_lf(line=%s)", line)
    return line == ("\n" if isinstance(line, str) else b"\n")
