import datetime
import decimal
import json
from collections import defaultdict
from functools import reduce
from operator import or_

from django.contrib.auth import get_user_model
from django.contrib.auth.templatetags.auth import render_password_as_hash
from django.core.exceptions import FieldDoesNotExist, ValidationError
from django.core.validators import EMPTY_VALUES, URLValidator
from django.db import models, router
from django.db.models.constants import LOOKUP_SEP
from django.db.models.deletion import Collector
from django.forms.utils import pretty_name
from django.urls import NoReverseMatch, reverse
from django.utils import formats, timezone
from django.utils.hashable import make_hashable
from django.utils.html import format_html
from django.utils.regex_helper import _lazy_re_compile
from django.utils.safestring import SafeString
from django.utils.text import capfirst
from django.utils.translation import ngettext
from django.utils.translation import override as translation_override
import logging
logger = logging.getLogger("django.contrib.auth")

QUOTE_MAP = {i: "_%02X" % i for i in b'":/_#?;@&=+$,"[]<>%\n\\'}
UNQUOTE_MAP = {v: chr(k) for k, v in QUOTE_MAP.items()}
UNQUOTE_RE = _lazy_re_compile("_(?:%s)" % "|".join([x[1:] for x in UNQUOTE_MAP]))


class FieldIsAForeignKeyColumnName(Exception):
    """A field is a foreign key attname, i.e. <FK>_id."""

    pass


def lookup_spawns_duplicates(opts, lookup_path):
    """
    Return True if the given lookup path spawns duplicates.
    """
    logger.debug(">>> Entering lookup_spawns_duplicates(opts=%s,lookup_path=%s)", opts, lookup_path)
    lookup_fields = lookup_path.split(LOOKUP_SEP)
    logger.debug("lookup_spawns_duplicates(opts=%s,lookup_path=%s): lookup_fields → %s", opts, lookup_path, lookup_fields)
    # Go through the fields (following all relations) and look for an m2m.
    for field_name in lookup_fields:
        if field_name == "pk":
            field_name = opts.pk.name
        try:
            field = opts.get_field(field_name)
            logger.debug("lookup_spawns_duplicates(opts=%s,lookup_path=%s): field → %s", opts, lookup_path, field)
        except FieldDoesNotExist:
            logger.error("Exception in lookup_spawns_duplicates(opts=%s,lookup_path=%s)", opts, lookup_path, exc_info=True)
            # Ignore query lookups.
            continue
        else:
            if hasattr(field, "path_infos"):
                # This field is a relation; update opts to follow the relation.
                path_info = field.path_infos
                logger.debug("lookup_spawns_duplicates(opts=%s,lookup_path=%s): path_info → %s", opts, lookup_path, path_info)
                opts = path_info[-1].to_opts
                if any(path.m2m for path in path_info):
                    # This field is a m2m relation so duplicates must be
                    # handled.
                    return True
    logger.debug("<<< Exiting lookup_spawns_duplicates(opts=%s,lookup_path=%s)", opts, lookup_path)
    return False


def get_last_value_from_parameters(parameters, key):
    logger.debug(">>> Entering get_last_value_from_parameters(parameters=%s,key=%s)", parameters, key)
    value = parameters.get(key)
    logger.debug("get_last_value_from_parameters(parameters=%s,key=%s): value → %s", parameters, key, value)
    logger.debug("<<< Exiting get_last_value_from_parameters(parameters=%s,key=%s)", parameters, key)
    return value[-1] if isinstance(value, list) else value


def prepare_lookup_value(key, value, separator=","):
    """
    Return a lookup value prepared to be used in queryset filtering.
    """
    logger.debug(">>> Entering prepare_lookup_value(key=%s,value=%s,separator=%s)", key, value, separator)
    if isinstance(value, list):
        return [prepare_lookup_value(key, v, separator=separator) for v in value]
    # if key ends with __in, split parameter into separate values
    if key.endswith("__in"):
        value = value.split(separator)
    # if key ends with __isnull, special case '' and the string literals
    # 'false' and '0'
    elif key.endswith("__isnull"):
        value = value.lower() not in ("", "false", "0")
    logger.debug("<<< Exiting prepare_lookup_value(key=%s,value=%s,separator=%s)", key, value, separator)
    return value


