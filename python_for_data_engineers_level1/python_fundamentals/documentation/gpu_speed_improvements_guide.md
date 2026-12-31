# Making the GPU version faster

A step-by-step guide for the calculator project. You type the code, this guide explains it.

It continues where [cpu_or_gpu_processing_guide.md](cpu_or_gpu_processing_guide.md) stops.

## 1. The short answer

**Can the bouncing be fixed? Yes.** The GPU waits because Python sends it too many tiny commands. We make two changes:

1. **Batching:** all the tiny jobs go to the GPU as one command.
2. **Odd numbers only:** we stop storing and crossing out even numbers.

**Is it worth it?** These are measurements from your laptop (GeForce RTX 4060), for prime numbers till 1 lakh crore (9,99,99,99,99,999):

| Version | Time (estimated) | GPU busy |
|---|---|---|
| Today | 31 minutes | 70% |
| After step 2: batching | 20 minutes | 95 to 100% |
| After step 3: odd numbers only | **9 min 40 seconds** | 95 to 100% |

```text
   today      |###############################  31 minutes
   batching   |####################             20 minutes
   odd only   |##########                        9 min 40 seconds
```

The times are estimated from a smaller piece of the range. For 99,99,99,99,999 the same method says 2 min 7 seconds, and your history file says 2 min 5 seconds. So the estimate is good.

**And using 7 GB of VRAM?** Bigger chunks help today's code, because they also mean fewer commands. After batching they don't help any more. Step 4 shows how to fill the VRAM if you still want it.

### What is in this guide

