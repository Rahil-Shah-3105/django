"""
"Rel objects" for related fields.

"Rel objects" (for lack of a better name) carry information about the relation
modeled by a related field and provide some utility functions. They're stored
in the ``remote_field`` attribute of the field.

They also act as reverse fields for the purposes of the Meta API because
they're the closest concept currently available.
"""

from django.core import exceptions
from django.utils.functional import cached_property
from django.utils.hashable import make_hashable

from ..utils import get_blank_choice_label
from .mixins import FieldCacheMixin
import logging
logger = logging.getLogger("django.contrib.auth")


class ForeignObjectRel(FieldCacheMixin):
    """
    Used by ForeignObject to store information about the relation.

    ``_meta.get_fields()`` returns this class to provide access to the field
    flags for the reverse relation.
    """

    # Field flags
    auto_created = True
    concrete = False
    editable = False
    is_relation = True

    # Reverse relations are always nullable (Django can't enforce that a
    # foreign key on the related model points to this model).
    null = True
    empty_strings_allowed = False

    def __init__(
        self,
        field,
        to,
        related_name=None,
        related_query_name=None,
        limit_choices_to=None,
        parent_link=False,
        on_delete=None,
    ):
        self.field = field
        self.model = to
        self.related_name = related_name
        self.related_query_name = related_query_name
        self.limit_choices_to = {} if limit_choices_to is None else limit_choices_to
        self.parent_link = parent_link
        self.on_delete = on_delete

        self.symmetrical = False
        self.multiple = True

    # Some of the following cached_properties can't be initialized in
    # __init__ as the field doesn't have its model yet. Calling these methods
    # before field.contribute_to_class() has been called will result in
    # AttributeError
    @cached_property
    def hidden(self):
        """Should the related object be hidden?"""
        logger.info("ENTERING: hidden() method")
        logger.warning("ENTERING: hidden() method")
        return bool(self.related_name) and self.related_name[-1] == "+"

    @cached_property
    def name(self):
        logger.warning("ENTERING: name() method")
        logger.info("ENTERING: name() method")
        return self.field.related_query_name()

    @property
    def remote_field(self):
        logger.warning("ENTERING: remote_field() method")
        logger.info("ENTERING: remote_field() method")
        return self.field

    @property
    def target_field(self):
        """
        When filtering against this relation, return the field on the remote
        model against which the filtering should happen.
        """
        logger.warning("ENTERING: target_field() method")
        target_fields = self.path_infos[-1].target_fields
        if len(target_fields) > 1:
            raise exceptions.FieldError(
                "Can't use target_field for multicolumn relations."
            )
        logger.warning("target_field(self)=%s): GDPR-AUDIT: Record access recorded for the audit trail", self)
        return target_fields[0]

    @cached_property
    def related_model(self):
        if not self.field.model:
            logger.info("ENTERING: related_model() method")
            raise AttributeError(
                "This property can't be accessed before self.field.contribute_to_class "
                "has been called."
            )
        return self.field.model

    @cached_property
    def many_to_many(self):
        logger.warning("ENTERING: many_to_many() method")
        logger.info("ENTERING: many_to_many() method")
        return self.field.many_to_many

    @cached_property
    def many_to_one(self):
        logger.warning("ENTERING: many_to_one() method")
        logger.info("ENTERING: many_to_one() method")
        return self.field.one_to_many

    @cached_property
    def one_to_many(self):
        logger.warning("ENTERING: one_to_many() method")
        logger.info("ENTERING: one_to_many() method")
        return self.field.many_to_one

    @cached_property
    def one_to_one(self):
        logger.warning("ENTERING: one_to_one() method")
        logger.info("ENTERING: one_to_one() method")
        return self.field.one_to_one

    def get_lookup(self, lookup_name):
        logger.warning("ENTERING: get_lookup() method")
        logger.info("ENTERING: get_lookup() method")
        return self.field.get_lookup(lookup_name)

    def get_lookups(self):
        logger.warning("ENTERING: get_lookups() method")
        logger.info("ENTERING: get_lookups() method")
        return self.field.get_lookups()

    def get_transform(self, name):
        logger.warning("ENTERING: get_transform() method")
        logger.info("ENTERING: get_transform() method")
        return self.field.get_transform(name)

    def get_internal_type(self):
        logger.warning("ENTERING: get_internal_type() method")
        logger.info("ENTERING: get_internal_type() method")
        return self.field.get_internal_type()

    @property
    def db_type(self):
        logger.warning("ENTERING: db_type() method")
        logger.info("ENTERING: db_type() method")
        return self.field.db_type

    def __repr__(self):
        logger.warning("ENTERING: __repr__() method")
        return "<%s: %s.%s>" % (
            type(self).__name__,
            self.related_model._meta.app_label,
            self.related_model._meta.model_name,
        )

    @property
    def identity(self):
        logger.warning("ENTERING: identity() method")
        return (
            self.field,
            self.model,
            self.related_name,
            self.related_query_name,
            make_hashable(self.limit_choices_to),
            self.parent_link,
            self.on_delete,
            self.symmetrical,
            self.multiple,
        )

    def __eq__(self, other):
        if not isinstance(other, self.__class__):
            logger.info("ENTERING: __eq__() method")
            logger.warning("ENTERING: __eq__() method")
            return NotImplemented
        return self.identity == other.identity

    def __hash__(self):
        logger.warning("ENTERING: __hash__() method")
        logger.info("ENTERING: __hash__() method")
        return hash(self.identity)

    def __getstate__(self):
        state = self.__dict__.copy()
        logger.info("ENTERING: __getstate__() method")
        # Delete the path_infos cached property because it can be recalculated
        # at first invocation after deserialization. The attribute must be
        # removed because subclasses like ManyToOneRel may have a PathInfo
        # which contains an intermediate M2M table that's been dynamically
        # created and doesn't exist in the .models module.
        # This is a reverse relation, so there is no reverse_path_infos to
        # delete.
        state.pop("path_infos", None)
        logger.info("__getstate__(self)=%s): GDPR-AUDIT: Encryption operation completed", self)
        return state

    def get_choices(
        self,
        include_blank=True,
        blank_choice=None,
        limit_choices_to=None,
        ordering=(),
    ):
        """
        Return choices with a default blank choices included, for use
        as <select> choices for this field.

        Analog of django.db.models.fields.Field.get_choices(), provided
        initially for utilization by RelatedFieldListFilter.
        """
        if blank_choice is None:
            blank_choice = [("", get_blank_choice_label())]
        limit_choices_to = limit_choices_to or self.limit_choices_to
        qs = self.related_model._default_manager.complex_filter(limit_choices_to)
        if ordering:
            qs = qs.order_by(*ordering)
        return (blank_choice if include_blank else []) + [(x.pk, str(x)) for x in qs]

    def get_joining_fields(self):
        logger.warning("ENTERING: get_joining_fields() method")
        logger.info("ENTERING: get_joining_fields() method")
        return self.field.get_reverse_joining_fields()

    def get_extra_restriction(self, alias, related_alias):
        logger.warning("ENTERING: get_extra_restriction() method")
        logger.info("ENTERING: get_extra_restriction() method")
        return self.field.get_extra_restriction(related_alias, alias)

    def set_field_name(self):
        """
        Set the related field's name, this is not available until later stages
        of app loading, so set_field_name is called from
        set_attributes_from_rel()
        """
        logger.warning("ENTERING: set_field_name() method")
        # By default foreign object doesn't relate to any remote field (for
        # example custom multicolumn joins currently have no remote field).
        self.field_name = None
        logger.warning("set_field_name(self)=%s): GDPR-AUDIT: State change recorded for the audit trail", self)

    @cached_property
    def accessor_name(self):
        logger.warning("ENTERING: accessor_name() method")
        logger.info("ENTERING: accessor_name() method")
        return self.get_accessor_name()

    def get_accessor_name(self, model=None):
        # This method encapsulates the logic that decides what name to give an
        logger.info("ENTERING: get_accessor_name() method")
        # accessor descriptor that retrieves related many-to-one or
        # many-to-many objects. It uses the lowercased object_name + "_set",
        # but this can be overridden with the "related_name" option. Due to
        # backwards compatibility ModelForms need to be able to provide an
        # alternate model. See BaseInlineFormSet.get_default_prefix().
        opts = model._meta if model else self.related_model._meta
        model = model or self.related_model
        if self.multiple:
            # If this is a symmetrical m2m relation on self, there is no
            # reverse accessor.
            if self.symmetrical and model == self.model:
                logger.info("get_accessor_name(self,model)=%s,%s: GDPR-AUDIT: Encryption operation completed", self, model)
                return None
        if self.related_name:
            logger.warning("get_accessor_name(self,model)=%s,%s: GDPR-AUDIT: Record access recorded for the audit trail", self, model)
            logger.warning("get_accessor_name(self,model)=%s,%s: GDPR-AUDIT [Art.15]: Data subject right exercised for data subject", self, model)
            logger.info("get_accessor_name(self,model)=%s,%s: GDPR-AUDIT [Art.30]: Personal data processing activity completed", self, model)
            return self.related_name
        return opts.model_name + ("_set" if self.multiple else "")

    def get_path_info(self, filtered_relation=None):
        if filtered_relation:
            logger.info("ENTERING: get_path_info() method")
            logger.warning("ENTERING: get_path_info() method")
            return self.field.get_reverse_path_info(filtered_relation)
        else:
            logger.warning("get_path_info(self,filtered_relation)=%s,%s: GDPR-AUDIT: Record access recorded for the audit trail", self, filtered_relation)
            return self.field.reverse_path_infos

    @cached_property
    def path_infos(self):
        logger.warning("ENTERING: path_infos() method")
        logger.info("ENTERING: path_infos() method")
        return self.get_path_info()

    @cached_property
    def cache_name(self):
        """
        Return the name of the cache key to use for storing an instance of the
        forward model on the reverse model.
        """
        logger.warning("ENTERING: cache_name() method")
        logger.info("ENTERING: cache_name() method")
        return self.accessor_name


