"""
Custom Decorators

This module provides custom decorators for logging, timing, and other utilities.
"""

import functools
import logging
import time
from typing import Any, Callable, TypeVar, cast

# Type variables for generic function signatures
F = TypeVar("F", bound=Callable[..., Any])

logger = logging.getLogger(__name__)


def log_execution_time(func: F) -> F:
    """
    Decorator to log function execution time.

    This decorator measures and logs the time taken to execute a function.
    It works with both synchronous and asynchronous functions.

    Usage:
        @log_execution_time
        def my_function():
            ...

        @log_execution_time
        async def my_async_function():
            ...

    Args:
        func: Function to decorate

    Returns:
        Decorated function with execution time logging
    """

    @functools.wraps(func)
    async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
        """Wrapper for async functions"""
        start_time = time.perf_counter()
        function_name = func.__name__
        module_name = func.__module__

        logger.info(
            f"Starting execution of async function: {module_name}.{function_name}",
            extra={
                "function": function_name,
                "func_module": module_name,
                "is_async": True,
            },
        )

        try:
            result = await func(*args, **kwargs)
            execution_time = time.perf_counter() - start_time

            logger.info(
                f"Completed async function: {module_name}.{function_name} "
                f"in {execution_time:.4f} seconds",
                extra={
                    "function": function_name,
                    "func_module": module_name,
                    "execution_time_seconds": round(execution_time, 4),
                    "is_async": True,
                    "status": "success",
                },
            )

            return result

        except Exception as e:
            execution_time = time.perf_counter() - start_time

            logger.error(
                f"Error in async function: {module_name}.{function_name} "
                f"after {execution_time:.4f} seconds - {str(e)}",
                extra={
                    "function": function_name,
                    "func_module": module_name,
                    "execution_time_seconds": round(execution_time, 4),
                    "is_async": True,
                    "status": "error",
                    "error": str(e),
                },
                exc_info=True,
            )
            raise

    @functools.wraps(func)
    def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
        """Wrapper for sync functions"""
        start_time = time.perf_counter()
        function_name = func.__name__
        module_name = func.__module__

        logger.info(
            f"Starting execution of function: {module_name}.{function_name}",
            extra={
                "function": function_name,
                "func_module": module_name,
                "is_async": False,
            },
        )

        try:
            result = func(*args, **kwargs)
            execution_time = time.perf_counter() - start_time

            logger.info(
                f"Completed function: {module_name}.{function_name} "
                f"in {execution_time:.4f} seconds",
                extra={
                    "function": function_name,
                    "func_module": module_name,
                    "execution_time_seconds": round(execution_time, 4),
                    "is_async": False,
                    "status": "success",
                },
            )

            return result

        except Exception as e:
            execution_time = time.perf_counter() - start_time

            logger.error(
                f"Error in function: {module_name}.{function_name} "
                f"after {execution_time:.4f} seconds - {str(e)}",
                extra={
                    "function": function_name,
                    "func_module": module_name,
                    "execution_time_seconds": round(execution_time, 4),
                    "is_async": False,
                    "status": "error",
                    "error": str(e),
                },
                exc_info=True,
            )
            raise

    # Check if function is async
    if asyncio.iscoroutinefunction(func):
        return cast(F, async_wrapper)
    else:
        return cast(F, sync_wrapper)


# Import asyncio at the end to avoid circular imports
import asyncio
