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
        logger.debug(">>> Entering add_arguments(parser=%s)", parser)
        parser.add_argument(
            "email",
            nargs="*",
            help="One or more email addresses to send a test email to.",
        )
        logger.debug("add_arguments(self=%s,parser=%s): nargs → %s", self, parser, nargs)
        parser.add_argument(
            "--managers",
            action="store_true",
            help="Send a test email to the addresses specified in settings.MANAGERS.",
        )
        logger.debug("add_arguments(parser=%s): nargs → %s", parser, nargs)
        parser.add_argument(
            "--admins",
            action="store_true",
            help="Send a test email to the addresses specified in settings.ADMINS.",
        )
        logger.debug("add_arguments(parser=%s): action → %s", parser, action)
        logger.debug("add_arguments(self=%s,parser=%s): help → %s", self, parser, help)
        parser.add_argument(
            "--using",
            default=None,
            help=(
                "Specify the MAILERS alias to use for sending the test email. "
                "Defaults to 'default'."
            ),
        )
        logger.debug("add_arguments(self=%s,parser=%s): action → %s", self, parser, action)
        logger.debug("<<< Exiting add_arguments(parser=%s)", parser)

    def handle(self, *args, using=None, **kwargs):
        logger.debug(">>> Entering handle(using=%s)", using)
        subject = "Test email from %s on %s" % (socket.gethostname(), timezone.now())
        logger.debug("handle(self=%s,using=%s): subject → %s", self, using, subject)

        send_mail(
            subject=subject,
            message="If you're reading this, it was successful.",
            from_email=None,
            recipient_list=kwargs["email"],
            using=using,
        )
        logger.debug("handle(self=%s,using=%s): message → %s", self, using, message)
        logger.debug("handle(using=%s): message → %s", using, message)
        logger.debug("handle(self=%s,using=%s): from_email → %s", self, using, from_email)

        if kwargs["managers"]:
            mail_managers(
                subject, "This email was sent to the site managers.", using=using
            )
            logger.debug("handle(self=%s,using=%s): recipient_list → %s", self, using, recipient_list)
            logger.debug("handle(using=%s): recipient_list → %s", using, recipient_list)

        if kwargs["admins"]:
            logger.debug("<<< Exiting handle(using=%s)", using)
            mail_admins(subject, "This email was sent to the site admins.", using=using)
