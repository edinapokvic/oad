from fastapi import Request
from fastapi.templating import Jinja2Templates
from starlette.exceptions import HTTPException as StarletteHTTPException
import traceback

error_responses = {
    404: {"description": "The page you are trying to open does not exist"},
    422: {"description": "Invalid input"},
    500: {"description": "Server error"},
}


def handle_error_frontend(templates: Jinja2Templates, request: Request, status_code: int):
    tab_title = "Error " + str(status_code)
    description = error_responses.get(
        status_code,
        {"description": "An error occured while trying to handle the request"},
    )["description"]

    return templates.TemplateResponse(
        request,
        "error.html",
        {
            "tab_title": tab_title,
            "status_code": status_code,
            "description": description,
        },
        status_code=status_code,
    )


def register_error_handlers(app, templates: Jinja2Templates):
    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(request: Request, error: StarletteHTTPException):
        print(traceback.format_exc())
        return handle_error_frontend(templates, request, error.status_code)

    @app.exception_handler(Exception)
    async def handle_server_error(request: Request, error: Exception):
        print(traceback.format_exc())
        return handle_error_frontend(templates, request, 500)