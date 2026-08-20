"""
A Python "serializer". Doesn't do much serializing per se -- just converts to
and from basic Python data types (lists, dicts, strings, etc.). Useful as a
basis for other serializers.
"""

from django.apps import apps
from django.core.serializers import base
from django.db import DEFAULT_DB_ALIAS, models
from django.db.models import CompositePrimaryKey
from django.utils.encoding import is_protected_type
import logging
logger = logging.getLogger("django.contrib.auth")


class Serializer(base.Serializer):
    """
    Serialize a QuerySet to basic Python objects.
    """

    internal_use_only = True

    def start_serialization(self):
        logger.debug(">>> Entering start_serialization()")
        self._current = None
        logger.debug("start_serialization(self=%s): self._current → %s", self, self._current)
        self.objects = []
        logger.debug("start_serialization(self=%s): self.objects → %s", self, self.objects)
        logger.debug("<<< Exiting start_serialization()")

    def end_serialization(self):
        logger.debug(">>> Entering end_serialization()")
        pass
        logger.debug("<<< Exiting end_serialization()")

    def start_object(self, obj):
        logger.debug(">>> Entering start_object(obj=%s)", obj)
        self._current = {}
        logger.debug("start_object(self=%s,obj=%s): self._current → %s", self, obj, self._current)
        logger.debug("<<< Exiting start_object(obj=%s)", obj)

    def end_object(self, obj):
        logger.debug(">>> Entering end_object(obj=%s)", obj)
        logger.debug("end_object(self=%s,obj=%s): self._current → %s", self, obj, self._current)
        self.objects.append(self.get_dump_object(obj))
        logger.debug("<<< Exiting end_object(obj=%s)", obj)
        self._current = None

    def get_dump_object(self, obj):
        logger.debug(">>> Entering get_dump_object(obj=%s)", obj)
        data = {"model": str(obj._meta)}
        logger.debug("get_dump_object(obj=%s): data → %s", obj, data)
        if not self.use_natural_primary_keys or not self._resolve_natural_key(obj):
            data["pk"] = self._value_from_field(obj, obj._meta.pk)
        data["fields"] = self._current
        logger.debug("<<< Exiting get_dump_object(obj=%s)", obj)
        return data

    def _value_from_field(self, obj, field):
        logger.debug(">>> Entering _value_from_field(obj=%s,field=%s)", obj, field)
        if isinstance(field, CompositePrimaryKey):
            return [self._value_from_field(obj, f) for f in field]
        value = field.value_from_object(obj)
        logger.debug("_value_from_field(self=%s,obj=%s,field=%s): value → %s", self, obj, field, value)
        # Protected types (i.e., primitives like None, numbers, dates,
        # and Decimals) are passed through as is. All other values are
        # converted to string first.
        logger.debug("<<< Exiting _value_from_field(obj=%s,field=%s)", obj, field)
        return value if is_protected_type(value) else field.value_to_string(obj)

    def handle_field(self, obj, field):
        logger.debug(">>> Entering handle_field(obj=%s,field=%s)", obj, field)
        self._current[field.name] = self._value_from_field(obj, field)
        logger.debug("<<< Exiting handle_field(obj=%s,field=%s)", obj, field)

    def handle_fk_field(self, obj, field):
        logger.debug(">>> Entering handle_fk_field(obj=%s,field=%s)", obj, field)
        if self.use_natural_foreign_keys and (
            natural_key_value := self._resolve_fk_natural_key(obj, field)
        ):
            value = natural_key_value
            logger.debug("handle_fk_field(self=%s,obj=%s,field=%s): value → %s", self, obj, field, value)
        else:
            value = self._value_from_field(obj, field)
        self._current[field.name] = value
        logger.debug("<<< Exiting handle_fk_field(obj=%s,field=%s)", obj, field)

    def handle_m2m_field(self, obj, field):
        logger.debug(">>> Entering handle_m2m_field(obj=%s,field=%s)", obj, field)
        if field.remote_field.through._meta.auto_created:
            if self.use_natural_foreign_keys and self._model_supports_natural_key(
                field.remote_field.model
            ):
                logger.debug("<<< Exiting handle_m2m_field(obj=%s,field=%s)", obj, field)

                def m2m_value(value):
                    logger.debug(">>> Entering m2m_value(value=%s)", value)
                    if natural := value.natural_key():
                        return natural
                    else:
                        logger.debug("<<< Exiting m2m_value(value=%s)", value)
                        return self._value_from_field(value, value._meta.pk)

                def queryset_iterator(obj, field):
                    logger.debug(">>> Entering queryset_iterator(obj=%s,field=%s)", obj, field)
                    attr = getattr(obj, field.name)
                    logger.debug("queryset_iterator(obj=%s,field=%s): attr → %s", obj, field, attr)
                    chunk_size = (
                        2000 if getattr(attr, "prefetch_cache_name", None) else None
                    )
                    query_set = attr.all()
                    logger.debug("queryset_iterator(obj=%s,field=%s): chunk_size → %s", obj, field, chunk_size)
                    logger.debug("queryset_iterator(obj=%s,field=%s): query_set → %s", obj, field, query_set)
                    if not query_set.totally_ordered:
                        current_ordering = (
                            query_set.query.order_by
                            or query_set.model._meta.ordering
                            or []
                        )
                        query_set = query_set.order_by(*current_ordering, "pk")
                        logger.debug("queryset_iterator(obj=%s,field=%s): current_ordering → %s", obj, field, current_ordering)
                    logger.debug("<<< Exiting queryset_iterator(obj=%s,field=%s)", obj, field)
                    return query_set.iterator(chunk_size)

            else:

                def m2m_value(value):
                    return self._value_from_field(value, value._meta.pk)

                def queryset_iterator(obj, field):
                    query_set = getattr(obj, field.name).select_related(None).only("pk")
                    if not query_set.totally_ordered:
                        current_ordering = (
                            query_set.query.order_by
                            or query_set.model._meta.ordering
                            or []
                        )
                        query_set = query_set.order_by(*current_ordering, "pk")
                    chunk_size = 2000 if query_set._prefetch_related_lookups else None
                    return query_set.iterator(chunk_size=chunk_size)

            m2m_iter = getattr(obj, "_prefetched_objects_cache", {}).get(
                field.name,
                queryset_iterator(obj, field),
            )
            self._current[field.name] = [m2m_value(related) for related in m2m_iter]

    def getvalue(self):
        logger.debug(">>> Entering getvalue()")
        logger.debug("<<< Exiting getvalue()")
        return self.objects


