import asyncio
import logging
import time
from functools import wraps
from typing import Any, Callable, TypeVar

logger = logging.getLogger(__name__)

T = TypeVar("T")

class CircuitBreakerOpenError(Exception):
    """Raised when the circuit breaker is open."""
    pass

class CircuitBreaker:
    """Circuit Breaker pattern to protect against cascading failures."""

    def __init__(
        self,
        failure_threshold: int = 3,
        recovery_timeout: float = 60.0,
        name: str = "default",
    ):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.name = name
        self.failures = 0
        self.last_failure_time: float | None = None
        self.state: str = "CLOSED"  # CLOSED, OPEN, HALF-OPEN

    def reset(self):
        self.failures = 0
        self.state = "CLOSED"
        self.last_failure_time = None

    def __call__(self, func: Callable[..., Any]) -> Callable[..., Any]:
        @wraps(func)
        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            if self.state == "OPEN":
                if time.time() - (self.last_failure_time or 0) > self.recovery_timeout:
                    self.state = "HALF-OPEN"
                    logger.info(f"Circuit Breaker [{self.name}] entering HALF-OPEN state")
                else:
                    logger.warning(f"Circuit Breaker [{self.name}] is OPEN. Blocking call.")
                    return None

            try:
                result = await func(*args, **kwargs)
                if self.state == "HALF-OPEN":
                    self.state = "CLOSED"
                    self.failures = 0
                    logger.info(f"Circuit Breaker [{self.name}] recovered to CLOSED state")
                return result
            except Exception as e:
                self.failures += 1
                self.last_failure_time = time.time()
                logger.error(f"Circuit Breaker [{self.name}] failure {self.failures}: {e}")
                
                if self.failures >= self.failure_threshold:
                    self.state = "OPEN"
                    logger.error(f"Circuit Breaker [{self.name}] opened!")
                
                raise e

        return wrapper

# Global circuit breakers for different services
llm_circuit_breaker = CircuitBreaker(name="LLM", failure_threshold=3, recovery_timeout=60.0)
stt_circuit_breaker = CircuitBreaker(name="STT", failure_threshold=5, recovery_timeout=30.0)
db_circuit_breaker = CircuitBreaker(name="DB", failure_threshold=10, recovery_timeout=10.0)
