import ctypes

from data_models.output_data_model import ClassMethodOutput
from utils.error_messages import ErrorMessages

# This class is the only place where cuda-pu is imported 
# CuPy is imported inside the methods, so the calcualtor still works on the computer without GPU
class GpuDevice():
    # This method asks a very important question : can we use a gpu right now ? 
    # if yes then it will return the gpu name , if not then it will return the reason why in error_message why 
    def check(self) -> ClassMethodOutput:
        try:
            import cupy
            properties = cupy.cuda.runtime.getDeviceProperties(0)
            # this is a sample code that runs to prove that the gpu can really run the code 
            int(cupy.arange(3).sum())
            return ClassMethodOutput(result=properties["name"].decode(), operation_performed="gpu check")
        except ImportError as e:
            return ClassMethodOutput(error_message=ErrorMessages.GPU_IMPORT_ERROR.value.format(error=e), status=False)
        except Exception as e:
            return ClassMethodOutput(error_message=str(e),status=False)

    def array_library(self):
        import cupy
        return cupy

    # VRAM this program holds right now, in bytes. Other programs are not counted
    def vram_in_use(self) -> int:
        return self.array_library().get_default_memory_pool().total_bytes()

    # CuPy keeps freed VRAM for later. Give it back, so an earlier calculation is not counted in the next one
    def release_unused_vram(self):
        self.array_library().get_default_memory_pool().free_all_blocks()

    # One GPU core works on one number at a time, so the GPU itself is the upper limit (same idea as CpuCounter)
    def cores_used(self, numbers_at_once : int) -> int | None:
        total_cores = self.total_cores()
        if total_cores is None:
            return None
        return min(numbers_at_once, total_cores)

    # CuPy can't tell the number of cores, so we ask NVML, the library that comes with the NVIDIA driver
    def total_cores(self) -> int | None:
        try:
            nvml = ctypes.CDLL("libnvidia-ml.so.1")
            gpu_address = self.array_library().cuda.Device(0).pci_bus_id.encode()
            gpu = ctypes.c_void_p()
            cores = ctypes.c_uint()
            # NVML is written in C: every function returns 0 when it worked, and writes its answer into byref(...)
            nvml.nvmlInit_v2()
            nvml.nvmlDeviceGetHandleByPciBusId_v2(gpu_address, ctypes.byref(gpu))
            error_code = nvml.nvmlDeviceGetNumGpuCores(gpu, ctypes.byref(cores))
            return cores.value if error_code == 0 else None
        except (OSError, AttributeError):  # no NVML on this computer, or a version that is too old
            return None
