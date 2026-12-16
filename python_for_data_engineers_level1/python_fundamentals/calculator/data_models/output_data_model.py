from pydantic import BaseModel, Field, ConfigDict

class MainClassMethodOutput(BaseModel):
    result_message : str = ""
    error_message : str = ""

class ClassMethodOutput(BaseModel):
    result : float = None
    operation_performed : str = ""
    status : bool = True
    error_message : str = ""