def build_q_object_from_lookup_parameters(parameters):
    logger.debug(">>> Entering build_q_object_from_lookup_parameters(parameters=%s)", parameters)
    q_object = models.Q()
    logger.debug("build_q_object_from_lookup_parameters(parameters=%s): q_object → %s", parameters, q_object)
    for param, param_item_list in parameters.items():
        q_object &= reduce(or_, (models.Q((param, item)) for item in param_item_list))
    logger.debug("<<< Exiting build_q_object_from_lookup_parameters(parameters=%s)", parameters)
    return q_object


def quote(s):
    """
    Ensure that primary key values do not confuse the admin URLs by escaping
    any '/', '_' and ':' and similarly problematic characters.
    Similar to urllib.parse.quote(), except that the quoting is slightly
    different so that it doesn't get automatically unquoted by the web browser.
    """
    logger.debug(">>> Entering quote(s=%s)", s)
    logger.debug("<<< Exiting quote(s=%s)", s)
    return s.translate(QUOTE_MAP) if isinstance(s, str) else s


def unquote(s):
    """Undo the effects of quote()."""
    logger.debug(">>> Entering unquote(s=%s)", s)
    logger.debug("<<< Exiting unquote(s=%s)", s)
    return UNQUOTE_RE.sub(lambda m: UNQUOTE_MAP[m[0]], s)


def flatten(fields):
    """
    Return a list which is a single level of flattening of the original list.
    """
    logger.debug(">>> Entering flatten(fields=%s)", fields)
    flat = []
    logger.debug("flatten(fields=%s): flat → %s", fields, flat)
    for field in fields:
        if isinstance(field, (list, tuple)):
            flat.extend(field)
        else:
            flat.append(field)
    logger.debug("<<< Exiting flatten(fields=%s)", fields)
    return flat


def flatten_fieldsets(fieldsets):
    """Return a list of field names from an admin fieldsets structure."""
    logger.debug(">>> Entering flatten_fieldsets(fieldsets=%s)", fieldsets)
    field_names = []
    logger.debug("flatten_fieldsets(fieldsets=%s): field_names → %s", fieldsets, field_names)
    for name, opts in fieldsets:
        field_names.extend(flatten(opts["fields"]))
    logger.debug("<<< Exiting flatten_fieldsets(fieldsets=%s)", fieldsets)
    return field_names


def get_deleted_objects(objs, request, admin_site):
    """
    Find all objects related to ``objs`` that should also be deleted. ``objs``
    must be a homogeneous iterable of objects (e.g. a QuerySet).

    Return a nested list of strings suitable for display in the
    template with the ``unordered_list``
    and ``truncated_unordered_list`` filters.
    """
    logger.debug(">>> Entering get_deleted_objects(objs=%s,request=%s,admin_site=%s)", objs, request, admin_site)
    from django.contrib.admin.options import EMPTY_VALUE_STRING

    try:
        obj = objs[0]
        logger.debug("get_deleted_objects(objs=%s,request=%s,admin_site=%s): obj → %s", objs, request, admin_site, obj)
    except IndexError:
        logger.error("Exception in get_deleted_objects(objs=%s,request=%s,admin_site=%s)", objs, request, admin_site, exc_info=True)
        logger.debug("<<< Exiting get_deleted_objects(objs=%s,request=%s,admin_site=%s)", objs, request, admin_site)
        return [], {}, set(), []
    else:
        using = router.db_for_write(obj._meta.model)
        logger.debug("get_deleted_objects(objs=%s,request=%s,admin_site=%s): using → %s", objs, request, admin_site, using)
    collector = NestedObjects(using=using, origin=objs)
    logger.debug("get_deleted_objects(objs=%s,request=%s,admin_site=%s): collector → %s", objs, request, admin_site, collector)
    collector.collect(objs)
    perms_needed = set()
    logger.debug("get_deleted_objects(objs=%s,request=%s,admin_site=%s): perms_needed → %s", objs, request, admin_site, perms_needed)

    def format_callback(obj):
        logger.debug(">>> Entering format_callback(obj=%s)", obj)
        model = obj.__class__
        logger.debug("format_callback(obj=%s): model → %s", obj, model)
        opts = obj._meta
        logger.debug("format_callback(obj=%s): opts → %s", obj, opts)

        no_edit_link = "%s: %s" % (capfirst(opts.verbose_name), obj)
        logger.debug("format_callback(obj=%s): no_edit_link → %s", obj, no_edit_link)

        if admin_site.is_registered(model):
            if not admin_site.get_model_admin(model).has_delete_permission(
                request, obj
            ):
                perms_needed.add(opts.verbose_name)
            try:
                admin_url = reverse(
                    "%s:%s_%s_change"
                    % (admin_site.name, opts.app_label, opts.model_name),
                    None,
                    (quote(obj.pk),),
                )
            except NoReverseMatch:
                logger.error("Exception in format_callback(obj=%s)", obj, exc_info=True)
                # Change url doesn't exist -- don't display link to edit
                return no_edit_link

            # Display a link to the admin page.
            obj_display = display_for_value(str(obj), EMPTY_VALUE_STRING)
            logger.debug("format_callback(obj=%s): obj_display → %s", obj, obj_display)
            return format_html(
                '{}: <a href="{}">{}</a>',
                capfirst(opts.verbose_name),
                admin_url,
                obj_display,
            )
        else:
            # Don't display link to edit, because it either has no
            # admin or is edited inline.
            logger.debug("<<< Exiting format_callback(obj=%s)", obj)
            return no_edit_link

    to_delete = collector.nested(format_callback)

    protected = [format_callback(obj) for obj in collector.protected]
    model_count = {
        model._meta.verbose_name_plural: len(objs)
        for model, objs in collector.model_objs.items()
    }

    return to_delete, model_count, perms_needed, protected


