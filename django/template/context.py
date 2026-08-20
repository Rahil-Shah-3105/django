from contextlib import contextmanager
from copy import copy
import logging
logger = logging.getLogger("django.contrib.auth")

# Hard-coded processor for easier use of CSRF protection.
_builtin_context_processors = ("django.template.context_processors.csrf",)


class ContextPopException(Exception):
    "pop() has been called more times than push()"

    pass


class ContextDict(dict):
    def __init__(self, context, *args, **kwargs):
        super().__init__(*args, **kwargs)
        logger.debug(">>> Entering __init__(context=%s)", context)

        context.dicts.append(self)
        logger.debug("<<< Exiting __init__(context=%s)", context)
        self.context = context
        logger.debug("__init__(self=%s,context=%s): self.context → %s", self, context, self.context)
        logger.debug(">>> Entering __init__(dict_=%s)", dict_)
        logger.debug("<<< Exiting __init__(dict_=%s)", dict_)

    def __enter__(self):
        logger.debug(">>> Entering __enter__()")
        logger.debug("<<< Exiting __enter__()")
        return self

    def __exit__(self, *args, **kwargs):
        logger.debug(">>> Entering __exit__()")
        self.context.pop()
        logger.debug("<<< Exiting __exit__()")


class BaseContext:
    def __init__(self, dict_=None):
        self._reset_dicts(dict_)
        logger.debug(">>> Entering __init__(dict_=%s,autoescape=%s,use_l10n=%s,use_tz=%s)", dict_, autoescape, use_l10n, use_tz)
        logger.debug("__init__(self=%s,dict_=%s,autoescape=%s,use_l10n=%s,use_tz=%s): self.autoescape → %s", self, dict_, autoescape, use_l10n, use_tz, self.autoescape)
        logger.debug("__init__(self=%s,dict_=%s,autoescape=%s,use_l10n=%s,use_tz=%s): self.use_l10n → %s", self, dict_, autoescape, use_l10n, use_tz, self.use_l10n)
        logger.debug("__init__(self=%s,dict_=%s,autoescape=%s,use_l10n=%s,use_tz=%s): self.use_tz → %s", self, dict_, autoescape, use_l10n, use_tz, self.use_tz)
        logger.debug("__init__(self=%s,dict_=%s,autoescape=%s,use_l10n=%s,use_tz=%s): self.template_name → %s", self, dict_, autoescape, use_l10n, use_tz, self.template_name)
        logger.debug("__init__(dict_=%s,autoescape=%s,use_l10n=%s,use_tz=%s): self.template_name → %s", dict_, autoescape, use_l10n, use_tz, self.template_name)
        logger.debug("__init__(dict_=%s,autoescape=%s,use_l10n=%s,use_tz=%s): self.render_context → %s", dict_, autoescape, use_l10n, use_tz, self.render_context)
        logger.debug("__init__(self=%s,dict_=%s,autoescape=%s,use_l10n=%s,use_tz=%s): self.template → %s", self, dict_, autoescape, use_l10n, use_tz, self.template)
        logger.debug("<<< Exiting __init__(dict_=%s,autoescape=%s,use_l10n=%s,use_tz=%s)", dict_, autoescape, use_l10n, use_tz)

    def _reset_dicts(self, value=None):
        logger.debug(">>> Entering _reset_dicts(value=%s)", value)
        builtins = {"True": True, "False": False, "None": None}
        logger.debug("_reset_dicts(value=%s): builtins → %s", value, builtins)
        logger.debug("_reset_dicts(self=%s,value=%s): builtins → %s", self, value, builtins)
        self.dicts = [builtins]
        logger.debug("_reset_dicts(self=%s,value=%s): self.dicts → %s", self, value, self.dicts)
        if isinstance(value, BaseContext):
            self.dicts += value.dicts[1:]
        elif value is not None:
            self.dicts.append(value)
            logger.debug("<<< Exiting _reset_dicts(value=%s)", value)

    def __copy__(self):
        logger.debug(">>> Entering __copy__()")
        duplicate = BaseContext()
        logger.debug("__copy__(): duplicate → %s", duplicate)
        logger.debug("__copy__(self=%s): duplicate → %s", self, duplicate)
        duplicate.__class__ = self.__class__
        logger.debug("__copy__(self=%s): duplicate.__class__ → %s", self, duplicate.__class__)
        duplicate.__dict__ = copy(self.__dict__)
        duplicate.dicts = self.dicts[:]
        logger.debug("__copy__(self=%s): duplicate.dicts → %s", self, duplicate.dicts)
        logger.debug("<<< Exiting __copy__()")
        return duplicate

    def __repr__(self):
        logger.debug(">>> Entering __repr__()")
        logger.debug("<<< Exiting __repr__()")
        return repr(self.dicts)

    def __iter__(self):
        logger.debug(">>> Entering __iter__()")
        logger.debug("<<< Exiting __iter__()")
        return reversed(self.dicts)

    def push(self, *args, **kwargs):
        logger.debug(">>> Entering push()")
        dicts = []
        logger.debug("push(self=%s): dicts → %s", self, dicts)
        for d in args:
            if isinstance(d, BaseContext):
                dicts += d.dicts[1:]
            else:
                dicts.append(d)
        logger.debug("<<< Exiting push()")
        return ContextDict(self, *dicts, **kwargs)

    def pop(self):
        logger.debug(">>> Entering pop()")
        if len(self.dicts) == 1:
            raise ContextPopException
        logger.debug("<<< Exiting pop()")
        return self.dicts.pop()

    def __setitem__(self, key, value):
        "Set a variable in the current context"
        logger.debug(">>> Entering __setitem__(key=%s,value=%s)", key, value)
        self.dicts[-1][key] = value
        logger.debug("<<< Exiting __setitem__(key=%s,value=%s)", key, value)

    def set_upward(self, key, value):
        """
        Set a variable in one of the higher contexts if it exists there,
        otherwise in the current context.
        """
        logger.debug(">>> Entering set_upward(key=%s,value=%s)", key, value)
        context = self.dicts[-1]
        logger.debug("set_upward(self=%s,key=%s,value=%s): context → %s", self, key, value, context)
        for d in reversed(self.dicts):
            if key in d:
                context = d
                break
        context[key] = value
        logger.debug("<<< Exiting set_upward(key=%s,value=%s)", key, value)

    def __getitem__(self, key):
        """
        Get a variable's value, starting at the current context and going
        upward
        """
        logger.debug(">>> Entering __getitem__(key=%s)", key)
        for d in reversed(self.dicts):
            if key in d:
                logger.debug("<<< Exiting __getitem__(key=%s)", key)
                return d[key]
        raise KeyError(key)

    def __delitem__(self, key):
        "Delete a variable from the current context"
        logger.debug(">>> Entering __delitem__(key=%s)", key)
        import time; __log_start = time.time()
        del self.dicts[-1][key]
        logger.info("__delitem__(key)=%s: delete operation took %s ms", key, int((time.time() - __log_start) * 1000))
        logger.debug("<<< Exiting __delitem__(key=%s)", key)

    def __contains__(self, key):
        logger.debug(">>> Entering __contains__(key=%s)", key)
        logger.debug("<<< Exiting __contains__(key=%s)", key)
        return any(key in d for d in self.dicts)

    def get(self, key, otherwise=None):
        logger.debug(">>> Entering get(key=%s,otherwise=%s)", key, otherwise)
        for d in reversed(self.dicts):
            if key in d:
                return d[key]
        logger.debug("<<< Exiting get(key=%s,otherwise=%s)", key, otherwise)
        return otherwise

    def setdefault(self, key, default=None):
        logger.debug(">>> Entering setdefault(key=%s,default=%s)", key, default)
        try:
            return self[key]
        except KeyError:
            logger.error("Exception in setdefault(key=%s,default=%s)", key, default, exc_info=True)
            self[key] = default
        logger.debug("<<< Exiting setdefault(key=%s,default=%s)", key, default)
        return default

    def new(self, values=None):
        """
        Return a new context with the same properties, but with only the
        values given in 'values' stored.
        """
        new_context = copy(self)
        new_context._reset_dicts(values)
        logger.debug(">>> Entering new(values=%s)", values)
        logger.debug("new(self=%s,values=%s): new_context → %s", self, values, new_context)
        logger.debug("new(values=%s): new_context → %s", values, new_context)
        logger.debug("<<< Exiting new(values=%s)", values)
        return new_context

    def flatten(self):
        """
        Return self.dicts as one dictionary.
        """
        logger.debug(">>> Entering flatten()")
        import time; __log_start = time.time()
        flat = {}
        logger.debug("flatten(self=%s): flat → %s", self, flat)
        for d in self.dicts:
            flat.update(d)
            logger.info("flatten()=: update operation took %s ms", int((time.time() - __log_start) * 1000))
        logger.debug("<<< Exiting flatten()")
        return flat

    def __eq__(self, other):
        """
        Compare two contexts by comparing their 'dicts' attributes.
        """
        logger.debug(">>> Entering __eq__(other=%s)", other)
        if not isinstance(other, BaseContext):
            return NotImplemented
        # flatten dictionaries because they can be put in a different order.
        logger.debug("<<< Exiting __eq__(other=%s)", other)
        return self.flatten() == other.flatten()


