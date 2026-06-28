"""
CareerOS - HTTP Utility
Sprint 1.1: Retry logic + exponential backoff

Rules:
- Max 3 attempts
- Exponential backoff: 1s, 2s, 4s
- Never crash — always return None on failure
"""

import time
import requests
from typing import Optional
from backend.utils.logger import get_logger

logger = get_logger(__name__)

MAX_RETRIES = 3
BASE_DELAY = 1  # seconds


def get_with_retry(
    url: str,
    headers: dict,
    timeout: int = 20,
    retries: int = MAX_RETRIES,
) -> Optional[requests.Response]:
    """
    GET request with retry + exponential backoff.
    Returns Response on success, None on all failures.
    Never raises an exception.
    """
    for attempt in range(1, retries + 1):
        try:
            logger.info(f"GET {url} (attempt {attempt}/{retries})")
            response = requests.get(url, headers=headers, timeout=timeout)

            if response.status_code == 200:
                return response

            # Retryable HTTP errors
            if response.status_code in [429, 500, 502, 503, 504]:
                logger.warning(
                    f"HTTP {response.status_code} from {url} "
                    f"— retrying in {2 ** (attempt - 1)}s"
                )
                if attempt < retries:
                    time.sleep(2 ** (attempt - 1))
                continue

            # Non-retryable (403, 404, etc.)
            logger.warning(f"HTTP {response.status_code} from {url} — not retrying")
            return response

        except requests.Timeout:
            logger.warning(f"Timeout on {url} (attempt {attempt}/{retries})")
        except requests.ConnectionError:
            logger.warning(f"Connection error on {url} (attempt {attempt}/{retries})")
        except requests.RequestException as e:
            logger.warning(f"Request error on {url}: {e} (attempt {attempt}/{retries})")

        if attempt < retries:
            delay = 2 ** (attempt - 1)
            logger.info(f"Retrying in {delay}s...")
            time.sleep(delay)

    logger.error(f"All {retries} attempts failed for {url}")
    return None