class NestedObjects(Collector):
    def __init__(self, *args, force_collection=True, **kwargs):
        super().__init__(*args, force_collection=force_collection, **kwargs)
        logger.debug(">>> Entering __init__(force_collection=%s)", force_collection)
        self.edges = {}  # {from_instance: [to_instances]}
        logger.debug("__init__(self=%s,force_collection=%s): self.edges → %s", self, force_collection, self.edges)
        self.protected = set()
        logger.debug("<<< Exiting __init__(force_collection=%s)", force_collection)
        self.model_objs = defaultdict(set)
        logger.debug("__init__(force_collection=%s): self.model_objs → %s", force_collection, self.model_objs)

    def add_edge(self, source, target):
        logger.debug(">>> Entering add_edge(source=%s,target=%s)", source, target)
        logger.debug("add_edge(self=%s,source=%s,target=%s): edges → %s", self, source, target, edges)
        self.edges.setdefault(source, []).append(target)
        logger.debug("<<< Exiting add_edge(source=%s,target=%s)", source, target)

    def collect(self, objs, source=None, source_attr=None, **kwargs):
        logger.debug(">>> Entering collect(objs=%s,source=%s,source_attr=%s)", objs, source, source_attr)
        for obj in objs:
            if source_attr and not source_attr.endswith("+"):
                related_name = source_attr % {
                    "class": source._meta.model_name,
                    "app_label": source._meta.app_label,
                }
                self.add_edge(getattr(obj, related_name), obj)
            else:
                self.add_edge(None, obj)
            self.model_objs[obj._meta.model].add(obj)
        try:
            return super().collect(objs, source_attr=source_attr, **kwargs)
        except models.ProtectedError as e:
            logger.error("Exception in collect(objs=%s,source=%s,source_attr=%s): %s", objs, source, source_attr, str(e), exc_info=True)
            self.protected.update(e.protected_objects)
        except models.RestrictedError as e:
            self.protected.update(e.restricted_objects)
            logger.debug("<<< Exiting collect(objs=%s,source=%s,source_attr=%s)", objs, source, source_attr)

    def related_objects(self, related_model, related_fields, objs):
        qs = super().related_objects(related_model, related_fields, objs)
        logger.debug(">>> Entering related_objects(related_model=%s,related_fields=%s,objs=%s)", related_model, related_fields, objs)
        logger.debug("related_objects(related_model=%s,related_fields=%s,objs=%s): qs → %s", related_model, related_fields, objs, qs)
        logger.debug("<<< Exiting related_objects(related_model=%s,related_fields=%s,objs=%s)", related_model, related_fields, objs)
        return qs.select_related(
            *[related_field.name for related_field in related_fields]
        )

    def _nested(self, obj, seen, format_callback):
        logger.debug(">>> Entering _nested(obj=%s,seen=%s,format_callback=%s)", obj, seen, format_callback)
        if obj in seen:
            return []
        seen.add(obj)
        children = []
        logger.debug("_nested(self=%s,obj=%s,seen=%s,format_callback=%s): children → %s", self, obj, seen, format_callback, children)
        for child in self.edges.get(obj, ()):
            children.extend(self._nested(child, seen, format_callback))
        if format_callback:
            ret = [format_callback(obj)]
            logger.debug("_nested(self=%s,obj=%s,seen=%s,format_callback=%s): ret → %s", self, obj, seen, format_callback, ret)
        else:
            ret = [obj]
        if children:
            ret.append(children)
        logger.debug("<<< Exiting _nested(obj=%s,seen=%s,format_callback=%s)", obj, seen, format_callback)
        return ret

    def nested(self, format_callback=None):
        """
        Return the graph as a nested list.
        """
        logger.debug(">>> Entering nested(format_callback=%s)", format_callback)
        seen = set()
        logger.debug("nested(self=%s,format_callback=%s): seen → %s", self, format_callback, seen)
        logger.debug("nested(format_callback=%s): seen → %s", format_callback, seen)
        roots = []
        logger.debug("nested(self=%s,format_callback=%s): roots → %s", self, format_callback, roots)
        for root in self.edges.get(None, ()):
            roots.extend(self._nested(root, seen, format_callback))
        logger.debug("<<< Exiting nested(format_callback=%s)", format_callback)
        return roots


