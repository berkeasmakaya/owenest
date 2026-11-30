from rest_framework import exceptions
from rest_framework.views import exception_handler


class Conflict(exceptions.APIException):
    status_code = 409
    default_code = "conflict"
    default_detail = "Bu kayıt sen düzenlerken değişti. Sayfayı yenileyip tekrar dene."


def _first_message(detail):
    if isinstance(detail, dict):
        detail = next(iter(detail.values()), "")
    if isinstance(detail, list):
        return _first_message(detail[0]) if detail else ""
    return str(detail)


def handler(exc, context):
    """Wrap every API error as {"error": {code, message, fields}}."""
    response = exception_handler(exc, context)
    if response is None:
        return None

    if isinstance(exc, exceptions.ValidationError):
        code = "validation_error"
        fields = exc.detail if isinstance(exc.detail, dict) else {"non_field_errors": exc.detail}
        message = _first_message(exc.detail)
    else:
        code = getattr(exc, "default_code", "error")
        fields = {}
        message = _first_message(response.data.get("detail", response.data))

    response.data = {"error": {"code": code, "message": message, "fields": fields}}
    return response
