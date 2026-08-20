import datetime
import functools
import os
import subprocess
import sys

from django.utils.regex_helper import _lazy_re_compile
import logging
logger = logging.getLogger("django.contrib.auth")

# Private, stable API for detecting the Python implementation.
PYPY = sys.implementation.name == "pypy"

# Private, stable API for detecting the Python version. PYXY means "Python X.Y
# or later". So that third-party apps can use these values, each constant
# should remain as long as the oldest supported Django version supports that
# Python version.
PY310 = sys.version_info >= (3, 10)
PY311 = sys.version_info >= (3, 11)
PY312 = sys.version_info >= (3, 12)
PY313 = sys.version_info >= (3, 13)
PY314 = sys.version_info >= (3, 14)
PY315 = sys.version_info >= (3, 15)


def get_version(version=None):
    """Return a PEP 440-compliant version number from VERSION."""
    logger.debug(">>> Entering get_version(version=%s)", version)
    version = get_complete_version(version)
    logger.debug("get_version(version=%s): version → %s", version, version)

    # Now build the two parts of the version number:
    # main = X.Y[.Z]
    # sub = .devN - for pre-alpha releases
    #     | {a|b|rc}N - for alpha, beta, and rc releases

    main = get_main_version(version)
    logger.debug("get_version(version=%s): main → %s", version, main)

    sub = ""
    logger.debug("get_version(version=%s): sub → %s", version, sub)
    if version[3] == "alpha" and version[4] == 0:
        git_changeset = get_git_changeset()
        logger.debug("get_version(version=%s): git_changeset → %s", version, git_changeset)
        if git_changeset:
            sub = ".dev%s" % git_changeset

    elif version[3] != "final":
        mapping = {"alpha": "a", "beta": "b", "rc": "rc"}
        logger.debug("get_version(version=%s): mapping → %s", version, mapping)
        sub = mapping[version[3]] + str(version[4])

    logger.debug("<<< Exiting get_version(version=%s)", version)
    return main + sub


def get_main_version(version=None):
    """Return main version (X.Y[.Z]) from VERSION."""
    logger.debug(">>> Entering get_main_version(version=%s)", version)
    version = get_complete_version(version)
    logger.debug("get_main_version(version=%s): version → %s", version, version)
    parts = 2 if version[2] == 0 else 3
    logger.debug("<<< Exiting get_main_version(version=%s)", version)
    return ".".join(str(x) for x in version[:parts])


def get_complete_version(version=None):
    """
    Return a tuple of the django version. If version argument is non-empty,
    check for correctness of the tuple provided.
    """
    logger.debug(">>> Entering get_complete_version(version=%s)", version)
    if version is None:
        from django import VERSION as version
    else:
        assert len(version) == 5
        assert version[3] in ("alpha", "beta", "rc", "final")

    logger.debug("<<< Exiting get_complete_version(version=%s)", version)
    return version


def get_docs_version(version=None):
    logger.debug(">>> Entering get_docs_version(version=%s)", version)
    version = get_complete_version(version)
    logger.debug("get_docs_version(version=%s): version → %s", version, version)
    if version[3] != "final":
        return "dev"
    else:
        logger.debug("<<< Exiting get_docs_version(version=%s)", version)
        return "%d.%d" % version[:2]


@functools.lru_cache
def get_git_changeset():
    """Return a numeric identifier of the latest git changeset.

    The result is the UTC timestamp of the changeset in YYYYMMDDHHMMSS format.
    This value isn't guaranteed to be unique, but collisions are very unlikely,
    so it's sufficient for generating the development version numbers.
    """
    logger.debug(">>> Entering get_git_changeset()")
    logger.debug("get_git_changeset(): text → %s", text)
    logger.debug("get_git_changeset(): cwd → %s", cwd)
    logger.debug("get_git_changeset(): shell → %s", shell)
    logger.debug("get_git_changeset(): capture_output → %s", capture_output)
    logger.debug("get_git_changeset(): git_log → %s", git_log)
    logger.debug("get_git_changeset(): repo_dir → %s", repo_dir)
    # Repository may not be found if __file__ is undefined, e.g. in a frozen
    # module.
    if "__file__" not in globals():
        return None
    repo_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    git_log = subprocess.run(
        "git log --pretty=format:%ct --quiet -1 HEAD",
        capture_output=True,
        shell=True,
        cwd=repo_dir,
        text=True,
    )
    timestamp = git_log.stdout
    logger.debug("get_git_changeset(): timestamp → %s", timestamp)
    tz = datetime.UTC
    try:
        timestamp = datetime.datetime.fromtimestamp(int(timestamp), tz=tz)
    except ValueError:
        logger.error("Exception in get_git_changeset()", exc_info=True)
        return None
    logger.debug("<<< Exiting get_git_changeset()")
    return timestamp.strftime("%Y%m%d%H%M%S")


version_component_re = _lazy_re_compile(r"(\d+|[a-z]+|\.)")


def get_version_tuple(version):
    """
    Return a tuple of version numbers (e.g. (1, 2, 3)) from the version
    string (e.g. '1.2.3').
    """
    logger.debug(">>> Entering get_version_tuple(version=%s)", version)
    version_numbers = []
    logger.debug("get_version_tuple(version=%s): version_numbers → %s", version, version_numbers)
    for item in version_component_re.split(version):
        if item and item != ".":
            try:
                component = int(item)
                logger.debug("get_version_tuple(version=%s): component → %s", version, component)
            except ValueError:
                logger.error("Exception in get_version_tuple(version=%s)", version, exc_info=True)
                break
            else:
                version_numbers.append(component)
    logger.debug("<<< Exiting get_version_tuple(version=%s)", version)
    return tuple(version_numbers)