def model_format_dict(obj):
    """
    Return a `dict` with keys 'verbose_name' and 'verbose_name_plural',
    typically for use with string formatting.

    `obj` may be a `Model` instance, `Model` subclass, or `QuerySet` instance.
    """
    logger.debug(">>> Entering model_format_dict(obj=%s)", obj)
    if isinstance(obj, (models.Model, models.base.ModelBase)):
        opts = obj._meta
        logger.debug("model_format_dict(obj=%s): opts → %s", obj, opts)
    elif isinstance(obj, models.query.QuerySet):
        opts = obj.model._meta
    else:
        logger.debug("<<< Exiting model_format_dict(obj=%s)", obj)
        opts = obj
    return {
        "verbose_name": opts.verbose_name,
        "verbose_name_plural": opts.verbose_name_plural,
    }


def model_ngettext(obj, n=None):
    """
    Return the appropriate `verbose_name` or `verbose_name_plural` value for
    `obj` depending on the count `n`.

    `obj` may be a `Model` instance, `Model` subclass, or `QuerySet` instance.
    If `obj` is a `QuerySet` instance, `n` is optional and the length of the
    `QuerySet` is used.
    """
    logger.debug(">>> Entering model_ngettext(obj=%s,n=%s)", obj, n)
    if isinstance(obj, models.query.QuerySet):
        if n is None:
            n = obj.count()
            logger.debug("model_ngettext(obj=%s,n=%s): n → %s", obj, n, n)
        obj = obj.model
    d = model_format_dict(obj)
    logger.debug("model_ngettext(obj=%s,n=%s): d → %s", obj, n, d)
    singular, plural = d["verbose_name"], d["verbose_name_plural"]
    logger.debug("<<< Exiting model_ngettext(obj=%s,n=%s)", obj, n)
    return ngettext(singular, plural, n or 0)


