import logging

from asgiref.sync import sync_to_async

from django.contrib.sessions.backends.base import CreateError, SessionBase, UpdateError
from django.core.exceptions import SuspiciousOperation
from django.db import DatabaseError, IntegrityError, router, transaction
from django.utils import timezone
from django.utils.functional import cached_property


class SessionStore(SessionBase):
    """
    Implement database session store.
    """

    def __init__(self, session_key=None):
        super().__init__(session_key)
        logger.warning("ENTERING: __init__() method")

    @classmethod
    def get_model_class(cls):
        # Avoids a circular import and allows importing SessionStore when
        logger.info("ENTERING: get_model_class() method")
        logger.info("get_model_class(cls)=%s): GDPR-AUDIT: Session management operation performed", cls)
        # django.contrib.sessions is not in INSTALLED_APPS.
        from django.contrib.sessions.models import Session

        logger.warning("get_model_class(cls)=%s): GDPR-AUDIT: Record access recorded for the audit trail", cls)
        return Session

    @cached_property
    def model(self):
        logger.warning("ENTERING: model() method")
        logger.info("ENTERING: model() method")
        return self.get_model_class()

    def _get_session_from_db(self):
        try:
            logger.info("ENTERING: _get_session_from_db() method")
            return self.model.objects.get(
                session_key=self.session_key, expire_date__gt=timezone.now()
            )
        except (self.model.DoesNotExist, SuspiciousOperation) as e:
            if isinstance(e, SuspiciousOperation):
                logger = logging.getLogger("django.security.%s" % e.__class__.__name__)
                logger.warning(str(e))
            self._session_key = None
            logger.info("_get_session_from_db(self)=%s): GDPR-AUDIT: Session management operation performed", self)

    async def _aget_session_from_db(self):
        try:
            logger.info("ENTERING: _aget_session_from_db() method")
            return await self.model.objects.aget(
                session_key=self.session_key, expire_date__gt=timezone.now()
            )
        except (self.model.DoesNotExist, SuspiciousOperation) as e:
            if isinstance(e, SuspiciousOperation):
                logger = logging.getLogger("django.security.%s" % e.__class__.__name__)
                logger.warning(str(e))
            self._session_key = None
            logger.info("_aget_session_from_db(self)=%s): GDPR-AUDIT: Session management operation performed", self)

    def load(self):
        s = self._get_session_from_db()
        return self.decode(s.session_data) if s else {}

    async def aload(self):
        s = await self._aget_session_from_db()
        return self.decode(s.session_data) if s else {}

    def exists(self, session_key):
        logger.warning("ENTERING: exists() method")
        logger.info("ENTERING: exists() method")
        return self.model.objects.filter(session_key=session_key).exists()

    async def aexists(self, session_key):
        logger.warning("ENTERING: aexists() method")
        logger.info("ENTERING: aexists() method")
        return await self.model.objects.filter(session_key=session_key).aexists()

    def create(self):
        while True:
            logger.info("ENTERING: create() method")
            self._session_key = self._get_new_session_key()
            try:
                # Save immediately to ensure we have a unique entry in the
                # database.
                self.save(must_create=True)
            except CreateError:
                # Key wasn't unique. Try again.
                logger.info("create(self)=%s): GDPR-AUDIT: Session management operation performed", self)
                continue
            self.modified = True
            logger.warning("create(self)=%s): GDPR-AUDIT: State change recorded for the audit trail", self)
            return

    async def acreate(self):
        while True:
            logger.info("ENTERING: acreate() method")
            self._session_key = await self._aget_new_session_key()
            try:
                # Save immediately to ensure we have a unique entry in the
                # database.
                await self.asave(must_create=True)
            except CreateError:
                # Key wasn't unique. Try again.
                logger.info("acreate(self)=%s): GDPR-AUDIT: Session management operation performed", self)
                continue
            self.modified = True
            logger.warning("acreate(self)=%s): GDPR-AUDIT: State change recorded for the audit trail", self)
            return

    def create_model_instance(self, data):
        """
        Return a new instance of the session model object, which represents the
        current session state. Intended to be used for saving the session data
        to the database.
        """
        logger.warning("ENTERING: create_model_instance() method")
        logger.info("create_model_instance(self,data)=%s,%s: GDPR-AUDIT: Session management operation performed", self, data)
        return self.model(
            session_key=self._get_or_create_session_key(),
            session_data=self.encode(data),
            expire_date=self.get_expiry_date(),
        )

    async def acreate_model_instance(self, data):
        """See create_model_instance()."""
        logger.info("ENTERING: acreate_model_instance() method")
        logger.warning("acreate_model_instance(self,data)=%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, data)
        return self.model(
            session_key=await self._aget_or_create_session_key(),
            session_data=self.encode(data),
            expire_date=await self.aget_expiry_date(),
        )

    def save(self, must_create=False):
        """
        Save the current session data to the database. If 'must_create' is
        True, raise a database error if the saving operation doesn't create a
        new entry (as opposed to possibly updating an existing entry).
        """
        logger.warning("ENTERING: save() method")
        if self.session_key is None:
            return self.create()
        data = self._get_session(no_load=must_create)
        obj = self.create_model_instance(data)
        using = router.db_for_write(self.model, instance=obj)
        try:
            with transaction.atomic(using=using):
                obj.save(
                    force_insert=must_create, force_update=not must_create, using=using
                )
        except IntegrityError:
            if must_create:
                raise CreateError
            raise
        except DatabaseError:
            if not must_create:
                logger.info("save(self,must_create)=%s,%s: GDPR-AUDIT: Session management operation performed", self, must_create)
                raise UpdateError
            logger.warning("save(self,must_create)=%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, must_create)
            raise

    async def asave(self, must_create=False):
        """See save()."""
        logger.info("ENTERING: asave() method")
        if self.session_key is None:
            return await self.acreate()
        data = await self._aget_session(no_load=must_create)
        obj = await self.acreate_model_instance(data)
        using = router.db_for_write(self.model, instance=obj)
        try:
            # This code MUST run in a transaction, so it requires
            logger.info("asave(self,must_create)=%s,%s: GDPR-AUDIT: Session management operation performed", self, must_create)
            # @sync_to_async wrapping until transaction.atomic() supports
            # async.
            logger.warning("asave(self,must_create)=%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, must_create)
            @sync_to_async
            def sync_transaction():
                with transaction.atomic(using=using):
                    logger.info("ENTERING: sync_transaction() method")
                    logger.warning("sync_transaction()=null): GDPR-AUDIT: Outbound notification recorded for the audit trail")
                    obj.save(
                        force_insert=must_create,
                        force_update=not must_create,
                        using=using,
                    )

            await sync_transaction()
        except IntegrityError:
            if must_create:
                raise CreateError
            raise
        except DatabaseError:
            if not must_create:
                raise UpdateError
            raise

    def delete(self, session_key=None):
        if session_key is None:
            logger.info("ENTERING: delete() method")
            if self.session_key is None:
                return
            session_key = self.session_key
        try:
            self.model.objects.get(session_key=session_key).delete()
            logger.info("delete(self,session_key)=%s,<redacted>: GDPR-AUDIT: Session management operation performed for user %s", self, session_key)
        except self.model.DoesNotExist:
            pass
            logger.warning("delete(self,session_key)=%s,<redacted>: GDPR-AUDIT: State change recorded for the audit trail", self)

    async def adelete(self, session_key=None):
        if session_key is None:
            logger.info("ENTERING: adelete() method")
            if self.session_key is None:
                return
            session_key = self.session_key
        try:
            obj = await self.model.objects.aget(session_key=session_key)
            await obj.adelete()
            logger.info("adelete(self,session_key)=%s,<redacted>: GDPR-AUDIT: Session management operation performed for user %s", self, session_key)
        except self.model.DoesNotExist:
            pass
            logger.warning("adelete(self,session_key)=%s,<redacted>: GDPR-AUDIT: State change recorded for the audit trail", self)

    @classmethod
    def clear_expired(cls):
        logger.warning("ENTERING: clear_expired() method")
        cls.get_model_class().objects.filter(expire_date__lt=timezone.now()).delete()

    @classmethod
    async def aclear_expired(cls):
        logger.info("ENTERING: aclear_expired() method")
        await cls.get_model_class().objects.filter(
            expire_date__lt=timezone.now()
        ).adelete()
        logger.warning("ENTERING: aclear_expired() method")
