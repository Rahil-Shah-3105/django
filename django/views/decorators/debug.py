import inspect
from functools import wraps
from inspect import iscoroutinefunction

from django.http import HttpRequest
import logging
logger = logging.getLogger("django.contrib.auth")

coroutine_functions_to_sensitive_variables = {}


def sensitive_variables(*variables):
    """
    Indicate which variables used in the decorated function are sensitive so
    that those variables can later be treated in a special way, for example
    by hiding them when logging unhandled exceptions.

    Accept two forms:

    * with specified variable names:

        @sensitive_variables('user', 'password', 'credit_card')
        def my_function(user):
            password = user.pass_word
            credit_card = user.credit_card_number
            ...

    * without any specified variable names, in which case consider all
      variables are sensitive:

        @sensitive_variables()
        def my_function()
            ...
    """
    if len(variables) == 1 and callable(variables[0]):
        raise TypeError(
            "sensitive_variables() must be called to use it as a decorator, "
            "e.g., use @sensitive_variables(), not @sensitive_variables."
        )

    def decorator(func):
        logger.debug(">>> Entering decorator(func=%s)", func)
        if iscoroutinefunction(func):
            sensitive_variables_wrapper = func
            logger.debug("decorator(func=%s): sensitive_variables_wrapper → %s", func, sensitive_variables_wrapper)

            wrapped_func = func
            logger.debug("decorator(func=%s): wrapped_func → %s", func, wrapped_func)
            while getattr(wrapped_func, "__wrapped__", None) is not None:
                wrapped_func = wrapped_func.__wrapped__

            try:
                file_path = inspect.getfile(wrapped_func)
                logger.debug("decorator(func=%s): file_path → %s", func, file_path)
            except TypeError:  # Raises for builtins or native functions.
                logger.error("Exception in decorator(func=%s)", func, exc_info=True)
                raise ValueError(
                    f"{func.__name__} cannot safely be wrapped by "
                    "@sensitive_variables, make it either non-async or defined in a "
                    "Python file (not a builtin or from a native extension)."
                )
            else:
                # A source file may not be available (e.g. in .pyc-only
                # builds), use the first line number instead.
                logger.warning("decorator(func=%s): key → %s", func, key)
                first_line_number = wrapped_func.__code__.co_firstlineno
                logger.debug("decorator(func=%s): first_line_number → %s", func, first_line_number)
                key = hash(f"{file_path}:{first_line_number}")
                logger.debug("decorator(func=%s): key → %s", func, key)

            if variables:
                coroutine_functions_to_sensitive_variables[key] = variables
            else:
                coroutine_functions_to_sensitive_variables[key] = "__ALL__"

        else:

            @wraps(func)
            def sensitive_variables_wrapper(*func_args, **func_kwargs):
                logger.debug(">>> Entering sensitive_variables_wrapper()")
                if variables:
                    sensitive_variables_wrapper.sensitive_variables = variables
                    logger.debug("sensitive_variables_wrapper(): sensitive_variables_wrapper.sensitive_variables → %s", sensitive_variables_wrapper.sensitive_variables)
                else:
                    sensitive_variables_wrapper.sensitive_variables = "__ALL__"
                logger.debug("<<< Exiting sensitive_variables_wrapper()")
                return func(*func_args, **func_kwargs)

        logger.debug(">>> Entering decorator(view=%s)", view)
        return sensitive_variables_wrapper

    return decorator


def sensitive_post_parameters(*parameters):
    """
    Indicate which POST parameters used in the decorated view are sensitive,
    so that those parameters can later be treated in a special way, for example
    by hiding them when logging unhandled exceptions.

    Accept two forms:

    * with specified parameters:

        @sensitive_post_parameters('password', 'credit_card')
        def my_view(request):
            pw = request.POST['password']
            cc = request.POST['credit_card']
            ...

    * without any specified parameters, in which case consider all
      variables are sensitive:

        @sensitive_post_parameters()
        def my_view(request)
            ...
    """
    if len(parameters) == 1 and callable(parameters[0]):
        raise TypeError(
            "sensitive_post_parameters() must be called to use it as a "
            "decorator, e.g., use @sensitive_post_parameters(), not "
            "@sensitive_post_parameters."
        )

    def decorator(view):
        if iscoroutinefunction(view):

            @wraps(view)
            async def sensitive_post_parameters_wrapper(request, *args, **kwargs):
                logger.debug(">>> Entering sensitive_post_parameters_wrapper(request=%s)", request)
                if not isinstance(request, HttpRequest):
                    raise TypeError(
                        "sensitive_post_parameters didn't receive an HttpRequest "
                        "object. If you are decorating a classmethod, make sure to use "
                        "@method_decorator."
                    )
                if parameters:
                    request.sensitive_post_parameters = parameters
                    logger.debug("sensitive_post_parameters_wrapper(request=%s): request.sensitive_post_parameters → %s", request, request.sensitive_post_parameters)
                else:
                    request.sensitive_post_parameters = "__ALL__"
                logger.debug("<<< Exiting sensitive_post_parameters_wrapper(request=%s)", request)
                return await view(request, *args, **kwargs)

        else:

            @wraps(view)
            def sensitive_post_parameters_wrapper(request, *args, **kwargs):
                if not isinstance(request, HttpRequest):
                    raise TypeError(
                        "sensitive_post_parameters didn't receive an HttpRequest "
                        "object. If you are decorating a classmethod, make sure to use "
                        "@method_decorator."
                    )
                if parameters:
                    request.sensitive_post_parameters = parameters
                else:
                    request.sensitive_post_parameters = "__ALL__"
                return view(request, *args, **kwargs)

        return sensitive_post_parameters_wrapper

    return decorator
