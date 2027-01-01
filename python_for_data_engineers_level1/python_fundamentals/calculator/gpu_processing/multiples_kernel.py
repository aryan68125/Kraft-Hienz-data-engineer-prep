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
    if (first % 2 == 0) first += p;  // an even multiple has no flag, the next multiple is odd

    for (long long position = (first - start) / 2; position < how_many_flags; position += p) {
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