import logging

from fastapi import FastAPI

from interlace import api

logger = logging.getLogger(__name__)
logger.addHandler(logging.NullHandler())

app = FastAPI()

api.add_platform_routes(app=app)
# api.add_tenant_routes(app=app)


@app.get("/")
async def root() -> dict[str, str]:
    return {"message": "Hello World"}
