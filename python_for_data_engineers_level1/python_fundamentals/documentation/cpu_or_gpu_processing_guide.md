# Choosing CPU or GPU for a number series

A step-by-step guide for the calculator project. You type the code, this guide explains it.

## 1. The short answer

**Can it be done? Yes.** When you finish, the calculator will talk to you like this:

```text
Enter the operation that you want to perform (+, -, /, *,)
 P for prime numbers
 F for fibonacci numbers
 E for even numbers
 or press 'q' to terminate the program :
p
Where do you want to run it?
 1 for CPU
 2 for GPU
2
Enter the number up to which you want to generate the series :
99999999999
```

The question appears for **every** number series, including ones you add later. You only write the calculation of the new series. The menu, the question, the timer and the history keep working by themselves.

**Is it worth it?** These are real measurements from your laptop (Intel i7-13620H and GeForce RTX 4060):

| Prime numbers till | CPU, 16 threads | GPU | Same answer? |
|---|---|---|---|
| 10,00,00,000 | 0.26 seconds | 0.08 seconds | yes |
| 1,00,00,00,000 | 3.1 seconds | 0.9 seconds | yes |
| 9,99,99,99,999 | 1 min 9 seconds | 10.4 seconds | yes |
| 99,99,99,99,999 | 27 min 59 seconds | **2 min 3 seconds** | yes |

The last two CPU times come from your own history file. For the biggest job, the GPU is almost 14 times faster:

```text
   CPU  |############################  27 min 59 seconds
   GPU  |##                             2 min  3 seconds
```

### What is in this guide

