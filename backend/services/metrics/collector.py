from core.websocket import manager
from services.metrics import cpu, memory, disk, network, battery, gpu, processes


async def collect_snapshot() -> dict:
    return {
        "cpu": cpu.get_cpu_metrics().model_dump(),
        "memory": memory.get_memory_metrics().model_dump(),
        "disk": disk.get_disk_metrics().model_dump(),
        "network": network.get_network_metrics().model_dump(),
        "battery": battery.get_battery_metrics().model_dump(),
        "gpu": gpu.get_gpu_metrics().model_dump(),
        "processes": [p.model_dump() for p in processes.get_top_processes()],
    }


async def collect_and_broadcast() -> None:
    payload = await collect_snapshot()
    await manager.broadcast(payload)
