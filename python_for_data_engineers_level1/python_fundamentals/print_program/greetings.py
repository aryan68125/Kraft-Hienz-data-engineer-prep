from data_model import UserDataModel, GreetingMessageDataModel 

class Greetings:
    def __init__(self, user : UserDataModel):
        self.user = user 

    def generate(self) -> GreetingMessageDataModel:
        try:
            greetings_message = f"Welcome {self.user.username}!"
            return GreetingMessageDataModel(greetings_message=greetings_message)
        except Exception as e: 
            return GreetingMessageDataModel(error_message=str(e), status=False)