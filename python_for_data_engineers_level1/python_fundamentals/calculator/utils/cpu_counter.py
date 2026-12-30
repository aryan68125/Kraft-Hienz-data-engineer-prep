import psutil


# Turns the number of workers into the number of CPU threads and CPU cores they kept busy.
# One worker keeps one CPU thread busy, so the CPU itself is the upper limit.
class CpuCounter():
    def __init__(self, workers : int):
        self.workers = workers

    # logical=True counts CPU threads (C0 to C7 in btop)
    def threads_used(self) -> int:
        return min(self.workers, psutil.cpu_count(logical=True))

    # logical=False counts the physical cores
    def cores_used(self) -> int | str:
        physical_cores = psutil.cpu_count(logical=False)
        if physical_cores is None:  # psutil can't find out, for example on some virtual machines
            return "unknown"
        return min(self.workers, physical_cores)