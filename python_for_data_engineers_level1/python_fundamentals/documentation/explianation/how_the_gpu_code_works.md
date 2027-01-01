# How the GPU code works, line by line

This document explains nine files of the calculator, in the order in which they run. It continues where the two older guides stop: they say *what to type*, this one says *what each line does* and what happens below Python.

The line numbers match the code as it was on 31 December 2026. If you change a file later, they will shift.

**What is in here**

1. [The whole program in one picture](#1-the-whole-program-in-one-picture)
2. [How Python uses the GPU](#2-how-python-uses-the-gpu)
3. [main.py](#3-mainpy)
4. [take_user_input.py](#4-take_user_inputpy)
5. [take_processor_choice.py](#5-take_processor_choicepy)
6. [gpu_device.py](#6-gpu_devicepy)
7. [series_base.py](#7-series_basepy)
8. [number_series.py](#8-number_seriespy)
9. [multiples_kernel.py](#9-multiples_kernelpy)
10. [vram_monitor.py](#10-vram_monitorpy)
11. [operation_history_maintainer.py](#11-operation_history_maintainerpy)
12. [One full run, from key press to history file](#12-one-full-run-from-key-press-to-history-file)
13. [Things that are easy to misunderstand](#13-things-that-are-easy-to-misunderstand)
14. [Word list](#14-word-list)

If you only have ten minutes, read sections 2, 8.3 and 9. The GPU work happens there.

---

## 1. The whole program in one picture

```text
 main.py                          starts everything, loops forever
   |
   |-- take_user_input.py         asks: which operation? which number?
   |      `-- take_processor_choice.py      asks: CPU or GPU?
   |             `-- gpu_device.py          is there a working GPU?
   |
   |-- OPERATION_REGISTRY         "p" -> PrimeNumberSeries, "f" -> FibonacciNumberSeries
   |
   |-- number_series.py           the maths: HOW to find primes / Fibonacci numbers
   |      |-- (inherits from) series_base.py     the manager: chunks, CPU or GPU, counting
   |      |                      |-- gpu_device.py      gives access to CuPy
   |      |                      `-- vram_monitor.py    measures the GPU memory
   |      `-- multiples_kernel.py            our own small program that runs ON the GPU
   |
   `-- operation_history_maintainer.py       writes the result to history/history_<date>.md
```

Only **three places** make the GPU calculate something:

| Place | What the GPU does there |
|---|---|
| `GpuDevice.check()` | Adds 0 + 1 + 2, just to prove that the GPU works |
| `gpu_numbers_between()` in `number_series.py` | The real calculation, written with CuPy |
| `MultiplesKernel.cross_out()` | A part of the prime calculation, written in C |

Everything else is normal Python on the CPU: asking questions, planning chunks, counting, writing files.

---

## 2. How Python uses the GPU

### 2.1 The GPU never runs Python

A GPU is a separate computer inside your computer. It has its own processor cores (3,072 on your RTX 4060) and its own memory (8 GB of **VRAM**). It can't read Python, and it can't see your Python variables.

So Python does not "run on the GPU". Python **sends orders** to it. There are only a few kinds:

1. Reserve some VRAM.
2. Copy data from normal memory (RAM) to VRAM, or back.
3. Run this small program (a **kernel**) on this data, with this many threads.
4. Tell me when you are finished.

### 2.2 The layers between your line and the chip

This is the path of one line, `flags[4::3] = False`:

```text
  number_series.py     flags[4::3] = False                       Python
        |
        v
  CuPy                 "that is a fill job": picks a kernel,      Python library
        |              works out the address and step size
        v
  libcuda.so           NVIDIA's driver library. Turns the         machine code, on the CPU
        |              request into a GPU command
        v
  /dev/nvidia0         the door to the driver part inside Linux
        |
        v
  GPU                  thousands of threads write "False"         machine code, on the GPU
```

I checked this on your laptop. After the first calculation, the Python process had `libcuda.so.620.85.02` loaded and `/dev/nvidia0` open.

**CUDA** is NVIDIA's name for this whole system. **CuPy** is the Python library that hides it from you.

### 2.3 Where does the GPU program come from?

You wrote `flags[4::3] = False`, but the GPU needs a program. CuPy writes one for you, in C. This is the real one that it generated for that line (shortened):

```c
extern "C" __global__ void cupy_fill(const bool x, CArray<bool, 1, 0, 1, 0> _raw_y, CIndexer<1, 1> _ind) {
    CUPY_FOR(i, _ind.size()) {   // each thread gets its own i
        _ind.set(i);
        T &y = _raw_y[_ind.get()];   // y is one element of the array
        y = x;                       // write False into it
    }
}
```

Every thread runs this same program, but with a different `i`. That is the central idea of GPU programming: **one program, thousands of threads, each with its own number.**

The C text is then translated (compiled) to machine code for your GPU:

```text
  C text  --->  NVRTC (NVIDIA's compiler, a library)  --->  GPU machine code
                                                              |
                                                              v
                                               saved in ~/.cupy/kernel_cache
```

Compiling happens only once per program. After that, the saved file is used. For your own kernel I measured:

| Call | Time |
|---|---|
| First call, has to compile | 33 milliseconds |
| Second call | 0.013 milliseconds |

Different Python lines give different kernels. These names come from the files CuPy generated for your code:

| Your line | Kernel on the GPU |
|---|---|
| `xp.ones(...)` | `cupy_fill` |
| `flags[...::p] = False` | `cupy_fill` (a version that can jump in steps) |
| `xp.flatnonzero(flags)` | `cupy_bsum_shfl`, `cupy_scan_naive`, `cupy_nonzero_kernel_incomplete_scan` |
| `numbers *= 2` | `cupy_multiply__int64_int_int64` |
| `numbers += first_odd` | `cupy_add__int64_int_int64` |
| `self.kernel(...)` | `cross_out`, the one **you** wrote |

### 2.4 A CuPy array is only a remote control

```text
          RAM (CPU side)                          VRAM (GPU side)

   flags (a Python object)
   +--------------------------+             +---+---+---+---+---+---+---
   | address: 0x1000a800000   | ----------> | 1 | 1 | 1 | 1 | 1 | 1 | ...
   | length : 20,00,00,000    |             +---+---+---+---+---+---+---
   | type   : bool (1 byte)   |                 200 MB of real data
   | step   : 1 byte          |
   +--------------------------+
        very small
```

The Python object `flags` is tiny. It holds an **address in VRAM**, a length, a type and a step size. The data itself never comes to the CPU unless you ask for it.

This also explains slicing. `flags[10::7]` copies nothing. It makes a second remote control for the same data:

| | Address | Step |
|---|---|---|
| `flags` | `0x1000a800000` | 1 byte |
| `flags[10::7]` | `0x1000a80000a` (10 bytes later) | 7 bytes |

### 2.5 Python doesn't wait for the GPU

When Python gives an order, the order goes into a queue (CUDA calls it a **stream**). Python continues immediately. Measured with 20 crore flags:

```text
   flags[1::3] = False

   Python:  |-|  done after about 0.05 ms, runs the next line
   GPU:       |==============================|  done after about 1.8 ms
```

The orders in the queue run one after the other, in the right order, so the result is always correct.

Python waits only when it **needs an answer**. In your code that happens here:

- `xp.flatnonzero(flags)`: CuPy must know how many positions there are, to reserve the right amount of VRAM.
- `int(part[-1])`: one number is copied from VRAM to RAM.
- `part.tolist()`: the whole array is copied from VRAM to RAM.

### 2.6 Why is it faster?

Not because a GPU core is fast. It is slower than a CPU core. It is faster because crossing out position 10 has nothing to do with crossing out position 17. **The jobs don't depend on each other**, so thousands of threads can do them together.

---

## 3. main.py

[Open the file](../../calculator/main.py). Its job: start the program, repeat forever, and connect the other files.

### 3.1 The imports, lines 1 to 16

```python
  1  from user_input.take_user_input import ArithematicTakeUserInputClass
  2  import operations.arithematic_operations
  3  import operations.number_series
  4  from operations.operations_registry import OPERATION_REGISTRY
  5  from data_models.output_data_model import MainClassMethodOutput
  6
  7  # operation history maintiainer related imports
  8  from multi_core_processing.series_base import NumberSeries
  9  from operation_history_maintainer.operation_history_maintainer import OperationHistoryMaintainer
 10  from utils.number_formatter import NumberFormatter
 11
 12  # tells the user at the start if the gpu can be used
 13  from gpu_processing.gpu_device import GpuDevice
 14
 15  #import related to time counter
 16  from time import perf_counter
```

- **Line 1:** the class that asks the questions.
- **Lines 2 and 3:** these look unused, but they are important. Importing a file **runs** it. Running `number_series.py` executes the `@register_operation("p")` lines, and those fill the registry. Without these two lines, the registry would be empty.
- **Line 4:** `OPERATION_REGISTRY` is a dictionary: `{"+": Addition, ..., "p": PrimeNumberSeries, "f": FibonacciNumberSeries}`. The values are classes, not objects.
- **Line 5:** the box in which `main.py` returns its answers: `result_message`, `error_message`, `should_exit`.
- **Line 8:** `NumberSeries` is needed for the question "is this a series, or a simple calculation?".
- **Lines 9, 10 and 13:** the history writer, the formatter for numbers like `5,08,47,534`, and the GPU helper.
- **Line 16:** `perf_counter` is a very exact stopwatch.

**How does the registry work?** This is the whole file `operations_registry.py`:

```python
  1  OPERATION_REGISTRY : dict[str, type] = {}
  2
  3  def register_operation(symbol : str):
  4      def decorator(cls : type) -> type:
  5          if symbol in OPERATION_REGISTRY:
  6              raise ValueError(f"{symbol!r} is already registered to {OPERATION_REGISTRY[symbol].__name__}")
  7          OPERATION_REGISTRY[symbol] = cls
  8          return cls
  9      return decorator
```

`@register_operation("p")` above a class means: create the class, then call `decorator(PrimeNumberSeries)`. Line 7 stores the class under `"p"`, and line 8 gives the class back unchanged.

### 3.2 The start, lines 88 to 100

Python runs this part first, so we read it first.

```python
 88  if __name__ == "__main__":
 89       gpu = GpuDevice().check()
 90       if gpu.status:
 91          print(f"GPU available for use : {gpu.result}")
 92       else:
 93          print(f"GPU not available, only the CPU can be used : {gpu.error_message}")
 94
 95       while True:
 96          main = Main()
 97          final = main.app()
 98          print(final.result_message or final.error_message)
 99          if final.should_exit:
100              break
```

- **Line 88:** `__name__` is `"__main__"` only when you start this file directly. This line is **required** here: on the CPU way, Python starts helper processes, and for them it imports `main.py` a second time, under the name `__mp_main__`. Without this line, that import would try to start a second calculator.
- **Line 89:** creates a `GpuDevice` and asks it "can we use the GPU?" (section 6).
- **Lines 90 to 93:** prints the GPU name, or the reason why it can't be used. The program continues in both cases.
- **Line 95:** repeat forever.
- **Lines 96 and 97:** a fresh `Main` object for every round, so nothing is left over from the last one. `app()` does one full round.
- **Line 98:** `a or b` gives `a`, unless `a` is empty. So this prints the result, or the error when there is no result.
- **Lines 99 and 100:** `should_exit` is only `True` after `q`. `break` ends the loop and the program.

### 3.3 `app()`, lines 19 to 33

```python
 19  class Main():
 20      #actual main class method runner for the application
 21      def app(self) -> MainClassMethodOutput:
 22          try:
 23              take_user_input_class = ArithematicTakeUserInputClass()
 24              self.user_input = take_user_input_class.input_taker()
 25              if not self.user_input.status:
 26                  return MainClassMethodOutput(error_message=self.user_input.error_message)
 27
 28              result = self.operation_choice()
 29              if not result.error_message == "":
 30                  return MainClassMethodOutput(error_message = result.error_message)
 31              return result
 32          except Exception as e:
 33              return MainClassMethodOutput(error_message = str(e))
```

- **Lines 23 and 24:** ask the user everything. The answers are stored in `self.user_input`, so that `operation_choice()` can use them too.
- **Lines 25 and 26:** if something was wrong with the input, stop this round and return the error.
- **Line 28:** do the calculation.
- **Lines 29 to 31:** return the error or the result.
- **Lines 32 and 33:** the safety net. An unexpected error becomes a message, and the program keeps running.

### 3.4 `operation_choice()`, lines 36 to 83

```python
 36      def operation_choice(self) -> MainClassMethodOutput:
 37          try:
 38              operator = self.user_input.operator
 39              num1 , num2 = self.user_input.num1 , self.user_input.num2
 40              if operator.lower() == "q":
 41                  return MainClassMethodOutput(result_message="Program terminated", should_exit=True)
 42
 43              # in here the class will be returned based on the operator symbol entered by the user in the terminal window
 44              operation_class = OPERATION_REGISTRY.get(operator)
 45              if operation_class is None:
 46                  return MainClassMethodOutput(error_message=f"Unknown operator {operator!r}. Choose from: {', '.join(OPERATION_REGISTRY)}")
 47
 48              # start the timer : this will allow us to calculate the time taken to perform a number series operation
 49              start_time = perf_counter()
 50
 51              #selecting number series operation class
 52              if issubclass(operation_class, NumberSeries):
 53                  operation = operation_class(num1=num1)
 54                  operation.processor = self.user_input.processor
 55                  formatted_last_number = NumberFormatter(number=operation.last_number).indian_number_format()
 56                  label = f"The list of {operation.series_name.lower()} till {formatted_last_number} : "
 57              # selecting the arithematic operation class
 58              else :
 59                  operation = operation_class(num1=num1,num2=num2)
 60                  label = f"{num1} {operator} {num2}"
 61              operation_result = operation.execute()
 62
 63              # calculate the time taken for an operation
 64              seconds_taken = perf_counter() - start_time
```

- **Lines 38 and 39:** take the answers out of the box.
- **Lines 40 and 41:** `q` ends the program.
- **Line 44:** look up the class. `.get()` returns `None` when the key doesn't exist, instead of an error.
- **Lines 45 and 46:** unknown symbol, so show the allowed ones.
- **Line 49:** press "start" on the stopwatch. The user has already typed everything, so typing time is not counted.
- **Line 52:** `issubclass(operation_class, NumberSeries)` asks: does this class inherit from `NumberSeries`? True for primes and Fibonacci, false for `+ - * /`.
- **Line 53:** creates the object, for example `PrimeNumberSeries(num1=1000.0)`. Its `__init__` already does some work (section 8.1).
- **Line 54:** **this is where your CPU/GPU choice enters the calculation.** The object gets `processor = "gpu"`. `execute()` reads it later.
- **Lines 55 and 56:** the text for the screen.
- **Lines 58 to 60:** the same for a simple calculation. The GPU is never used for those.
- **Line 61:** the actual work. `main.py` calls `execute()` and doesn't know how it is done.
- **Line 64:** current time minus start time = seconds taken.

```python
 66              if not operation_result.status:
 67                  return MainClassMethodOutput(error_message=operation_result.error_message)
 68
 69              # saving the operation in the history file
 70              history = OperationHistoryMaintainer()
 71              if isinstance(operation, NumberSeries):
 72                  history_output = history.save_number_series(operation.series_name, operation.last_number, operation_result.result, seconds_taken, operation.workers_used, operation.gpu_usage)
 73              else:
 74                  history_output = history.save_arithmetic(num1, operator, num2, operation_result.result)
 75              result_message = f"{label} = {operation_result.result}"
 76              # a history problem must not hide the answer, but the user should know about it
 77              if not history_output.status:
 78                  result_message += f"\nHistory was not saved: {history_output.error_message}"
 79
 80              return MainClassMethodOutput(result_message=result_message)
 81
 82          except Exception as e:
 83              return MainClassMethodOutput(error_message = str(e))
```

- **Lines 66 and 67:** the calculation failed, so return its error.
- **Line 70:** create the history writer.
- **Line 71:** `isinstance` is like `issubclass`, but for an object.
- **Line 72:** a series also saves the time, the number of workers and `gpu_usage`. On the CPU, `gpu_usage` is `None`.
- **Lines 73 and 74:** a simple calculation saves only the numbers.
- **Lines 75 to 80:** build the message. If saving failed, the user still gets the answer, plus a note.

Lines 85 and 86, `print_results()`, are not used by anything at the moment.

---

## 4. take_user_input.py

[Open the file](../../calculator/user_input/take_user_input.py). Its job: ask the questions and return the answers in one box.

```python
  8  class ArithematicTakeUserInputClass():
  9      def input_taker(self) -> ArithematicTakeUserInput:
 10          try:
 11              operator = input(f"Enter the operation that you want to perform (+, -, /, *,) \n{self.series_menu()} or press 'q' to terminate the program : \n").strip().lower()
 12              operation_class = OPERATION_REGISTRY.get(operator)
 13
 14              # 'q' or an unknown operator: there is nothing more to ask, main.py handles both
 15              if operation_class is None:
 16                  return ArithematicTakeUserInput(operator=operator)
 17
 18              # every number series needs one number
 19              if issubclass(operation_class, NumberSeries):
 20                  # sub menu: 1 for CPU, 2 for GPU
 21                  choice = ProcessorChoice().ask(operation_class)
 22                  if not choice.status:
 23                      return ArithematicTakeUserInput(status=False, error_message=choice.error_message)
 24                  last_number = float(input(f"Enter the number up to which you want to generate the series :\n"))
 25                  return ArithematicTakeUserInput(num1=last_number,operator=operator,processor=choice.result)
 26
 27
 28              # + - * / need two numbers
 29              num1 = float(input(f"Enter the first number :\n"))
 30              num2 = float(input(f"Enter the second number :\n"))
 31              return ArithematicTakeUserInput(num1=num1,num2=num2,operator=operator)
 32          except Exception as e:
 33              return ArithematicTakeUserInput(status=False, error_message=str(e))
 34
 35      # one menu line for every number series in the registry, so a new series shows up by itself
 36      def series_menu(self) -> str:
 37          menu = ""
 38          for symbol, operation_class in OPERATION_REGISTRY.items():
 39              if issubclass(operation_class, NumberSeries):
 40                  menu += f" {symbol.upper()} for {operation_class.series_name.lower()} \n"
 41          return menu
```

- **Line 11:** shows the menu and waits for Enter. `.strip()` removes spaces, `.lower()` turns `P` into `p`.
- **Line 12:** looks up the class, just like in `main.py`. Here it is only used to decide **which question comes next**.
- **Lines 15 and 16:** `q` or an unknown symbol. Nothing more to ask. `main.py` handles it.
- **Line 19:** is it a number series?
- **Line 21:** ask "CPU or GPU?". Note that the **class** is passed on, not an object. No object exists yet.
- **Lines 22 and 23:** the choice was not possible, so return the reason.
- **Line 24:** `input()` always gives text. `float()` turns `"1000"` into `1000.0`. Text like `"abc"` causes an error, which line 32 catches.
- **Line 25:** everything goes into one box. `choice.result` is `"cpu"` or `"gpu"`.
- **Lines 29 to 31:** `+ - * /` need two numbers. `processor` is not given, so it keeps its default, `"cpu"`.
- **Lines 36 to 41:** builds the menu from the registry. A new series appears by itself.

---

## 5. take_processor_choice.py

[Open the file](../../calculator/user_input/take_processor_choice.py). Its job: ask "CPU or GPU?" and refuse a GPU choice that can't work.

```python
  1  from data_models.output_data_model import ClassMethodOutput
  2  from gpu_processing.gpu_device import GpuDevice
  3
  4  PROCESSORS = {"1": "cpu", "2": "gpu"}
  5
  6
  7  # This class asks where a number series should run: on the CPU or on the GPU
  8  class ProcessorChoice():
  9      # result = "cpu" or "gpu"
 10      def ask(self, series_class : type) -> ClassMethodOutput:
 11          answer = input("Where do you want to run it? \n Press 1 for CPU \n Press 2 for GPU \n").strip().lower()
 12          processor = PROCESSORS.get(answer, answer)  # "1" becomes "cpu", and typing "cpu" works too
 13
 14          if processor not in PROCESSORS.values():
 15              return ClassMethodOutput(status=False, error_message=f"Unknown choice {answer!r}. Choose 1 or 2")
 16
 17          if processor == "gpu":
 18              if not series_class.has_gpu_version():
 19                  return ClassMethodOutput(status=False, error_message=f"{series_class.series_name} has no GPU version yet. Choose the CPU")
 20              gpu = GpuDevice().check()
 21              if not gpu.status:
 22                  return gpu
 23          return ClassMethodOutput(result=processor)
```

- **Line 4:** translates the keys to names.
- **Line 11:** asks the question.
- **Line 12:** `.get(answer, answer)` means "look up the answer, and if it isn't there, use the answer itself". So `1` becomes `cpu`, and typing `cpu` works too.
- **Lines 14 and 15:** anything else is refused. `!r` puts quotes around the text in the message.
- **Lines 18 and 19:** first check: has this series a GPU version at all? (section 7.2)
- **Lines 20 to 22:** second check: does the GPU work right now? If not, `gpu` already holds the error, so it is returned as it is.
- **Line 23:** all good, return `"cpu"` or `"gpu"`.

Both checks happen **before** the user types the number. That way nobody waits for a calculation that can't start.

---

## 6. gpu_device.py

[Open the file](../../calculator/gpu_processing/gpu_device.py). Its job: the only place in the project that imports CuPy.

### 6.1 `check()`, lines 11 to 21

```python
 11      def check(self) -> ClassMethodOutput:
 12          try:
 13              import cupy
 14              properties = cupy.cuda.runtime.getDeviceProperties(0)
 15              # this is a sample code that runs to prove that the gpu can really run the code
 16              int(cupy.arange(3).sum())
 17              return ClassMethodOutput(result=properties["name"].decode(), operation_performed="gpu check")
 18          except ImportError as e:
 19              return ClassMethodOutput(error_message=ErrorMessages.GPU_IMPORT_ERROR.value.format(error=e), status=False)
 20          except Exception as e:
 21              return ClassMethodOutput(error_message=str(e),status=False)
 22
 23      def array_library(self):
 24          import cupy
 25          return cupy
```

- **Line 13:** the import is **inside** the method. At the top of the file, a computer without CuPy would crash at the start. Here, it only gives an error message.
- **Line 14:** asks CUDA for the properties of GPU number 0, the first one. The answer is a dictionary.
- **Line 16:** a tiny real calculation. Step by step:
  1. `cupy.arange(3)` creates `[0, 1, 2]` in VRAM.
  2. `.sum()` adds them on the GPU. The result, 3, is also in VRAM.
  3. `int(...)` copies it to RAM. This forces Python to wait, so an error would show up here.

  The answer is thrown away. Line 14 alone would only prove that a GPU *exists*. This line proves that it can *calculate*.
- **Line 17:** `properties["name"]` is raw bytes, because it comes from C. `.decode()` turns it into text.
- **Lines 18 and 19:** CuPy is not installed correctly.
- **Lines 20 and 21:** every other problem, for example a broken driver.
- **Lines 23 to 25:** `array_library()` returns the CuPy module itself. In Python, a module is an object like any other, so you can return it and pass it on. The other files receive it under the name `xp`.

The first GPU calculation of a program is slow, because CUDA has to start up. I measured 0.12 to 0.21 seconds for line 16 the first time, and 0.00014 seconds the second time. Because `main.py` calls `check()` at the start, this doesn't count in your measured times.

### 6.2 The memory methods, lines 27 to 33

```python
 27      # VRAM this program holds right now, in bytes. Other programs are not counted
 28      def vram_in_use(self) -> int:
 29          return self.array_library().get_default_memory_pool().total_bytes()
 30
 31      # CuPy keeps freed VRAM for later. Give it back, so an earlier calculation is not counted in the next one
 32      def release_unused_vram(self):
 33          self.array_library().get_default_memory_pool().free_all_blocks()
```

Asking the driver for VRAM is slow. So CuPy keeps a **memory pool**: when an array is no longer needed, CuPy doesn't give the VRAM back. It keeps it for the next array.

```text
   Memory pool
   +------------------------+------------------+
   |  used by arrays now    |  free, but kept  |
   +------------------------+------------------+
   |<-------------- total_bytes() ------------>|

   free_all_blocks() gives the right part back to the driver
```

- **Line 29:** `total_bytes()` is both parts together: everything this program holds.
- **Line 33:** gives the unused part back. It is called before a calculation, so that the last calculation isn't counted in the new one.

`nvidia-smi` shows a higher number, because CUDA itself also needs some VRAM, and that is not in the pool.

### 6.3 The core methods, lines 35 to 55

```python
 36      def cores_used(self, numbers_at_once : int) -> int | None:
 37          total_cores = self.total_cores()
 38          if total_cores is None:
 39              return None
 40          return min(numbers_at_once, total_cores)
 41
 42      # CuPy can't tell the number of cores, so we ask NVML, the library that comes with the NVIDIA driver
 43      def total_cores(self) -> int | None:
 44          try:
 45              nvml = ctypes.CDLL("libnvidia-ml.so.1")
 46              gpu_address = self.array_library().cuda.Device(0).pci_bus_id.encode()
 47              gpu = ctypes.c_void_p()
 48              cores = ctypes.c_uint()
 49              # NVML is written in C: every function returns 0 when it worked, and writes its answer into byref(...)
 50              nvml.nvmlInit_v2()
 51              nvml.nvmlDeviceGetHandleByPciBusId_v2(gpu_address, ctypes.byref(gpu))
 52              error_code = nvml.nvmlDeviceGetNumGpuCores(gpu, ctypes.byref(cores))
 53              return cores.value if error_code == 0 else None
 54          except (OSError, AttributeError):  # no NVML on this computer, or a version that is too old
 55              return None
```

**`cores_used()`** gives the smaller of two numbers: how many numbers could be worked on together, and how many cores exist. 94 Fibonacci numbers can't use more than 94 cores. 40 crore numbers can't use more than 3,072.

**`total_cores()`** talks directly to a C library, without CuPy. That is what `ctypes` is for.

- **Line 45:** loads `libnvidia-ml.so.1` into the program. This is **NVML**, the library behind `nvidia-smi`.
- **Line 46:** the GPU's address on the mainboard, for example `0000:01:00.0`. `.encode()` turns the text into bytes, because C needs bytes.
- **Lines 47 and 48:** two empty C variables. `c_void_p` can hold an address, `c_uint` can hold a whole number.
- **Line 50:** starts NVML.
- **Line 51:** "find the GPU with this address and write its handle into `gpu`". A handle is like a ticket: you show it in later calls.
- **Line 52:** "how many cores has this GPU? Write the answer into `cores`".
- **Line 53:** in C, 0 means "it worked". `.value` turns the C number into a Python number.
- **Lines 54 and 55:** `OSError` = the library is missing. `AttributeError` = the library is too old for this function.

**Why `byref`?** A C function can return only one thing, and NVML uses that for the error code. So you give it the *address* of an empty variable, and it writes the answer there:

```text
   Python:  cores = c_uint()        [ 0 ]   at address 0x7f10
   Python:  nvml...(gpu, byref(cores))   -> passes 0x7f10
   C:       writes 3072 to 0x7f10   [ 3072 ]
   Python:  cores.value             -> 3072
```

---

## 7. series_base.py

[Open the file](../../calculator/multi_core_processing/series_base.py). Its job: everything that all series share. It is the manager. The maths is in `number_series.py`.

There are two classes:

```text
   NumberSeries                      one core, or GPU
      |
      |-- FibonacciNumberSeries      inherits directly
      |
      `-- MultiCoreSeries            only replaces parts(): all CPU cores
             |
             `-- PrimeNumberSeries
```

### 7.1 The settings, lines 18 to 45

```python
 18  MAX_NUMBERS_TO_SHOW = 1_000  # above this, show a summary instead of the whole list
 19
 20
 21  # Inherit from this class to run a series in one go, on one core.
 22  # It holds what every series shares: the input, the try/except and the output.
 23  class NumberSeries(ABC):
 24      series_name = "Numbers"
 25      # one core: the main program does all the work itself
 26      workers_used = 1
 27
 28      # gpu support related variables
 29      # This variable is set to cpu by default it will be set to gpu if the main gets the user input gpu in the terminal
 30      processor = "cpu"
 31      # gpu name, cores and vram: gpu_parts() fills it when the series runs on gpu, it stays None on the cpu
 32      gpu_usage = None
 33      # how many umbers gpu handles at a time , if None whole range in one go
 34      gpu_chunk_size = 40_00_00_000
 35      # how many numbers the gpu works on side by side, if None all the numbers of a chunk
 36      gpu_numbers_at_once = None
 37
 38      def __init__(self, num1):
 39          self.last_number = NumberSeriesDataModel(last_number=num1).last_number
 40
 41      # The only method a new series has to write:
 42      # return its numbers from start up to, but not including, end
 43      @abstractmethod
 44      def numbers_between(self, start : int, end : int):
 45          ...
```

- **Line 18:** up to 1,000 numbers are shown. Above that, only a summary.
- **Line 23:** `ABC` means "abstract base class": a plan for other classes. You can't create a `NumberSeries` object directly.
- **Lines 24 to 36:** class variables, the default values. Every series can replace them.
  - **Line 30:** `processor` is `"cpu"` until `main.py` line 54 changes it.
  - **Line 34:** `40_00_00_000` is 40 crore. Python ignores the `_`. This is the size of one GPU chunk.
  - **Line 36:** Fibonacci sets this to 94. It is only used for the "cores used" text.
- **Line 39:** `NumberSeriesDataModel` checks the number. `1000.0` becomes the whole number `1000`, and `10.5` is refused with an error.
- **Lines 43 to 45:** `@abstractmethod` means "every series **must** write this method itself". `...` is an empty body.

Why chunks? Prime numbers till 99,99,99,99,999 need 5,000 crore flags of 1 byte (odd numbers only). That is 50 GB, and you have 8 GB of VRAM.

### 7.2 Does a series have a GPU version? Lines 49 to 55

```python
 49      def gpu_numbers_between(self, start : int, end : int, xp):
 50          raise NotImplementedError(f"{self.series_name} has no GPU version yet")
 51
 52      # True when a series has written its own gpu_numbers_between
 53      @classmethod
 54      def has_gpu_version(cls) -> bool:
 55          return cls.gpu_numbers_between is not NumberSeries.gpu_numbers_between
```

- **Lines 49 and 50:** the default version only raises an error. It is not abstract, so a GPU version is optional.
- **Line 53:** `@classmethod` means you can call it on the class, without an object. `take_processor_choice.py` needs that.
- **Line 55:** "is the method that this class has a **different** one from the default?" If a series wrote its own, the answer is `True`.

### 7.3 `gpu_parts()`, lines 58 to 80

This is the bridge between the program and the GPU.

```python
 58      def gpu_parts(self):
 59          gpu = GpuDevice()
 60          gpu_name = gpu.check().result
 61          gpu.release_unused_vram()
 62          xp = gpu.array_library()
 63          stop = self.last_number + 1
 64          if self.gpu_chunk_size is None:
 65              chunks = [(1, stop)]
 66          else:
 67              chunks = [(start, min(start + self.gpu_chunk_size, stop)) for start in range(1, stop, self.gpu_chunk_size)]
 68          with VramMonitor(gpu.vram_in_use) as vram_monitor:
 69              for start, end in chunks:
 70                  part = self.gpu_numbers_between(start, end, xp)
 71                  # a short part is copied to normal memory, because it may be shown to the user.
 72                  # a long part stays on the GPU: only its length and its last number are needed
 73                  yield part.tolist() if len(part) <= MAX_NUMBERS_TO_SHOW else part
 74          biggest_chunk = max((end - start for start, end in chunks), default=0)
 75          numbers_at_once = self.gpu_numbers_at_once or biggest_chunk
 76          self.gpu_usage = GpuUsage(
 77              name=gpu_name,
 78              cores_used=gpu.cores_used(numbers_at_once),
 79              average_vram_bytes=vram_monitor.average_bytes(),
 80          )
```

**Before the work:**

- **Lines 59 and 60:** the GPU helper and the GPU name.
- **Line 61:** give back VRAM from the last calculation.
- **Line 62:** `xp` is now the CuPy module. `xp.ones(...)` is the same as `cupy.ones(...)`.
- **Line 63:** `+ 1`, because the end of a range is not included in Python.
- **Lines 64 and 65:** no chunk size means one chunk with everything (Fibonacci).
- **Lines 66 and 67:** make a list of chunks. For the number 100 crore:

```text
   range(1, stop, 40 crore)  gives the starts:   1,   40,00,00,001,   80,00,00,001

   chunks = [ (1,            40,00,00,001),
              (40,00,00,001, 80,00,00,001),
              (80,00,00,001, 1,00,00,00,001) ]     <- min() cuts the last one off
```

**The work:**

- **Line 68:** starts the memory measurement (section 10). It runs until the `with` block ends. `gpu.vram_in_use` has no `()`: the method itself is passed on, not its result.
- **Line 69:** one chunk after the other.
- **Line 70:** **the GPU calculation of one chunk.** For primes, this jumps to section 8.3. `part` is a CuPy array, so the numbers are still in VRAM.
- **Line 73:** `len(part)` doesn't need the data, because the length is in the "remote control". A short part goes to RAM with `.tolist()`. A long part stays in VRAM.

**What does `yield` do?** A method with `yield` is a **generator**. It gives one value, then pauses. When the next value is needed, it continues on the next line.

```text
   execute()                              gpu_parts()
   "give me a part"   ------------------>  calculates chunk 1
   counts chunk 1     <--- yield --------  (paused)
   "give me a part"   ------------------>  calculates chunk 2
   counts chunk 2     <--- yield --------  (paused)
   "give me a part"   ------------------>  no more chunks: runs lines 74 to 80
   loop ends          <--- finished -----
```

So the results of all chunks never have to be in memory at the same time.

**After the work:**

- **Line 74:** the size of the biggest chunk. `default=0` is for the case that there are no chunks.
- **Line 75:** `a or b`: take `gpu_numbers_at_once` if it is set, otherwise the biggest chunk.
- **Lines 76 to 80:** fill the box that the history uses later. It is only filled when `execute()` has taken **all** parts, because of the pausing.

### 7.4 `parts()` and `execute()`, lines 83 to 112

```python
 83      def parts(self):
 84          yield self.numbers_between(1, self.last_number + 1)
 85
 86      def execute(self) -> ClassMethodOutput:
 87          try:
 88              count = 0
 89              last = None
 90              numbers = []
 91              # here the executor will chosse the cpu or gpu base on the input the main.py file recieves from the terminal
 92              chosen_parts = self.gpu_parts() if self.processor == "gpu" else self.parts()
 93              for part in chosen_parts:
 94                  if len(part) == 0:
 95                      continue
 96                  count += len(part)
 97                  last = int(part[-1])
 98                  # keep the numbers only while the list is short enough to show
 99                  if count <= MAX_NUMBERS_TO_SHOW:
100                      numbers.extend(part)
101
102              if count <= MAX_NUMBERS_TO_SHOW:
103                  result = numbers
104              else:
105                  number_count_formatter = NumberFormatter(number = count)
106                  last_number_formatter = NumberFormatter(number = last)
107                  formatted_count_number = number_count_formatter.indian_number_format()
108                  formatted_last_number = last_number_formatter.indian_number_format()
109                  result = f"{formatted_count_number} numbers, the last one is {formatted_last_number}"
110              return ClassMethodOutput(result=result, operation_performed=self.series_name)
111          except Exception as e:
112              return ClassMethodOutput(error_message = str(e), status=False)
```

- **Lines 83 and 84:** the simplest CPU way: one part with everything.
- **Lines 88 to 90:** start values.
- **Line 92:** **the switch between CPU and GPU.** Everything before and after it is the same for both. Because both are generators, no calculation has started yet. It starts in line 93.
- **Lines 94 and 95:** skip an empty part. `part[-1]` would fail on it.
- **Line 96:** add to the count.
- **Line 97:** the last number so far. If the part is in VRAM, `int()` copies **this one number** to RAM, and Python waits for the GPU.
- **Lines 99 and 100:** collect the numbers while there are few enough.
- **Lines 102 to 109:** few numbers: return the list. Many numbers: return a text like `5,08,47,534 numbers, the last one is 99,99,99,937`.
- **Lines 111 and 112:** every error, also "out of GPU memory", becomes a message.

### 7.5 `MultiCoreSeries`: the CPU way, lines 117 to 136

```python
117  class MultiCoreSeries(NumberSeries):
118      chunk_size = 1_00_000  # how many numbers a worker handles at a time
119      max_workers = None      # None = one worker per CPU core
120
121      def parts(self):
122          stop = self.last_number + 1
123          starts = range(1, stop, self.chunk_size)
124          ends = [min(start + self.chunk_size, stop) for start in starts]
125
126          # a set keeps each id only once
127          worker_ids = set()
128          with ProcessPoolExecutor(max_workers=self.max_workers) as pool:
129              for worker_id, part in pool.map(self.numbers_with_worker_id, starts, ends):
130                  worker_ids.add(worker_id)
131                  yield part
132          self.workers_used = len(worker_ids)
133
134      # Runs in a worker: returns the id of the worker's process together with the numbers
135      def numbers_with_worker_id(self, start : int, end : int):
136          return os.getpid(), self.numbers_between(start, end)
```

This is **not** used when you choose the GPU. It is here so that you can compare the two.

- **Line 118:** `1_00_000` is 1 lakh. CPU chunks are much smaller than GPU chunks.
- **Lines 122 to 124:** the starts and ends of all chunks.
- **Line 128:** starts a team of worker **processes**. Processes, not threads, because Python normally lets only one thread run Python code at a time.
- **Line 129:** `pool.map` gives every worker one chunk. The results come back in the right order. Each one is a pair: worker id and numbers.
- **Line 130:** a `set` keeps every id once.
- **Line 131:** passes the part to `execute()`.
- **Line 132:** how many different workers really did something.
- **Lines 135 and 136:** this runs inside the worker. `os.getpid()` is the id of its process.

| | CPU way | GPU way |
|---|---|---|
| Chunk size | 1 lakh | 40 crore |
| Chunks at the same time | up to 16 | 1 |
| Where is the parallel work? | **between** chunks | **inside** a chunk |
| Where are the flags? | RAM | VRAM |

---

## 8. number_series.py

[Open the file](../../calculator/operations/number_series.py). Its job: the maths.

### 8.1 The setup, lines 13 to 26

```python
 13  # the GPU gets one command for each of these primes, all bigger primes share one command
 14  PRIMES_ONE_BY_ONE = 1_000
 15
 16  #Prime numbers class that calcualtes the prime numbers series
 17  @register_operation("p")
 18  class PrimeNumberSeries(MultiCoreSeries):
 19      series_name = "Prime numbers"
 20      def __init__(self, num1):
 21          super().__init__(num1)
 22          # every worker needs the primes up to the square root of the last number
 23          self.small_primes = [num for num in range(2, isqrt(self.last_number) + 1) if self.is_prime(num)]
 24
 25          # filled in by the first GPU chunk, stays None on the CPU
 26          self.multiples_kernel = None
```

- **Line 14:** the border between "big jobs" and "tiny jobs" (section 8.3).
- **Line 17:** puts this class into the registry under `"p"`.
- **Line 21:** runs the `__init__` of `NumberSeries`, which sets `self.last_number`.
- **Line 23:** a list of all primes up to the square root of the last number. `isqrt` is the square root without decimals. This runs on **one CPU core**, also when you choose the GPU.
- **Line 26:** a place for our own GPU program. It is created later, only if it is needed.

**Why only up to the square root?** If a number is not prime, it is `a * b`, and the smaller of the two is never above the square root. For numbers till 30, it is enough to know 2, 3 and 5.

| Last number | Small primes | Time for line 23 |
|---|---|---|
| 99,99,99,99,999 | 27,293 | 0.27 seconds |
| 9,99,99,99,99,999 | 2,27,647 | 7.7 seconds |

**`is_prime()`, lines 68 to 74:** tries all divisors up to the square root. If one divides without a rest (`% ... == 0`), the number is not prime. That is slow, but there are only few numbers to test.

### 8.2 The CPU version, lines 28 to 39

Read this first. The GPU version is the same idea.

```python
 28      def numbers_between(self, start : int, end : int) -> array:
 29          start = max(start, 2)  # 1 is not a prime number
 30          # one flag per number in this chunk: 1 = could be prime, 0 = crossed out
 31          flags = bytearray([1]) * (end - start)
 32          for p in self.small_primes:
 33              # first multiple of p in this chunk, never below p * p, so p itself is not crossed out
 34              first = max(p * p, (start + p - 1) // p * p)
 35              # cross out first, first + p, first + 2p, ... in one step
 36              positions = range(first - start, end - start, p)
 37              flags[first - start :: p] = bytes(len(positions))  # bytes(5) is five zeros
 38          # keep the numbers whose flag is still 1
 39          return array("Q", compress(range(start, end), flags))
```

This is the **sieve of Eratosthenes**: don't search for primes, cross out everything that isn't one.

- **Line 29:** never start below 2.
- **Line 31:** one byte per number, all set to 1.
- **Line 34:** where to start crossing out. `(start + p - 1) // p * p` rounds `start` **up** to the next multiple of `p`. Example: start = 100, p = 7: `106 // 7 = 15`, and `15 * 7 = 105`. Smaller multiples than `p * p` were already crossed out by smaller primes.
- **Line 36:** all positions that will be crossed out. It is only needed to count them.
- **Line 37:** `flags[a :: p]` means "from position a, every p-th one". They all become 0.
- **Line 39:** `compress` keeps the numbers whose flag is 1. `array("Q", ...)` is a compact list of 64-bit numbers.

### 8.3 The GPU version, lines 42 to 66

```python
 42      def gpu_numbers_between(self, start : int, end : int, xp):
 43          if end <= 2:
 44              return xp.arange(0)  # there is no prime number below 2
 45          if self.multiples_kernel is None:
 46              self.multiples_kernel = MultiplesKernel(self.small_primes[PRIMES_ONE_BY_ONE:], xp)
 47          # flag 0 is first_odd, flag 1 is first_odd + 2, flag 2 is first_odd + 4, ...
 48          first_odd = 1 if start <= 2 else start + 1 - start % 2
 49          flags = xp.ones((end - first_odd + 1) // 2, dtype=xp.bool_)
 50          # big jobs: one command per prime. [1: leaves out the 2, there are no even numbers to cross out
 51          for p in self.small_primes[1:PRIMES_ONE_BY_ONE]:
 52              first = max(p * p, (first_odd + p - 1) // p * p)
 53              if first % 2 == 0:
 54                  first += p  # an even multiple has no flag, the next multiple is odd
 55              # skip p when it has nothing to cross out in this chunk
 56              if first < end:
 57                  flags[(first - first_odd) // 2 :: p] = False
 58          # tiny jobs: one command for all the other primes together
 59          self.multiples_kernel.cross_out(flags, first_odd)
 60          # position -> number. *= and += change the array itself, so no second array is needed in VRAM
 61          numbers = xp.flatnonzero(flags)
 62          numbers *= 2
 63          numbers += first_odd
 64          if first_odd == 1:
 65              numbers[0] = 2  # 1 is not a prime number, and 2 has no flag: 2 takes the place of 1
 66          return numbers
```

**The trick with odd numbers.** Except for 2, no even number is prime. So we don't even store them. One flag stands for one **odd** number, and that halves memory and work:

```text
   position:   0   1   2   3   4   5   6   7   8   9  10  11  12  13  14
   number:     1   3   5   7   9  11  13  15  17  19  21  23  25  27  29

   position -> number:   number   = position * 2 + first_odd
   number -> position:   position = (number - first_odd) / 2
```

**Line by line:**

- **Lines 43 and 44:** below 2 there is no prime. `xp.arange(0)` is an empty array.
- **Lines 45 and 46:** only in the first chunk: create our own GPU program and give it all primes from number 1,000 on. Later chunks use it again.
- **Line 48:** the first odd number of the chunk. `start % 2` is 1 for odd and 0 for even numbers. So start = 101 gives 101, and start = 100 gives 101 too.
- **Line 49:** **reserves VRAM and fills it with `True`.** The size is the number of odd numbers from `first_odd` to `end`. For a full chunk that is 20 crore flags = 200 MB. They are created directly in VRAM. Nothing is copied from RAM.
- **Line 51:** the loop over the big jobs. `[1:1000]` leaves out the 2, because there are no even numbers to cross out. This is a normal Python loop on the CPU, and every round sends **one order** to the GPU.
- **Line 52:** the first multiple, just like in the CPU version.
- **Lines 53 and 54:** if that multiple is even, it has no flag. Adding `p` (which is odd) makes it odd.
- **Line 56:** nothing to cross out in this chunk? Then don't bother the GPU.
- **Line 57:** **the main GPU line.** `(first - first_odd) // 2` turns the number into a position. Then every `p`-th flag becomes `False`. All these positions are written by thousands of threads together.
- **Line 59:** all the remaining primes with one single order (section 9).
- **Line 61:** `flatnonzero` gives the **positions** that are still `True`.
- **Lines 62 and 63:** turn positions into numbers: times 2, plus `first_odd`. `*=` changes the array itself. `numbers = numbers * 2` would need a second big array for a moment.
- **Lines 64 and 65:** only in the first chunk. Position 0 stands for the number 1, which was never crossed out, but 1 is not a prime. And 2 is missing, because it is even. So we write 2 in the place of 1. That fixes both.
- **Line 66:** returns the CuPy array. The primes are still in VRAM.

**Why is the step still `p`, and not `p / 2`?** The odd multiples of 3 are 9, 15, 21, 27. They are 6 apart, that is `2 * p`. Because one position is worth 2 numbers, that is exactly `p` positions.

**A full example: primes till 30.** The small primes are 2, 3 and 5. This is the real output:

```text
   number:       1  3  5  7  9 11 13 15 17 19 21 23 25 27 29

   line 49:      1  1  1  1  1  1  1  1  1  1  1  1  1  1  1     all "could be prime"

   p = 3:  first = 9,   position (9 - 1) / 2 = 4,   flags[4::3] = False
                 1  1  1  1  0  1  1  0  1  1  0  1  1  0  1     9, 15, 21, 27 are out

   p = 5:  first = 25,  position (25 - 1) / 2 = 12, flags[12::5] = False
                 1  1  1  1  0  1  1  0  1  1  0  1  0  0  1     25 is out

   line 61:  positions   0  1  2  3  5  6  8  9 11 14
   line 62:  times 2     0  2  4  6 10 12 16 18 22 28
   line 63:  plus 1      1  3  5  7 11 13 17 19 23 29
   line 65:  1 -> 2      2  3  5  7 11 13 17 19 23 29            the answer
```

**How can `flatnonzero` run in parallel?** Every thread knows whether its own flag is `True`. But *where in the result* should it write? It has to know how many `True` flags are before it. The GPU solves this with a **running total** (also called prefix sum or scan):

```text
   flags:           1  1  0  1  0  0  1
   running total:   1  2  2  3  3  3  4       how many True flags up to here
                    |  |     |        |
   writes to place  0  1     2        3       running total - 1
```

After that, every thread knows its place, and all of them can write at once. The running total itself is also calculated in parallel, block by block. That is why CuPy needs three kernels for this one line.

**Why two groups of primes?** Every order costs Python and CuPy some time, about 7 microseconds in my measurement, no matter how small the job is.

```text
   a full chunk has 20 crore flags

   p = 3          crosses out about 6.7 crore flags     worth its own order
   p = 7,919      crosses out about 25,000 flags        still fine
   p = 3,16,223   crosses out about 630 flags           the order costs more than the work
```

Till 99,99,99,99,999 there are 26,293 of these bigger primes. As single orders they would take about 26,293 x 7 microseconds = 0.18 seconds per chunk, only for giving orders. One full chunk now takes about 0.21 seconds **in total**.

### 8.4 Fibonacci, lines 77 to 106

```python
 77  @register_operation("f")
 78  class FibonacciNumberSeries(NumberSeries):
 79      series_name = "Fibonacci numbers"
 80      # the whole series in one go, it is never longer than 94 numbers
 81      gpu_chunk_size = None
 82      gpu_numbers_at_once = 94
 83
 84      # start is not used: the series always has to be built from the beginning
 85      def numbers_between(self, start : int, end : int) -> list[int]:
 86          numbers = []
 87          current, following = 0, 1
 88          while current < end:
 89              numbers.append(current)
 90              current, following = following, current + following
 91          return numbers
 92
 93      # The GPU calculates all 94 numbers side by side with the "fast doubling" formulas:
 94      # F(2k) = F(k) * (2 * F(k+1) - F(k))   and   F(2k+1) = F(k)^2 + F(k+1)^2
 95      def gpu_numbers_between(self, start : int, end : int, xp):
 96          if end >= 2**64:
 97              raise ValueError("The GPU version works with 64-bit numbers. Choose a number below 2^64")
 98          n = xp.arange(94, dtype=xp.uint64)  # F(93) is the last one that fits in 64 bits
 99          current, following = xp.zeros_like(n), xp.ones_like(n)  # F(0) and F(1)
100          for bit in range(6, -1, -1):  # 93 needs 7 bits in binary
101              doubled = current * (2 * following - current)
102              doubled_next = current * current + following * following
103              is_odd = (n >> bit) & 1 == 1
104              current = xp.where(is_odd, doubled_next, doubled)
105              following = xp.where(is_odd, doubled + doubled_next, doubled_next)
106          return current[current < end]
```

**The CPU version, lines 85 to 91:** begin with 0 and 1. The next number is always the sum of the last two. Line 90 changes both variables at the same time.

This can't be parallel, because each number needs the one before it. So the GPU version uses other formulas, called **fast doubling**. They jump directly from place `k` to place `2k` or `2k + 1`:

```text
   F(2k)     = F(k) * (2 * F(k+1) - F(k))
   F(2k + 1) = F(k)^2 + F(k+1)^2
```

Now every Fibonacci number can be calculated on its own, and all 94 can run side by side.

- **Lines 96 and 97:** GPU numbers have a fixed size of 64 bits. Python numbers can grow without a limit, but these can't.
- **Line 98:** `n = [0, 1, 2, ..., 93]`: the places we want. `uint64` is a 64-bit number without a minus sign.
- **Line 99:** two arrays with 94 elements each. All places begin at `F(0) = 0` and `F(1) = 1`.
- **Line 100:** 7 rounds, from the highest binary digit (bit 6) to the lowest (bit 0).
- **Lines 101 and 102:** the two formulas, for all 94 places together.
- **Line 103:** `n >> bit` moves the binary digits to the right, `& 1` keeps only the last one. So this asks "is this binary digit of n a 1?", for all 94 places. The result is an array of `True` and `False`.
- **Lines 104 and 105:** `xp.where(question, yes, no)` picks per element. This is how you write `if` for a whole array. When the digit is 1, move one place further, to `2k + 1`.
- **Line 106:** `current < end` gives 94 times `True` or `False`. `current[...]` keeps only the elements with `True`.

Example for place 5, which is `101` in binary. The leading zeros change nothing, so we skip them:

| Digit | k before | k after | current = F(k) | following = F(k+1) |
|---|---|---|---|---|
| start | | 0 | 0 | 1 |
| 1 | 0 | 2 x 0 + 1 = 1 | 1 | 1 |
| 0 | 1 | 2 x 1 = 2 | 1 | 2 |
| 1 | 2 | 2 x 2 + 1 = 5 | **5** | 8 |

Honestly, for 94 numbers the GPU has no advantage. This version is a good exercise, not a speed-up.

---

## 9. multiples_kernel.py

[Open the file](../../calculator/gpu_processing/multiples_kernel.py). Its job: cross out the multiples of thousands of primes with **one** order.

CuPy has no ready-made function for this, so the program for the GPU is written by hand.

### 9.1 The C program, lines 3 to 18

For Python, this is only a text between `"""`. Python never runs it.

```python
  3  CROSS_OUT_CODE = """
  4  extern "C" __global__ void cross_out(const long long* primes, long long how_many_primes,
  5                                       long long start, long long how_many_flags, bool* flags) {
  6      long long my_number = (long long)blockIdx.x * blockDim.x + threadIdx.x;
  7      if (my_number >= how_many_primes) return;  // more threads than primes: nothing to do
  8
  9      long long p = primes[my_number];
 10      long long first = (start + p - 1) / p * p;  // first multiple of p in this chunk
 11      if (first < p * p) first = p * p;
 12      if (first % 2 == 0) first += p;  // an even multiple has no flag, the next multiple is odd
 13
 14      for (long long position = (first - start) / 2; position < how_many_flags; position += p) {
 15          flags[position] = false;
 16      }
 17  }
 18  """
```

**Lines 4 and 5, the head of the function:**

| Part | Meaning |
|---|---|
| `extern "C"` | Keep the name `cross_out` as it is, so that CuPy can find it |
| `__global__` | This function runs on the GPU and is started from the CPU side |
| `void` | It returns nothing. It changes `flags` directly |
| `const long long* primes` | The **address** of a list of 64-bit numbers in VRAM. `const` = read only |
| `long long how_many_primes` | A normal 64-bit number |
| `bool* flags` | The address of the flags in VRAM |

A `*` after a type means "address of". C doesn't know how long a list is. That is why the lengths are passed as extra numbers.

**Line 6, "who am I?":** the most important line. All threads run the same program, so each one must find out which job is its own. Threads are started in blocks of 128:

```text
   blockIdx.x  = number of my block             0, 1, 2, ...
   blockDim.x  = threads per block              128
   threadIdx.x = my place inside my block       0 ... 127

   block 0:   threads   0 ... 127    ->  my_number   0 ... 127
   block 1:   threads   0 ... 127    ->  my_number 128 ... 255
   block 2:   thread    5            ->  my_number = 2 * 128 + 5 = 261
```

`(long long)` makes the calculation use 64 bits.

- **Line 7:** blocks are always full, so there can be more threads than primes. The extra ones stop here. Without this line, they would read memory behind the end of the list.
- **Line 9:** take **my** prime from the list.
- **Lines 10 to 12:** the same three steps as in Python: round up to a multiple, not below `p * p`, and make it odd. In C, `/` between whole numbers cuts off the decimals, like `//` in Python.
- **Line 14:** a C loop has three parts: `start; continue while; after each round`. So: begin at the first position, stop at the end of the flags, jump `p` positions each time.
- **Line 15:** cross out. This writes directly into VRAM.

**Example.** The chunk begins at 101, with these ten flags. (The real list only has primes from 7,927 on, but small ones are easier to draw.)

```text
   position:   0    1    2    3    4    5    6    7    8    9
   number:   101  103  105  107  109  111  113  115  117  119

   thread 0, p = 3:  round up -> 102, even -> 105   position 2, 5, 8
   thread 1, p = 5:  round up -> 105                position 2, 7
   thread 2, p = 7:  round up -> 105                position 2, 9
```

All three threads write to position 2, maybe at the same moment. Usually that is dangerous (a **race condition**). Here it is harmless, because all of them write the same value, `false`. The order doesn't matter.

### 9.2 The Python part, lines 20 to 36

```python
 20  THREADS_PER_BLOCK = 128  # the GPU starts its threads in groups, called blocks
 21
 22
 23  # Crosses out the multiples of many primes with one single command
 24  class MultiplesKernel():
 25      def __init__(self, primes : list[int], xp):
 26          self.primes = xp.array(primes, dtype=xp.int64)  # copied to VRAM once, used for every chunk
 27          self.kernel = xp.RawKernel(CROSS_OUT_CODE, "cross_out")
 28
 29      # start is the number that belongs to flag 0
 30      def cross_out(self, flags, start : int):
 31          how_many_primes = len(self.primes)
 32          if how_many_primes == 0:
 33              return
 34          blocks = (how_many_primes + THREADS_PER_BLOCK - 1) // THREADS_PER_BLOCK  # rounded up
 35          arguments = (self.primes, how_many_primes, start, len(flags), flags)
 36          self.kernel((blocks,), (THREADS_PER_BLOCK,), arguments)
```

- **Line 26:** **copies the primes from RAM to VRAM.** The type must be `int64`, because the C program expects `long long`. If the types don't match, C reads nonsense without any error message.
- **Line 27:** connects the C text with the function name. Nothing is compiled yet. That happens at the first call.
- **Line 31:** the number of primes.
- **Lines 32 and 33:** nothing to do. This is the case for every last number below 6,28,37,329, which is 7,927 x 7,927. Up to there, the first 1,000 primes are enough and your C program never runs.
- **Line 34:** how many blocks? Adding 127 before dividing rounds up. For 26,293 primes: `26,420 // 128 = 206` blocks.
- **Line 35:** the arguments, in **exactly the same order** as in lines 4 and 5 of the C program:

```text
   Python:   self.primes     how_many_primes   start       len(flags)       flags
                  |                 |            |              |              |
   C:        long long*        long long     long long      long long        bool*
             (address)         (number)      (number)       (number)       (address)
```

- **Line 36:** **start!** The first value is the number of blocks, the second the threads per block. They have a comma, `(blocks,)`, because CuPy expects tuples: a kernel can also have two or three dimensions.

206 blocks x 128 = 26,368 threads. 26,293 of them have a prime, and 75 stop in line 7.

Your GPU has only 3,072 cores, but that doesn't mean that the other threads have to wait outside. The cores sit in 24 groups of 128, and each group can hold up to 1,536 threads. Together that is room for 36,864 threads, so all 26,368 are **loaded at the same time**. The cores switch between them: when some threads wait for memory, the cores work on others.

Only if there are more threads than fit, the remaining blocks wait until a loaded block is finished. In both cases, you don't have to organise anything.

### 9.3 The two ways, side by side

| | `flags[...::p] = False` | `MultiplesKernel` |
|---|---|---|
| Who wrote the GPU program? | CuPy | You |
| One order handles | one prime | all primes from the 1,000th on |
| One thread handles | a few **flags** of this prime | **all** multiples of its own prime |
| Good for | small primes with crores of multiples | big primes with few multiples |

Why not use the kernel for all primes? The thread with p = 3 would have to cross out 6.7 crore flags alone, while the others have finished long ago.

---

## 10. vram_monitor.py

[Open the file](../../calculator/gpu_processing/vram_monitor.py). Its job: measure the average VRAM while the calculation runs.

The problem: the main program is busy with the calculation. So a second **thread** looks at the memory every 10 milliseconds.

```python
  9  class VramMonitor():
 10      # read_vram is a function that returns the VRAM used right now, in bytes
 11      def __init__(self, read_vram : Callable[[], int]):
 12          self.read_vram = read_vram
 13          self.readings = []
 14          self.stop_signal = Event()
 15          self.thread = Thread(target=self.take_readings, daemon=True)
 16
 17      # runs when the "with" block starts
 18      def __enter__(self):
 19          self.thread.start()
 20          return self
 21
 22      # runs when the "with" block ends, also when it ends with an error
 23      def __exit__(self, *error_details):
 24          self.stop_signal.set()
 25          self.thread.join()
 26          # a very fast calculation can end before the first reading, so there is always this last one
 27          self.readings.append(self.read_vram())
 28
 29      def take_readings(self):
 30          # wait() returns False after the 10 milliseconds, and True once the stop signal is set
 31          while not self.stop_signal.wait(SECONDS_BETWEEN_READINGS):
 32              self.readings.append(self.read_vram())
 33
 34      def average_bytes(self) -> float:
 35          return sum(self.readings) / len(self.readings)
```

- **Line 11:** `Callable[[], int]` means: a function without arguments that returns a whole number. Here it is `gpu.vram_in_use`. This file doesn't know anything about GPUs. It only calls the function it was given.
- **Line 13:** the list for the measurements.
- **Line 14:** an `Event` is a flag that two threads can see. It starts as "not set".
- **Line 15:** prepares the thread, but doesn't start it. `daemon=True` means: this thread must not keep the program alive.
- **Lines 18 to 20:** `__enter__` runs at the start of the `with` block. What it returns becomes the name after `as`.
- **Lines 23 to 27:** `__exit__` runs at the end, even after an error. `set()` gives the stop signal, `join()` waits until the thread has finished, and line 27 takes one last measurement. So the list is never empty.
- **Lines 29 to 32:** the work of the second thread. `wait(0.01)` waits 10 milliseconds. It returns `False` if nothing happened, and `True` as soon as the stop signal comes. `while not` turns that around: continue as long as there is no signal.
- **Lines 34 and 35:** sum divided by number = average.

```text
   main thread:     __enter__ |==== chunk 1 ====|==== chunk 2 ====| __exit__
   second thread:             x  x  x  x  x  x  x  x  x  x  x  x  x  stop
                              each x = one measurement
```

This is a thread on the **CPU**. It has nothing to do with the GPU threads in section 9.

---

## 11. operation_history_maintainer.py

[Open the file](../../calculator/operation_history_maintainer/operation_history_maintainer.py). Its job: write the result to a file. It doesn't use the GPU, it only reports about it.

### 11.1 What is written, lines 12 to 42

```python
 12  HISTORY_DIR = Path(__file__).resolve().parent.parent / "history"
 13
 14
 15  # This class adds every successful operation to history/history_<date>.md
 16  class OperationHistoryMaintainer():
 17      # for + - * /
 18      def save_arithmetic(self, num1 : float, operator : str, num2 : float, result : float) -> ClassMethodOutput:
 19          return self.write_lines([f"{num1} {operator} {num2} = {result}"])
 20
 21      # for prime numbers, and any other number series you add later
 22      # gpu_usage is None when the CPU was used
 23      def save_number_series(self, series_name : str, last_number : int, result : list[int] | str, seconds_taken : float, workers_used : int, gpu_usage : GpuUsage | None = None) -> ClassMethodOutput:
 24          formatted_last_number = NumberFormatter(number=last_number)
 25          name = series_name.lower()
 26          time_taken = f"Time taken to calculate {name} = {self.format_duration(seconds_taken)}"
 27          if gpu_usage:
 28              usage = f"{self.describe_gpu(gpu_usage)}, {time_taken}"
 29          else:
 30              cpu_counter = CpuCounter(workers = workers_used)
 31              usage = f"{time_taken}, CPU threads used = {cpu_counter.threads_used()}, CPU cores used = {cpu_counter.cores_used()}"
 32          return self.write_lines([
 33              f"The {name} till {formatted_last_number.indian_number_format()} = {result}",
 34              usage,
 35          ])
 36
 37      def describe_gpu(self, gpu_usage : GpuUsage) -> str:
 38          cores = "unknown"
 39          if gpu_usage.cores_used is not None:
 40              cores = NumberFormatter(number=gpu_usage.cores_used).indian_number_format()
 41          average_vram = self.format_memory(gpu_usage.average_vram_bytes)
 42          return f"GPU used = {gpu_usage.name}, GPU cores used = {cores}, Average VRAM used = {average_vram}"
```

- **Line 12:** `__file__` is the path of this file. `.parent.parent` goes two folders up, to `calculator`, and `/ "history"` adds the folder name. So it works no matter where you start the program.
- **Lines 18 and 19:** `+ - * /` need only one line.
- **Line 23:** `gpu_usage : GpuUsage | None = None` means: a `GpuUsage` box or nothing, and nothing is the default.
- **Lines 24 to 26:** prepare the texts.
- **Line 27:** is there a `gpu_usage`? It was filled in `gpu_parts()`, so this means "was the GPU used?".
- **Line 28:** GPU: name, cores, VRAM and time.
- **Lines 30 and 31:** CPU: time, threads and cores.
- **Lines 32 to 35:** two lines go to the file: the result and the usage.
- **Lines 37 to 42:** builds the GPU text. If the number of cores is not known, it says `unknown`.

### 11.2 Writing and formatting, lines 44 to 76

```python
 44      def write_lines(self, lines : list[str]) -> ClassMethodOutput:
 45          try:
 46              now = datetime.now()
 47              timestamp = now.strftime("[%Y-%m-%d : %H:%M:%S]")
 48              history_file = HISTORY_DIR / f"history_{now:%Y-%m-%d}.md"
 49
 50              HISTORY_DIR.mkdir(exist_ok=True)
 51              # "a" (append) adds to the end of the file, and creates the file if it doesn't exist
 52              with history_file.open("a", encoding="utf-8") as file:
 53                  for line in lines:
 54                      # two spaces at the end are a line break in markdown,
 55                      # without them a markdown viewer joins all entries into one paragraph
 56                      file.write(f"{timestamp} = {line}  \n")
 57              return ClassMethodOutput(operation_performed="history saved")
 58          except Exception as e:
 59              return ClassMethodOutput(error_message = str(e), status=False)
 60
 61      # above 999 MB the number is shown in GB
 62      def format_memory(self, number_of_bytes : float) -> str:
 63          megabytes = number_of_bytes / 1_000_000
 64          if megabytes > 999:
 65              return f"{megabytes / 1_000:.2f} GB"
 66          if megabytes < 1:
 67              return "less than 1 MB"
 68          return f"{megabytes:.0f} MB"
 69
 70      def format_duration(self, seconds : float) -> str:
 71          if seconds < 0.001:
 72              return f"{seconds * 1_000_000:.0f} microseconds"
 73          if seconds < 60:
 74              return f"{seconds:.3f} seconds"
 75          minutes, remaining_seconds = divmod(round(seconds), 60)
 76          return f"{minutes} min {remaining_seconds} seconds"
```

- **Lines 46 to 48:** the current time, once for the line and once for the file name. Every day gets its own file.
- **Line 50:** creates the folder. `exist_ok=True`: no error if it is already there.
- **Line 52:** `"a"` = append, so old entries stay. `with` closes the file at the end, even after an error.
- **Lines 53 to 56:** writes the lines. The two spaces before `\n` are a line break in Markdown.
- **Lines 57 to 59:** report success or the error. An error here never stops the program.
- **Lines 62 to 68:** bytes to MB or GB. `:.2f` = two decimals, `:.0f` = no decimals.
- **Lines 70 to 76:** seconds to a readable text. `divmod(588, 60)` gives `(9, 48)`, so 9 min 48 seconds.

---

## 12. One full run, from key press to history file

You type `p`, `2`, `99999999999` (99,99,99,99,999).

| Step | File | What happens | Where |
|---|---|---|---|
| 1 | `main.py` 89 | `check()` wakes up CUDA and tests the GPU | CPU + GPU |
| 2 | `take_user_input.py` 11 | You type `p`, the registry gives `PrimeNumberSeries` | CPU |
| 3 | `take_processor_choice.py` 18 to 21 | You type `2`. Is there a GPU version? Does the GPU work? | CPU + GPU |
| 4 | `take_user_input.py` 24 | You type the number | CPU |
| 5 | `main.py` 49 | The stopwatch starts | CPU |
| 6 | `number_series.py` 23 | Finds the 27,293 small primes, 0.27 seconds | CPU |
| 7 | `main.py` 54 | `processor = "gpu"` | CPU |
| 8 | `series_base.py` 92 | `execute()` chooses `gpu_parts()` | CPU |
| 9 | `series_base.py` 67 | Plans 250 chunks of 40 crore numbers | CPU |
| 10 | `series_base.py` 68 | The VRAM monitor starts | CPU |
| 11 | `multiples_kernel.py` 26 | Only once: 26,293 primes are copied to VRAM | RAM -> VRAM |
| **12** | `number_series.py` 49 | **For each chunk:** 200 MB of flags are created | GPU |
| **13** | `number_series.py` 57 | 999 orders: cross out the multiples of 3 ... 7,919 | GPU |
| **14** | `multiples_kernel.py` 36 | 1 order: 26,293 threads cross out the rest | GPU |
| **15** | `number_series.py` 61 to 63 | Flags -> positions -> prime numbers | GPU |
| **16** | `series_base.py` 96 and 97 | Counts, and copies **one** number to RAM | VRAM -> RAM |
| 17 | `series_base.py` 76 | Fills `gpu_usage` | CPU |
| 18 | `main.py` 64 | The stopwatch stops | CPU |
| 19 | `operation_history_maintainer.py` 52 | Writes two lines to the file | CPU |

Steps 12 to 16 are repeated 250 times. Your history file shows 53.6 seconds for this run:

```text
[2026-12-31 : 20:15:47] = The prime numbers till 99,99,99,99,999 = 4,11,80,54,813 numbers, the last one is 99,99,99,99,977
[2026-12-31 : 20:15:47] = GPU used = NVIDIA GeForce RTX 4060 Laptop GPU, GPU cores used = 3,072, Average VRAM used = 529 MB, Time taken to calculate prime numbers = 53.647 seconds
```

**What travels between RAM and VRAM?** Almost nothing. The primes would be about 33 GB, but they never leave the GPU:

```text
   RAM -> VRAM:   26,293 small primes, once              about 0.2 MB
   VRAM -> RAM:   the last prime of each chunk           250 numbers, plus a few small answers for CuPy
```

---

## 13. Things that are easy to misunderstand

- **"GPU cores used = 3,072" is not a measurement.** It is calculated: the smaller of "numbers per chunk" and "cores of the GPU". To see how busy the GPU really is, use `nvtop` or `nvidia-smi` during a run.
- **"Average VRAM" is a measurement**, but it includes VRAM that CuPy only keeps for later.
- **The word "thread" has two meanings here.** A CPU thread (the VRAM monitor) is expensive, and you have a few of them. A GPU thread (the kernel) is very cheap, and you start 26,368 at once.
- **`xp` is not a special Python word.** It is a normal variable that holds the CuPy module.
- **Choosing the GPU doesn't turn the CPU off.** The CPU finds the small primes, runs the loop and gives the orders.
- **For small numbers the GPU doesn't help.** Giving the orders costs more than the work. Best of three runs on your laptop, prime numbers:

| Till | CPU way | GPU way |
|---|---|---|
| 1,00,000 | 0.007 seconds | 0.009 seconds |
| 1,00,00,000 | 0.037 seconds | 0.010 seconds |
| 1,00,00,00,000 | 3.3 seconds | 0.96 seconds |

- **CuPy is not in `requirements.txt`.** On a new computer, you have to install it separately: `pip install "cupy-cuda13x[ctk]"`. Without it, the calculator still works, but only on the CPU.

### Try it yourself

Run this in the `calculator` folder, with the virtual environment active. It shows the flags of the example in section 8.3:

```python
import cupy as cp

flags = cp.ones(15, dtype=cp.bool_)
print(type(flags), hex(flags.data.ptr))   # the address in VRAM

flags[4::3] = False                       # p = 3
print(flags.astype(int))
flags[12::5] = False                      # p = 5
print(flags.astype(int))

numbers = cp.flatnonzero(flags)
numbers *= 2
numbers += 1
numbers[0] = 2
print(numbers)                            # the primes till 30
```

To read the C programs that CuPy writes for you, start Python like this. The `.cu` files in the new folder are normal text:

```bash
CUPY_CACHE_DIR=/tmp/my_kernels CUPY_CACHE_SAVE_CUDA_SOURCE=1 python
```

---

## 14. Word list

| Word | Meaning |
|---|---|
| **Block** | A group of GPU threads that start together, here 128 |
| **Chunk** | A piece of the big range, here 40 crore numbers |
| **Compile** | Translate C text to machine code |
| **CUDA** | NVIDIA's system for calculations on the GPU |
| **CuPy** | Python library with arrays that live in VRAM |
| **Driver** | The software that lets Linux talk to the GPU |
| **Flag** | One `True` or `False`: "could this number be prime?" |
| **Generator** | A method with `yield`: gives one value, then pauses |
| **Kernel** | A small program that runs on the GPU |
| **Memory pool** | VRAM that CuPy keeps to use again |
| **NVML** | NVIDIA's library for information about the GPU |
| **NVRTC** | NVIDIA's compiler for kernels |
| **Race condition** | Several threads write to the same place at the same time |
| **Sieve** | Method to find primes by crossing out all other numbers |
| **Stream** | The queue of orders for the GPU |
| **VRAM** | The GPU's own memory |
