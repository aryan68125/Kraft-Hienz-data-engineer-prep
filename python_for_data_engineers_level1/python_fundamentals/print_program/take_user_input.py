from data_model import UserInputDataModel
# This class will take input from the user in the terminal and save it in the variable and then pass it on to the main class of this program 
class TakeUserInput:
    def input_taker(self) -> UserInputDataModel:
        try:
            username = input(f"Enter the user name \n")
            return UserInputDataModel(success_message="Data input success",username = username)
        except Exception as e:
            return UserInputDataModel(error_message = str(e), status=False)
        