1. [The short answer](#1-the-short-answer)
2. [The concepts: CPU, GPU, chunks, CuPy](#2-the-concepts)
3. [How your program works today](#3-how-your-program-works-today)
4. [The design: what we change and why](#4-the-design)
5. [Step 0: install CuPy](#5-step-0-install-cupy)
6. [Steps 1 to 7: write the code](#6-write-the-code)
7. [How the calculations work, with drawings](#7-how-the-calculations-work)
8. [One full run, from start to end](#8-one-full-run-from-start-to-end)
9. [Final test](#9-final-test)
10. [Add your own series later](#10-add-your-own-series-later)
11. [Common problems](#11-common-problems)
12. [What you learned](#12-what-you-learned)

---

## 2. The concepts

### 2.1 CPU and GPU

Think of a school that has to check one lakh answer sheets.

- The **CPU** is a team of 10 professors. Each one is very fast and can do any kind of job.
- The **GPU** is a hall with about 3,000 school children. Each child is slower and can only follow simple instructions. But all of them work at the same time.

```text
        CPU: few strong workers               GPU: many simple workers

   +--------+ +--------+ +--------+        +--+--+--+--+--+--+--+--+--+--+
   |        | |        | |        |        |  |  |  |  |  |  |  |  |  |  |
   | core 1 | | core 2 | | core 3 |        +--+--+--+--+--+--+--+--+--+--+
   |        | |        | |        |        |  |  |  |  |  |  |  |  |  |  |
   +--------+ +--------+ +--------+        +--+--+--+--+--+--+--+--+--+--+
        ... 10 cores on your laptop        |  |  |  |  |  |  |  |  |  |  |
                                           +--+--+--+--+--+--+--+--+--+--+
                                              ... 3,072 on your RTX 4060
```

Which team should get the job?

| Kind of job | Better choice | Why |
|---|---|---|
| "Cross out every 7th number in a list of 40 crore" | GPU | Simple, and every number is independent of the others |
| "Each answer needs the previous answer" | CPU | 3,000 workers would stand and wait for each other |
| A very small job | CPU | Explaining the job to the hall takes longer than doing it |

### 2.2 The GPU has its own memory

Your normal memory (RAM) is 16 GB. The GPU has a separate memory of 8 GB, called **VRAM**.

```text
   +-----------------------+                     +-----------------------+
   |   CPU                 |     PCIe "road"     |   GPU                 |
   |   works on RAM        | <=================> |   works on VRAM       |
   |   (16 GB)             |   (slower than the  |   (8 GB)              |
   +-----------------------+   memory itself)    +-----------------------+
```

Two rules follow from this picture:

1. **Don't send more than fits.** Ten thousand crore flags of 1 byte each need 100 GB. That can't fit in 8 GB, so we work in chunks.
2. **Don't use the road without a reason.** You have 4,11,80,54,813 prime numbers. At 8 bytes each that is 33 GB of traffic. But you only show *how many* there are and *the last one*. So we leave the primes on the GPU and bring back just those two numbers.

### 2.3 Chunks

A **chunk** is a small piece of the big range. Your `MultiCoreSeries` already does this for the CPU. The GPU does it too, but with much bigger pieces:

```text
 CPU: chunks of 1 lakh, up to 16 at the same time

   [1 lakh] [1 lakh] [1 lakh] [1 lakh] ...     <- each worker takes one
      |        |        |        |
    worker   worker   worker   worker


 GPU: chunks of 40 crore, one after the other

   [            40 crore            ]  then  [            40 crore            ] ...
     | | | | | | | | | | | | | | | |
     all GPU cores work inside this one chunk together
```

Why bigger? Giving the GPU an order costs a little time, no matter how big the job is. With a big chunk, that cost is shared by many numbers.

### 2.4 CuPy

A GPU doesn't run normal Python. **CuPy** is a library that gives you arrays which live in VRAM. You write one Python line, and CuPy makes the GPU do the work:

```python
flags[10::7] = False     # cross out position 10, 17, 24, 31, ... all together on the GPU
```

There is no loop over the numbers in your code. This style is called **vectorised** code: you describe what should happen to the whole array.

---

## 3. How your program works today

```text
   main.py
     |
     | 1. asks for input
     v
   take_user_input.py ----> user types "p" and 1000
     |
     | 2. looks up "p"
     v
   OPERATION_REGISTRY = { "+": Addition, ..., "p": PrimeNumberSeries, "f": FibonacciNumberSeries }
     |
     | 3. creates the object and calls execute()
     v
   series_base.py: execute()
     |
     | 4. "give me the numbers, part by part"
     v
   parts()  ---->  numbers_between(start, end)     <- each series writes this itself
     |
     | 5. counts the numbers and remembers the last one
     v
   history + answer on the screen
```

Two things in your code make it easy to add the GPU:

- **The registry.** `main.py` doesn't need to know the series by name.
- **`execute()` only asks for parts.** It doesn't care *who* calculates them. That is exactly the place where a GPU can be connected.

The problem is that the "where" is fixed inside the class. `PrimeNumberSeries(MultiCoreSeries)` always means "all CPU cores". The user can't change it while the program is running.

---

## 4. The design

We split two questions that are mixed today:

```text
      WHAT to calculate                      WHERE to calculate
   (written in each series)                (chosen by the user)

   +-----------------------+               +------------------+
   | PrimeNumberSeries     |               |  1 = CPU         |
   | FibonacciNumberSeries |       x       |  2 = GPU         |
   | EvenNumberSeries      |               +------------------+
   | ... your next one     |
   +-----------------------+
```

Every series can have two recipes for the same dish:

- `numbers_between(start, end)` is the CPU recipe. You already have it.
- `gpu_numbers_between(start, end, xp)` is the GPU recipe. It is new, and it is optional.

`execute()` picks the recipe:

```text
                          execute()
                              |
                  processor == "gpu" ?
                    /                \
                  no                  yes
                  |                    |
               parts()             gpu_parts()          <- new
                  |                    |
         numbers_between()     gpu_numbers_between()    <- new
                  \                    /
                   \                  /
              count the numbers, remember the last one
```

This idea has a name: the **strategy pattern**. The job stays the same, and the way of doing it can be swapped.

### Which files do we touch?

```text
calculator/
|-- main.py                                     CHANGE  2 lines
|-- data_models/
|   `-- input_data_model.py                     CHANGE  1 line
|-- gpu_processing/                             NEW FOLDER
|   `-- gpu_device.py                           NEW     talks to the GPU
|-- multi_core_processing/
|   `-- series_base.py                          CHANGE  learns the GPU way
|-- operation_history_maintainer/
|   `-- operation_history_maintainer.py         CHANGE  writes the GPU name
|-- operations/
|   |-- number_series.py                        CHANGE  GPU recipes + even numbers
|   |-- operations_registry.py                  no change
|   `-- arithematic_operations.py               no change
|-- user_input/
|   |-- take_user_input.py                      CHANGE  asks the new question
|   `-- take_processor_choice.py                NEW     the CPU / GPU question
`-- utils/                                      no change
```

The folders `TUI` and `history` also don't change.

---

## 5. Step 0: install CuPy

**1. Check the driver.** The driver is the program that lets Linux talk to the GPU.

```bash
nvidia-smi
```

You should see a table with `NVIDIA GeForce RTX 4060`. On your laptop, driver 620 is already installed and working.

**2. Install CuPy in your virtual environment.** Run this from the main project folder (the one that contains `venv`):

```bash
source venv/bin/activate
pip install "cupy-cuda13x[ctk]"
```

- `cuda13x` means "for CUDA 13". CUDA is NVIDIA's system for calculations on the GPU, and `nvidia-smi` shows that your driver supports 13.5.
- `[ctk]` also installs the CUDA files that CuPy needs. You don't have to install the big CUDA Toolkit yourself.
- The quotes are needed, because `zsh` gives `[ ]` a special meaning.
- The download is a little over 1 GB, so it takes some time.

**3. Test it.**

```bash
python -c "import cupy; print(cupy.arange(5) * 2)"
```

Expected: `[0 2 4 6 8]`. Your GPU just did its first calculation.

> **Tip:** Don't add CuPy to `requirements.txt`. A computer without an NVIDIA GPU doesn't need it, and the calculator will work without it. Put the line `cupy-cuda13x[ctk]` in a separate file, for example `requirements-gpu.txt`.

---

## 6. Write the code

Run all test commands from the `calculator` folder, with the virtual environment active. Follow the order of the steps: the program keeps working after every step.

### Step 1: `gpu_processing/gpu_device.py` (new file)

**Goal:** one small class that answers "can I use the GPU?".

Create the folder `calculator/gpu_processing`, and in it the file `gpu_device.py`:

```python
from data_models.output_data_model import ClassMethodOutput


# This class is the only place in the project that imports CuPy.
# CuPy is imported inside the methods, so the calculator still works on a computer without a GPU.
class GpuDevice():
    # Can we use the GPU right now? result = the GPU's name, error_message = why not
    def check(self) -> ClassMethodOutput:
        try:
            import cupy
            properties = cupy.cuda.runtime.getDeviceProperties(0)  # 0 = the first GPU
            # a tiny calculation: proves that the GPU can really run code
            int(cupy.arange(3).sum())
            return ClassMethodOutput(result=properties["name"].decode(), operation_performed="gpu check")
        except ImportError as e:
            return ClassMethodOutput(status=False, error_message=f"The GPU can't be used, CuPy is not installed correctly: {e}")
        except Exception as e:
            return ClassMethodOutput(status=False, error_message=f"The GPU can't be used: {e}")

    # Gives back the CuPy module. The series classes call it xp.
    def array_library(self):
        import cupy
        return cupy
```

**How it works**

```text
   check()
     |
     |-- import cupy ............ not installed?    -> status=False + reason
     |-- ask the name of GPU 0 .. no driver / GPU?  -> status=False + reason
     |-- calculate 0 + 1 + 2 .... can't run code?   -> status=False + reason
     v
   status=True, result="NVIDIA GeForce RTX 4060 Laptop GPU"
```

- **Why is `import cupy` inside the method?** An import at the top of the file runs when the program starts. On a computer without CuPy, the whole calculator would crash, even for `2 + 3`. Inside the method, it only runs when somebody chooses the GPU.
- **Why the tiny calculation?** CuPy can be installed and still not work, for example when a CUDA file is missing. It is better to find out now than in the middle of a long job.
- **`.decode()`** turns the name from bytes (`b"NVIDIA..."`) into normal text.
- It returns your own `ClassMethodOutput`, like your other classes do.

**Test it**

```bash
python -c "from gpu_processing.gpu_device import GpuDevice; print(GpuDevice().check())"
```

You should see the name of your GPU and `status=True`.

---

### Step 2: `multi_core_processing/series_base.py` (change)

**Goal:** teach the parent class the GPU way. All series inherit from it, so they all learn it at once.

**2a.** Add one import below the other imports:

```python
from gpu_processing.gpu_device import GpuDevice
```

**2b.** In the class `NumberSeries`, below `workers_used = 1`, add three settings:

```python
    # "cpu" or "gpu": main.py sets it to what the user chose
    processor = "cpu"
    # filled in when the series runs on the GPU
    gpu_name = None
    # how many numbers the GPU handles at a time, None = the whole range in one go
    gpu_chunk_size = 40_00_00_000
```

`40_00_00_000` is 40 crore. Python ignores the underscores, they only help you to read the number. Chunks of 10, 20 and 40 crore were tested on your GPU. 40 crore was the fastest, and it used only about 0.7 GB of VRAM for prime numbers.

**2c.** Below the abstract method `numbers_between`, add three methods:

```python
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
        self.gpu_name = gpu.check().result
        xp = gpu.array_library()
        stop = self.last_number + 1
        chunk_size = self.gpu_chunk_size or stop
        for start in range(1, stop, chunk_size):
            part = self.gpu_numbers_between(start, min(start + chunk_size, stop), xp)
            # a short part is copied to normal memory, because it may be shown to the user.
            # a long part stays on the GPU: only its length and its last number are needed
            yield part.tolist() if len(part) <= MAX_NUMBERS_TO_SHOW else part
```

**2d.** In `execute()`, change two places. The loop:

```python
# before
            for part in self.parts():

# after
            chosen_parts = self.gpu_parts() if self.processor == "gpu" else self.parts()
            for part in chosen_parts:
```

And the last number:

```python
# before
                last = part[-1]

# after
                last = int(part[-1])
```

**How it works**

- **`gpu_numbers_between`** is the empty GPU recipe. It is *not* an `@abstractmethod`. An abstract method must be written by every child class. This one is optional, so a new series can start with only a CPU version.
- **`has_gpu_version`** asks: "did the child class replace the empty recipe with its own?" If both names still point to the same function, the answer is no.
- **`xp`** is just a name for the CuPy module. We hand it to the recipe, so `number_series.py` never has to import CuPy.
- **`self.gpu_chunk_size or stop`** means: use the chunk size, but when it is `None`, use one chunk that is as big as the whole range.
- **`yield`** gives back one part and then pauses. The next chunk is only calculated when the `for` loop asks for it. So only a small piece of the numbers is in memory at any time.
- **`int(part[-1])`** brings one number from the GPU to the CPU. It also makes Python wait until the GPU has finished, so your timer stays honest.

What `gpu_parts` does with the result of each chunk:

```text
              result of one chunk (in VRAM)
                          |
               1,000 numbers or fewer?
                /                    \
              yes                     no
               |                       |
       .tolist() copies it       it stays in VRAM
       to a normal list          only len() and the last
       (it may be shown)         number are read from it
```

**Test it:** start `python main.py` and calculate some prime numbers. Everything should work as before, because `processor` is still `"cpu"`.

You changed this file in several places. If something doesn't work, compare it with the complete version:

<details>
<summary>Show the complete series_base.py</summary>

```python
from abc import ABC, abstractmethod
from concurrent.futures import ProcessPoolExecutor

from data_models.operation_data_model import NumberSeriesDataModel
from data_models.output_data_model import ClassMethodOutput
from gpu_processing.gpu_device import GpuDevice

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
    # "cpu" or "gpu": main.py sets it to what the user chose
    processor = "cpu"
    # filled in when the series runs on the GPU
    gpu_name = None
    # how many numbers the GPU handles at a time, None = the whole range in one go
    gpu_chunk_size = 40_00_00_000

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
        self.gpu_name = gpu.check().result
        xp = gpu.array_library()
        stop = self.last_number + 1
        chunk_size = self.gpu_chunk_size or stop
        for start in range(1, stop, chunk_size):
            part = self.gpu_numbers_between(start, min(start + chunk_size, stop), xp)
            # a short part is copied to normal memory, because it may be shown to the user.
            # a long part stays on the GPU: only its length and its last number are needed
            yield part.tolist() if len(part) <= MAX_NUMBERS_TO_SHOW else part

    # One core: ask for the whole range as a single part
    def parts(self):
        yield self.numbers_between(1, self.last_number + 1)

    def execute(self) -> ClassMethodOutput:
        try:
            count = 0
            last = None
            numbers = []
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
```

</details>

---

### Step 3: `operations/number_series.py` (change)

**Goal:** write the GPU recipes. Section 7 explains the mathematics with drawings.

**3a. Prime numbers.** Add this method to `PrimeNumberSeries`, below `numbers_between`:

```python
    # the same sieve, but the flags live in the GPU's memory
    def gpu_numbers_between(self, start : int, end : int, xp):
        start = max(start, 2)
        flags = xp.ones(end - start, dtype=xp.bool_)
        for p in self.small_primes:
            first = max(p * p, (start + p - 1) // p * p)
            # skip p when it has nothing to cross out in this chunk
            if first < end:
                flags[first - start :: p] = False
        # flatnonzero gives the positions that are still True, + start turns them into numbers
        return xp.flatnonzero(flags) + start
```

Compare it with your CPU version. It is the same idea, line by line:

| CPU version | GPU version | Meaning |
|---|---|---|
| `bytearray([1]) * (end - start)` | `xp.ones(end - start, dtype=xp.bool_)` | one flag per number, all "could be prime" |
| `flags[first - start :: p] = bytes(...)` | `flags[first - start :: p] = False` | cross out the multiples of `p` |
| `compress(range(start, end), flags)` | `xp.flatnonzero(flags) + start` | keep the numbers that are left |

**3b. Fibonacci numbers.** In `FibonacciNumberSeries`, add one setting below `series_name`:

```python
    gpu_chunk_size = None  # the whole series in one go, it is never longer than 94 numbers
```

Then add this method at the end of the class:

```python
    # The GPU calculates all 94 numbers side by side with the "fast doubling" formulas:
    # F(2k) = F(k) * (2 * F(k+1) - F(k))   and   F(2k+1) = F(k)^2 + F(k+1)^2
    def gpu_numbers_between(self, start : int, end : int, xp):
        if end >= 2**64:
            raise ValueError("The GPU version works with 64-bit numbers. Choose a number below 2^64")
        n = xp.arange(94, dtype=xp.uint64)  # F(93) is the last one that fits in 64 bits
        current, following = xp.zeros_like(n), xp.ones_like(n)  # F(0) and F(1)
        for bit in range(6, -1, -1):  # 93 needs 7 bits in binary
            doubled = current * (2 * following - current)
            doubled_next = current * current + following * following
            is_odd = (n >> bit) & 1 == 1
            current = xp.where(is_odd, doubled_next, doubled)
            following = xp.where(is_odd, doubled + doubled_next, doubled_next)
        return current[current < end]
```

> **Good to know:** the GPU is *slower* here. For Fibonacci numbers till 1,000, your CPU needs about 5 microseconds and your GPU about 1,500. The numbers grow so fast that only 94 of them fit in 64 bits, and that is a tiny job. We write the GPU version because it teaches you how to turn a "one after the other" problem into a "side by side" problem.

**3c. Even numbers.** This is the new series from your example. Add it at the end of the file:

```python
# Even numbers class, this gives the even numbers series
@register_operation("e")
class EvenNumberSeries(MultiCoreSeries):
    series_name = "Even numbers"

    def numbers_between(self, start : int, end : int) -> range:
        first_even = start + start % 2  # an odd start moves up by one
        return range(first_even, end, 2)

    def gpu_numbers_between(self, start : int, end : int, xp):
        first_even = start + start % 2
        return xp.arange(first_even, end, 2, dtype=xp.int64)
```

- `start % 2` is 1 for an odd number and 0 for an even number. So 7 becomes 8, and 8 stays 8.
- The CPU version returns a `range`. A `range` only remembers start, end and step, so it needs almost no memory. `len()` and `[-1]` still work on it.
- `@register_operation("e")` puts the class into your registry. That's all the program needs to find it.

**Test it**

```bash
python -c "
from operations.number_series import EvenNumberSeries, PrimeNumberSeries
for series_class in (EvenNumberSeries, PrimeNumberSeries):
    series = series_class(num1=20)
    series.processor = 'gpu'
    print(series.execute().result)
"
```

Expected:

```text
[2, 4, 6, 8, 10, 12, 14, 16, 18, 20]
[2, 3, 5, 7, 11, 13, 17, 19]
```

---

### Step 4: `user_input/take_processor_choice.py` (new file)

**Goal:** ask the CPU or GPU question, and check the answer.

```python
from data_models.output_data_model import ClassMethodOutput
from gpu_processing.gpu_device import GpuDevice

PROCESSORS = {"1": "cpu", "2": "gpu"}


# This class asks where a number series should run: on the CPU or on the GPU
class ProcessorChoice():
    # result = "cpu" or "gpu"
    def ask(self, series_class : type) -> ClassMethodOutput:
        answer = input("Where do you want to run it? \n 1 for CPU \n 2 for GPU \n").strip().lower()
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
```

**How it works**

```text
   user types      PROCESSORS.get(answer, answer)      result
   ----------      ------------------------------      -------------------------
      "1"       ->            "cpu"                 ->  cpu
      "2"       ->            "gpu"                 ->  check the GPU, then gpu
      "gpu"     ->            "gpu"                 ->  check the GPU, then gpu
      "9"       ->            "9"                   ->  Unknown choice '9'
```

- `dict.get(key, default)` returns the default when the key doesn't exist. Here the default is the answer itself, so typing the word `cpu` works too.
- If the GPU isn't ready, the program tells you why. It does **not** silently switch to the CPU. Otherwise you could wait 28 minutes and think that your GPU is slow.

---

### Step 5: the input (change two files)

**5a. `data_models/input_data_model.py`:** add one line below `operator`:

```python
    processor : str = "cpu"
```

The default is `"cpu"`, so `+ - * /` don't have to care about it.

**5b. `user_input/take_user_input.py`:** the complete file now looks like this:

```python
from data_models.input_data_model import ArithematicTakeUserInput
from multi_core_processing.series_base import NumberSeries
from operations.operations_registry import OPERATION_REGISTRY
from user_input.take_processor_choice import ProcessorChoice

# This class is the one that takes user input and then passes it on to the main class 
class ArithematicTakeUserInputClass():
    def input_taker(self) -> ArithematicTakeUserInput:
        try:
            operator = input(f"Enter the operation that you want to perform (+, -, /, *,) \n{self.series_menu()} or press 'q' to terminate the program : \n").strip().lower()
            operation_class = OPERATION_REGISTRY.get(operator)

            # 'q' or an unknown operator: there is nothing more to ask, main.py handles both
            if operation_class is None:
                return ArithematicTakeUserInput(operator=operator)

            # every number series needs one number
            if issubclass(operation_class, NumberSeries):
                choice = ProcessorChoice().ask(operation_class)
                if not choice.status:
                    return ArithematicTakeUserInput(status=False, error_message=choice.error_message)
                last_number = float(input(f"Enter the number up to which you want to generate the series :\n"))
                return ArithematicTakeUserInput(num1=last_number,operator=operator,processor=choice.result)

            
            # + - * / need two numbers
            num1 = float(input(f"Enter the first number :\n"))
            num2 = float(input(f"Enter the second number :\n"))
            return ArithematicTakeUserInput(num1=num1,num2=num2,operator=operator)
        except Exception as e:
            return ArithematicTakeUserInput(status=False, error_message=str(e))

    # one menu line for every number series in the registry, so a new series shows up by itself
    def series_menu(self) -> str:
        menu = ""
        for symbol, operation_class in OPERATION_REGISTRY.items():
            if issubclass(operation_class, NumberSeries):
                menu += f" {symbol.upper()} for {operation_class.series_name.lower()} \n"
        return menu
```

**What changed**

1. The import of `ProcessorChoice`.
2. The menu text. `series_menu()` builds it from the registry. Before, you had to edit this text for every new series. Now a new series shows up by itself.
3. The question. It is asked *before* the number, so you find out early if the GPU isn't ready.
4. `processor=choice.result` carries the choice to `main.py`.

**Test it:** start `python main.py`. The menu shows "E for even numbers", and the new question appears. The choice has no effect yet, that comes in step 7.

---

### Step 6: `operation_history_maintainer/operation_history_maintainer.py` (change)

**Goal:** the history should say which hardware did the work. Replace the method `save_number_series` with this one:

```python
    # for prime numbers, and any other number series you add later
    def save_number_series(self, series_name : str, last_number : int, result : list[int] | str, seconds_taken : float, workers_used : int, gpu_name : str | None = None) -> ClassMethodOutput:
        formatted_last_number = NumberFormatter(number=last_number)
        name = series_name.lower()
        if gpu_name:
            hardware = f"GPU used = {gpu_name}"
        else:
            cpu_counter = CpuCounter(workers = workers_used)
            hardware = f"CPU threads used = {cpu_counter.threads_used()}, CPU cores used = {cpu_counter.cores_used()}"
        return self.write_lines([
            f"The {name} till {formatted_last_number.indian_number_format()} = {result}",
            f"Time taken to calculate {name} = {self.format_duration(seconds_taken)}, {hardware}",
        ])
```

`gpu_name` is `None` when the CPU was used, and `None` counts as "false" in an `if`. The default value `= None` also means that your old call in `main.py` still works until you change it.

---

### Step 7: `main.py` (change)

**Goal:** connect everything. Two small changes in `operation_choice`.

**7a.** Tell the series where to run:

```python
# before
                operation = operation_class(num1=num1)

# after
                operation = operation_class(num1=num1)
                operation.processor = self.user_input.processor
```

Change only the one with `num1=num1` alone. The one for `+ - * /` stays as it is.

**7b.** Give the GPU's name to the history. Add `operation.gpu_name` at the end:

```python
                history_output = history.save_number_series(operation.series_name, operation.last_number, operation_result.result, seconds_taken, operation.workers_used, operation.gpu_name)
```

**Done.** Look at what you did *not* write: there is no `if prime` or `if even` anywhere in `main.py`.

---

## 7. How the calculations work

### 7.1 Prime numbers: the sieve

A sieve doesn't ask "is this number prime?". It crosses out everything that can't be prime. What is left must be prime.

Example: primes from 2 to 30. We only need the primes up to the square root of 30, which are 2, 3 and 5.

```text
 start      2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30

 p = 2      2  3  x  5  x  7  x  9  x 11  x 13  x 15  x 17  x 19  x 21  x 23  x 25  x 27  x 29  x
 p = 3      2  3  .  5  .  7  .  x  . 11  . 13  .  x  . 17  . 19  .  x  . 23  . 25  .  x  . 29  .
 p = 5      2  3  .  5  .  7  .  .  . 11  . 13  .  .  . 17  . 19  .  .  . 23  .  x  .  .  . 29  .

 left       2  3     5     7          11    13          17    19          23                29
```

**Why only up to the square root?** If a number is not prime, it is `a x b`. If both were bigger than the square root, the result would be bigger than the number. So one of them is always small enough to be in our list.

**Where do we start in a chunk?** This line finds the first multiple of `p` inside the chunk:

```python
first = max(p * p, (start + p - 1) // p * p)
```

Example with `start = 100` and `p = 7`:

```text
   (100 + 7 - 1) // 7 * 7  =  106 // 7 * 7  =  15 * 7  =  105

   chunk:   100 101 102 103 104 105 106 107 108 109 110 111 112 ...
                                 ^                           ^
                               first                    first + 7
```

`p * p` is the lower limit, because smaller multiples were already crossed out by smaller primes. It also protects `p` itself.

**Why is the GPU so good at this?** Crossing out position 105 and crossing out position 112 have nothing to do with each other. Many GPU cores can do it at the same moment:

```text
   CPU worker:   105 -> 112 -> 119 -> 126 -> 133 -> ...      one after the other

   GPU cores:    105    112    119    126    133    ...      together
                  |      |      |      |      |
                core1  core2  core3  core4  core5
```

**From flags back to numbers:**

```text
   start = 100
   position      0      1      2      3      4      5      6      7
   number      100    101    102    103    104    105    106    107
   flag          0      1      0      1      0      0      0      1

   flatnonzero(flags)          ->  [1, 3, 7]          positions that are still True
   flatnonzero(flags) + 100    ->  [101, 103, 107]    the prime numbers
```

### 7.2 Fibonacci: from "one after the other" to "side by side"

Your CPU version is a chain. Every number needs the two before it:

```text
   0 -> 1 -> 1 -> 2 -> 3 -> 5 -> 8 -> 13 -> ...
```

3,000 workers can't help with a chain. So we need a way to calculate `F(50)` without knowing `F(49)`. The **fast doubling** formulas can jump from position `k` to position `2k`:

```text
   F(2k)     = F(k) * (2 * F(k+1) - F(k))
   F(2k + 1) = F(k)^2 + F(k+1)^2
```

To reach a position, we read it in binary, from left to right. Every bit doubles the position. If the bit is 1, we also move one step further. Example for `F(5)`, and 5 is `101` in binary:

```text
   position    0  ----bit 1---->  1  ----bit 0---->  2  ----bit 1---->  5
               double: 0             double: 2          double: 4
               plus 1: 1                                plus 1: 5

   F(position) 0                  1                  1                  5
```

`F(5) = 5` is right, and we needed 3 jumps. Every position up to 93 needs only 7 jumps. The GPU makes these 7 jumps for all 94 positions together:

```text
   n = [ 0    1    2    3    4   ...   93 ]
         |    |    |    |    |          |
         7 jumps, all columns at the same time
         |    |    |    |    |          |
         0    1    1    2    3   ...   F(93)
```

`xp.where(is_odd, a, b)` is an `if` for a whole array: take `a` where the bit is 1, and `b` where it is 0.

**Why stop at 93?** A GPU number here has 64 bits, so the biggest one is 2^64 - 1. `F(94)` is bigger than that. This is enough for your calculator, because its menu already refuses numbers above about 9.2 x 10^18 (2^63), on the CPU as well. The `ValueError` in the code is a safety net for when you use the class directly.

### 7.3 Even numbers

```text
   start = 7, end = 16

   7 is odd  ->  first_even = 7 + 1 = 8

   arange(8, 16, 2)  ->  [8, 10, 12, 14]        16 is not included, like in range()
```

---

## 8. One full run, from start to end

The user chooses `p`, then `2` for GPU, then `99999999999`:

```text
 take_user_input.py        series_menu() shows P, F and E from the registry
        |                  user types "p"
        v
 take_processor_choice.py  user types "2" -> "gpu"
        |                  has_gpu_version()?   yes
        |                  GpuDevice().check()? yes, RTX 4060
        v
 main.py                   operation = PrimeNumberSeries(num1=99999999999)
        |                      -> prepares the 27,293 primes up to the square root
        |                  operation.processor = "gpu"
        v
 series_base.py            execute() chooses gpu_parts()
        |
        |     +--> chunk 1:   1 to 40 crore          -> count, last number --+
        |     |    chunk 2:   40 crore to 80 crore   -> count, last number   |
        |     |    ...                                                       |
        |     +--- chunk 250: the end of the range   <-----------------------+
        v
 main.py                   stops the timer
        |
        v
 history                   "... GPU used = NVIDIA GeForce RTX 4060 Laptop GPU"
        |
        v
 screen                    4,11,80,54,813 numbers, the last one is 99,99,99,99,977
```

---

## 9. Final test

Start `python main.py` and try each line. CPU and GPU must always give the same answer.

| Series | Till | Expected answer |
|---|---|---|
| `p` | 30 | `[2, 3, 5, 7, 11, 13, 17, 19, 23, 29]` |
| `p` | 100000000 | `57,61,455 numbers, the last one is 9,99,99,989` |
| `e` | 21 | `[2, 4, 6, 8, 10, 12, 14, 16, 18, 20]` |
| `f` | 100 | `[0, 1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89]` |

Also try a wrong choice, for example `9`. You should get a clear message and see the menu again.

To watch the GPU while it works, run this in a second terminal and look at `GPU-Util`:

```bash
watch -n 1 nvidia-smi
```

**About time:** the first GPU run after the installation can be slower. CuPy has to translate its instructions for your GPU once, then it stores them for later runs.

---

## 10. Add your own series later

You only touch **one file**, `operations/number_series.py`. Here is a complete example with square numbers (1, 4, 9, 16, ...):

```python
# Square numbers class, this gives 1, 4, 9, 16, ...
@register_operation("s")
class SquareNumberSeries(MultiCoreSeries):
    series_name = "Square numbers"

    def numbers_between(self, start : int, end : int) -> list[int]:
        first_root, last_root = isqrt(start - 1) + 1, isqrt(end - 1)
        return [root * root for root in range(first_root, last_root + 1)]

    def gpu_numbers_between(self, start : int, end : int, xp):
        first_root, last_root = isqrt(start - 1) + 1, isqrt(end - 1)
        roots = xp.arange(first_root, last_root + 1, dtype=xp.int64)
        return roots * roots
```

That's all. The menu shows "S for square numbers", and the CPU or GPU question works.

**Checklist for a new series**

1. Choose a free letter for `@register_operation("...")`. `q` is taken, because it ends the program.
2. Choose the parent class:

```text
   Can chunk 5 be calculated without knowing chunk 4?
        |
        |-- yes -> MultiCoreSeries   (primes, even numbers, squares)
        |
        `-- no  -> NumberSeries      (Fibonacci)
```

3. Write `numbers_between(start, end)`. `end` is not included. Give back something with a length, like a list, a `range` or an `array`.
4. If you want a GPU version, write `gpu_numbers_between(start, end, xp)`. Without it, the user gets "has no GPU version yet. Choose the CPU".
5. If your answer in step 2 was "no", also set `gpu_chunk_size = None`, like in Fibonacci. Otherwise every chunk starts the series from the beginning again, and you get **wrong answers without an error message**.
6. Test with small numbers that both versions give the same answer.

**Rules for GPU recipes**

- Don't loop over the numbers. Use whole-array operations like `xp.arange`, `xp.where` and `array[mask]`.
- A loop over a *short* list is fine. The loop over `small_primes` has at most 27,293 steps for your biggest job, and each step can cross out crores of numbers.
- Numbers must stay below 2^63 when you use `xp.int64`. A bigger result becomes wrong **without an error message**.
- Never store `xp` in `self`. The CPU version sends the object to other processes, and a module can't be sent.

---

## 11. Common problems

| What you see | Reason | Solution |
|---|---|---|
| `No module named 'cupy'` | CuPy isn't in this environment | Activate `venv`, then do step 0 again |
| `Failure finding "libnvrtc.so..."` | CuPy was installed without `[ctk]` | `pip install "cupy-cuda13x[ctk]"` |
| `zsh: no matches found: cupy-cuda13x[ctk]` | The quotes are missing | Put the package name in quotes |
| `nvidia-smi` shows an error | The driver isn't loaded, often after a kernel update | Restart the computer, then check the driver |
| `Out of memory allocating ...` | The chunk is too big, or another program uses the VRAM | Make `gpu_chunk_size` smaller, for example `10_00_00_000` |
| `No module named 'gpu_processing'` | You started Python from another folder | Go to the `calculator` folder first |
| `'e' is already registered to ...` | Two series use the same letter | Choose another letter |
| `Unable to parse input string as an integer, exceeded maximum size` | The number is above about 9.2 x 10^18 | Type a smaller number |
| The GPU isn't faster | The job is too small, or it is the first run | Normal. Try 1,00,00,00,000 or more |

---

## 12. What you learned

- **CPU:** few strong workers. **GPU:** thousands of simple workers with their own memory.
- **Chunks** keep the memory small, on both sides.
- **Vectorised code** describes what happens to a whole array, without a loop.
- **Strategy pattern:** separate *what* you calculate from *where* you calculate it.
- **Registry:** a new series registers itself, and the rest of the program doesn't change.

**A question to think about:** 2 is the only even prime number. What if the sieve only stored flags for odd numbers? The array would be half as big, and `p = 2`, which has the most numbers to cross out, would disappear. Try it when everything works.

---

*How this was tested: all code in this guide was run in a separate copy of the calculator with CuPy 14.3.0, Python 3.14.4 and NVIDIA driver 620 on this laptop. CPU and GPU gave the same results for every series, for small and large numbers and for different chunk sizes. The calculator was also started after each of the 7 steps. Your project's code was not changed.*