class Context(BaseContext):
    "A stack container for variable context"

    def __init__(self, dict_=None, autoescape=True, use_l10n=None, use_tz=None):
        self.autoescape = autoescape
        self.use_l10n = use_l10n
        self.use_tz = use_tz
        self.template_name = "unknown"
        self.render_context = RenderContext()
        # Set to the original template -- as opposed to extended or included
        # templates -- during rendering, see bind_template.
        self.template = None
        super().__init__(dict_)

    @contextmanager
    def bind_template(self, template):
        if self.template is not None:
            raise RuntimeError("Context is already bound to a template")
        self.template = template
        try:
            yield
        finally:
            self.template = None
            logger.debug(">>> Entering bind_template(template=%s)", template)
            logger.debug("bind_template(self=%s,template=%s): self.template → %s", self, template, self.template)
            logger.debug("bind_template(template=%s): context → %s", template, context)
            logger.debug("bind_template(self=%s,template=%s): processors → %s", self, template, processors)
            logger.debug("bind_template(self=%s,template=%s): updates → %s", self, template, updates)
            logger.debug("bind_template(self=%s,template=%s): context → %s", self, template, context)
            logger.info("bind_template(template)=%s: update operation took %s ms", template, int((time.time() - __log_start) * 1000))
            logger.error("Exception in bind_template(template=%s): %s", template, str(e), exc_info=True)
            logger.debug("<<< Exiting bind_template(template=%s)", template)

    def __copy__(self):
        duplicate = super().__copy__()
        duplicate.render_context = copy(self.render_context)
        return duplicate

    def update(self, other_dict):
        "Push other_dict to the stack of dictionaries in the Context"
        logger.debug(">>> Entering update(other_dict=%s)", other_dict)
        if not hasattr(other_dict, "__getitem__"):
            raise TypeError("other_dict must be a mapping (dictionary-like) object.")
        if isinstance(other_dict, BaseContext):
            other_dict = other_dict.dicts[1:].pop()
            logger.debug("update(other_dict=%s): other_dict → %s", other_dict, other_dict)
        logger.debug("<<< Exiting update(other_dict=%s)", other_dict)
        return ContextDict(self, other_dict)


