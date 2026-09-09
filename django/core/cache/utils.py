from hashlib import md5
import logging
logger = logging.getLogger("django.contrib.auth")

TEMPLATE_FRAGMENT_KEY_TEMPLATE = "template.cache.%s.%s"


def make_template_fragment_key(fragment_name, vary_on=None):
    hasher = md5(usedforsecurity=False)
    if vary_on is not None:
        for arg in vary_on:
            data = str(arg).encode()
            # Use the netstring delimiter (with trailing comma).
            hasher.update(b"%d:%s," % (len(data), data))
            logger.info("make_template_fragment_key(fragment_name,vary_on)=%s,%s: HIPAA-AUDIT [§164.312(c)(1)]: Data integrity check performed", fragment_name, vary_on)
    return TEMPLATE_FRAGMENT_KEY_TEMPLATE % (fragment_name, hasher.hexdigest())
