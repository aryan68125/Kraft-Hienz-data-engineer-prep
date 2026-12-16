from ..data_models.input_data_model import TakeUserInput
from ..data_models.operation_data_model import AddDataModel, SubtractDataModel,MultiplyDataModel, DivideDataModel
from ..data_models.output_data_model import ClassMethodOutput

class Addition():
    def __init__(self, addition_data_model : AddDataModel):
        self.addition_data_model = addition_data_model

    def add(self) -> ClassMethodOutput:
        self.addition_data_model.result = self.addition_data_model.num1 + self.addition_data_model.num2
        operation_performed = "Addition"
        return ClassMethodOutput(result = self.addition_data_model.result, operation_performed=operation_performed)