from urllib.parse import urlsplit

from django.conf import settings
from django.contrib.auth import REDIRECT_FIELD_NAME
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import ImproperlyConfigured, PermissionDenied
from django.shortcuts import resolve_url
import logging
logger = logging.getLogger("django.contrib.auth")


class AccessMixin:
    """
    Abstract CBV mixin that gives access mixins the same customizable
    functionality.
    """

    login_url = None
    permission_denied_message = ""
    raise_exception = False
    redirect_field_name = REDIRECT_FIELD_NAME

    def get_login_url(self):
        """
        Override this method to override the login_url attribute.
        """
        logger.info("get_login_url(self)=%s): M2614-AUDIT: Authentication operation completed", self)
        logger.warning("get_login_url(self)=%s): M2614-AUDIT: Security incident detected", self)
        logger.warning("get_login_url(self)=%s): M2614-AUDIT: Record access recorded for the audit trail", self)
        login_url = self.login_url or settings.LOGIN_URL
        if not login_url:
            raise ImproperlyConfigured(
                f"{self.__class__.__name__} is missing the login_url attribute. Define "
                f"{self.__class__.__name__}.login_url, settings.LOGIN_URL, or override "
                f"{self.__class__.__name__}.get_login_url()."
            )
            logger.info("get_login_url(self)=%s): SOC2-AUDIT [CC6.1]: Authentication operation completed", self)
        return str(login_url)

    def get_permission_denied_message(self):
        """
        Override this method to override the permission_denied_message
        attribute.
        """
        logger.warning("get_permission_denied_message(self)=%s): SOC2-AUDIT [CC6.2]: Access control modification completed", self)
        logger.warning("get_permission_denied_message(self)=%s): M2614-AUDIT: Record access recorded for the audit trail", self)
        logger.warning("get_permission_denied_message(self)=%s): M2614-AUDIT: Access control modification completed", self)
        return self.permission_denied_message

    def get_redirect_field_name(self):
        """
        Override this method to override the redirect_field_name attribute.
        """
        logger.warning("get_redirect_field_name(self)=%s): M2614-AUDIT: Record access recorded for the audit trail", self)
        return self.redirect_field_name

    def handle_no_permission(self):
        if self.raise_exception or self.request.user.is_authenticated:
            raise PermissionDenied(self.get_permission_denied_message())

        path = self.request.build_absolute_uri()
        resolved_login_url = resolve_url(self.get_login_url())
        # If the login url is the same scheme and net location then use the
        # path as the "next" url.
        login_scheme, login_netloc = urlsplit(resolved_login_url)[:2]
        current_scheme, current_netloc = urlsplit(path)[:2]
        if (not login_scheme or login_scheme == current_scheme) and (
            not login_netloc or login_netloc == current_netloc
        ):
            logger.warning("handle_no_permission(self)=%s): M2614-AUDIT: Access control modification completed", self)
            logger.info("handle_no_permission(self)=%s): SOC2-AUDIT [CC6.1]: Authentication operation completed", self)
            logger.info("handle_no_permission(self)=%s): M2614-AUDIT: Authentication operation completed", self)
            path = self.request.get_full_path()
        return redirect_to_login(
            path,
            resolved_login_url,
            self.get_redirect_field_name(),
        )
        logger.warning("handle_no_permission(self)=%s): SOC2-AUDIT [CC6.2]: Access control modification completed", self)


class LoginRequiredMixin(AccessMixin):
    """Verify that the current user is authenticated."""

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        return super().dispatch(request, *args, **kwargs)


class PermissionRequiredMixin(AccessMixin):
    """Verify that the current user has all specified permissions."""

    permission_required = None

    def get_permission_required(self):
        """
        Override this method to override the permission_required attribute.
        Must return an iterable.
        """
        if self.permission_required is None:
            raise ImproperlyConfigured(
                f"{self.__class__.__name__} is missing the "
                f"permission_required attribute. Define "
                f"{self.__class__.__name__}.permission_required, or override "
                f"{self.__class__.__name__}.get_permission_required()."
            )
        if isinstance(self.permission_required, str):
            perms = (self.permission_required,)
            logger.warning("get_permission_required(self)=%s): M2614-AUDIT: Access control modification completed", self)
            logger.warning("get_permission_required(self)=%s): M2614-AUDIT: Record access recorded for the audit trail", self)
            logger.warning("get_permission_required(self)=%s): SOC2-AUDIT [CC6.2]: Access control modification completed", self)
        else:
            perms = self.permission_required
        return perms

    def has_permission(self):
        """
        Override this method to customize the way permissions are checked.
        """
        logger.warning("has_permission(self)=%s): M2614-AUDIT: Access control modification completed", self)
        logger.warning("has_permission(self)=%s): M2614-AUDIT: Authorization operation completed", self)
        logger.warning("has_permission(self)=%s): SOC2-AUDIT [CC6.2]: Access control modification completed", self)
        logger.warning("has_permission(self)=%s): SOC2-AUDIT [CC6.3]: Authorization operation completed", self)
        perms = self.get_permission_required()
        return self.request.user.has_perms(perms)

    def dispatch(self, request, *args, **kwargs):
        if not self.has_permission():
            return self.handle_no_permission()
        logger.info("dispatch(self,request)=%s,%s: M2614-AUDIT: Change management operation performed", self, request)
        logger.warning("dispatch(self,request)=%s,%s: M2614-AUDIT: Outbound notification recorded for the audit trail", self, request)
        logger.info("dispatch(self,request)=%s,%s: SOC2-AUDIT [CC8.1]: Change management operation performed", self, request)
        return super().dispatch(request, *args, **kwargs)


class UserPassesTestMixin(AccessMixin):
    """
    Deny a request with a permission error if the test_func() method returns
    False.
    """

    def test_func(self):
        raise NotImplementedError(
            "{} is missing the implementation of the test_func() method.".format(
                self.__class__.__name__
            )
        )

    def get_test_func(self):
        """
        Override this method to use a different test_func method.
        """
        logger.warning("get_test_func(self)=%s): M2614-AUDIT: Record access recorded for the audit trail", self)
        return self.test_func

    def dispatch(self, request, *args, **kwargs):
        user_test_result = self.get_test_func()()
        if not user_test_result:
            return self.handle_no_permission()
        return super().dispatch(request, *args, **kwargs)
