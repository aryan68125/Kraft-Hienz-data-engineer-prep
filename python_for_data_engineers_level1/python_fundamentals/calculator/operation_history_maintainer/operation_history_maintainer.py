from datetime import datetime
from pathlib import Path

from data_models.gpu_usage_model import GpuUsage
from data_models.output_data_model import ClassMethodOutput
from utils.number_formatter import NumberFormatter

# imports realted to cpu load watcher 
from utils.cpu_counter import CpuCounter

# background processing support related imports
from threading import Lock

# always calculator/history, no matter which folder the program is started from
HISTORY_DIR = Path(__file__).resolve().parent.parent / "history"

# only one thread at a time may write to the history file
HISTORY_LOCK = Lock()

# This class adds every successful operation to history/history_<date>.md
class OperationHistoryMaintainer():
    # for + - * /
    def save_arithmetic(self, num1 : float, operator : str, num2 : float, result : float) -> ClassMethodOutput:
        return self.write_lines([f"{num1} {operator} {num2} = {result}"])

    # for prime numbers, and any other number series you add later
    # gpu_usage is None when the CPU was used
    def save_number_series(self, series_name : str, last_number : int, result : list[int] | str, seconds_taken : float, workers_used : int, gpu_usage : GpuUsage | None = None, run_mode : str = "foreground") -> ClassMethodOutput:
        formatted_last_number = NumberFormatter(number=last_number)
        name = series_name.lower()
        time_taken = f"Time taken to calculate {name} = {self.format_duration(seconds_taken)}"
        if gpu_usage:
            usage = f"{self.describe_gpu(gpu_usage)}, {time_taken}"
        else:
            cpu_counter = CpuCounter(workers = workers_used)
            usage = f"{time_taken}, CPU threads used = {cpu_counter.threads_used()}, CPU cores used = {cpu_counter.cores_used()}"
        return self.write_lines([
            f"The {name} till {formatted_last_number.indian_number_format()} = {result}",
            f"{usage}, Processed in the {run_mode}",
        ])

    def describe_gpu(self, gpu_usage : GpuUsage) -> str:
        cores = "unknown"
        if gpu_usage.cores_used is not None:
            cores = NumberFormatter(number=gpu_usage.cores_used).indian_number_format()
        average_vram = self.format_memory(gpu_usage.average_vram_bytes)
        return f"GPU used = {gpu_usage.name}, GPU cores used = {cores}, Average VRAM used = {average_vram}"

    def write_lines(self, lines : list[str]) -> ClassMethodOutput:
        try:
            now = datetime.now()
            timestamp = now.strftime("[%Y-%m-%d : %H:%M:%S]")
            history_file = HISTORY_DIR / f"history_{now:%Y-%m-%d}.md"

            HISTORY_DIR.mkdir(exist_ok=True)
            # "a" (append) adds to the end of the file, and creates the file if it doesn't exist
            with HISTORY_LOCK, history_file.open("a", encoding="utf-8") as file:
                for line in lines:
                    # two spaces at the end are a line break in markdown,
                    # without them a markdown viewer joins all entries into one paragraph
                    file.write(f"{timestamp} = {line}  \n")
            return ClassMethodOutput(operation_performed="history saved")
        except Exception as e:
            return ClassMethodOutput(error_message = str(e), status=False)

    # above 999 MB the number is shown in GB
    def format_memory(self, number_of_bytes : float) -> str:
        megabytes = number_of_bytes / 1_000_000
        if megabytes > 999:
            return f"{megabytes / 1_000:.2f} GB"
        if megabytes < 1:
            return "less than 1 MB"
        return f"{megabytes:.0f} MB"

    def format_duration(self, seconds : float) -> str:
        if seconds < 0.001:
            return f"{seconds * 1_000_000:.0f} microseconds"
        if seconds < 60:
            return f"{seconds:.3f} seconds"
        minutes, remaining_seconds = divmod(round(seconds), 60)
        if minutes >= 60:
            hours, remaining_minutes = divmod(minutes, 60)
            return f"{hours}hr {remaining_minutes} min {remaining_seconds} sec"
        return f"{minutes} min {remaining_seconds} seconds"