1. [The short answer](#1-the-short-answer)
2. [The concepts: commands, kernels, threads](#2-the-concepts)
3. [Why the GPU waits today](#3-why-the-gpu-waits-today)
4. [The design: what we change and why](#4-the-design)
5. [Step 0: before you start](#5-step-0-before-you-start)
6. [Steps 1 to 4: write the code](#6-write-the-code)
7. [How the calculations work, with drawings](#7-how-the-calculations-work)
8. [Final test](#8-final-test)
9. [Common problems](#9-common-problems)
10. [What you learned](#10-what-you-learned)

---

## 2. The concepts

### 2.1 A command has a fixed price

Think again of the hall with 3,000 school children. One teacher, Python, gives the orders through a microphone.

- "Everybody: cross out every 2nd number!" The children are busy for a while.
- "Cross out these 400 numbers!" The children finish before the teacher has taken the next breath.

Speaking takes the same time for both orders. With thousands of tiny orders, the hall waits for the teacher.

```text
   big jobs:    [say][======= work =======][say][======= work =======]     hall is busy
   tiny jobs:   [say][w]......[say][w]......[say][w]......[say][w]....     hall waits
```

### 2.2 Batching

**Batching** means: put many small jobs into one order. The teacher hands out a list and says once: "Child 1 takes the first line, child 2 takes the second line, and so on."

```text
   before:   [say][w]......[say][w]......[say][w]......
   after:    [say][w w w w w w w w w w w w w w w w w w]
```

### 2.3 Kernel, thread and block

CuPy has no ready-made function for our list of jobs, so we write one ourselves.

| Word | Meaning | In our code |
|---|---|---|
| **Kernel** | A small program that runs on the GPU | "Cross out all multiples of my prime" |
| **Thread** | One run of the kernel | One child, with one prime number |
| **Block** | A group of threads that start together | 128 threads |

A kernel is written in C, because a GPU can't run Python. Ours is only a few lines long.

---

## 3. Why the GPU waits today

This loop in `operations/number_series.py` sends one command for every small prime:

```text
   for p in self.small_primes:            one chunk = 40 crore numbers

      p = 2          ->  cross out 20 crore positions     big job
      p = 3          ->  cross out 13 crore positions     big job
      ...
      p = 9,99,983   ->  cross out 400 positions          tiny job
```

Till 1 lakh crore there are 78,498 small primes, so there are 78,498 commands **per chunk**. The first 100 commands do 73% of the crossing out. Almost all the others are tiny.

This is the bouncing that you saw in `nvtop`:

```text
 GPU %
 100 |#########                      #########
     |         ##                             ##
  50 |           ## # ## #  # ## # ##           ## # ## #  # ##
     +-----------------------------------------------------------> time
      big jobs    tiny jobs          big jobs    tiny jobs
      |------------ chunk 1 --------|------------ chunk 2 -----
```

The numbers don't come from the system memory. The flags are created directly in VRAM. The GPU is missing **commands**, not data.

---

## 4. The design

We split the small primes into two groups:

```text
                       self.small_primes  (78,498 primes)
                      /                                  \
        the first 1,000                                  all the others
        2, 3, 5, ... 7,919                               7,927 ... 9,99,983
              |                                                |
        big jobs                                         tiny jobs
        one command per prime                            ONE command for all of them
        all cores share one prime                        every thread takes its own prime
              |                                                |
        flags[...::p] = False                            MultiplesKernel.cross_out()   <- new
```

**Why not put all primes into the kernel?** Then a single thread would have to cross out all 20 crore multiples of 2, while the others have finished long ago. A big job should be shared by all cores.

Commands per chunk, till 1 lakh crore:

| | One by one | Batched | Together |
|---|---|---|---|
| Today | 78,498 | 0 | 78,498 |
| After step 2 | 1,000 | 1 | **1,001** |

### Which files do we touch?

```text
calculator/
|-- gpu_processing/
|   |-- gpu_device.py                           no change
|   |-- vram_monitor.py                         no change
|   `-- multiples_kernel.py                     NEW     the program for the GPU
`-- operations/
    `-- number_series.py                        CHANGE  only PrimeNumberSeries
```

The menu, the history, Fibonacci and the CPU version don't change.

---

## 5. Step 0: before you start

**1. Save your current version** with a git commit. Then you can always go back.

**2. Write down the "before" time.** Start `python main.py`, choose `p`, then `2`, then `99999999999`. It takes about 2 minutes, and the time is saved in your history file.

**3. Close other calculator windows.** An open calculator keeps about 1 GB of VRAM, even when it only shows the menu.

---

## 6. Write the code

Run all test commands from the `calculator` folder, with the virtual environment active. Follow the order of the steps: the program keeps working after every step.

### Step 1: `gpu_processing/multiples_kernel.py` (new file)

**Goal:** a class that crosses out the multiples of many primes with one command.

```python
# This text is a small program for the GPU. It is written in C, because a GPU can't run Python.
# Every GPU thread runs it once, and every thread takes care of one prime number.
CROSS_OUT_CODE = """
extern "C" __global__ void cross_out(const long long* primes, long long how_many_primes,
                                     long long start, long long how_many_flags, bool* flags) {
    long long my_number = (long long)blockIdx.x * blockDim.x + threadIdx.x;
    if (my_number >= how_many_primes) return;  // more threads than primes: nothing to do

    long long p = primes[my_number];
    long long first = (start + p - 1) / p * p;  // first multiple of p in this chunk
    if (first < p * p) first = p * p;

    for (long long position = first - start; position < how_many_flags; position += p) {
        flags[position] = false;
    }
}
"""

THREADS_PER_BLOCK = 128  # the GPU starts its threads in groups, called blocks


# Crosses out the multiples of many primes with one single command
class MultiplesKernel():
    def __init__(self, primes : list[int], xp):
        self.primes = xp.array(primes, dtype=xp.int64)  # copied to VRAM once, used for every chunk
        self.kernel = xp.RawKernel(CROSS_OUT_CODE, "cross_out")

    # start is the number that belongs to flag 0
    def cross_out(self, flags, start : int):
        how_many_primes = len(self.primes)
        if how_many_primes == 0:
            return
        blocks = (how_many_primes + THREADS_PER_BLOCK - 1) // THREADS_PER_BLOCK  # rounded up
        arguments = (self.primes, how_many_primes, start, len(flags), flags)
        self.kernel((blocks,), (THREADS_PER_BLOCK,), arguments)
```

**How it works**

The C code is the same idea as your Python loop:

| C on the GPU | Python | Meaning |
|---|---|---|
| `my_number = blockIdx.x * blockDim.x + threadIdx.x` | the index in a `for` loop | which thread am I? |
| `p = primes[my_number]` | `p = small_primes[i]` | take my own prime |
| `(start + p - 1) / p * p` | `(start + p - 1) // p * p` | first multiple in the chunk |
| `for (...; position += p)` | `flags[first - start :: p] = False` | cross out every p-th flag |

- **`long long`** is a whole number with 64 bits. The normal `int` in C stops at about 214 crore, which is too small for us.
- **`xp.RawKernel(code, name)`** translates the C text for your GPU. CuPy stores the result, so later starts are faster.
- **`blocks`** is rounded up, so that every prime gets a thread. 77,498 primes need 606 blocks of 128, which is 77,568 threads. The last 70 threads find no prime and stop at `return`.
- **Can two threads cross out the same flag?** Yes, for example for a multiple of two different primes. That is no problem, because both write the same value: `false`.

**Test it**

```bash
python -c "
import cupy as xp
from gpu_processing.multiples_kernel import MultiplesKernel
flags = xp.ones(30, dtype=xp.bool_)
MultiplesKernel([3, 5], xp).cross_out(flags, 2)
print((xp.flatnonzero(flags) + 2).tolist())
"
```

This crosses out the multiples of 3 (from 9) and of 5 (from 25). Expected:

```text
[2, 3, 4, 5, 6, 7, 8, 10, 11, 13, 14, 16, 17, 19, 20, 22, 23, 26, 28, 29, 31]
```

---

### Step 2: `operations/number_series.py` (change)

**Goal:** send the big jobs one by one, and all the tiny jobs together.

**2a.** Add this below the other imports:

```python
from gpu_processing.multiples_kernel import MultiplesKernel

# the GPU gets one command for each of these primes, all bigger primes share one command
PRIMES_ONE_BY_ONE = 1_000
```

**2b.** In `PrimeNumberSeries`, add two lines at the end of `__init__`:

```python
        # filled in by the first GPU chunk, stays None on the CPU
        self.multiples_kernel = None
```

**2c.** In the same class, replace the method `gpu_numbers_between`:

```python
    # the same sieve, but the flags live in the GPU's memory
    def gpu_numbers_between(self, start : int, end : int, xp):
        if self.multiples_kernel is None:
            self.multiples_kernel = MultiplesKernel(self.small_primes[PRIMES_ONE_BY_ONE:], xp)
        start = max(start, 2)
        flags = xp.ones(end - start, dtype=xp.bool_)
        # big jobs: one command per prime
        for p in self.small_primes[:PRIMES_ONE_BY_ONE]:
            first = max(p * p, (start + p - 1) // p * p)
            # skip p when it has nothing to cross out in this chunk
            if first < end:
                flags[first - start :: p] = False
        # tiny jobs: one command for all the other primes together
        self.multiples_kernel.cross_out(flags, start)
        # flatnonzero gives the positions that are still True, + start turns them into numbers
        return xp.flatnonzero(flags) + start
```

**How it works**

- **`small_primes[:1000]`** is the first group, and **`small_primes[1000:]`** is the rest. Together they are the complete list.
- **Why is the kernel created here and not in `__init__`?** `__init__` also runs when the user chooses the CPU, and then there may be no GPU at all. Here it is created by the first chunk, and all later chunks use it again.
- **Why 1,000?** Values from 100 to 3,000 were tested on your GPU. The difference was less than 3%, so the exact number isn't important.

**Test it**

```bash
python -c "
from operations.number_series import PrimeNumberSeries
for last_number in (30, 1000, 99999999):
    answers = []
    for processor in ('cpu', 'gpu'):
        series = PrimeNumberSeries(num1=last_number)
        series.processor = processor
        answers.append(series.execute().result)
    print(last_number, 'same answer:', answers[0] == answers[1])
"
```

Expected: three times `same answer: True`.

> **Important:** always test with a number above 6,28,37,329. Below that, there are 1,000 small primes or fewer, so the new kernel has nothing to do. A mistake in it would stay hidden.

Now start `python main.py` and look at `nvtop` while it counts till a big number. The line should stay close to 100%.

---

### Step 3: odd numbers only (change two files)

**Goal:** give the GPU less work. 2 is the only even prime number, so flags for even numbers are a waste.

**3a. `gpu_processing/multiples_kernel.py`:** change the end of the C code:

```c
// before
    if (first < p * p) first = p * p;

    for (long long position = first - start; position < how_many_flags; position += p) {

// after
    if (first < p * p) first = p * p;
    if (first % 2 == 0) first += p;  // an even multiple has no flag, the next multiple is odd

    for (long long position = (first - start) / 2; position < how_many_flags; position += p) {
```

**3b. `operations/number_series.py`:** replace the method `gpu_numbers_between` again:

```python
    # the same sieve, but the flags live in the GPU's memory, and there are flags for odd numbers only
    def gpu_numbers_between(self, start : int, end : int, xp):
        if end <= 2:
            return xp.arange(0)  # there is no prime number below 2
        if self.multiples_kernel is None:
            self.multiples_kernel = MultiplesKernel(self.small_primes[PRIMES_ONE_BY_ONE:], xp)
        # flag 0 is first_odd, flag 1 is first_odd + 2, flag 2 is first_odd + 4, ...
        first_odd = 1 if start <= 2 else start + 1 - start % 2
        flags = xp.ones((end - first_odd + 1) // 2, dtype=xp.bool_)
        # big jobs: one command per prime. [1: leaves out the 2, there are no even numbers to cross out
        for p in self.small_primes[1:PRIMES_ONE_BY_ONE]:
            first = max(p * p, (first_odd + p - 1) // p * p)
            if first % 2 == 0:
                first += p  # an even multiple has no flag, the next multiple is odd
            # skip p when it has nothing to cross out in this chunk
            if first < end:
                flags[(first - first_odd) // 2 :: p] = False
        # tiny jobs: one command for all the other primes together
        self.multiples_kernel.cross_out(flags, first_odd)
        # position -> number. *= and += change the array itself, so no second array is needed in VRAM
        numbers = xp.flatnonzero(flags)
        numbers *= 2
        numbers += first_odd
        if first_odd == 1:
            numbers[0] = 2  # 1 is not a prime number, and 2 has no flag: 2 takes the place of 1
        return numbers
```

Do 3a and 3b together. With only one of them, the answers are wrong **without an error message**.

Section 7 explains the mathematics with drawings.

**Test it:** run the test of step 2 again. Expected: three times `same answer: True`.

> **Good to know:** the test of step 1 gives a different list now. That is correct, because one flag no longer means one number.

---

### Step 4: fill the VRAM (optional)

**Goal:** use most of the 8 GB. This does **not** make the program faster.

In `PrimeNumberSeries`, add one setting below `series_name`:

```python
    # 400 crore numbers at a time, this fills most of the 8 GB of VRAM
    gpu_chunk_size = 4_00_00_00_000
```

These chunk sizes were tested with the code from step 3:

| Chunk | VRAM of the calculation (peak) | Time till 1 lakh crore (estimated) |
|---|---|---|
| **40 crore** (without this step) | 0.5 GB | **9 min 40 seconds** |
| 250 crore | 3.1 GB | 10 min 20 seconds |
| 400 crore | 5.0 GB | 10 min 25 seconds |
| 500 crore | failed: out of memory | - |

- **Why isn't it faster?** After step 2 the GPU is already busy all the time. A bigger desk doesn't help when the children are already writing as fast as they can.
- **Why not all 8 GB?** Your desktop and VS Code also use about 1 GB. The test with 500 crore failed while a second calculator window was open.
- **Why in `PrimeNumberSeries` and not in `series_base.py`?** Other series need a different amount of memory per number. This way, the setting is only for prime numbers.

The recommendation is to **skip this step**. The rest of your VRAM stays free for other programs.

---

## 7. How the calculations work

### 7.1 One flag for two numbers

Before, every number had a flag. Now only odd numbers have one:

```text
   before    number      1   2   3   4   5   6   7   8   9  10  11  12  13  14  15
             position    -   0   1   2   3   4   5   6   7   8   9  10  11  12  13

   now       number      1       3       5       7       9      11      13      15
             position    0       1       2       3       4       5       6       7
```

Two small formulas translate between them:

```text
   position = (number - first_odd) / 2          (9 - 1) / 2   = 4
   number   = position * 2 + first_odd           4 * 2 + 1    = 9
```

### 7.2 Why is the step still p?

The multiples of 3 are 3, 6, 9, 12, 15, 18, 21. Every second one is even and has no flag. So we jump from one odd multiple to the next:

```text
   number      9   (12)   15   (18)   21   (24)   27        +6 = 2 * p each time
   position    4           7          10          13        +3 = p     each time
```

The number grows by `2 * p`. One position is worth 2 numbers, so the position grows by `p`.

### 7.3 Where do we start in a chunk?

The first multiple must be odd. If it is even, we add `p` once. Even + odd = odd, and every prime except 2 is odd.

```text
   first_odd = 101, p = 7

   (101 + 7 - 1) // 7 * 7  =  107 // 7 * 7  =  105      odd, we can start here
   position = (105 - 101) / 2 = 2

   first_odd = 107, p = 7

   (107 + 7 - 1) // 7 * 7  =  113 // 7 * 7  =  112      even, no flag
   112 + 7 = 119                                        odd, we can start here
   position = (119 - 107) / 2 = 6
```

### 7.4 What happens to 1 and 2?

1 is not a prime number, but nothing crosses it out. 2 is a prime number, but it has no flag. So we solve both problems with one line, `numbers[0] = 2`:

```text
   flags that are left    1   3   5   7   11   13  ...
                          |
   numbers[0] = 2         v
   result                 2   3   5   7   11   13  ...
```

This only happens in the very first chunk.

### 7.5 How much work do we save?

For one chunk of 40 crore numbers, till 1 lakh crore:

| | Today | Odd numbers only |
|---|---|---|
| Flags | 40 crore | 20 crore |
| Crossing out for `p = 2` | 20 crore | 0 |
| Crossing out in total | about 115 crore | about 48 crore |

That fits the measurement: step 3 makes the program about 2 times faster.

---

## 8. Final test

Start `python main.py`, choose `p` and then `2` for GPU. The answers must be the same as before.

| Till | Expected answer |
|---|---|
| 1 | `[]` |
| 2 | `[2]` |
| 30 | `[2, 3, 5, 7, 11, 13, 17, 19, 23, 29]` |
| 100000000 | `57,61,455 numbers, the last one is 9,99,99,989` |
| 99999999999 | `4,11,80,54,813 numbers, the last one is 99,99,99,99,977` |

Then compare the last time in your history file with the "before" time from step 0:

| Till 99,99,99,99,999 | Time |
|---|---|
| Before | 2 min 5 seconds |
| After step 3 | **54 seconds** |

One full run now looks like this:

```text
 main.py                   operation = PrimeNumberSeries(...)
        |                      -> prepares the small primes
        v
 series_base.py            gpu_parts() makes chunks of 40 crore
        |
        v
 number_series.py          gpu_numbers_between(start, end, xp)
        |
        |-- first chunk only:  copy the large primes to VRAM, create the kernel
        |-- create 20 crore flags, for odd numbers only
        |-- 999 commands:      p = 3, 5, 7, ... 7,919
        |-- 1 command:         all other primes together
        |-- flags -> numbers
        v
 series_base.py            counts them, remembers the last one, next chunk
```

---

## 9. Common problems

| What you see | Reason | Solution |
|---|---|---|
| Nothing is faster | The calculator was already running when you changed the code | Close it and start it again |
| `CompileException` | A typing mistake in the C text | Read the line number in the message. In C, every command ends with `;` |
| Wrong answers only above 6,28,37,329 | A mistake in the kernel, or only one of 3a and 3b was changed. Smaller numbers don't use the kernel | Compare the C code with step 1 and 3a, and check that 3b is done too |
| `Out of memory allocating ...` | The chunk is too big, or another calculator is open | Close the other window, or make `gpu_chunk_size` smaller |
| `nvtop` still shows a short dip | Between two chunks the GPU waits for a moment | Normal |
| Small jobs aren't faster | There are few tiny commands to save | Normal. Try 99,99,99,99,999 or more |

---

## 10. What you learned

- **100% busy is not the goal, less time is.** Batching removed the waiting. Skipping even numbers removed work, and that saved as much time again.
- **Every command has a fixed price.** Many tiny jobs belong in one command.
- **Batching** is used everywhere in data engineering: one `INSERT` with 1,000 rows is much faster than 1,000 `INSERT`s with one row.
- **A kernel** is a small program that thousands of GPU threads run at the same time.
- **More memory only helps when memory is the problem.** Measure first, then change.

**A question to think about:** we skip the multiples of 2. What if we also skipped the multiples of 3? How many flags would be left for every 6 numbers, and how would you translate a position into a number?

---

*How this was tested: the code in this guide was copied from this file into a separate copy of the calculator, step by step, with CuPy 14.3.0, Python 3.14.4 and NVIDIA driver 620 on this laptop. After step 2 and after step 3, CPU and GPU gave the same answers in 142 comparisons, for small and large numbers and for different chunk sizes. The run till 99,99,99,99,999 was measured completely. The times till 1 lakh crore are estimated from pieces of 400 to 1,000 crore numbers in the middle of the range. Your project's code was not changed.*
