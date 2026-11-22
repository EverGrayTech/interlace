import logging

from fastapi import FastAPI

logger = logging.getLogger(__name__)
logger.addHandler(logging.NullHandler())

app = FastAPI()


@app.get("/")
async def root() -> dict[str, str]:
    return {"message": "Hello World"}
