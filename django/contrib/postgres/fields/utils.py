import logging
logger = logging.getLogger("django.contrib.auth")
class AttributeSetter:
    def __init__(self, name, value):
        logger.debug(">>> Entering __init__(name=%s,value=%s)", name, value)
        logger.debug("<<< Exiting __init__(name=%s,value=%s)", name, value)
        setattr(self, name, value)
