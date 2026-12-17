from user_input.take_user_input import TakeUserInputClass
from operations.arithematic_operations import Addition
from data_models.input_data_model import TakeUserInput
from data_models.output_data_model import ClassMethodOutput, MainClassMethodOutput
from data_models.operation_data_model import AddDataModel, SubtractDataModel, MultiplyDataModel, DivideDataModel

class Main():

    def app(self) -> MainClassMethodOutput:
        try:
            take_user_input_class = TakeUserInputClass()
            self.user_input = take_user_input_class.input_taker()
            if not self.user_input.status:
                return MainClassMethodOutput(error_message=self.user_input.error_message)
            
            result = self.operation_choice()
            if not result.error_message == "": 
                return MainClassMethodOutput(error_message = result.error_message)
            return result
        except Exception as e:
            return MainClassMethodOutput(error_message = str(e))

        
    def operation_choice(self):
        try:
            if self.user_input.operator == '+':
                addition = Addition(num1=self.user_input.num1, num2=self.user_input.num2)
                addition_operation_result = addition.add()
                if not addition_operation_result.status:
                    return MainClassMethodOutput(error_message=self.user_input.error_message)
                result_message = f"{self.user_input.num1} {self.user_input.operator} {self.user_input.num2} = {addition_operation_result.result}"
                
                return MainClassMethodOutput(result_message=result_message)
            elif self.user_input.operator.strip().lower() == 'q':
                return MainClassMethodOutput(result_message="Program terminated",should_exit=True)
            else:
                return MainClassMethodOutput(error_message="Wrong operator no such operator is in the menu!")
        except Exception as e:
            return MainClassMethodOutput(error_message = str(e))

    def print_results(self,  result_message : str):
        print(result_message)

if __name__ == "__main__":
     while True:
        main = Main()
        final = main.app()
        print(final.result_message or final.error_message)
        if final.should_exit:
            break