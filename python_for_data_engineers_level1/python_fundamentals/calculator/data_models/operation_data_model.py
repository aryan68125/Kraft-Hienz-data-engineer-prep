from pydantic import BaseModel, ConfigDict, Field

class ArithematicOperationDataModel(BaseModel):
    num1 : float = None 
    num2 : float = None 
    result : float = None
    error_message : str = ""
    status  : bool = True

class NumberSeriesDataModel(BaseModel):
    last_number : float = None
    result : [float] = None 
    error_message : str = ""
    status  : bool = True 