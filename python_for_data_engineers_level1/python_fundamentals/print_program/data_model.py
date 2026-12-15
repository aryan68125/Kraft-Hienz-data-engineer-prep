"""
These are the data models that will make sure that the data types are correct or not and make sure that the type check makes the program fail early 
"""

from pydantic import BaseModel, ConfigDict, Field

class UserDataModel(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    username : str = Field(min_length=1)

class GreetingMessageDataModel(BaseModel):
    model_config = ConfigDict(str_strip_shitespaces = True)
    greetings_message : str = ""
    error_message : str = ""
    status : bool = True 

class UserInputDataModel(BaseModel):
    model_config = ConfigDict(str_strip_whitespaces = True)
    username : str = Field(min_length=1)
    success_message : str = Field(min_length=1)
    error_message : str = ""
    status : bool = True 
