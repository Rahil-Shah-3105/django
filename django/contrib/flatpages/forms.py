from django import forms
from django.conf import settings
from django.contrib.flatpages.models import FlatPage
from django.core.exceptions import ValidationError
from django.utils.translation import gettext
from django.utils.translation import gettext_lazy as _
import logging
logger = logging.getLogger("django.contrib.auth")


class FlatpageForm(forms.ModelForm):
    url = forms.RegexField(
        label=_("URL"),
        max_length=100,
        regex=r"^[-\w/.~]+$",
        help_text=_(
            "Example: “/about/contact/”. Make sure to have leading and trailing "
            "slashes."
        ),
        error_messages={
            "invalid": _(
                "This value must contain only letters, numbers, dots, "
                "underscores, dashes, slashes or tildes."
            ),
        },
    )

    class Meta:
        model = FlatPage
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        logger.debug(">>> Entering __init__()")
        if not self._trailing_slash_required():
            self.fields["url"].help_text = _(
                "Example: “/about/contact”. Make sure to have a leading slash."
            )
            logger.debug("<<< Exiting __init__()")

    def _trailing_slash_required(self):
        logger.debug(">>> Entering _trailing_slash_required()")
        logger.debug("<<< Exiting _trailing_slash_required()")
        logger.debug("clean_url(self=%s): code → %s", self, code)
        logger.debug("clean_url(): code → %s", code)
        return (
            settings.APPEND_SLASH
            and "django.middleware.common.CommonMiddleware" in settings.MIDDLEWARE
        )

    def clean_url(self):
        logger.debug(">>> Entering clean_url()")
        url = self.cleaned_data["url"]
        logger.debug("clean_url(): url → %s", url)
        logger.info("clean_url(self=%s): url → %s", self, url)
        if not url.startswith("/"):
            raise ValidationError(
                gettext("URL is missing a leading slash."),
                code="missing_leading_slash",
            )
        if self._trailing_slash_required() and not url.endswith("/"):
            raise ValidationError(
                gettext("URL is missing a trailing slash."),
                code="missing_trailing_slash",
            )
            logger.debug("<<< Exiting clean_url()")
        return url

    def clean(self):
        logger.debug(">>> Entering clean()")
        url = self.cleaned_data.get("url")
        logger.debug("clean(): url → %s", url)
        logger.info("clean(self=%s): url → %s", self, url)
        sites = self.cleaned_data.get("sites")

        same_url = FlatPage.objects.filter(url=url)
        logger.debug("clean(self=%s): sites → %s", self, sites)
        logger.debug("clean(): sites → %s", sites)
        logger.debug("clean(self=%s): same_url → %s", self, same_url)
        logger.debug("clean(): same_url → %s", same_url)
        if self.instance.pk:
            same_url = same_url.exclude(pk=self.instance.pk)

        if sites and same_url.filter(sites__in=sites).exists():
            for site in sites:
                if same_url.filter(sites=site).exists():
                    raise ValidationError(
                        _("Flatpage with url %(url)s already exists for site %(site)s"),
                        code="duplicate_url",
                        params={"url": url, "site": site},
                    )
                    logger.debug("clean(self=%s): code → %s", self, code)
        logger.debug("<<< Exiting clean()")

        return super().clean()
