from data_models.output_data_model import ClassMethodOutput
from gpu_processing.gpu_device import GpuDevice

PROCESSORS = {"1": "cpu", "2": "gpu"}


# This class asks where a number series should run: on the CPU or on the GPU
class ProcessorChoice():
    # result = "cpu" or "gpu"
    def ask(self, series_class : type) -> ClassMethodOutput:
        answer = input("Where do you want to run it? \n Press 1 for CPU \n Press 2 for GPU \n").strip().lower()
        processor = PROCESSORS.get(answer, answer)  # "1" becomes "cpu", and typing "cpu" works too

        if processor not in PROCESSORS.values():
            return ClassMethodOutput(status=False, error_message=f"Unknown choice {answer!r}. Choose 1 or 2")

        if processor == "gpu":
            if not series_class.has_gpu_version():
                return ClassMethodOutput(status=False, error_message=f"{series_class.series_name} has no GPU version yet. Choose the CPU")
            gpu = GpuDevice().check()
            if not gpu.status:
                return gpu
        return ClassMethodOutput(result=processor)