"""Helpers for JSON requests."""

import json
from typing import Any

from django.http import HttpRequest


def json_body(request: HttpRequest) -> dict[str, Any]:
    """The request's JSON object, or an empty one for anything else."""

    try:
        body = json.loads(request.body)
        # Half a surrogate pair is valid JSON, but neither a digest nor a database takes it.
        json.dumps(body, ensure_ascii=False).encode()
    except (RecursionError, ValueError):
        return {}
    return body if isinstance(body, dict) else {}
