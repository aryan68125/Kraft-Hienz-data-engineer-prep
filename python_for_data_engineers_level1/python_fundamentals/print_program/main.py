from greetings import Greetings
from take_user_input import TakeUserInput
from data_model import UserDataModel

# main class 
# This is the main class 
class Main():
    def __init__(self):
        self.take_user_input = TakeUserInput()
        self.user : UserDataModel | None = None
        self.generate_greetings : Greetings | None = None 
    def run(self) -> int:
        try:
            input_result = self.take_user_input.input_taker()
            if not input_result.status:
                error = input_result.error_message
                print(error)
                return 0
            self.user = UserDataModel(username = input_result.username)


            self.generate_greetings = Greetings(self.user)
            greetings_result = self.generate_greetings.generate()
            if not greetings_result.status:
                error = greetings_result.error_message
                print(error)
                return 0
            print(greetings_result.greetings_message)
            return 1
        except Exception as e:
            print(f"Unexpected error : {e}")
            return 0

# Call the main class 
# This is the main entry point into our program 
if __name__ == "__main__":
    app = Main()
    app.run()