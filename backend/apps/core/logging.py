import logging
from uuid import uuid4

from django.conf import settings


class RequestIdFilter(logging.Filter):
    def filter(self, record):
        record.request_id = getattr(record, "request_id", None) or getattr(settings, "REQUEST_ID_HEADER", "")
        return True


def set_request_id_middleware(get_response):
    def middleware(request):
        request_id = request.headers.get("X-Request-Id") or str(uuid4())
        request.request_id = request_id
        response = get_response(request)
        response["X-Request-Id"] = request_id
        return response

    return middleware