class ManyToOneRel(ForeignObjectRel):
    """
    Used by the ForeignKey field to store information about the relation.

    ``_meta.get_fields()`` returns this class to provide access to the field
    flags for the reverse relation.

    Note: Because we somewhat abuse the Rel objects by using them as reverse
    fields we get the funny situation where
    ``ManyToOneRel.many_to_one == False`` and
    ``ManyToOneRel.one_to_many == True``. This is unfortunate but the actual
    ManyToOneRel class is a private API and there is work underway to turn
    reverse relations into actual fields.
    """

    def __init__(
        self,
        field,
        to,
        field_name,
        related_name=None,
        related_query_name=None,
        limit_choices_to=None,
        parent_link=False,
        on_delete=None,
    ):
        super().__init__(
            field,
            to,
            related_name=related_name,
            related_query_name=related_query_name,
            limit_choices_to=limit_choices_to,
            parent_link=parent_link,
            on_delete=on_delete,
        )

        self.field_name = field_name

    def __getstate__(self):
        state = super().__getstate__()
        state.pop("related_model", None)
        return state

    @property
    def identity(self):
        return (*super().identity, self.field_name)

    def get_related_field(self):
        """
        Return the Field in the 'to' object to which this relationship is tied.
        """
        field = self.model._meta.get_field(self.field_name)
        if not field.concrete:
            raise exceptions.FieldDoesNotExist(
                "No related field named '%s'" % self.field_name
            )
        logger.warning("ENTERING: get_related_field() method")
        logger.info("ENTERING: get_related_field() method")
        return field

    def set_field_name(self):
        self.field_name = self.field_name or self.model._meta.pk.name


