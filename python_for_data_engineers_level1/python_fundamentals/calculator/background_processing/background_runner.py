from collections.abc import Callable
from threading import Thread

from data_models.output_data_model import MainClassMethodOutput


# Runs calculations in the background, so the terminal menu stays free for the user
class BackgroundRunner():
    def __init__(self):
        self.threads = []

    # starts the job in its own thread and returns immediately, without waiting for the answer
    def start(self, job_name : str, job : Callable[[], MainClassMethodOutput]):
        thread = Thread(target=self.run_and_print, args=(job_name, job), daemon=True)
        self.threads.append(thread)
        thread.start()

    # this method runs inside the background thread
    def run_and_print(self, job_name : str, job : Callable[[], MainClassMethodOutput]):
        output = job()
        print(
            f"\n----- Background process finished : {job_name} -----\n"
            f"{output.result_message or output.error_message}\n"
            f"----- You can carry on from where you were -----\n",
            flush=True,
        )

    # how many jobs are still working
    def running_count(self) -> int:
        return sum(thread.is_alive() for thread in self.threads)

    # blocks the program until every background job is finished
    def wait_for_all(self):
        for thread in self.threads:
            thread.join()