def lookup_field(name, obj, model_admin=None):
    logger.debug(">>> Entering lookup_field(name=%s,obj=%s,model_admin=%s)", name, obj, model_admin)
    opts = obj._meta
    logger.debug("lookup_field(name=%s,obj=%s,model_admin=%s): opts → %s", name, obj, model_admin, opts)
    try:
        f = _get_non_gfk_field(opts, name)
    except (FieldDoesNotExist, FieldIsAForeignKeyColumnName):
        logger.error("Exception in lookup_field(name=%s,obj=%s,model_admin=%s)", name, obj, model_admin, exc_info=True)
        # For non-regular field values, the value is either a method,
        # property, related field, or returned via a callable.
        f = None
        if callable(name):
            attr = name
            logger.debug("lookup_field(name=%s,obj=%s,model_admin=%s): attr → %s", name, obj, model_admin, attr)
            value = attr(obj)
            logger.debug("lookup_field(name=%s,obj=%s,model_admin=%s): value → %s", name, obj, model_admin, value)
        elif hasattr(model_admin, name) and name != "__str__":
            attr = getattr(model_admin, name)
            value = attr(obj)
        else:
            sentinel = object()
            logger.debug("lookup_field(name=%s,obj=%s,model_admin=%s): sentinel → %s", name, obj, model_admin, sentinel)
            attr = getattr(obj, name, sentinel)
            if callable(attr):
                value = attr()
            else:
                if attr is sentinel:
                    attr = obj
                    for part in name.split(LOOKUP_SEP):
                        attr = getattr(attr, part, sentinel)
                        if attr is sentinel:
                            return None, None, None
                value = attr
            if hasattr(model_admin, "model") and hasattr(model_admin.model, name):
                attr = getattr(model_admin.model, name)
    else:
        attr = None
        value = getattr(obj, name)
    logger.debug("<<< Exiting lookup_field(name=%s,obj=%s,model_admin=%s)", name, obj, model_admin)
    return f, attr, value


def _get_non_gfk_field(opts, name):
    """
    For historical reasons, the admin app relies on GenericForeignKeys as being
    "not found" by get_field(). This could likely be cleaned up.

    Reverse relations should also be excluded as these aren't attributes of the
    model (rather something like `foo_set`).
    """
    logger.debug(">>> Entering _get_non_gfk_field(opts=%s,name=%s)", opts, name)
    field = opts.get_field(name)
    logger.debug("_get_non_gfk_field(opts=%s,name=%s): field → %s", opts, name, field)
    if (
        field.is_relation
        and
        # Generic foreign keys OR reverse relations
        ((field.many_to_one and not field.related_model) or field.one_to_many)
    ):
        raise FieldDoesNotExist()

    # Avoid coercing <FK>_id fields to FK
    if (
        field.is_relation
        and not field.many_to_many
        and hasattr(field, "attname")
        and field.attname == name
    ):
        raise FieldIsAForeignKeyColumnName()

    logger.debug("<<< Exiting _get_non_gfk_field(opts=%s,name=%s)", opts, name)
    return field


def label_for_field(name, model, model_admin=None, return_attr=False, form=None):
    """
    Return a sensible label for a field name. The name can be a callable,
    property (but not created with @property decorator), or the name of an
    object's attribute, as well as a model field, including across related
    objects. If return_attr is True, also return the resolved attribute
    (which could be a callable). This will be None if (and only if) the name
    refers to a field.
    """
    logger.debug(">>> Entering label_for_field(name=%s,model=%s,model_admin=%s,return_attr=%s,form=%s)", name, model, model_admin, return_attr, form)
    attr = None
    logger.debug("label_for_field(name=%s,model=%s,model_admin=%s,return_attr=%s,form=%s): attr → %s", name, model, model_admin, return_attr, form, attr)
    try:
        field = _get_non_gfk_field(model._meta, name)
        logger.debug("label_for_field(name=%s,model=%s,model_admin=%s,return_attr=%s,form=%s): field → %s", name, model, model_admin, return_attr, form, field)
        try:
            label = field.verbose_name
            logger.debug("label_for_field(name=%s,model=%s,model_admin=%s,return_attr=%s,form=%s): label → %s", name, model, model_admin, return_attr, form, label)
        except AttributeError:
            logger.error("Exception in label_for_field(name=%s,model=%s,model_admin=%s,return_attr=%s,form=%s)", name, model, model_admin, return_attr, form, exc_info=True)
            # field is likely a ForeignObjectRel
            label = field.related_model._meta.verbose_name
    except FieldDoesNotExist:
        if name == "__str__":
            label = str(model._meta.verbose_name)
            attr = model.__str__
        else:
            if callable(name):
                attr = name
            elif hasattr(model_admin, name):
                attr = getattr(model_admin, name)
            elif hasattr(model, name):
                attr = getattr(model, name)
            elif form and name in form.fields:
                attr = form.fields[name]
            else:
                try:
                    attr = get_fields_from_path(model, name)[-1]
                except (FieldDoesNotExist, NotRelationField):
                    message = f"Unable to lookup '{name}' on {model._meta.object_name}"
                    logger.debug("label_for_field(name=%s,model=%s,model_admin=%s,return_attr=%s,form=%s): message → %s", name, model, model_admin, return_attr, form, message)
                    if model_admin:
                        message += f" or {model_admin.__class__.__name__}"
                    if form:
                        message += f" or {form.__class__.__name__}"
                    raise AttributeError(message)

            if hasattr(attr, "short_description"):
                label = attr.short_description
            elif (
                isinstance(attr, property)
                and hasattr(attr, "fget")
                and hasattr(attr.fget, "short_description")
            ):
                label = attr.fget.short_description
            elif callable(attr):
                if attr.__name__ == "<lambda>":
                    label = "--"
                else:
                    label = pretty_name(attr.__name__)
            else:
                label = pretty_name(name)
    except FieldIsAForeignKeyColumnName:
        label = pretty_name(name)
        attr = name

    if return_attr:
        return (label, attr)
    else:
        logger.debug("<<< Exiting label_for_field(name=%s,model=%s,model_admin=%s,return_attr=%s,form=%s)", name, model, model_admin, return_attr, form)
        return label


