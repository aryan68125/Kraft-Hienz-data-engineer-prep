from data_models.operation_data_model import NumberSeriesDataModel
from data_models.output_data_model import ClassMethodOutput
from operations.operations_registry import register_operation
from math import isqrt

#imports related to multi-processing 
from array import array
from itertools import compress 
from multi_core_processing.series_base import MultiCoreSeries, NumberSeries

#Prime numbers class that calcualtes the prime numbers series 
@register_operation("p")
class PrimeNumberSeries(MultiCoreSeries):
    series_name = "Prime numbers"
    def __init__(self, num1):
        super().__init__(num1)
        # every worker needs the primes up to the square root of the last number
        self.small_primes = [num for num in range(2, isqrt(self.last_number) + 1) if self.is_prime(num)]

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

    # start is not used: the series always has to be built from the beginning
    def numbers_between(self, start : int, end : int) -> list[int]:
        numbers = []
        current, following = 0, 1
        while current < end:
            numbers.append(current)
            current, following = following, current + following
        return numbers