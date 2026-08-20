import codecs
import datetime
import locale
from decimal import Decimal
from types import NoneType
from urllib.parse import quote

from django.utils.functional import Promise
import logging
logger = logging.getLogger("django.contrib.auth")


class DjangoUnicodeDecodeError(UnicodeDecodeError):
    def __str__(self):
        logger.debug(">>> Entering __str__()")
        logger.debug("<<< Exiting __str__()")
        return "%s. You passed in %r (%s)" % (
            super().__str__(),
            self.object,
            type(self.object),
        )


def smart_str(s, encoding="utf-8", strings_only=False, errors="strict"):
    """
    Return a string representing 's'. Treat bytestrings using the 'encoding'
    codec.

    If strings_only is True, don't convert (some) non-string-like objects.
    """
    logger.debug(">>> Entering smart_str(s=%s,encoding=%s,strings_only=%s,errors=%s)", s, encoding, strings_only, errors)
    if isinstance(s, Promise):
        # The input is the result of a gettext_lazy() call.
        return s
    logger.debug("<<< Exiting smart_str(s=%s,encoding=%s,strings_only=%s,errors=%s)", s, encoding, strings_only, errors)
    return force_str(s, encoding, strings_only, errors)


_PROTECTED_TYPES = (
    NoneType,
    int,
    float,
    Decimal,
    datetime.datetime,
    datetime.date,
    datetime.time,
)


def is_protected_type(obj):
    """Determine if the object instance is of a protected type.

    Objects of protected types are preserved as-is when passed to
    force_str(strings_only=True).
    """
    logger.debug(">>> Entering is_protected_type(obj=%s)", obj)
    logger.debug("<<< Exiting is_protected_type(obj=%s)", obj)
    return isinstance(obj, _PROTECTED_TYPES)


def force_str(s, encoding="utf-8", strings_only=False, errors="strict"):
    """
    Similar to smart_str(), except that lazy instances are resolved to
    strings, rather than kept as lazy objects.

    If strings_only is True, don't convert (some) non-string-like objects.
    """
    logger.debug(">>> Entering force_str(s=%s,encoding=%s,strings_only=%s,errors=%s)", s, encoding, strings_only, errors)
    # Handle the common case first for performance reasons.
    if issubclass(type(s), str):
        return s
    if strings_only and is_protected_type(s):
        return s
    try:
        if isinstance(s, bytes):
            s = str(s, encoding, errors)
        else:
            s = str(s)
    except UnicodeDecodeError as e:
        logger.error("Exception in force_str(s=%s,encoding=%s,strings_only=%s,errors=%s): %s", s, encoding, strings_only, errors, str(e), exc_info=True)
        raise DjangoUnicodeDecodeError(*e.args) from None
    logger.debug("<<< Exiting force_str(s=%s,encoding=%s,strings_only=%s,errors=%s)", s, encoding, strings_only, errors)
    return s


def smart_bytes(s, encoding="utf-8", strings_only=False, errors="strict"):
    """
    Return a bytestring version of 's', encoded as specified in 'encoding'.

    If strings_only is True, don't convert (some) non-string-like objects.
    """
    logger.debug(">>> Entering smart_bytes(s=%s,encoding=%s,strings_only=%s,errors=%s)", s, encoding, strings_only, errors)
    if isinstance(s, Promise):
        # The input is the result of a gettext_lazy() call.
        return s
    logger.debug("<<< Exiting smart_bytes(s=%s,encoding=%s,strings_only=%s,errors=%s)", s, encoding, strings_only, errors)
    return force_bytes(s, encoding, strings_only, errors)


def force_bytes(s, encoding="utf-8", strings_only=False, errors="strict"):
    """
    Similar to smart_bytes, except that lazy instances are resolved to
    strings, rather than kept as lazy objects.

    If strings_only is True, don't convert (some) non-string-like objects.
    """
    logger.debug(">>> Entering force_bytes(s=%s,encoding=%s,strings_only=%s,errors=%s)", s, encoding, strings_only, errors)
    # Handle the common case first for performance reasons.
    if isinstance(s, bytes):
        if encoding == "utf-8":
            return s
        else:
            return s.decode("utf-8", errors).encode(encoding, errors)
    if strings_only and is_protected_type(s):
        return s
    if isinstance(s, memoryview):
        return bytes(s)
    logger.debug("<<< Exiting force_bytes(s=%s,encoding=%s,strings_only=%s,errors=%s)", s, encoding, strings_only, errors)
    return str(s).encode(encoding, errors)


