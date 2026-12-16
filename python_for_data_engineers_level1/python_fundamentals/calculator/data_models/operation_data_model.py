from pydantic import BaseModel, ConfigDict, Field

class AddDataModel(BaseModel):
    num1 : float = None 
    num2 : float = None 
    result : float = None
    error_message : str = ""
    status  : bool = True

class SubtractDataModel(BaseModel):
    num1 : float = None 
    num2 : float = None 
    result : float = None
    error_message : str = ""
    status  : bool = True

class MultiplyDataModel(BaseModel):
    num1 : float = None 
    num2 : float = None 
    result : float = None
    error_message : str = ""
    status  : bool = True

class DivideDataModel(BaseModel):
    num1 : float = None 
    num2 : float = None 
    result : float = None
    error_message : str = ""
    status  : bool = True