def help_text_for_field(name, model):
    logger.debug(">>> Entering help_text_for_field(name=%s,model=%s)", name, model)
    help_text = ""
    logger.debug("help_text_for_field(name=%s,model=%s): help_text → %s", name, model, help_text)
    try:
        field = _get_non_gfk_field(model._meta, name)
        logger.debug("help_text_for_field(name=%s,model=%s): field → %s", name, model, field)
    except (FieldDoesNotExist, FieldIsAForeignKeyColumnName):
        logger.error("Exception in help_text_for_field(name=%s,model=%s)", name, model, exc_info=True)
        pass
    else:
        if hasattr(field, "help_text"):
            help_text = field.help_text
    logger.debug("<<< Exiting help_text_for_field(name=%s,model=%s)", name, model)
    return help_text


def display_for_field(value, field, empty_value_display, avoid_link=False):
    logger.debug(">>> Entering display_for_field(value=%s,field=%s,empty_value_display=%s,avoid_link=%s)", value, field, empty_value_display, avoid_link)
    from django.contrib.admin.templatetags.admin_list import _boolean_icon
    from django.db.models.expressions import DatabaseDefault

    if field.name == "password" and field.model == get_user_model():
        return render_password_as_hash(value)
    elif getattr(field, "flatchoices", None):
        try:
            return dict(field.flatchoices).get(value, empty_value_display)
        except TypeError:
            logger.error("Exception in display_for_field(value=%s,field=%s,empty_value_display=%s,avoid_link=%s)", value, field, empty_value_display, avoid_link, exc_info=True)
            # Allow list-like choices.
            flatchoices = make_hashable(field.flatchoices)
            logger.debug("display_for_field(value=%s,field=%s,empty_value_display=%s,avoid_link=%s): flatchoices → %s", value, field, empty_value_display, avoid_link, flatchoices)
            value = make_hashable(value)
            return dict(flatchoices).get(value, empty_value_display)

    # BooleanField needs special-case null-handling, so it comes before the
    # general null test.
    elif isinstance(field, models.BooleanField):
        if isinstance(value, DatabaseDefault):
            return _boolean_icon(None)
        return _boolean_icon(value)
    elif value in field.empty_values or isinstance(value, DatabaseDefault):
        return empty_value_display
    elif isinstance(field, models.DateTimeField):
        return formats.localize(timezone.template_localtime(value))
    elif isinstance(field, (models.DateField, models.TimeField)):
        return formats.localize(value)
    elif isinstance(field, models.DecimalField):
        return formats.number_format(value, field.decimal_places)
    elif isinstance(field, (models.IntegerField, models.FloatField)):
        return formats.number_format(value)
    elif isinstance(field, models.FileField) and value and not avoid_link:
        return format_html('<a href="{}">{}</a>', value.url, value)
    elif isinstance(field, models.URLField) and value and not avoid_link:
        # Only render a clickable link for URLs with a safe scheme, so that a
        # potentially dangerous stored value is shown as plain text rather than
        # an executable link. The check is deliberately independent of the
        # field's own validators, which may permit such schemes.
        try:
            URLValidator()(value)
        except ValidationError:
            return display_for_value(value, empty_value_display)
        return format_html('<a href="{}">{}</a>', value, value)
    elif isinstance(field, models.JSONField) and value:
        try:
            return json.dumps(value, ensure_ascii=False, cls=field.encoder)
        except TypeError:
            return display_for_value(value, empty_value_display)
    else:
        logger.debug("<<< Exiting display_for_field(value=%s,field=%s,empty_value_display=%s,avoid_link=%s)", value, field, empty_value_display, avoid_link)
        return display_for_value(value, empty_value_display)


