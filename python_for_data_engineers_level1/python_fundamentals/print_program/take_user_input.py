from data_model import UserInputDataModel

class TakeUserInput:
    def input_taker(self) -> UserInputDataModel:
        try:
            username = input(f"Enter the user name \n")
            return UserInputDataModel(success_message="Data input success",username = username)
        except Exception as e:
            return UserInputDataModel(error_message = str(e), status=False)
        