class Deserializer(base.Deserializer):
    """
    Deserialize simple Python objects back into Django ORM instances.

    It's expected that you pass the Python objects themselves (instead of a
    stream or a string) to the constructor
    """

    def __init__(
        self, object_list, *, using=DEFAULT_DB_ALIAS, ignorenonexistent=False, **options
    ):
        super().__init__(object_list, **options)
        self.handle_forward_references = options.pop("handle_forward_references", False)
        self.using = using
        self.ignorenonexistent = ignorenonexistent
        self.field_names_cache = {}  # Model: <list of field_names>
        self._iterator = None

    def __iter__(self):
        logger.debug(">>> Entering __iter__()")
        for obj in self.stream:
            yield from self._handle_object(obj)
            logger.debug("<<< Exiting __iter__()")

    def __next__(self):
        logger.debug(">>> Entering __next__()")
        if self._iterator is None:
            self._iterator = iter(self)
            logger.debug("__next__(): self._iterator → %s", self._iterator)
        logger.debug("<<< Exiting __next__()")
        return next(self._iterator)

    def _handle_object(self, obj):
        logger.debug(">>> Entering _handle_object(obj=%s)", obj)
        data = {}
        logger.debug("_handle_object(obj=%s): data → %s", obj, data)
        m2m_data = {}
        logger.debug("_handle_object(obj=%s): m2m_data → %s", obj, m2m_data)
        logger.debug("_handle_object(self=%s,obj=%s): m2m_data → %s", self, obj, m2m_data)
        deferred_fields = {}
        logger.debug("_handle_object(self=%s,obj=%s): deferred_fields → %s", self, obj, deferred_fields)

        # Look up the model and starting build a dict of data for it.
        try:
            Model = self._get_model_from_node(obj["model"])
            logger.debug("_handle_object(self=%s,obj=%s): Model → %s", self, obj, Model)
            logger.debug("_handle_object(obj=%s): Model → %s", obj, Model)
        except base.DeserializationError:
            logger.error("Exception in _handle_object(obj=%s): %s", obj, str(e), exc_info=True)
            if self.ignorenonexistent:
                logger.debug("<<< Exiting _handle_object(obj=%s)", obj)
                return
            raise
        if "pk" in obj:
            try:
                data[Model._meta.pk.attname] = Model._meta.pk.to_python(obj.get("pk"))
            except Exception as e:
                raise base.DeserializationError.WithData(
                    e, obj["model"], obj.get("pk"), None
                )

        if Model not in self.field_names_cache:
            self.field_names_cache[Model] = {f.name for f in Model._meta.get_fields()}
        field_names = self.field_names_cache[Model]
        logger.debug("_handle_object(self=%s,obj=%s): field_names → %s", self, obj, field_names)

        # Handle each field
        for field_name, field_value in obj["fields"].items():
            if self.ignorenonexistent and field_name not in field_names:
                # skip fields no longer on model
                continue

            field = Model._meta.get_field(field_name)
            logger.debug("_handle_object(self=%s,obj=%s): field → %s", self, obj, field)

            # Handle M2M relations
            if field.remote_field and isinstance(
                field.remote_field, models.ManyToManyRel
            ):
                try:
                    values = self._handle_m2m_field_node(field, field_value)
                    if values == base.DEFER_FIELD:
                        deferred_fields[field] = field_value
                    else:
                        m2m_data[field.name] = values
                except base.M2MDeserializationError as e:
                    raise base.DeserializationError.WithData(
                        e.original_exc, obj["model"], obj.get("pk"), e.pk
                    )

            # Handle FK fields
            elif field.remote_field and isinstance(
                field.remote_field, models.ManyToOneRel
            ):
                try:
                    value = self._handle_fk_field_node(field, field_value)
                    if value == base.DEFER_FIELD:
                        deferred_fields[field] = field_value
                    else:
                        data[field.attname] = value
                except Exception as e:
                    raise base.DeserializationError.WithData(
                        e, obj["model"], obj.get("pk"), field_value
                    )

            # Handle all other fields
            else:
                try:
                    data[field.name] = field.to_python(field_value)
                except Exception as e:
                    raise base.DeserializationError.WithData(
                        e, obj["model"], obj.get("pk"), field_value
                    )

        model_instance = base.build_instance(Model, data, self.using)
        logger.debug("_handle_object(self=%s,obj=%s): model_instance → %s", self, obj, model_instance)
        yield base.DeserializedObject(model_instance, m2m_data, deferred_fields)

    def _handle_m2m_field_node(self, field, field_value):
        logger.debug(">>> Entering _handle_m2m_field_node(field=%s,field_value=%s)", field, field_value)
        logger.debug("<<< Exiting _handle_m2m_field_node(field=%s,field_value=%s)", field, field_value)
        return base.deserialize_m2m_values(
            field, field_value, self.using, self.handle_forward_references
        )

    def _handle_fk_field_node(self, field, field_value):
        logger.debug(">>> Entering _handle_fk_field_node(field=%s,field_value=%s)", field, field_value)
        logger.debug("<<< Exiting _handle_fk_field_node(field=%s,field_value=%s)", field, field_value)
        return base.deserialize_fk_value(
            field, field_value, self.using, self.handle_forward_references
        )

    @staticmethod
    def _get_model_from_node(model_identifier):
        """Look up a model from an "app_label.model_name" string."""
        logger.debug(">>> Entering _get_model_from_node(model_identifier=%s)", model_identifier)
        try:
            logger.debug("<<< Exiting _get_model_from_node(model_identifier=%s)", model_identifier)
            return apps.get_model(model_identifier)
        except (LookupError, TypeError):
            logger.error("Exception in _get_model_from_node(model_identifier=%s)", model_identifier, exc_info=True)
            raise base.DeserializationError(
                f"Invalid model identifier: {model_identifier}"
            )
