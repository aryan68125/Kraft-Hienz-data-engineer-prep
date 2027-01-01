# Can I see how many GPU cores are working?

Researched on 31 December 2026 for the calculator, on an RTX 4060 Laptop GPU (Ada generation) with Linux.

**Short answer:** not as a live number on this GPU. No ready-made tool shows it. The closest you can get is to record a few seconds with NVIDIA's profiler, Nsight Systems, and look at the result afterwards.

## What the calculator uses

The 3,072 cores sit in 24 groups of 128. NVIDIA calls such a group an **SM** (streaming multiprocessor).

For a test, every thread in a copy of the `cross_out` kernel wrote down its group. The run had 26,293 primes:

| Question | Result |
|---|---|
| How many groups were used? | All 24 |
| How many threads did each group get? | More than 1,000 |
| Were all threads loaded at the same time? | Yes |

The last result fits NVIDIA's limits. A group on an Ada GPU can hold 1,536 threads, so 24 groups can hold 36,864. The kernel starts 26,368 (206 blocks of 128).

So "GPU cores used = 3,072" in the history file is calculated, not measured, but for big prime runs it is plausible: there is work for every core. It doesn't mean that all cores calculate at every moment, because they often wait for memory.

## What each tool can show

| Tool | Live? | What you see |
|---|---|---|
| `nvtop`, `nvidia-smi` | Yes | If the GPU is busy and how much power it draws, but not the cores |
| `nvidia-smi dmon --gpm-metrics 2` | Yes | Share of active groups, but only on Hopper or newer GPUs. On this Ada GPU it only prints `-` |
| Nsight Systems | No, it records first | Share of active groups ("SMs Active"). Supports this GPU, but needs `sudo` and has to be installed |
| CUPTI | Possible | The same kind of counters. You write your own tool, for example in Python with `cupti-python`, and run it with admin rights. See [step 10 of the GPU monitor guide](../../gpu_monitor_gui_guide.md#step-10-optional-an-experiment-with-the-real-counters) |

## How to read "SMs Active"

These counters count **groups**, not single cores. 75% means that about 18 of the 24 groups were active. Those groups have 2,304 cores, but not all of them have to be calculating: a group already counts as active when only 32 threads are loaded in it.

## What to use

- **Every day:** `nvtop`. Watch the GPU % and the watts.
- **To see the groups once:** Nsight Systems.

## Sources

- [Nsight Systems user guide](https://docs.nvidia.com/nsight-systems/UserGuide/index.html)
- [CUPTI guide](https://docs.nvidia.com/cupti/main/main.html)
- [NVML GPM functions](https://docs.nvidia.com/deploy/nvml-api/api/group__nvmlGpmFunctions.html)
- [GPU profiling permissions](https://docs.nvidia.com/ccluster/resources/gpu-profiling)
- [CUDA limits per GPU generation](https://docs.nvidia.com/cuda/cuda-programming-guide/05-appendices/compute-capabilities.html) (Ada is 8.9)

How the kernel itself works: [How the GPU code works, section 9](../../explianation/how_the_gpu_code_works.md#9-multiples_kernelpy)
