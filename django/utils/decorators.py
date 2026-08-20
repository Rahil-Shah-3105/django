"Functions that help with dynamically creating decorators for views."

from functools import partial, update_wrapper, wraps
from inspect import iscoroutinefunction, markcoroutinefunction
import logging
logger = logging.getLogger("django.contrib.auth")


class classonlymethod(classmethod):
    def __get__(self, instance, cls=None):
        logger.debug(">>> Entering __get__(instance=%s)", instance)
        if instance is not None:
            raise AttributeError(
                "This method is available only on the class, not on instances."
            )
        logger.debug("<<< Exiting __get__(instance=%s)", instance)
        return super().__get__(instance, cls)


def _update_method_wrapper(_wrapper, decorator):
    logger.debug(">>> Entering _update_method_wrapper(_wrapper=%s,decorator=%s)", _wrapper, decorator)
    # _multi_decorate()'s bound_method isn't available in this scope. Cheat by
    # using it on a dummy function.
    @decorator
    def dummy(*args, **kwargs):
        logger.debug(">>> Entering dummy()")
        pass
        logger.debug("<<< Exiting dummy()")

    update_wrapper(_wrapper, dummy)


def _multi_decorate(decorators, method):
    """
    Decorate `method` with one or more function decorators. `decorators` can be
    a single decorator or an iterable of decorators.
    """
    logger.debug(">>> Entering _multi_decorate(decorators=%s,method=%s)", decorators, method)
    if hasattr(decorators, "__iter__"):
        # Apply a list/tuple of decorators if 'decorators' is one. Decorator
        # functions are applied so that the call order is the same as the
        # order in which they appear in the iterable.
        decorators = decorators[::-1]
    else:
        decorators = [decorators]
        logger.debug("<<< Exiting _multi_decorate(decorators=%s,method=%s)", decorators, method)

    def _wrapper(self, *args, **kwargs):
        logger.debug(">>> Entering _wrapper()")
        # bound_method has the signature that 'decorator' expects i.e. no
        # 'self' argument, but it's a closure over self so it can call
        # 'func'. Also, wrap method.__get__() in a function because new
        # attributes can't be set on bound method objects, only on functions.
        bound_method = wraps(method)(partial(method.__get__(self, type(self))))
        logger.debug("_wrapper(self=%s): bound_method → %s", self, bound_method)
        logger.debug("_wrapper(): bound_method → %s", bound_method)
        for dec in decorators:
            bound_method = dec(bound_method)
        logger.debug("<<< Exiting _wrapper()")
        return bound_method(*args, **kwargs)

    # Copy any attributes that a decorator adds to the function it decorates.
    for dec in decorators:
        _update_method_wrapper(_wrapper, dec)
    # Preserve any existing attributes of 'method', including the name.
    update_wrapper(_wrapper, method)

    if iscoroutinefunction(method):
        markcoroutinefunction(_wrapper)

    return _wrapper


def method_decorator(decorator, name=""):
    """
    Convert a function decorator into a method decorator
    """
    logger.debug(">>> Entering method_decorator(decorator=%s,name=%s)", decorator, name)

    logger.debug("<<< Exiting method_decorator(decorator=%s,name=%s)", decorator, name)
    # 'obj' can be a class or a function. If 'obj' is a function at the time it
    # is passed to _dec,  it will eventually be a method of the class it is
    # defined on. If 'obj' is a class, the 'name' is required to be the name
    # of the method that will be decorated.
    def _dec(obj):
        logger.debug(">>> Entering _dec(obj=%s)", obj)
        if not isinstance(obj, type):
            return _multi_decorate(decorator, obj)
        if not (name and hasattr(obj, name)):
            raise ValueError(
                "The keyword argument `name` must be the name of a method "
                "of the decorated class: %s. Got '%s' instead." % (obj, name)
            )
        method = getattr(obj, name)
        logger.debug("_dec(obj=%s): method → %s", obj, method)
        if not callable(method):
            raise TypeError(
                "Cannot decorate '%s' as it isn't a callable attribute of "
                "%s (%s)." % (name, obj, method)
            )
        _wrapper = _multi_decorate(decorator, method)
        logger.debug("_dec(obj=%s): _wrapper → %s", obj, _wrapper)
        setattr(obj, name, _wrapper)
        logger.debug("<<< Exiting _dec(obj=%s)", obj)
        return obj

    # Don't worry about making _dec look similar to a list/tuple as it's rather
    # meaningless.
    if not hasattr(decorator, "__iter__"):
        update_wrapper(_dec, decorator)
    # Change the name to aid debugging.
    obj = decorator if hasattr(decorator, "__name__") else decorator.__class__
    _dec.__name__ = "method_decorator(%s)" % obj.__name__
    return _dec


def decorator_from_middleware_with_args(middleware_class):
    """
    Like decorator_from_middleware, but return a function
    that accepts the arguments to be passed to the middleware_class.
    Use like::

         cache_page = decorator_from_middleware_with_args(CacheMiddleware)
         # ...

         @cache_page(3600)
         def my_view(request):
             # ...
    """
    return make_middleware_decorator(middleware_class)


def decorator_from_middleware(middleware_class):
    """
    Given a middleware class (not an instance), return a view decorator. This
    lets you use middleware functionality on a per-view basis. The middleware
    is created with no params passed.
    """
    logger.debug(">>> Entering decorator_from_middleware(middleware_class=%s)", middleware_class)
    logger.debug("<<< Exiting decorator_from_middleware(middleware_class=%s)", middleware_class)
    return make_middleware_decorator(middleware_class)()


