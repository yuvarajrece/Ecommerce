from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler

# Maps HTTP status codes to user-facing messages shown in error responses.
_ERROR_MESSAGES = {
    400: "Validation error.",
    401: "Authentication required.",
    403: "Permission denied.",
    404: "Not found.",
    405: "Method not allowed.",
}


def custom_exception_handler(exc, context):
    """Wrap DRF exceptions in a consistent {success, message, errors} envelope."""
    response = exception_handler(exc, context)

    if response is not None:
        response.data = {
            "success": False,
            "message": _ERROR_MESSAGES.get(response.status_code, "An error occurred."),
            "errors": response.data,
        }

    return response


def success_response(data=None, message="Success", status_code=status.HTTP_200_OK):
    """Return a standardised response envelope.

    Despite the name, this also covers the "expected failure" responses used
    throughout the views (e.g. out-of-stock, invalid state transitions) — the
    `success` flag reflects the actual status code rather than always being
    True, so a 4xx/5xx response never claims success.
    """
    payload = {"success": status_code < 400, "message": message}
    if data is not None:
        payload["data"] = data
    return Response(payload, status=status_code)
