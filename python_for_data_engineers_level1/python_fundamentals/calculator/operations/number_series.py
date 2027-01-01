from data_models.operation_data_model import NumberSeriesDataModel
from data_models.output_data_model import ClassMethodOutput
from operations.operations_registry import register_operation
from math import isqrt

#imports related to multi-processing 
from array import array
from itertools import compress 
from multi_core_processing.series_base import MultiCoreSeries, NumberSeries

from gpu_processing.multiples_kernel import MultiplesKernel

# the GPU gets one command for each of these primes, all bigger primes share one command
PRIMES_ONE_BY_ONE = 1_000

#Prime numbers class that calcualtes the prime numbers series 
@register_operation("p")
class PrimeNumberSeries(MultiCoreSeries):
    series_name = "Prime numbers"
    def __init__(self, num1):
        super().__init__(num1)
        # every worker needs the primes up to the square root of the last number
        self.small_primes = [num for num in range(2, isqrt(self.last_number) + 1) if self.is_prime(num)]

        # filled in by the first GPU chunk, stays None on the CPU
        self.multiples_kernel = None

    def numbers_between(self, start : int, end : int) -> array:
        start = max(start, 2)  # 1 is not a prime number
        # one flag per number in this chunk: 1 = could be prime, 0 = crossed out
        flags = bytearray([1]) * (end - start)
        for p in self.small_primes:
            # first multiple of p in this chunk, never below p * p, so p itself is not crossed out
            first = max(p * p, (start + p - 1) // p * p)
            # cross out first, first + p, first + 2p, ... in one step
            positions = range(first - start, end - start, p)
            flags[first - start :: p] = bytes(len(positions))  # bytes(5) is five zeros
        # keep the numbers whose flag is still 1
        return array("Q", compress(range(start, end), flags))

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

    def is_prime(self, num : int) -> bool:
        if num < 2:
            return False
        for divisor in range(2, isqrt(num) + 1):
            if num % divisor == 0:
                return False
        return True

# Fibnocci numbers class this calcualtes the fibnocci numbers series 
@register_operation("f")
class FibonacciNumberSeries(NumberSeries):
    series_name = "Fibonacci numbers"
    # the whole series in one go, it is never longer than 94 numbers
    gpu_chunk_size = None  
    gpu_numbers_at_once = 94

    # start is not used: the series always has to be built from the beginning
    def numbers_between(self, start : int, end : int) -> list[int]:
        numbers = []
        current, following = 0, 1
        while current < end:
            numbers.append(current)
            current, following = following, current + following
        return numbers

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