from fastapi import APIRouter
from services.homebrew import manager as brew

router = APIRouter()


@router.get("/formulae")
async def formulae():
    return brew.get_formulae()


@router.get("/casks")
async def casks():
    return brew.get_casks()


@router.get("/outdated")
async def outdated():
    return brew.get_outdated()


@router.get("/services")
async def services():
    return brew.get_services()


@router.post("/update")
async def brew_update():
    return await brew.update()


@router.post("/upgrade")
async def brew_upgrade():
    return await brew.upgrade()


@router.post("/cleanup")
async def brew_cleanup():
    return await brew.cleanup()
