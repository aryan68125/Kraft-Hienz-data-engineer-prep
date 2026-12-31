from abc import ABC, abstractmethod
from concurrent.futures import ProcessPoolExecutor

from data_models.gpu_usage_model import GpuUsage
from data_models.operation_data_model import NumberSeriesDataModel
from data_models.output_data_model import ClassMethodOutput

# This import helps with the formatting of numbers
from utils.number_formatter import NumberFormatter

# imports related to cpu load watcher
import os

# adding gpu support 
from gpu_processing.gpu_device import GpuDevice
from gpu_processing.vram_monitor import VramMonitor

MAX_NUMBERS_TO_SHOW = 1_000  # above this, show a summary instead of the whole list


# Inherit from this class to run a series in one go, on one core.
# It holds what every series shares: the input, the try/except and the output.
class NumberSeries(ABC):
    series_name = "Numbers"
    # one core: the main program does all the work itself
    workers_used = 1  

    # gpu support related variables
    # This variable is set to cpu by default it will be set to gpu if the main gets the user input gpu in the terminal
    processor = "cpu"
    # gpu name, cores and vram: gpu_parts() fills it when the series runs on gpu, it stays None on the cpu
    gpu_usage = None 
    # how many umbers gpu handles at a time , if None whole range in one go
    gpu_chunk_size = 40_00_00_000
    # how many numbers the gpu works on side by side, if None all the numbers of a chunk
    gpu_numbers_at_once = None

    def __init__(self, num1):
        self.last_number = NumberSeriesDataModel(last_number=num1).last_number

    # The only method a new series has to write:
    # return its numbers from start up to, but not including, end
    @abstractmethod
    def numbers_between(self, start : int, end : int):
        ...

    # Optional: the same job as numbers_between, but written for the GPU.
    # xp is the CuPy module
    def gpu_numbers_between(self, start : int, end : int, xp):
        raise NotImplementedError(f"{self.series_name} has no GPU version yet")

    # True when a series has written its own gpu_numbers_between
    @classmethod
    def has_gpu_version(cls) -> bool:
        return cls.gpu_numbers_between is not NumberSeries.gpu_numbers_between

    # GPU: one chunk after the other, the GPU works on many numbers of a chunk together
    def gpu_parts(self):
        gpu = GpuDevice()
        gpu_name = gpu.check().result
        gpu.release_unused_vram()
        xp = gpu.array_library()
        stop = self.last_number + 1
        if self.gpu_chunk_size is None:
            chunks = [(1, stop)]
        else:
            chunks = [(start, min(start + self.gpu_chunk_size, stop)) for start in range(1, stop, self.gpu_chunk_size)]
        with VramMonitor(gpu.vram_in_use) as vram_monitor:
            for start, end in chunks:
                part = self.gpu_numbers_between(start, end, xp)
                # a short part is copied to normal memory, because it may be shown to the user.
                # a long part stays on the GPU: only its length and its last number are needed
                yield part.tolist() if len(part) <= MAX_NUMBERS_TO_SHOW else part
        biggest_chunk = max((end - start for start, end in chunks), default=0)
        numbers_at_once = self.gpu_numbers_at_once or biggest_chunk
        self.gpu_usage = GpuUsage(
            name=gpu_name,
            cores_used=gpu.cores_used(numbers_at_once),
            average_vram_bytes=vram_monitor.average_bytes(),
        )

    # One core: ask for the whole range as a single part : CPU_PROCESSING
    def parts(self):
        yield self.numbers_between(1, self.last_number + 1)

    def execute(self) -> ClassMethodOutput:
        try:
            count = 0
            last = None
            numbers = []
            # here the executor will chosse the cpu or gpu base on the input the main.py file recieves from the terminal
            chosen_parts = self.gpu_parts() if self.processor == "gpu" else self.parts()
            for part in chosen_parts:
                if len(part) == 0:
                    continue
                count += len(part)
                last = int(part[-1])
                # keep the numbers only while the list is short enough to show
                if count <= MAX_NUMBERS_TO_SHOW:
                    numbers.extend(part)

            if count <= MAX_NUMBERS_TO_SHOW:
                result = numbers
            else:
                number_count_formatter = NumberFormatter(number = count)
                last_number_formatter = NumberFormatter(number = last)
                formatted_count_number = number_count_formatter.indian_number_format()
                formatted_last_number = last_number_formatter.indian_number_format()
                result = f"{formatted_count_number} numbers, the last one is {formatted_last_number}"
            return ClassMethodOutput(result=result, operation_performed=self.series_name)
        except Exception as e:
            return ClassMethodOutput(error_message = str(e), status=False)


# Inherit from this class to run a series in chunks, on all cores.
# Only the parts() step is different. Everything else comes from NumberSeries.
class MultiCoreSeries(NumberSeries):
    chunk_size = 1_00_000  # how many numbers a worker handles at a time
    max_workers = None      # None = one worker per CPU core

    def parts(self):
        stop = self.last_number + 1
        starts = range(1, stop, self.chunk_size)
        ends = [min(start + self.chunk_size, stop) for start in starts]
        
        # a set keeps each id only once
        worker_ids = set()  
        with ProcessPoolExecutor(max_workers=self.max_workers) as pool:
            for worker_id, part in pool.map(self.numbers_with_worker_id, starts, ends):
                worker_ids.add(worker_id)
                yield part
        self.workers_used = len(worker_ids)

    # Runs in a worker: returns the id of the worker's process together with the numbers
    def numbers_with_worker_id(self, start : int, end : int):
        return os.getpid(), self.numbers_between(start, end)