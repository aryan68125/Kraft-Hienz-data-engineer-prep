from abc import ABC, abstractmethod
from concurrent.futures import ProcessPoolExecutor

from data_models.operation_data_model import NumberSeriesDataModel
from data_models.output_data_model import ClassMethodOutput

# This import helps with the formatting of numbers
from utils.number_formatter import NumberFormatter

# imports related to cpu load watcher
import os

MAX_NUMBERS_TO_SHOW = 1_000  # above this, show a summary instead of the whole list


# Inherit from this class to run a series in one go, on one core.
# It holds what every series shares: the input, the try/except and the output.
class NumberSeries(ABC):
    series_name = "Numbers"
    # one core: the main program does all the work itself
    workers_used = 1  

    def __init__(self, num1):
        self.last_number = NumberSeriesDataModel(last_number=num1).last_number

    # The only method a new series has to write:
    # return its numbers from start up to, but not including, end
    @abstractmethod
    def numbers_between(self, start : int, end : int):
        ...

    # One core: ask for the whole range as a single part
    def parts(self):
        yield self.numbers_between(1, self.last_number + 1)

    def execute(self) -> ClassMethodOutput:
        try:
            count = 0
            last = None
            numbers = []
            for part in self.parts():
                if len(part) == 0:
                    continue
                count += len(part)
                last = part[-1]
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