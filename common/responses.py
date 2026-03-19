from rest_framework.response import Response


def api_response(success=True, data=None, message="", errors=None, status_code=200):
    return Response(
        {
            "success": success,
            "data": data,
            "message": message,
            "errors": errors or {},
        },
        status=status_code,
    )
