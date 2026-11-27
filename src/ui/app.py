import os
import uvicorn
from fastapi import FastAPI, Request
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles

from src.ui.routers import example
from src.ui.routers import recommendations
from src.ui.errors import register_error_handlers

app = FastAPI()
app.include_router(example.router)
app.include_router(recommendations.router)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")
templates = Jinja2Templates(directory=FRONTEND_DIR)

if os.path.exists(FRONTEND_DIR):
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR + "/src"), name="static")

    @app.get("/")
    def serve_frontend(request: Request):
        return templates.TemplateResponse(request, "index.html")

    register_error_handlers(app, templates)

else:
    @app.get("/")
    def root_fallback():
        return {
            "message": f"API is running, but '{FRONTEND_DIR}' folder was not found."
        }

if __name__ == "__main__":
    uvicorn.run("src.ui.app:app", host="127.0.0.1", port=8000, reload=True)