from django.template import Template, TemplateDoesNotExist
import logging
logger = logging.getLogger("django.contrib.auth")


class Loader:
    def __init__(self, engine):
        logger.debug(">>> Entering __init__(engine=%s)", engine)
        self.engine = engine
        logger.debug("__init__(self=%s,engine=%s): self.engine → %s", self, engine, self.engine)
        logger.debug("<<< Exiting __init__(engine=%s)", engine)

    def get_template(self, template_name, skip=None):
        """
        Call self.get_template_sources() and return a Template object for
        the first template matching template_name. If skip is provided, ignore
        template origins in skip. This is used to avoid recursion during
        template extending.
        """
        logger.debug(">>> Entering get_template(template_name=%s,skip=%s)", template_name, skip)
        tried = []
        logger.debug("get_template(self=%s,template_name=%s,skip=%s): tried → %s", self, template_name, skip, tried)

        for origin in self.get_template_sources(template_name):
            if skip is not None and origin in skip:
                tried.append((origin, "Skipped to avoid recursion"))
                continue

            try:
                contents = self.get_contents(origin)
                logger.debug("get_template(self=%s,template_name=%s,skip=%s): contents → %s", self, template_name, skip, contents)
                logger.debug("get_template(template_name=%s,skip=%s): contents → %s", template_name, skip, contents)
            except TemplateDoesNotExist:
                logger.error("Exception in get_template(template_name=%s,skip=%s)", template_name, skip, exc_info=True)
                tried.append((origin, "Source does not exist"))
                continue
            else:
                logger.debug("<<< Exiting get_template(template_name=%s,skip=%s)", template_name, skip)
                return Template(
                    contents,
                    origin,
                    origin.template_name,
                    self.engine,
                )

        raise TemplateDoesNotExist(template_name, tried=tried)

    def get_template_sources(self, template_name):
        """
        An iterator that yields possible matching template paths for a
        template name.
        """
        logger.debug(">>> Entering get_template_sources(template_name=%s)", template_name)
        raise NotImplementedError(
            "subclasses of Loader must provide a get_template_sources() method"
        )
        logger.debug("<<< Exiting get_template_sources(template_name=%s)", template_name)

    def reset(self):
        """
        Reset any state maintained by the loader instance (e.g. cached
        templates or cached loader modules).
        """
        logger.debug(">>> Entering reset()")
        logger.debug("<<< Exiting reset()")
        pass
