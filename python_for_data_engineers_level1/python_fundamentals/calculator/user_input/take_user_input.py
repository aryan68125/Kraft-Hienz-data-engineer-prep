from data_models.input_data_model import ArithematicTakeUserInput
from multi_core_processing.series_base import NumberSeries
from operations.operations_registry import OPERATION_REGISTRY

# This class is the one that takes user input and then passes it on to the main class 
class ArithematicTakeUserInputClass():
    def input_taker(self) -> ArithematicTakeUserInput:
        try:
            operator = input(f"Enter the operation that you want to perform (+, -, /, *,) \n P for calculating prime numbert series \n F for calculating fibnocci seres \n or press 'q' to terminate the program : \n").strip().lower()
            operation_class = OPERATION_REGISTRY.get(operator)

            # 'q' or an unknown operator: there is nothing more to ask, main.py handles both
            if operation_class is None:
                return ArithematicTakeUserInput(operator=operator)

            # every number series needs one number
            if issubclass(operation_class, NumberSeries):
                last_number = float(input(f"Enter the number up to which you want to generate the series :\n"))
                return ArithematicTakeUserInput(num1=last_number,operator=operator)

            
            # + - * / need two numbers
            num1 = float(input(f"Enter the first number :\n"))
            num2 = float(input(f"Enter the second number :\n"))
            return ArithematicTakeUserInput(num1=num1,num2=num2,operator=operator)
        except Exception as e:
            return ArithematicTakeUserInput(status=False, error_message=str(e))
        