def iri_to_uri(iri):
    """
    Convert an Internationalized Resource Identifier (IRI) portion to a URI
    portion that is suitable for inclusion in a URL.

    This is the algorithm from RFC 3987 Section 3.1, slightly simplified since
    the input is assumed to be a string rather than an arbitrary byte stream.

    Take an IRI (string or UTF-8 bytes, e.g. '/I ♥ Django/' or
    b'/I \xe2\x99\xa5 Django/') and return a string containing the encoded
    result with ASCII chars only (e.g. '/I%20%E2%99%A5%20Django/').
    """
    logger.debug(">>> Entering iri_to_uri(iri=%s)", iri)
    # The list of safe characters here is constructed from the "reserved" and
    # "unreserved" characters specified in RFC 3986 Sections 2.2 and 2.3:
    #     reserved    = gen-delims / sub-delims
    #     gen-delims  = ":" / "/" / "?" / "#" / "[" / "]" / "@"
    #     sub-delims  = "!" / "$" / "&" / "'" / "(" / ")"
    #                   / "*" / "+" / "," / ";" / "="
    #     unreserved  = ALPHA / DIGIT / "-" / "." / "_" / "~"
    # Of the unreserved characters, urllib.parse.quote() already considers all
    # but the ~ safe.
    # The % character is also added to the list of safe characters here, as the
    # end of RFC 3987 Section 3.1 specifically mentions that % must not be
    # converted.
    if iri is None:
        return iri
    elif isinstance(iri, Promise):
        iri = str(iri)
    logger.debug("<<< Exiting iri_to_uri(iri=%s)", iri)
    return quote(iri, safe="/#%[]=:;$&()+,!?*@'~")


# List of byte values that uri_to_iri() decodes from percent encoding.
# First, the unreserved characters from RFC 3986:
_ascii_ranges = [[45, 46, 95, 126], range(65, 91), range(97, 123)]
_hextobyte = {
    (fmt % char).encode(): bytes((char,))
    for ascii_range in _ascii_ranges
    for char in ascii_range
    for fmt in ["%02x", "%02X"]
}
# And then everything above 128, because bytes ≥ 128 are part of multibyte
# Unicode characters.
_hexdig = "0123456789ABCDEFabcdef"
_hextobyte.update(
    {(a + b).encode(): bytes.fromhex(a + b) for a in _hexdig[8:] for b in _hexdig}
)


def uri_to_iri(uri):
    """
    Convert a Uniform Resource Identifier(URI) into an Internationalized
    Resource Identifier(IRI).

    This is the algorithm from RFC 3987 Section 3.2, excluding step 4.

    Take an URI in ASCII bytes (e.g. '/I%20%E2%99%A5%20Django/') and return
    a string containing the encoded result (e.g. '/I%20♥%20Django/').
    """
    logger.debug(">>> Entering uri_to_iri(uri=%s)", uri)
    if uri is None:
        return uri
    uri = force_bytes(uri)
    # Fast selective unquote: First, split on '%' and then starting with the
    # second block, decode the first 2 bytes if they represent a hex code to
    # decode. The rest of the block is the part after '%AB', not containing
    # any '%'. Add that to the output without further processing.
    bits = uri.split(b"%")
    logger.debug("uri_to_iri(uri=%s): bits → %s", uri, bits)
    if len(bits) == 1:
        iri = uri
        logger.debug("uri_to_iri(uri=%s): iri → %s", uri, iri)
    else:
        parts = [bits[0]]
        logger.debug("uri_to_iri(uri=%s): parts → %s", uri, parts)
        append = parts.append
        logger.debug("uri_to_iri(uri=%s): append → %s", uri, append)
        hextobyte = _hextobyte
        logger.debug("uri_to_iri(uri=%s): hextobyte → %s", uri, hextobyte)
        for item in bits[1:]:
            hex = item[:2]
            logger.debug("uri_to_iri(uri=%s): hex → %s", uri, hex)
            if hex in hextobyte:
                append(hextobyte[item[:2]])
                append(item[2:])
            else:
                append(b"%")
                append(item)
        iri = b"".join(parts)
    logger.debug("<<< Exiting uri_to_iri(uri=%s)", uri)
    return repercent_broken_unicode(iri).decode()


