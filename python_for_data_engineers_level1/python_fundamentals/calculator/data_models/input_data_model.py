from pydantic import BaseModel, ConfigDict

class TakeUserInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    num1 : float = None
    num2 : float = None
    operator : str = None
    error_message : str = ""
    status : bool = True