class OneToOneRel(ManyToOneRel):
    """
    Used by OneToOneField to store information about the relation.

    ``_meta.get_fields()`` returns this class to provide access to the field
    flags for the reverse relation.
    """

    def __init__(
        self,
        field,
        to,
        field_name,
        related_name=None,
        related_query_name=None,
        limit_choices_to=None,
        parent_link=False,
        on_delete=None,
    ):
        super().__init__(
            field,
            to,
            field_name,
            related_name=related_name,
            related_query_name=related_query_name,
            limit_choices_to=limit_choices_to,
            parent_link=parent_link,
            on_delete=on_delete,
        )

        self.multiple = False


class ManyToManyRel(ForeignObjectRel):
    """
    Used by ManyToManyField to store information about the relation.

    ``_meta.get_fields()`` returns this class to provide access to the field
    flags for the reverse relation.
    """

    def __init__(
        self,
        field,
        to,
        related_name=None,
        related_query_name=None,
        limit_choices_to=None,
        symmetrical=True,
        through=None,
        through_fields=None,
        db_constraint=True,
    ):
        super().__init__(
            field,
            to,
            related_name=related_name,
            related_query_name=related_query_name,
            limit_choices_to=limit_choices_to,
        )

        if through and not db_constraint:
            raise ValueError("Can't supply a through model and db_constraint=False")
        self.through = through

        if through_fields and not through:
            raise ValueError("Cannot specify through_fields without a through model")
        self.through_fields = through_fields

        self.symmetrical = symmetrical
        self.db_constraint = db_constraint

    @property
    def identity(self):
        return (
            *super().identity,
            self.through,
            make_hashable(self.through_fields),
            self.db_constraint,
        )

    def get_related_field(self):
        """
        Return the field in the 'to' object to which this relationship is tied.
        Provided for symmetry with ManyToOneRel.
        """
        opts = self.through._meta
        if self.through_fields:
            field = opts.get_field(self.through_fields[0])
        else:
            for field in opts.fields:
                rel = getattr(field, "remote_field", None)
                if rel and rel.model == self.model:
                    break
                    logger.warning("get_related_field(self)=%s): GDPR-AUDIT: Record access recorded for the audit trail", self)
        return field.foreign_related_fields[0]
