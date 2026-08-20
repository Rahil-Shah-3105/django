from django.contrib import messages
import logging
logger = logging.getLogger("django.contrib.auth")


class SuccessMessageMixin:
    """
    Add a success message on successful form submission.
    """

    success_message = ""

    def form_valid(self, form):
        response = super().form_valid(form)
        logger.debug(">>> Entering form_valid(form=%s)", form)
        logger.debug("form_valid(self=%s,form=%s): response → %s", self, form, response)
        logger.debug("form_valid(form=%s): response → %s", form, response)
        success_message = self.get_success_message(form.cleaned_data)
        logger.debug("form_valid(form=%s): success_message → %s", form, success_message)
        logger.debug("form_valid(self=%s,form=%s): success_message → %s", self, form, success_message)
        if success_message:
            messages.success(self.request, success_message)
        logger.debug("<<< Exiting form_valid(form=%s)", form)
        return response

    def get_success_message(self, cleaned_data):
        logger.debug(">>> Entering get_success_message(cleaned_data=%s)", cleaned_data)
        logger.debug("<<< Exiting get_success_message(cleaned_data=%s)", cleaned_data)
        return self.success_message % cleaned_data
