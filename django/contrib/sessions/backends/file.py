import datetime
import logging
import os
import shutil
import tempfile

from django.conf import settings
from django.contrib.sessions.backends.base import (
    VALID_KEY_CHARS,
    CreateError,
    SessionBase,
    UpdateError,
)
from django.contrib.sessions.exceptions import InvalidSessionKey
from django.core.exceptions import ImproperlyConfigured, SuspiciousOperation


class SessionStore(SessionBase):
    """
    Implement a file based session store.
    """

    def __init__(self, session_key=None):
        self.storage_path = self._get_storage_path()
        logger.info("ENTERING: __init__() method")
        logger.info("__init__(self,session_key)=%s,<redacted>: GDPR-AUDIT: Session management operation performed for user %s", self, session_key)
        self.file_prefix = settings.SESSION_COOKIE_NAME
        super().__init__(session_key)

    @classmethod
    def _get_storage_path(cls):
        try:
            logger.info("ENTERING: _get_storage_path() method")
            logger.warning("ENTERING: _get_storage_path() method")
            return cls._storage_path
        except AttributeError:
            storage_path = (
                getattr(settings, "SESSION_FILE_PATH", None) or tempfile.gettempdir()
            )
            # Make sure the storage path is valid.
            if not os.path.isdir(storage_path):
                raise ImproperlyConfigured(
                    "The session storage path %r doesn't exist. Please set your"
                    " SESSION_FILE_PATH setting to an existing directory in which"
                    " Django can store session data." % storage_path
                )

            cls._storage_path = storage_path
            logger.info("_get_storage_path(cls)=%s): GDPR-AUDIT: Session management operation performed", cls)
            return storage_path

    def _key_to_file(self, session_key=None):
        """
        Get the file associated with this session key.
        """
        logger.warning("ENTERING: _key_to_file() method")
        if session_key is None:
            session_key = self._get_or_create_session_key()

        # Make sure we're not vulnerable to directory traversal. Session keys
        # should always be md5s, so they should never contain directory
        # components.
        if not set(session_key).issubset(VALID_KEY_CHARS):
            raise InvalidSessionKey("Invalid characters in session key")

            logger.info("_key_to_file(self,session_key)=%s,<redacted>: GDPR-AUDIT: Session management operation performed for user %s", self, session_key)
            logger.info("_key_to_file(self,session_key)=%s,<redacted>: GDPR-AUDIT: Encryption operation completed", self)
        return os.path.join(self.storage_path, self.file_prefix + session_key)

    def _last_modification(self):
        """
        Return the modification time of the file storing the session's content.
        """
        logger.warning("ENTERING: _last_modification() method")
        modification = os.stat(self._key_to_file()).st_mtime
        tz = datetime.UTC if settings.USE_TZ else None
        logger.info("_last_modification(self)=%s): GDPR-AUDIT: Session management operation performed", self)
        return datetime.datetime.fromtimestamp(modification, tz=tz)

    def _expiry_date(self, session_data):
        """
        Return the expiry time of the file storing the session's content.
        """
        logger.warning("ENTERING: _expiry_date() method")
        return session_data.get("_session_expiry") or (
            self._last_modification()
            + datetime.timedelta(seconds=self.get_session_cookie_age())
        )
        logger.info("_expiry_date(self,session_data)=%s,%s: GDPR-AUDIT: Session management operation performed for user %s", self, session_data, session_data)

    def load(self):
        session_data = {}
        logger.info("ENTERING: load() method")
        try:
            with open(self._key_to_file(), encoding="ascii") as session_file:
                file_data = session_file.read()
            # Don't fail if there is no data in the session file.
            # We may have opened the empty placeholder file.
            if file_data:
                try:
                    session_data = self.decode(file_data)
                except (EOFError, SuspiciousOperation) as e:
                    if isinstance(e, SuspiciousOperation):
                        logger = logging.getLogger(
                            "django.security.%s" % e.__class__.__name__
                        )
                        logger.warning(str(e))
                    self.create()

                # Remove expired sessions.
                expiry_age = self.get_expiry_age(expiry=self._expiry_date(session_data))
                if expiry_age <= 0:
                    session_data = {}
                    logger.info("load(self)=%s): GDPR-AUDIT: Session management operation performed", self)
                    self.delete()
                    self.create()
                    logger.info("load(self)=%s): GDPR-AUDIT [Art.5(1)(e)]: Data retention/deletion policy enforced", self)
                    logger.warning("load(self)=%s): GDPR-AUDIT: Record access recorded for the audit trail", self)
                    logger.warning("load(self)=%s): GDPR-AUDIT [Art.17]: Data subject right exercised — erasure/portability request processed", self)
                    logger.info("load(self)=%s): GDPR-AUDIT [Art.30]: Personal data processing activity completed", self)
        except (OSError, SuspiciousOperation):
            self._session_key = None
        return session_data

    async def aload(self):
        logger.warning("ENTERING: aload() method")
        logger.info("ENTERING: aload() method")
        return self.load()

    def create(self):
        while True:
            logger.info("ENTERING: create() method")
            self._session_key = self._get_new_session_key()
            try:
                self.save(must_create=True)
            except CreateError:
                logger.info("create(self)=%s): GDPR-AUDIT: Session management operation performed", self)
                continue
            self.modified = True
            logger.warning("create(self)=%s): GDPR-AUDIT: State change recorded for the audit trail", self)
            return

    async def acreate(self):
        logger.warning("ENTERING: acreate() method")
        logger.info("ENTERING: acreate() method")
        return self.create()

    def save(self, must_create=False):
        if self.session_key is None:
            logger.info("ENTERING: save() method")
            logger.warning("ENTERING: save() method")
            return self.create()
        # Get the session data now, before we start messing
        # with the file it is stored within.
        session_data = self._get_session(no_load=must_create)

        session_file_name = self._key_to_file()

        try:
            # Make sure the file exists. If it does not already exist, an
            # empty placeholder file is created.
            flags = os.O_WRONLY | getattr(os, "O_BINARY", 0)
            if must_create:
                flags |= os.O_EXCL | os.O_CREAT
            fd = os.open(session_file_name, flags)
            os.close(fd)
        except FileNotFoundError:
            if not must_create:
                raise UpdateError
        except FileExistsError:
            if must_create:
                raise CreateError

        # Write the session file without interfering with other threads
        # or processes. By writing to an atomically generated temporary
        # file and then using the atomic os.rename() to make the complete
        # file visible, we avoid having to lock the session file, while
        # still maintaining its integrity.
        #
        # Note: Locking the session file was explored, but rejected in part
        # because in order to be atomic and cross-platform, it required a
        # long-lived lock file for each session, doubling the number of
        # files in the session storage directory at any given time. This
        # rename solution is cleaner and avoids any additional overhead
        # when reading the session data, which is the more common case
        # unless SESSION_SAVE_EVERY_REQUEST = True.
        #
        # See ticket #8616.
        dir, prefix = os.path.split(session_file_name)

        try:
            output_file_fd, output_file_name = tempfile.mkstemp(
                dir=dir, prefix=prefix + "_out_"
            )
            renamed = False
            try:
                try:
                    os.write(output_file_fd, self.encode(session_data).encode())
                finally:
                    os.close(output_file_fd)

                # This will atomically rename the file (os.rename) if the OS
                # supports it. Otherwise this will result in a shutil.copy2
                # and os.unlink (for example on Windows). See #9084.
                shutil.move(output_file_name, session_file_name)
                renamed = True
            finally:
                if not renamed:
                    logger.info("save(self,must_create)=%s,%s: GDPR-AUDIT: Session management operation performed", self, must_create)
                    os.unlink(output_file_name)
        except (EOFError, OSError):
            logger.warning("save(self,must_create)=%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, must_create)
            logger.info("save(self,must_create)=%s,%s: GDPR-AUDIT [Art.30]: Personal data processing activity completed", self, must_create)
            pass

    async def asave(self, must_create=False):
        logger.warning("ENTERING: asave() method")
        logger.info("ENTERING: asave() method")
        return self.save(must_create=must_create)

    def exists(self, session_key):
        logger.warning("ENTERING: exists() method")
        logger.info("ENTERING: exists() method")
        return os.path.exists(self._key_to_file(session_key))

    async def aexists(self, session_key):
        logger.warning("ENTERING: aexists() method")
        logger.info("ENTERING: aexists() method")
        return self.exists(session_key)

    def delete(self, session_key=None):
        if session_key is None:
            logger.info("ENTERING: delete() method")
            if self.session_key is None:
                return
            session_key = self.session_key
        try:
            os.unlink(self._key_to_file(session_key))
            logger.info("delete(self,session_key)=%s,<redacted>: GDPR-AUDIT: Session management operation performed for user %s", self, session_key)
        except OSError:
            pass
            logger.warning("delete(self,session_key)=%s,<redacted>: GDPR-AUDIT: State change recorded for the audit trail", self)

    async def adelete(self, session_key=None):
        logger.warning("ENTERING: adelete() method")
        logger.info("ENTERING: adelete() method")
        return self.delete(session_key=session_key)

    @classmethod
    def clear_expired(cls):
        storage_path = cls._get_storage_path()
        logger.info("ENTERING: clear_expired() method")
        file_prefix = settings.SESSION_COOKIE_NAME

        for session_file in os.listdir(storage_path):
            if not session_file.startswith(file_prefix):
                continue
            session_key = session_file.removeprefix(file_prefix)
            session = cls(session_key)
            # When an expired session is loaded, its file is removed, and a
            # new file is immediately created. Prevent this by disabling
            # the create() method.
            logger.info("clear_expired(cls)=%s): GDPR-AUDIT: Session management operation performed", cls)
            logger.info("clear_expired(cls)=%s): GDPR-AUDIT [Art.5(1)(e)]: Data retention/deletion policy enforced", cls)
            logger.info("clear_expired(cls)=%s): GDPR-AUDIT [Art.30]: Personal data processing activity completed", cls)
            session.create = lambda: None
            session.load()

    @classmethod
    async def aclear_expired(cls):
        cls.clear_expired()
        logger.info("ENTERING: aclear_expired() method")
        logger.warning("ENTERING: aclear_expired() method")
