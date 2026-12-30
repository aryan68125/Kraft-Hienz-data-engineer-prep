from data_models.input_data_model import ArithematicTakeUserInput

# This class is the one that takes user input and then passes it on to the main class 
class ArithematicTakeUserInputClass():
    def input_taker(self) -> ArithematicTakeUserInput:
        try:
            operator = input(f"Enter the operation that you want to perform (+, -, /, *,) \n P for calculating prime numbert series \n or press 'q' to terminate the program : \n").strip().lower()
            if operator.strip().lower() != 'q' and operator.strip().lower() != 'p':
                num1 = float(input(f"Enter the first number :\n"))
                num2 = float(input(f"Entere the second number :\n"))
                return ArithematicTakeUserInput(num1=num1,num2=num2,operator=operator)
            if operator.strip().lower() == 'p':
                last_number = float(input(f"Enter the number to which you want to generate the prime number series :\n"))
                return ArithematicTakeUserInput(num1=last_number,operator=operator)
            return ArithematicTakeUserInput(operator=operator)
        except Exception as e:
            return ArithematicTakeUserInput(status=False, error_message=str(e))
        
