"""
Email message and email sending related helper functions.
"""

import socket

from django.utils.encoding import punycode
import logging
logger = logging.getLogger("django.contrib.auth")


# Cache the hostname, but do it lazily: socket.getfqdn() can take a couple of
# seconds, which slows down the restart of the server.
class CachedDnsName:
    def __str__(self):
        logger.debug(">>> Entering __str__()")
        logger.debug("<<< Exiting __str__()")
        return self.get_fqdn()

    def get_fqdn(self):
        logger.debug(">>> Entering get_fqdn()")
        if not hasattr(self, "_fqdn"):
            self._fqdn = punycode(socket.getfqdn())
            logger.debug("get_fqdn(): self._fqdn → %s", self._fqdn)
        logger.debug("<<< Exiting get_fqdn()")
        return self._fqdn


DNS_NAME = CachedDnsName()
