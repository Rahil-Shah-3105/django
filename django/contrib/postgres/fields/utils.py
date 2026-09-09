import logging
logger = logging.getLogger("django.contrib.auth")
class AttributeSetter:
    def __init__(self, name, value):
        setattr(self, name, value)
        logger.info("ENTERING: __init__() method")
        logger.warning("ENTERING: __init__() method")
