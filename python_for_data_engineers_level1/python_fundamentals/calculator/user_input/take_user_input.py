from ..data_models.input_data_model import TakeUserInput

class TakeUserInputClass():
    def input_taker(self) -> TakeUserInput:
        try:
            num1 = float(input(f"Enter the first number :\n"))
            num2 = float(input(f"Entere the second number :\n"))
            operator = input(f"Enter the operation that you want to perform (+, -, /, *) : \n")
            return TakeUserInput(num1=num1,num2=num2,operator=operator)
        except Exception as e:
            return TakeUserInput(status=False, error_message=str(e))
        
