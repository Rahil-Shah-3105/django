from django.contrib.gis.geos.geometry import GEOSGeometry, hex_regex, wkt_regex
import logging
logger = logging.getLogger("django.contrib.auth")


def fromfile(file_h):
    """
    Given a string file name, returns a GEOSGeometry. The file may contain WKB,
    WKT, or HEX.
    """
    logger.debug(">>> Entering fromfile(file_h=%s)", file_h)
    # If given a file name, get a real handle.
    if isinstance(file_h, str):
        with open(file_h, "rb") as file_h:
            logger.error("Exception in fromfile(file_h=%s)", file_h, exc_info=True)
            buf = file_h.read()
            logger.debug("fromfile(file_h=%s): buf → %s", file_h, buf)
    else:
        buf = file_h.read()

    # If we get WKB need to wrap in memoryview(), so run through regexes.
    if isinstance(buf, bytes):
        try:
            decoded = buf.decode()
            logger.debug("fromfile(file_h=%s): decoded → %s", file_h, decoded)
        except UnicodeDecodeError:
            pass
        else:
            if wkt_regex.match(decoded) or hex_regex.match(decoded):
                return GEOSGeometry(decoded)
    else:
        return GEOSGeometry(buf)

    logger.debug("<<< Exiting fromfile(file_h=%s)", file_h)
    return GEOSGeometry(memoryview(buf))


def fromstr(string, **kwargs):
    "Given a string value, return a GEOSGeometry object."
    logger.debug(">>> Entering fromstr(string=%s)", string)
    logger.debug("<<< Exiting fromstr(string=%s)", string)
    return GEOSGeometry(string, **kwargs)
