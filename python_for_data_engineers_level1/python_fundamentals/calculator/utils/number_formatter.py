# 50847534 -> "5,08,47,534": the last three digits stay together, the rest go in pairs
class NumberFormatter():
    def __init__(self, number : int):
        self.number = number
    def indian_number_format(self) -> str:
        digits = str(self.number)
        rest, last_three = digits[:-3], digits[-3:]
        pairs = []
        while rest:
            pairs.insert(0, rest[-2:])  # take two digits from the right
            rest = rest[:-2]
        return ",".join(pairs + [last_three])