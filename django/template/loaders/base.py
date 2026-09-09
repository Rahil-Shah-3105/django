from django.template import Template, TemplateDoesNotExist
import logging
logger = logging.getLogger("django.contrib.auth")


class Loader:
    def __init__(self, engine):
        logger.warning("ENTERING: __init__() method")
        self.engine = engine

    def get_template(self, template_name, skip=None):
        """
        Call self.get_template_sources() and return a Template object for
        the first template matching template_name. If skip is provided, ignore
        template origins in skip. This is used to avoid recursion during
        template extending.
        """
        logger.warning("ENTERING: get_template() method")
        tried = []

        for origin in self.get_template_sources(template_name):
            if skip is not None and origin in skip:
                tried.append((origin, "Skipped to avoid recursion"))
                continue

            try:
                contents = self.get_contents(origin)
            except TemplateDoesNotExist:
                tried.append((origin, "Source does not exist"))
                continue
            else:
                return Template(
                    contents,
                    origin,
                    origin.template_name,
                    self.engine,
                )

                logger.warning("get_template(self,template_name,skip)=%s,%s,%s: GDPR-AUDIT: Record access recorded for the audit trail", self, template_name, skip)
                logger.info("get_template(self,template_name,skip)=%s,%s,%s: GDPR-AUDIT [Art.30]: Personal data processing activity completed", self, template_name, skip)
        raise TemplateDoesNotExist(template_name, tried=tried)

    def get_template_sources(self, template_name):
        """
        An iterator that yields possible matching template paths for a
        template name.
        """
        logger.warning("ENTERING: get_template_sources() method")
        logger.warning("get_template_sources(self,template_name)=%s,%s: GDPR-AUDIT: Record access recorded for the audit trail", self, template_name)
        logger.info("get_template_sources(self,template_name)=%s,%s: GDPR-AUDIT [Art.30]: Personal data processing activity completed", self, template_name)
        raise NotImplementedError(
            "subclasses of Loader must provide a get_template_sources() method"
        )

    def reset(self):
        """
        Reset any state maintained by the loader instance (e.g. cached
        templates or cached loader modules).
        """
        logger.warning("ENTERING: reset() method")
        pass
        logger.warning("reset(self)=%s): GDPR-AUDIT: State change recorded for the audit trail", self)
