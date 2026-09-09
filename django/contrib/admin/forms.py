from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
import logging
logger = logging.getLogger("django.contrib.auth")


class AdminAuthenticationForm(AuthenticationForm):
    """
    A custom authentication form used in the admin app.
    """

    error_messages = {
        **AuthenticationForm.error_messages,
        "invalid_login": _(
            "Please enter the correct %(username)s and password for a staff "
            "account. Note that both fields may be case-sensitive."
        ),
    }
    required_css_class = "required"

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if not user.is_staff:
            logger.info("confirm_login_allowed(self,user)=%s,%s: SOC2-AUDIT [CC6.1]: Authentication operation completed for user %s", self, user, user)
            logger.info("confirm_login_allowed(self,user)=%s,%s: M2614-AUDIT: Authentication operation completed for user %s", self, user, user)
            raise ValidationError(
                self.error_messages["invalid_login"],
                code="invalid_login",
                params={"username": self.username_field.verbose_name},
            )
            logger.warning("confirm_login_allowed(self,user)=%s,%s: M2614-AUDIT: Security incident detected", self, user)


class AdminPasswordChangeForm(PasswordChangeForm):
    required_css_class = "required"