def make_middleware_decorator(middleware_class):
    logger.debug(">>> Entering make_middleware_decorator(middleware_class=%s)", middleware_class)
    def _make_decorator(*m_args, **m_kwargs):
        logger.debug(">>> Entering _make_decorator()")
        def _decorator(view_func):
            logger.debug(">>> Entering _decorator(view_func=%s)", view_func)
            middleware = middleware_class(view_func, *m_args, **m_kwargs)
            logger.debug("_decorator(view_func=%s): middleware → %s", view_func, middleware)

            logger.debug("<<< Exiting _decorator(view_func=%s)", view_func)
            def _pre_process_request(request, *args, **kwargs):
                logger.debug(">>> Entering _pre_process_request(request=%s)", request)
                if hasattr(middleware, "process_request"):
                    result = middleware.process_request(request)
                    logger.debug("_pre_process_request(request=%s): result → %s", request, result)
                    if result is not None:
                        return result
                if hasattr(middleware, "process_view"):
                    result = middleware.process_view(request, view_func, args, kwargs)
                    if result is not None:
                        return result
                logger.debug("<<< Exiting _pre_process_request(request=%s)", request)
                return None

            def _process_exception(request, exception):
                logger.debug(">>> Entering _process_exception(request=%s,exception=%s)", request, exception)
                if hasattr(middleware, "process_exception"):
                    result = middleware.process_exception(request, exception)
                    logger.debug("_process_exception(request=%s,exception=%s): result → %s", request, exception, result)
                    if result is not None:
                        logger.debug("<<< Exiting _process_exception(request=%s,exception=%s)", request, exception)
                        return result
                raise

            def _post_process_request(request, response):
                logger.debug(">>> Entering _post_process_request(request=%s,response=%s)", request, response)
                if hasattr(response, "render") and callable(response.render):
                    if hasattr(middleware, "process_template_response"):
                        response = middleware.process_template_response(
                            request, response
                        )
                    # Defer running of process_response until after the
                    # template has been rendered:
                    if hasattr(middleware, "process_response"):
                        logger.debug("<<< Exiting _post_process_request(request=%s,response=%s)", request, response)

                        def callback(response):
                            logger.debug(">>> Entering callback(response=%s)", response)
                            logger.debug("<<< Exiting callback(response=%s)", response)
                            return middleware.process_response(request, response)

                        response.add_post_render_callback(callback)
                else:
                    if hasattr(middleware, "process_response"):
                        return middleware.process_response(request, response)
                return response

            if iscoroutinefunction(view_func):

                async def _view_wrapper(request, *args, **kwargs):
                    logger.debug(">>> Entering _view_wrapper(request=%s)", request)
                    result = _pre_process_request(request, *args, **kwargs)
                    logger.debug("_view_wrapper(request=%s): result → %s", request, result)
                    if result is not None:
                        return result

                    try:
                        response = await view_func(request, *args, **kwargs)
                        logger.debug("_view_wrapper(request=%s): response → %s", request, response)
                    except Exception as e:
                        logger.error("Exception in _view_wrapper(request=%s): %s", request, str(e), exc_info=True)
                        result = _process_exception(request, e)
                        if result is not None:
                            return result

                    logger.debug("<<< Exiting _view_wrapper(request=%s)", request)
                    return _post_process_request(request, response)

            else:

                def _view_wrapper(request, *args, **kwargs):
                    result = _pre_process_request(request, *args, **kwargs)
                    if result is not None:
                        return result

                    try:
                        response = view_func(request, *args, **kwargs)
                    except Exception as e:
                        result = _process_exception(request, e)
                        if result is not None:
                            return result

                    return _post_process_request(request, response)

            return wraps(view_func)(_view_wrapper)

        return _decorator

    return _make_decorator


def sync_and_async_middleware(func):
    """
    Mark a middleware factory as returning a hybrid middleware supporting both
    types of request.
    """
    logger.debug(">>> Entering sync_and_async_middleware(func=%s)", func)
    func.sync_capable = True
    logger.debug("sync_and_async_middleware(func=%s): func.sync_capable → %s", func, func.sync_capable)
    func.async_capable = True
    logger.debug("sync_and_async_middleware(func=%s): func.async_capable → %s", func, func.async_capable)
    logger.debug("<<< Exiting sync_and_async_middleware(func=%s)", func)
    return func


def sync_only_middleware(func):
    """
    Mark a middleware factory as returning a sync middleware.
    This is the default.
    """
    logger.debug(">>> Entering sync_only_middleware(func=%s)", func)
    func.sync_capable = True
    logger.debug("sync_only_middleware(func=%s): func.sync_capable → %s", func, func.sync_capable)
    func.async_capable = False
    logger.debug("sync_only_middleware(func=%s): func.async_capable → %s", func, func.async_capable)
    logger.debug("<<< Exiting sync_only_middleware(func=%s)", func)
    return func


def async_only_middleware(func):
    """Mark a middleware factory as returning an async middleware."""
    logger.debug(">>> Entering async_only_middleware(func=%s)", func)
    func.sync_capable = False
    logger.debug("async_only_middleware(func=%s): func.sync_capable → %s", func, func.sync_capable)
    func.async_capable = True
    logger.debug("async_only_middleware(func=%s): func.async_capable → %s", func, func.async_capable)
    logger.debug("<<< Exiting async_only_middleware(func=%s)", func)
    return func
