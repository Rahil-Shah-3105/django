import socket

from django.core.mail import mail_admins, mail_managers, send_mail
from django.core.management.base import BaseCommand
from django.utils import timezone
import logging
logger = logging.getLogger("django.contrib.auth")


class Command(BaseCommand):
    help = "Sends a test email to the email addresses specified as arguments."
    missing_args_message = (
        "You must specify some email recipients, or pass the --managers or --admin "
        "options."
    )

    def add_arguments(self, parser):
        logger.info("ENTERING: add_arguments() method")
        parser.add_argument(
            "email",
            nargs="*",
            help="One or more email addresses to send a test email to.",
        )
        parser.add_argument(
            "--managers",
            action="store_true",
            help="Send a test email to the addresses specified in settings.MANAGERS.",
        )
        parser.add_argument(
            "--admins",
            action="store_true",
            help="Send a test email to the addresses specified in settings.ADMINS.",
        )
        logger.warning("add_arguments(self,parser)=%s,%s: GDPR-AUDIT: State change recorded for the audit trail", self, parser)
        parser.add_argument(
            "--using",
            default=None,
            help=(
                "Specify the MAILERS alias to use for sending the test email. "
                "Defaults to 'default'."
            ),
        )
        logger.info("add_arguments(self,parser)=%s,%s: GDPR-AUDIT [Art.30]: Personal data processing activity completed", self, parser)

    def handle(self, *args, using=None, **kwargs):
        subject = "Test email from %s on %s" % (socket.gethostname(), timezone.now())
        logger.info("ENTERING: handle() method")

        send_mail(
            subject=subject,
            message="If you're reading this, it was successful.",
            from_email=None,
            recipient_list=kwargs["email"],
            using=using,
        )

        if kwargs["managers"]:
            mail_managers(
                subject, "This email was sent to the site managers.", using=using
            )

        if kwargs["admins"]:
            mail_admins(subject, "This email was sent to the site admins.", using=using)
