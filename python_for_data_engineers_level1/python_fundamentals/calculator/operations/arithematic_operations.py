from data_models.input_data_model import TakeUserInput
from data_models.operation_data_model import ArithematicOperationDataModel
from data_models.output_data_model import ClassMethodOutput

class Addition():
    def __init__(self, num1, num2):
        self.addition_data_model = ArithematicOperationDataModel(num1=num1, num2=num2)

    def add(self) -> ClassMethodOutput:
        try:
            self.addition_data_model.result = self.addition_data_model.num1 + self.addition_data_model.num2
            operation_performed = "Addition"
            answer = ClassMethodOutput(result = self.addition_data_model.result, operation_performed=operation_performed)
            return answer
        except Exception as e:
            return ClassMethodOutput(status=False, error_message = str(e))

class Subtraction():
    def __init__(self, num1 , num2):
        self.subtraction_data_model = ArithematicOperationDataModel(num1=num1,num2=num2)
    def subtract(self) -> ClassMethodOutput:
        try:
            self.subtraction_data_model.result = self.subtraction_data_model.num1 - self.subtraction_data_model.num2
            operation_performed = "subtraction"
            answer = ClassMethodOutput(result = self.subtraction_data_model.result, operation_performed = operation_performed)
            return answer
        except Exception as e:
            return ClassMethodOutput(error_message = str(e), status=False)

class Multiplication():
    def __init__(self, num1, num2):
        self.multiplication_data_model = ArithematicOperationDataModel(num1=num1,num2=num2)
    def multiply(self):
        try:
            self.multiplication_data_model.result = self.multiplication_data_model.num1 * self.multiplication_data_model.num2
            operation_performed = "multiplication"
            answer = ClassMethodOutput(result = self.multiplication_data_model.result, operation_performed=operation_performed)
            return answer
        except Exception as e:
            return ClassMethodOutput(error_message = str(e), status=False)