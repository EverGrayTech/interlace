import logging
from uuid import UUID

from fastapi import FastAPI, status

from interlace import database, models

logger = logging.getLogger(__name__)
logger.addHandler(logging.NullHandler())

app = FastAPI()


@app.get("/")
async def root() -> dict[str, str]:
    return {"message": "Hello World"}


@app.get(
    "/tenants",
    response_model=list[models.TenantResponse],
)
async def find_tenants():
    return await database.Tenant.find()


@app.post(
    "/tenants",
    response_model=models.TenantResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_tenant(tenant: models.TenantCreate):
    return await database.Tenant.create(tenant.name)


@app.get(
    "/tenants/{tenant}",
    response_model=models.TenantResponse,
)
async def get_tenant(tenant: UUID):
    return await database.Tenant.get(tenant)


@app.get(
    "/tenants/{tenant}/projects",
    response_model=list[models.ProjectResponse],
)
async def find_projects(tenant: UUID):
    tenant = await database.Tenant.get(tenant)
    return await tenant.find_projects()


@app.post(
    "/tenants/{tenant}/projects",
    response_model=models.ProjectResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_project(tenant: UUID, project: models.ProjectCreate):
    tenant = await database.Tenant.get(tenant)
    return await tenant.create_project(project.name)
