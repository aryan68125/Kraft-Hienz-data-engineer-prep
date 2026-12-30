from data_models.operation_data_model import NumberSeriesDataModel
from data_models.output_data_model import ClassMethodOutput
from operations.operations_registry import register_operation
from math import isqrt

@register_operation("p")
class PrimeNumberSeries():
    def __init__(self, num1):
        self.prime_number_series_data_model = NumberSeriesDataModel(last_number=num1)

    def execute(self) -> ClassMethodOutput:
        try:
            last_number = self.prime_number_series_data_model.last_number

            self.prime_number_series_data_model.result = [num for num in range(1,last_number) if self.is_prime(num)]
            operation_performed = "prime number series"
            return ClassMethodOutput(result=self.prime_number_series_data_model.result, operation_performed=operation_performed)
        except Exception as e:
            return ClassMethodOutput(error_message = str(e), status=False)
            
    def is_prime(self,num) -> bool:
        if num < 2:
            return False
        for divisor in range(2,isqrt(num)+1):
            if num % divisor == 0 :
                return False
        return True 