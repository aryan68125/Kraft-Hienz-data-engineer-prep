from collections.abc import Callable
from threading import Event, Thread

SECONDS_BETWEEN_READINGS = 0.01


# Measures the average GPU memory (VRAM) used by the code inside a "with" block.
# A second thread takes a reading every 10 milliseconds, while the main thread does the real work.
class VramMonitor():
    # read_vram is a function that returns the VRAM used right now, in bytes
    def __init__(self, read_vram : Callable[[], int]):
        self.read_vram = read_vram
        self.readings = []
        self.stop_signal = Event()
        self.thread = Thread(target=self.take_readings, daemon=True)

    # runs when the "with" block starts
    def __enter__(self):
        self.thread.start()
        return self

    # runs when the "with" block ends, also when it ends with an error
    def __exit__(self, *error_details):
        self.stop_signal.set()
        self.thread.join()
        # a very fast calculation can end before the first reading, so there is always this last one
        self.readings.append(self.read_vram())

    def take_readings(self):
        # wait() returns False after the 10 milliseconds, and True once the stop signal is set
        while not self.stop_signal.wait(SECONDS_BETWEEN_READINGS):
            self.readings.append(self.read_vram())

    def average_bytes(self) -> float:
        return sum(self.readings) / len(self.readings)
