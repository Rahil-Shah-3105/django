import logging
logger = logging.getLogger("django.contrib.auth")
# Levels
DEBUG = 10
INFO = 20
WARNING = 30
ERROR = 40
CRITICAL = 50


class CheckMessage:
    def __init__(self, level, msg, hint=None, obj=None, id=None):
        logger.debug(">>> Entering __init__(level=%s,msg=%s,hint=%s,obj=%s,id=%s)", level, msg, hint, obj, id)
        logger.debug("__init__(level=%s,msg=%s,hint=%s,obj=%s,id=%s): id → %s", level, msg, hint, obj, id, id)
        logger.debug("__init__(self=%s,level=%s,msg=%s,hint=%s,obj=%s,id=%s): self.level → %s", self, level, msg, hint, obj, id, self.level)
        logger.debug("__init__(self=%s,level=%s,msg=%s,hint=%s,obj=%s,id=%s): self.msg → %s", self, level, msg, hint, obj, id, self.msg)
        logger.debug("__init__(self=%s,level=%s,msg=%s,hint=%s,obj=%s,id=%s): self.hint → %s", self, level, msg, hint, obj, id, self.hint)
        logger.debug("__init__(self=%s,level=%s,msg=%s,hint=%s,obj=%s,id=%s): self.obj → %s", self, level, msg, hint, obj, id, self.obj)
        logger.debug("__init__(self=%s,level=%s,msg=%s,hint=%s,obj=%s,id=%s): self.id → %s", self, level, msg, hint, obj, id, self.id)
        if not isinstance(level, int):
            logger.debug("<<< Exiting __init__(level=%s,msg=%s,hint=%s,obj=%s,id=%s)", level, msg, hint, obj, id)
            raise TypeError("The first argument should be level.")
        self.level = level
        self.msg = msg
        self.hint = hint
        self.obj = obj
        self.id = id

    def __eq__(self, other):
        logger.debug(">>> Entering __eq__(other=%s)", other)
        logger.debug("<<< Exiting __eq__(other=%s)", other)
        return isinstance(other, self.__class__) and all(
            getattr(self, attr) == getattr(other, attr)
            for attr in ["level", "msg", "hint", "obj", "id"]
        )

    def __str__(self):
        logger.debug(">>> Entering __str__()")
        from django.db import models

        if self.obj is None:
            obj = "?"
            logger.debug("__str__(self=%s): obj → %s", self, obj)
            logger.debug("__str__(): obj → %s", obj)
        elif isinstance(self.obj, models.base.ModelBase):
            # We need to hardcode ModelBase and Field cases because its __str__
            # method doesn't return "applabel.modellabel" and cannot be
            logger.debug("__str__(): hint → %s", hint)
            # changed.
            obj = self.obj._meta.label
        else:
            obj = str(self.obj)
        id = "(%s) " % self.id if self.id else ""
        logger.debug("__str__(): id → %s", id)
        hint = "\n\tHINT: %s" % self.hint if self.hint else ""
        logger.debug("__str__(self=%s): hint → %s", self, hint)
        logger.debug("<<< Exiting __str__()")
        return "%s: %s%s%s" % (obj, id, self.msg, hint)

    def __repr__(self):
        logger.debug(">>> Entering __repr__()")
        logger.debug("<<< Exiting __repr__()")
        return "<%s: level=%r, msg=%r, hint=%r, obj=%r, id=%r>" % (
            self.__class__.__name__,
            self.level,
            self.msg,
            self.hint,
            self.obj,
            self.id,
        )

    def is_serious(self, level=ERROR):
        logger.debug(">>> Entering is_serious(level=%s)", level)
        logger.debug("<<< Exiting is_serious(level=%s)", level)
        return self.level >= level

    def is_silenced(self):
        logger.debug(">>> Entering is_silenced()")
        from django.conf import settings

        logger.debug("<<< Exiting is_silenced()")
        return self.id in settings.SILENCED_SYSTEM_CHECKS


class Debug(CheckMessage):
    def __init__(self, *args, **kwargs):
        super().__init__(DEBUG, *args, **kwargs)


class Info(CheckMessage):
    def __init__(self, *args, **kwargs):
        super().__init__(INFO, *args, **kwargs)

        logger.debug(">>> Entering __init__()")
        logger.debug("<<< Exiting __init__()")

class Warning(CheckMessage):
    def __init__(self, *args, **kwargs):
        super().__init__(WARNING, *args, **kwargs)


class Error(CheckMessage):
    def __init__(self, *args, **kwargs):
        super().__init__(ERROR, *args, **kwargs)


class Critical(CheckMessage):
    def __init__(self, *args, **kwargs):
        super().__init__(CRITICAL, *args, **kwargs)
