from pydantic import BaseModel

# What a number series used while it ran on the GPU, the history writes this down
class GpuUsage(BaseModel):
    name : str
    cores_used : int | None = None  # None = the driver could not tell us
    average_vram_bytes : float = 0