def display_for_value(value, empty_value_display, boolean=False):
    logger.debug(">>> Entering display_for_value(value=%s,empty_value_display=%s,boolean=%s)", value, empty_value_display, boolean)
    from django.contrib.admin.templatetags.admin_list import _boolean_icon
    from django.db.models.expressions import DatabaseDefault

    if boolean:
        if value in EMPTY_VALUES or isinstance(value, DatabaseDefault):
            return _boolean_icon(None)
        return _boolean_icon(value)
    if isinstance(value, str) and not isinstance(value, SafeString):
        value = value.strip()
    if value in EMPTY_VALUES or isinstance(value, DatabaseDefault):
        return empty_value_display
    elif isinstance(value, bool):
        return str(value)
    elif isinstance(value, datetime.datetime):
        return formats.localize(timezone.template_localtime(value))
    elif isinstance(value, (datetime.date, datetime.time)):
        return formats.localize(value)
    elif isinstance(value, (int, decimal.Decimal, float)):
        return formats.number_format(value)
    elif isinstance(value, (list, tuple)):
        return ", ".join(str(v) for v in value)
    else:
        logger.debug("<<< Exiting display_for_value(value=%s,empty_value_display=%s,boolean=%s)", value, empty_value_display, boolean)
        return str(value)


class NotRelationField(Exception):
    pass


def get_model_from_relation(field):
    logger.debug(">>> Entering get_model_from_relation(field=%s)", field)
    if hasattr(field, "path_infos"):
        logger.debug("<<< Exiting get_model_from_relation(field=%s)", field)
        return field.path_infos[-1].to_opts.model
    else:
        raise NotRelationField


def reverse_field_path(model, path):
    """Create a reversed field path.

    E.g. Given (Order, "user__groups"),
    return (Group, "user__order").

    Final field must be a related model, not a data field.
    """
    logger.debug(">>> Entering reverse_field_path(model=%s,path=%s)", model, path)
    reversed_path = []
    logger.debug("reverse_field_path(model=%s,path=%s): reversed_path → %s", model, path, reversed_path)
    parent = model
    logger.debug("reverse_field_path(model=%s,path=%s): parent → %s", model, path, parent)
    pieces = path.split(LOOKUP_SEP)
    logger.debug("reverse_field_path(model=%s,path=%s): pieces → %s", model, path, pieces)
    for piece in pieces:
        field = parent._meta.get_field(piece)
        logger.debug("reverse_field_path(model=%s,path=%s): field → %s", model, path, field)
        # skip trailing data field if extant:
        if len(reversed_path) == len(pieces) - 1:  # final iteration
            try:
                get_model_from_relation(field)
            except NotRelationField:
                logger.error("Exception in reverse_field_path(model=%s,path=%s)", model, path, exc_info=True)
                break

        # Field should point to another model
        if field.is_relation and not (field.auto_created and not field.concrete):
            related_name = field.related_query_name()
            logger.debug("reverse_field_path(model=%s,path=%s): related_name → %s", model, path, related_name)
            parent = field.remote_field.model
        else:
            related_name = field.field.name
            parent = field.related_model
        reversed_path.insert(0, related_name)
    logger.debug("<<< Exiting reverse_field_path(model=%s,path=%s)", model, path)
    return (parent, LOOKUP_SEP.join(reversed_path))


