from data_models.input_data_model import TakeUserInput
from data_models.operation_data_model import ArithematicOperationDataModel
from data_models.output_data_model import ClassMethodOutput
from operations.operations_registry import register_operation

# This file holds the actual arithematic classes that perform actual arithematic operations on given inputs based on the selected operator in the input
@register_operation("+")
class Addition():
    def __init__(self, num1, num2):
        self.addition_data_model = ArithematicOperationDataModel(num1=num1, num2=num2)

    def execute(self) -> ClassMethodOutput:
        try:
            self.addition_data_model.result = self.addition_data_model.num1 + self.addition_data_model.num2
            operation_performed = "Addition"
            answer = ClassMethodOutput(result = self.addition_data_model.result, operation_performed=operation_performed)
            return answer
        except Exception as e:
            return ClassMethodOutput(status=False, error_message = str(e))

@register_operation("-")
class Subtraction():
    def __init__(self, num1 , num2):
        self.subtraction_data_model = ArithematicOperationDataModel(num1=num1,num2=num2)
    def execute(self) -> ClassMethodOutput:
        try:
            self.subtraction_data_model.result = self.subtraction_data_model.num1 - self.subtraction_data_model.num2
            operation_performed = "subtraction"
            answer = ClassMethodOutput(result = self.subtraction_data_model.result, operation_performed = operation_performed)
            return answer
        except Exception as e:
            return ClassMethodOutput(error_message = str(e), status=False)

@register_operation("*")
class Multiplication():
    def __init__(self, num1, num2):
        self.multiplication_data_model = ArithematicOperationDataModel(num1=num1,num2=num2)
    def execute(self) -> ClassMethodOutput:
        try:
            self.multiplication_data_model.result = self.multiplication_data_model.num1 * self.multiplication_data_model.num2
            operation_performed = "multiplication"
            answer = ClassMethodOutput(result = self.multiplication_data_model.result, operation_performed=operation_performed)
            return answer
        except Exception as e:
            return ClassMethodOutput(error_message = str(e), status=False)

@register_operation("/")
class Division():
    def __init__(self, num1, num2):
        self.division_data_model = ArithematicOperationDataModel(num1=num1, num2=num2) 
    
    def execute(self) -> ClassMethodOutput:
        try:
            validation = self.is_valid_division()
            if not validation.status:
                return validation
            self.division_data_model.result = self.division_data_model.num1 / self.division_data_model.num2
            operation_performed = "division"
            answer = ClassMethodOutput(result = self.division_data_model.result, operation_performed=operation_performed)
            return answer 
        except Exception as e:
            return ClassMethodOutput(error_message = str(e),status=False)

    def is_valid_division(self) -> ClassMethodOutput:
        try:
            if self.division_data_model.num2 == 0:
                return ClassMethodOutput(error_message = "Divide by zero error!", status=False)
            return ClassMethodOutput()
        except Exception as e:
            return ClassMethodOutput(error_message = str(e), status=False)