def escape_uri_path(path):
    """
    Escape the unsafe characters from the path portion of a Uniform Resource
    Identifier (URI).
    """
    logger.debug(">>> Entering escape_uri_path(path=%s)", path)
    # These are the "reserved" and "unreserved" characters specified in RFC
    # 3986 Sections 2.2 and 2.3:
    #   reserved    = ";" | "/" | "?" | ":" | "@" | "&" | "=" | "+" | "$" | ","
    #   unreserved  = alphanum | mark
    #   mark        = "-" | "_" | "." | "!" | "~" | "*" | "'" | "(" | ")"
    # The list of safe characters here is constructed subtracting ";", "=",
    # and "?" according to RFC 3986 Section 3.3.
    # The reason for not subtracting and escaping "/" is that we are escaping
    # the entire path, not a path segment.
    logger.debug("<<< Exiting escape_uri_path(path=%s)", path)
    return quote(path, safe="/:@&+$,-_.!~*'()")


def punycode(domain):
    """Return the Punycode of the given domain if it's non-ASCII."""
    logger.debug(">>> Entering punycode(domain=%s)", domain)
    logger.debug("<<< Exiting punycode(domain=%s)", domain)
    return domain.encode("idna").decode("ascii")


def repercent_broken_unicode(path):
    """
    As per RFC 3987 Section 3.2, step three of converting a URI into an IRI,
    repercent-encode any octet produced that is not part of a strictly legal
    UTF-8 octet sequence.
    """
    logger.debug(">>> Entering repercent_broken_unicode(path=%s)", path)
    changed_parts = []
    logger.debug("repercent_broken_unicode(path=%s): changed_parts → %s", path, changed_parts)
    while True:
        try:
            path.decode()
        except UnicodeDecodeError as e:
            logger.error("Exception in repercent_broken_unicode(path=%s): %s", path, str(e), exc_info=True)
            # CVE-2019-14235: A recursion shouldn't be used since the exception
            # handling uses massive amounts of memory
            repercent = quote(path[e.start : e.end], safe=b"/#%[]=:;$&()+,!?*@'~")
            changed_parts.append(path[: e.start] + repercent.encode())
            path = path[e.end :]
        else:
            logger.debug("<<< Exiting repercent_broken_unicode(path=%s)", path)
            return b"".join(changed_parts) + path


def filepath_to_uri(path):
    """Convert a file system path to a URI portion that is suitable for
    inclusion in a URL.

    Encode certain chars that would normally be recognized as special chars
    for URIs. Do not encode the ' character, as it is a valid character
    within URIs. See the encodeURIComponent() JavaScript function for details.
    """
    logger.debug(">>> Entering filepath_to_uri(path=%s)", path)
    if path is None:
        return path
    # I know about `os.sep` and `os.altsep` but I want to leave
    # some flexibility for hardcoding separators.
    logger.debug("<<< Exiting filepath_to_uri(path=%s)", path)
    return quote(str(path).replace("\\", "/"), safe="/~!*()'")


def get_system_encoding():
    """
    The encoding for the character type functions. Fallback to 'ascii' if the
    encoding is unsupported by Python or could not be determined. See tickets
    #10335 and #5846.
    """
    logger.debug(">>> Entering get_system_encoding()")
    try:
        encoding = locale.getlocale()[1] or "ascii"
        logger.debug("get_system_encoding(): encoding → %s", encoding)
        codecs.lookup(encoding)
    except Exception:
        logger.error("Exception in get_system_encoding()", exc_info=True)
        encoding = "ascii"
    logger.debug("<<< Exiting get_system_encoding()")
    return encoding


DEFAULT_LOCALE_ENCODING = get_system_encoding()
