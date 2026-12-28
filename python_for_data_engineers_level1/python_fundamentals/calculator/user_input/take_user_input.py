from data_models.input_data_model import TakeUserInput

# This class is the one that takes user input and then passes it on to the main class 
class TakeUserInputClass():
    def input_taker(self) -> TakeUserInput:
        try:
            operator = input(f"Enter the operation that you want to perform (+, -, /, *) or press 'q' to terminate the program : \n")
            if not operator.strip().lower() == 'q':
                num1 = float(input(f"Enter the first number :\n"))
                num2 = float(input(f"Entere the second number :\n"))
                return TakeUserInput(num1=num1,num2=num2,operator=operator)
            return TakeUserInput(operator=operator)
        except Exception as e:
            return TakeUserInput(status=False, error_message=str(e))
        
