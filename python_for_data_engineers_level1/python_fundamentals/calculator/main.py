from user_input.take_user_input import ArithematicTakeUserInputClass
import operations.arithematic_operations 
import operations.number_series
from operations.operations_registry import OPERATION_REGISTRY
from data_models.output_data_model import MainClassMethodOutput


# MAin class 
class Main():
    #actual main class method runner for the application
    def app(self) -> MainClassMethodOutput:
        try:
            take_user_input_class = ArithematicTakeUserInputClass()
            self.user_input = take_user_input_class.input_taker()
            if not self.user_input.status:
                return MainClassMethodOutput(error_message=self.user_input.error_message)
            
            result = self.operation_choice()
            if not result.error_message == "": 
                return MainClassMethodOutput(error_message = result.error_message)
            return result
        except Exception as e:
            return MainClassMethodOutput(error_message = str(e))

    # operation selector method 
    def operation_choice(self) -> MainClassMethodOutput:
        try:
            operator = self.user_input.operator
            if operator.lower() == "q":
                return MainClassMethodOutput(result_message="Program terminated", should_exit=True)

            # in here the class will be returned based on the operator symbol entered by the user in the terminal window 
            operation_class = OPERATION_REGISTRY.get(operator)
            if operation_class is None:
                return MainClassMethodOutput(error_message=f"Unknown operator {operator!r}. Choose from: {', '.join(OPERATION_REGISTRY)}")

            #selecting number series operation class
            if operator.lower() == "p":
                operation = operation_class(num1=self.user_input.num1)
                operation_result = operation.execute()
                if not operation_result.status:
                    return MainClassMethodOutput(error_message=operation_result.error_message)

                return MainClassMethodOutput(result_message=f"The list of prime numbers till {self.user_input.num1} = {operation_result.result}")

            # selecting the arithematic operation class 
            operation = operation_class(num1=self.user_input.num1, num2=self.user_input.num2)
            operation_result = operation.execute()
            if not operation_result.status:
                return MainClassMethodOutput(error_message=operation_result.error_message)
            
            return MainClassMethodOutput(result_message=f"{self.user_input.num1} {operator} {self.user_input.num2} = {operation_result.result}")
            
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