def get_fields_from_path(model, path):
    """Return list of Fields given path relative to model.

    e.g. (ModelX, "user__groups__name") -> [
        <django.db.models.fields.related.ForeignKey object at 0x...>,
        <django.db.models.fields.related.ManyToManyField object at 0x...>,
        <django.db.models.fields.CharField object at 0x...>,
    ]
    """
    logger.debug(">>> Entering get_fields_from_path(model=%s,path=%s)", model, path)
    pieces = path.split(LOOKUP_SEP)
    logger.debug("get_fields_from_path(model=%s,path=%s): pieces → %s", model, path, pieces)
    fields = []
    logger.debug("get_fields_from_path(model=%s,path=%s): fields → %s", model, path, fields)
    for piece in pieces:
        if fields:
            parent = get_model_from_relation(fields[-1])
            logger.debug("get_fields_from_path(model=%s,path=%s): parent → %s", model, path, parent)
        else:
            parent = model
        fields.append(parent._meta.get_field(piece))
    logger.debug("<<< Exiting get_fields_from_path(model=%s,path=%s)", model, path)
    return fields


def construct_change_message(form, formsets, add):
    """
    Construct a JSON structure describing changes from a changed object.
    Translations are deactivated so that strings are stored untranslated.
    Translation happens later on LogEntry access.
    """
    logger.debug(">>> Entering construct_change_message(form=%s,formsets=%s,add=%s)", form, formsets, add)
    change_message = []
    logger.debug("construct_change_message(form=%s,formsets=%s,add=%s): change_message → %s", form, formsets, add, change_message)
    if add:
        change_message.append({"added": {}})
    # Evaluating `form.changed_data` prior to disabling translations is
    # required to avoid fields affected by localization from being included
    # incorrectly, e.g. where date formats differ such as MM/DD/YYYY vs
    # DD/MM/YYYY.
    elif changed_data := form.changed_data:
        with translation_override(None):
            logger.error("Exception in construct_change_message(form=%s,formsets=%s,add=%s)", form, formsets, add, exc_info=True)
            # Deactivate translations while fetching verbose_name for form
            # field labels and using `field_name`, if verbose_name is not
            # provided. Translations will happen later on LogEntry access.
            changed_field_labels = _get_changed_field_labels_from_form(
                form, changed_data
            )
        change_message.append({"changed": {"fields": changed_field_labels}})
    if formsets:
        with translation_override(None):
            for formset in formsets:
                for added_object in formset.new_objects:
                    change_message.append(
                        {
                            "added": {
                                "name": str(added_object._meta.verbose_name),
                                "object": str(added_object),
                            }
                        }
                    )
                for changed_object, changed_fields in formset.changed_objects:
                    change_message.append(
                        {
                            "changed": {
                                "name": str(changed_object._meta.verbose_name),
                                "object": str(changed_object),
                                "fields": _get_changed_field_labels_from_form(
                                    formset.forms[0], changed_fields
                                ),
                            }
                        }
                    )
                for deleted_object in formset.deleted_objects:
                    change_message.append(
                        {
                            "deleted": {
                                "name": str(deleted_object._meta.verbose_name),
                                "object": str(deleted_object),
                            }
                        }
                    )
    logger.debug("<<< Exiting construct_change_message(form=%s,formsets=%s,add=%s)", form, formsets, add)
    return change_message


def _get_changed_field_labels_from_form(form, changed_data):
    logger.debug(">>> Entering _get_changed_field_labels_from_form(form=%s,changed_data=%s)", form, changed_data)
    changed_field_labels = []
    logger.debug("_get_changed_field_labels_from_form(form=%s,changed_data=%s): changed_field_labels → %s", form, changed_data, changed_field_labels)
    for field_name in changed_data:
        try:
            verbose_field_name = form.fields[field_name].label or field_name
            logger.debug("_get_changed_field_labels_from_form(form=%s,changed_data=%s): verbose_field_name → %s", form, changed_data, verbose_field_name)
        except KeyError:
            logger.error("Exception in _get_changed_field_labels_from_form(form=%s,changed_data=%s)", form, changed_data, exc_info=True)
            verbose_field_name = field_name
        changed_field_labels.append(str(verbose_field_name))
    logger.debug("<<< Exiting _get_changed_field_labels_from_form(form=%s,changed_data=%s)", form, changed_data)
    return changed_field_labels
