from datetime import datetime
from pathlib import Path

from data_models.output_data_model import ClassMethodOutput
from utils.number_formatter import NumberFormatter

# imports realted to cpu load watcher 
from utils.cpu_counter import CpuCounter

# always calculator/history, no matter which folder the program is started from
HISTORY_DIR = Path(__file__).resolve().parent.parent / "history"


# This class adds every successful operation to history/history_<date>.md
class OperationHistoryMaintainer():
    # for + - * /
    def save_arithmetic(self, num1 : float, operator : str, num2 : float, result : float) -> ClassMethodOutput:
        return self.write_lines([f"{num1} {operator} {num2} = {result}"])

    # for prime numbers, and any other number series you add later
    def save_number_series(self, series_name : str, last_number : int, result : list[int] | str, seconds_taken : float, workers_used : int) -> ClassMethodOutput:
        formatted_last_number = NumberFormatter(number=last_number)
        name = series_name.lower()
        cpu_counter = CpuCounter(workers = workers_used)
        return self.write_lines([
            f"The {name} till {formatted_last_number.indian_number_format()} = {result}",
            f"Time taken to calculate {name} = {self.format_duration(seconds_taken)}, "
            f"CPU threads used = {cpu_counter.threads_used()}, CPU cores used = {cpu_counter.cores_used()}",
        ])

    def write_lines(self, lines : list[str]) -> ClassMethodOutput:
        try:
            now = datetime.now()
            timestamp = now.strftime("[%Y-%m-%d : %H:%M:%S]")
            history_file = HISTORY_DIR / f"history_{now:%Y-%m-%d}.md"

            HISTORY_DIR.mkdir(exist_ok=True)
            # "a" (append) adds to the end of the file, and creates the file if it doesn't exist
            with history_file.open("a", encoding="utf-8") as file:
                for line in lines:
                    # two spaces at the end are a line break in markdown,
                    # without them a markdown viewer joins all entries into one paragraph
                    file.write(f"{timestamp} = {line}  \n")
            return ClassMethodOutput(operation_performed="history saved")
        except Exception as e:
            return ClassMethodOutput(error_message = str(e), status=False)

    def format_duration(self, seconds : float) -> str:
        if seconds < 0.001:
            return f"{seconds * 1_000_000:.0f} microseconds"
        if seconds < 60:
            return f"{seconds:.3f} seconds"
        minutes, remaining_seconds = divmod(round(seconds), 60)
        return f"{minutes} min {remaining_seconds} seconds"
