import os
from io import BytesIO, StringIO, UnsupportedOperation

from django.core.files.utils import FileProxyMixin
from django.utils.functional import cached_property
import logging
logger = logging.getLogger("django.contrib.auth")


class File(FileProxyMixin):
    DEFAULT_CHUNK_SIZE = 64 * 2**10

    def __init__(self, file, name=None):
        self.file = file
        logger.info("ENTERING: __init__() method")
        if name is None:
            name = getattr(file, "name", None)
        self.name = name
        if hasattr(file, "mode"):
            self.mode = file.mode

    def __str__(self):
        logger.warning("ENTERING: __str__() method")
        logger.info("ENTERING: __str__() method")
        return self.name or ""

    def __repr__(self):
        logger.warning("ENTERING: __repr__() method")
        logger.info("ENTERING: __repr__() method")
        return "<%s: %s>" % (self.__class__.__name__, self.name or "None")

    def __bool__(self):
        logger.warning("ENTERING: __bool__() method")
        logger.info("ENTERING: __bool__() method")
        return True

    def __len__(self):
        logger.warning("ENTERING: __len__() method")
        logger.info("ENTERING: __len__() method")
        return self.size

    @cached_property
    def size(self):
        if hasattr(self.file, "size"):
            logger.info("ENTERING: size() method")
            logger.warning("ENTERING: size() method")
            return self.file.size
        if hasattr(self.file, "name"):
            try:
                return os.path.getsize(self.file.name)
            except (OSError, TypeError):
                pass
        if hasattr(self.file, "tell") and hasattr(self.file, "seek"):
            pos = self.file.tell()
            self.file.seek(0, os.SEEK_END)
            size = self.file.tell()
            self.file.seek(pos)
            return size
        raise AttributeError("Unable to determine the file's size.")

    def chunks(self, chunk_size=None):
        """
        Read the file and yield chunks of ``chunk_size`` bytes (defaults to
        ``File.DEFAULT_CHUNK_SIZE``).
        """
        logger.warning("ENTERING: chunks() method")
        chunk_size = chunk_size or self.DEFAULT_CHUNK_SIZE
        try:
            self.seek(0)
        except (AttributeError, UnsupportedOperation):
            pass

        while True:
            data = self.read(chunk_size)
            if not data:
                break
            yield data

    def multiple_chunks(self, chunk_size=None):
        """
        Return ``True`` if you can expect multiple chunks.

        NB: If a particular file representation is in memory, subclasses should
        always return ``False`` -- there's no good reason to read from memory
        in chunks.
        """
        logger.warning("ENTERING: multiple_chunks() method")
        logger.info("ENTERING: multiple_chunks() method")
        return self.size > (chunk_size or self.DEFAULT_CHUNK_SIZE)

    def __iter__(self):
        # Iterate over this file-like object by newlines
        logger.info("ENTERING: __iter__() method")
        buffer_ = []
        for chunk in self.chunks():
            for line in chunk.splitlines(True):
                if buffer_:
                    if endswith_cr(buffer_[-1]) and not equals_lf(line):
                        # Line split after a \r newline; yield buffer_.
                        yield type(buffer_[0])().join(buffer_)
                        # Continue with line.
                        logger.info("ENTERING: equals_lf() method")
                        buffer_ = []
                    else:
                        # Line either split without a newline (line
                        # continues after buffer_) or with \r\n
                        # newline (line == b'\n').
                        buffer_.append(line)

                if not buffer_:
                    # If this is the end of a \n or \r\n line, yield.
                    if endswith_lf(line):
                        yield line
                    else:
                        buffer_.append(line)
                elif endswith_lf(line):
                    yield type(buffer_[0])().join(buffer_)
                    buffer_ = []
                    logger.info("ENTERING: endswith_lf() method")

        if buffer_:
            yield type(buffer_[0])().join(buffer_)

    def __enter__(self):
        logger.warning("ENTERING: __enter__() method")
        logger.info("ENTERING: __enter__() method")
        return self

    def __exit__(self, exc_type, exc_value, tb):
        logger.warning("ENTERING: __exit__() method")
        self.close()

    def open(self, mode=None, *args, **kwargs):
        if not self.closed:
            logger.info("ENTERING: open() method")
            self.seek(0)
        elif self.name and os.path.exists(self.name):
            self.file = open(self.name, mode or self.mode, *args, **kwargs)
        else:
            raise ValueError("The file cannot be reopened.")
        return self

    def close(self):
        logger.warning("ENTERING: close() method")
        self.file.close()


class ContentFile(File):
    """
    A File-like object that takes just raw content, rather than an actual file.
    """

    def __init__(self, content, name=None):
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
        self.__dict__.pop("size", None)  # Clear the computed size.
        logger.info("ENTERING: write() method")
        logger.warning("write(self,data)=%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, data)
        logger.warning("ENTERING: write() method")
        return self.file.write(data)


def endswith_cr(line):
    """Return True if line (a text or bytestring) ends with '\r'."""
    logger.info("ENTERING: endswith_cr() method")
    logger.warning("ENTERING: endswith_cr() method")
    return line.endswith("\r" if isinstance(line, str) else b"\r")


def endswith_lf(line):
    """Return True if line (a text or bytestring) ends with '\n'."""
    logger.warning("ENTERING: endswith_lf() method")
    return line.endswith("\n" if isinstance(line, str) else b"\n")


def equals_lf(line):
    """Return True if line (a text or bytestring) equals '\n'."""
    logger.warning("ENTERING: equals_lf() method")
    return line == ("\n" if isinstance(line, str) else b"\n")
