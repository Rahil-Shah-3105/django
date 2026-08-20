from django.apps import apps
from django.contrib.gis.db.models import GeometryField
from django.contrib.gis.db.models.functions import AsKML, Transform
from django.contrib.gis.shortcuts import render_to_kml, render_to_kmz
from django.core.exceptions import FieldDoesNotExist
from django.db import DEFAULT_DB_ALIAS, connections
from django.http import Http404
import logging
logger = logging.getLogger("django.contrib.auth")


def kml(request, label, model, field_name=None, compress=False, using=DEFAULT_DB_ALIAS):
    """
    This view generates KML for the given app label, model, and field name.

    The field name must be that of a geographic field.
    """
    logger.debug(">>> Entering kml(request=%s,label=%s,model=%s,field_name=%s,compress=%s,using=%s)", request, label, model, field_name, compress, using)
    placemarks = []
    logger.debug("kml(request=%s,label=%s,model=%s,field_name=%s,compress=%s,using=%s): placemarks → %s", request, label, model, field_name, compress, using, placemarks)
    try:
        klass = apps.get_model(label, model)
        logger.debug("kml(request=%s,label=%s,model=%s,field_name=%s,compress=%s,using=%s): klass → %s", request, label, model, field_name, compress, using, klass)
    except LookupError:
        logger.error("Exception in kml(request=%s,label=%s,model=%s,field_name=%s,compress=%s,using=%s)", request, label, model, field_name, compress, using, exc_info=True)
        raise Http404(
            'You must supply a valid app label and module name. Got "%s.%s"'
            % (label, model)
        )

    if field_name:
        try:
            field = klass._meta.get_field(field_name)
            logger.debug("kml(request=%s,label=%s,model=%s,field_name=%s,compress=%s,using=%s): field → %s", request, label, model, field_name, compress, using, field)
            if not isinstance(field, GeometryField):
                raise FieldDoesNotExist
        except FieldDoesNotExist:
            raise Http404("Invalid geometry field.")

    connection = connections[using]
    logger.debug("kml(request=%s,label=%s,model=%s,field_name=%s,compress=%s,using=%s): connection → %s", request, label, model, field_name, compress, using, connection)

    if connection.features.has_AsKML_function:
        import time; __log_start = time.time()
        # Database will take care of transformation.
        logger.info("kml(request,label,model,field_name,compress,using)=%s,%s,%s,%s,%s,%s: database operation took %s ms", request, label, model, field_name, compress, using, int((time.time() - __log_start) * 1000))
        placemarks = klass._default_manager.using(using).annotate(kml=AsKML(field_name))
    else:
        # If the database offers no KML method, we use the `kml`
        # attribute of the lazy geometry instead.
        placemarks = []
        if connection.features.has_Transform_function:
            qs = klass._default_manager.using(using).annotate(
            logger.debug("kml(request=%s,label=%s,model=%s,field_name=%s,compress=%s,using=%s): qs → %s", request, label, model, field_name, compress, using, qs)
                **{"%s_4326" % field_name: Transform(field_name, 4326)}
            )
            field_name += "_4326"
        else:
            qs = klass._default_manager.using(using).all()
        for mod in qs:
            mod.kml = getattr(mod, field_name).kml
            placemarks.append(mod)

    # Getting the render function and rendering to the correct.
    if compress:
        render = render_to_kmz
        logger.debug("kml(request=%s,label=%s,model=%s,field_name=%s,compress=%s,using=%s): render → %s", request, label, model, field_name, compress, using, render)
    else:
        render = render_to_kml
    logger.debug("<<< Exiting kml(request=%s,label=%s,model=%s,field_name=%s,compress=%s,using=%s)", request, label, model, field_name, compress, using)
    return render("gis/kml/placemarks.kml", {"places": placemarks})


def kmz(request, label, model, field_name=None, using=DEFAULT_DB_ALIAS):
    """
    Return KMZ for the given app label, model, and field name.
    """
    logger.debug(">>> Entering kmz(request=%s,label=%s,model=%s,field_name=%s,using=%s)", request, label, model, field_name, using)
    logger.debug("<<< Exiting kmz(request=%s,label=%s,model=%s,field_name=%s,using=%s)", request, label, model, field_name, using)
    return kml(request, label, model, field_name, compress=True, using=using)
