from fastapi import APIRouter
from services.docker_svc import manager as dock

router = APIRouter()


@router.get("/containers")
async def containers():
    return dock.get_containers()


@router.get("/images")
async def images():
    return dock.get_images()


@router.get("/volumes")
async def volumes():
    return dock.get_volumes()


@router.get("/networks")
async def networks():
    return dock.get_networks()


@router.post("/containers/{container_id}/start")
async def container_start(container_id: str):
    return await dock.start_container(container_id)


@router.post("/containers/{container_id}/stop")
async def container_stop(container_id: str):
    return await dock.stop_container(container_id)


@router.post("/containers/{container_id}/restart")
async def container_restart(container_id: str):
    return await dock.restart_container(container_id)


@router.post("/prune")
async def docker_prune():
    return await dock.prune()
