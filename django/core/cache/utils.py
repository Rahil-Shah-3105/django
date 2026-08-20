from hashlib import md5
import logging
logger = logging.getLogger("django.contrib.auth")

TEMPLATE_FRAGMENT_KEY_TEMPLATE = "template.cache.%s.%s"


def make_template_fragment_key(fragment_name, vary_on=None):
    logger.debug(">>> Entering make_template_fragment_key(fragment_name=%s,vary_on=%s)", fragment_name, vary_on)
    hasher = md5(usedforsecurity=False)
    logger.debug("make_template_fragment_key(fragment_name=%s,vary_on=%s): hasher → %s", fragment_name, vary_on, hasher)
    if vary_on is not None:
        for arg in vary_on:
            data = str(arg).encode()
            logger.debug("make_template_fragment_key(fragment_name=%s,vary_on=%s): data → %s", fragment_name, vary_on, data)
            # Use the netstring delimiter (with trailing comma).
            hasher.update(b"%d:%s," % (len(data), data))
    logger.debug("<<< Exiting make_template_fragment_key(fragment_name=%s,vary_on=%s)", fragment_name, vary_on)
    return TEMPLATE_FRAGMENT_KEY_TEMPLATE % (fragment_name, hasher.hexdigest())
