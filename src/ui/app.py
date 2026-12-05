import os
import uvicorn
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles

from src.agents.graph import create_agent
from src.ui.routers import recommendations
from src.ui.errors import register_error_handlers
from src.ui.cache_handling import init_cache_handling

from src.utils.config import FRONTEND_DIR, STATIC_DIR

@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.agent = create_agent()
    yield

app = FastAPI(lifespan=lifespan)
app.include_router(recommendations.router)

templates = Jinja2Templates(directory=FRONTEND_DIR)

if os.path.exists(FRONTEND_DIR):
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    @app.get("/")
    def serve_frontend(request: Request):
        return templates.TemplateResponse(request, "index.html")

    register_error_handlers(app, templates)
    init_cache_handling(templates)

else:
    @app.get("/")
    def root_fallback():
        return {
            "message": f"API is running, but '{FRONTEND_DIR}' folder was not found."
        }

if __name__ == "__main__":
    uvicorn.run("src.ui.app:app", host="127.0.0.1", port=8000, reload=True)