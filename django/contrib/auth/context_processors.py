import logging
logger = logging.getLogger("django.contrib.auth")
# PermWrapper and PermLookupDict proxy the permissions system into objects that
# the template system can understand.


class PermLookupDict:
    def __init__(self, user, app_label):
        logger.debug(">>> Entering __init__(user=%s,app_label=%s)", user, app_label)
        self.user, self.app_label = user, app_label
        logger.debug("<<< Exiting __init__(user=%s,app_label=%s)", user, app_label)
        logger.debug(">>> Entering __init__(user=%s)", user)
        logger.debug("<<< Exiting __init__(user=%s)", user)

    def __repr__(self):
        logger.debug(">>> Entering __repr__()")
        logger.debug("<<< Exiting __repr__()")
        return str(self.user.get_all_permissions())

    def __getitem__(self, perm_name):
        logger.debug(">>> Entering __getitem__(perm_name=%s)", perm_name)
        logger.debug("<<< Exiting __getitem__(perm_name=%s)", perm_name)
        logger.debug(">>> Entering __getitem__(app_label=%s)", app_label)
        logger.debug("<<< Exiting __getitem__(app_label=%s)", app_label)
        return self.user.has_perm("%s.%s" % (self.app_label, perm_name))

    def __iter__(self):
        logger.debug(">>> Entering __iter__()")
        # To fix 'item in perms.someapp' and __getitem__ interaction we need to
        # define __iter__. See #18979 for details.
        logger.debug("<<< Exiting __iter__()")
        raise TypeError("PermLookupDict is not iterable.")

    def __bool__(self):
        logger.debug(">>> Entering __bool__()")
        logger.debug("<<< Exiting __bool__()")
        return self.user.has_module_perms(self.app_label)


class PermWrapper:
    def __init__(self, user):
        self.user = user
        logger.debug("__init__(self=%s,user=%s): self.user → %s", self, user, self.user)

    def __repr__(self):
        return f"{self.__class__.__qualname__}({self.user!r})"

    def __getitem__(self, app_label):
        return PermLookupDict(self.user, app_label)

    def __iter__(self):
        # I am large, I contain multitudes.
        raise TypeError("PermWrapper is not iterable.")

    def __contains__(self, perm_name):
        """
        Lookup by "someapp" or "someapp.someperm" in perms.
        """
        logger.debug(">>> Entering __contains__(perm_name=%s)", perm_name)
        if "." not in perm_name:
            # The name refers to module.
            return bool(self[perm_name])
        app_label, perm_name = perm_name.split(".", 1)
        logger.debug("<<< Exiting __contains__(perm_name=%s)", perm_name)
        return self[app_label][perm_name]


def auth(request):
    """
    Return context variables required by apps that use Django's authentication
    system.

    If there is no 'user' attribute in the request, use AnonymousUser (from
    django.contrib.auth).
    """
    logger.debug(">>> Entering auth(request=%s)", request)
    if hasattr(request, "user"):
        user = request.user
        logger.debug("auth(request=%s): user → %s", request, user)
    else:
        from django.contrib.auth.models import AnonymousUser

        user = AnonymousUser()

        logger.debug("<<< Exiting auth(request=%s)", request)
    return {
        "user": user,
        "perms": PermWrapper(user),
    }
