from pydantic import BaseModel, ConfigDict

class ArithematicTakeUserInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    num1 : float = None
    num2 : float = None
    operator : str = None
    error_message : str = ""
    status : bool = True
    processor : str = "cpu"
    run_mode : str = "foreground"
