import pytest
from django.core.cache import cache


@pytest.fixture(autouse=True)
def _empty_cache():
    """ithibati counts requests in the cache; each test starts with no count."""

    cache.clear()