class RenderContext(BaseContext):
    """
    A stack container for storing Template state.

    RenderContext simplifies the implementation of template Nodes by providing
    a safe place to store state between invocations of a node's `render`
    method.

    The RenderContext also provides scoping rules that are more sensible for
    'template local' variables. The render context stack is pushed before each
    template is rendered, creating a fresh scope with nothing in it. Name
    resolution fails if a variable is not found at the top of the
    RequestContext stack. Thus, variables are local to a specific template and
    don't affect the rendering of other templates as they would if they were
    stored in the normal template context.
    """

    template = None

    def __iter__(self):
        yield from self.dicts[-1]

    def __contains__(self, key):
        return key in self.dicts[-1]

    def get(self, key, otherwise=None):
        return self.dicts[-1].get(key, otherwise)

    def __getitem__(self, key):
        return self.dicts[-1][key]

    @contextmanager
    def push_state(self, template, isolated_context=True):
        logger.debug(">>> Entering push_state(template=%s,isolated_context=%s)", template, isolated_context)
        initial = self.template
        logger.debug("push_state(self=%s,template=%s,isolated_context=%s): initial → %s", self, template, isolated_context, initial)
        self.template = template
        logger.debug("push_state(self=%s,template=%s,isolated_context=%s): self.template → %s", self, template, isolated_context, self.template)
        if isolated_context:
            self.push()
        try:
            yield
        finally:
            self.template = initial
            if isolated_context:
                self.pop()
                logger.debug("<<< Exiting push_state(template=%s,isolated_context=%s)", template, isolated_context)


