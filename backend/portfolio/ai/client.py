"""Single Gemini wrapper: generate_json() with retries, timeouts and error mapping.

Errors are raised as DRF exceptions, so a view can let them propagate:
  AIUnavailable -> 503 (timeout, overloaded, rate-limited, or no API key)
  AIBadResponse -> 502 (blocked, empty, not JSON, or rejected request)
"""
import json
import logging
import time

import httpx
from django.conf import settings
from rest_framework.exceptions import APIException

logger = logging.getLogger(__name__)

ATTEMPTS = 3


class AIUnavailable(APIException):
    status_code = 503
    default_detail = 'The AI service is busy or timed out. Try again in a minute.'
    default_code = 'ai_unavailable'


class AINotConfigured(AIUnavailable):
    default_detail = 'AI is not set up on the server: GEMINI_API_KEY is missing.'
    default_code = 'ai_not_configured'


class AIBadResponse(APIException):
    status_code = 502
    default_detail = 'The AI service returned an unusable response. Try again.'
    default_code = 'ai_bad_response'


_client = None


def get_client():
    global _client
    if _client is None:
        if not settings.GEMINI_API_KEY:
            raise AINotConfigured()
        from google import genai

        _client = genai.Client(api_key=settings.GEMINI_API_KEY)
    return _client


def generate_json(system, user, schema, temperature=0.7):
    """Ask Gemini for JSON matching `schema`. Returns a dict."""
    from google.genai import errors, types

    client = get_client()
    config = types.GenerateContentConfig(
        system_instruction=system,
        response_mime_type='application/json',
        response_json_schema=schema,
        temperature=temperature,
        max_output_tokens=4096,
        http_options=types.HttpOptions(timeout=60_000),
    )

    resp = None
    for attempt in range(ATTEMPTS):
        last = attempt == ATTEMPTS - 1
        try:
            resp = client.models.generate_content(
                model=settings.GEMINI_MODEL, contents=user, config=config
            )
            break
        except errors.APIError as exc:
            retryable = exc.code == 429 or (exc.code or 0) >= 500
            logger.warning('Gemini API error %s (attempt %s): %s', exc.code, attempt + 1, exc)
            if retryable and not last:
                time.sleep(2 ** attempt)
                continue
            if retryable:
                raise AIUnavailable()
            raise AIBadResponse(f'The AI service rejected the request (error {exc.code}).')
        except httpx.TransportError as exc:  # timeouts, connection errors
            logger.warning('Gemini transport error (attempt %s): %s', attempt + 1, exc)
            if not last:
                time.sleep(2 ** attempt)
                continue
            raise AIUnavailable()

    text = resp.text if resp is not None else None
    if not text:
        reason = ''
        if resp is not None and resp.candidates:
            reason = str(resp.candidates[0].finish_reason or '')
        if 'SAFETY' in reason or 'PROHIBITED' in reason:
            raise AIBadResponse(
                "The AI's safety filter blocked this response. Rephrase your input and try again."
            )
        raise AIBadResponse('The AI returned an empty response. Try again.')

    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        raise AIBadResponse('The AI returned text that is not valid JSON. Try again.')
    if not isinstance(data, dict):
        raise AIBadResponse('The AI returned JSON in the wrong shape. Try again.')
    return data