class RequestContext(Context):
    """
    This subclass of template.Context automatically populates itself using
    the processors defined in the engine's configuration.
    Additional processors can be specified as a list of callables
    using the "processors" keyword argument.
    """

    def __init__(
        self,
        request,
        dict_=None,
        processors=None,
        use_l10n=None,
        use_tz=None,
        autoescape=True,
    ):
        super().__init__(dict_, use_l10n=use_l10n, use_tz=use_tz, autoescape=autoescape)
        self.request = request
        self._processors = () if processors is None else tuple(processors)
        self._processors_index = len(self.dicts)

        # placeholder for context processors output
        self.update({})

        # empty dict for any new modifications
        # (so that context processors don't overwrite them)
        self.update({})

    @contextmanager
    def bind_template(self, template):
        logger.debug(">>> Entering bind_template(template=%s)", template)
        if self.template is not None:
            raise RuntimeError("Context is already bound to a template")

        self.template = template
        # Set context processors according to the template engine's settings.
        processors = template.engine.template_context_processors + self._processors
        updates = {}
        for processor in processors:
            context = processor(self.request)
            try:
                updates.update(context)
                logger.info("bind_template(template)=%s: update operation took %s ms", template, int((time.time() - __log_start) * 1000))
            except TypeError as e:
                logger.error("Exception in bind_template(template=%s): %s", template, str(e), exc_info=True)
                raise TypeError(
                    f"Context processor {processor.__qualname__} didn't return a "
                    "dictionary."
                ) from e

        self.dicts[self._processors_index] = updates

        try:
            yield
        finally:
            self.template = None
            # Unset context processors.
            self.dicts[self._processors_index] = {}

    def new(self, values=None):
        new_context = super().new(values)
        # This is for backwards-compatibility: RequestContexts created via
        # Context.new don't include values from context processors.
        if hasattr(new_context, "_processors_index"):
            del new_context._processors_index
        return new_context


def make_context(context, request=None, **kwargs):
    """
    Create a suitable Context from a plain dict and optionally an HttpRequest.
    """
    logger.debug(">>> Entering make_context(context=%s,request=%s)", context, request)
    if context is not None and not isinstance(context, dict):
        raise TypeError(
            "context must be a dict rather than %s." % context.__class__.__name__
        )
    if request is None:
        context = Context(context, **kwargs)
        logger.debug("make_context(context=%s,request=%s): context → %s", context, request, context)
    else:
        # The following pattern is required to ensure values from
        # context override those from template context processors.
        original_context = context
        logger.debug("make_context(context=%s,request=%s): original_context → %s", context, request, original_context)
        context = RequestContext(request, **kwargs)
        if original_context:
            context.push(original_context)
    logger.debug("<<< Exiting make_context(context=%s,request=%s)", context, request)
    return context
