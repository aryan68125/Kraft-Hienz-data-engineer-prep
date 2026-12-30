from pydantic import BaseModel, Field, ConfigDict

class MainClassMethodOutput(BaseModel):
    result_message : str = ""
    error_message : str = ""
    should_exit : bool = False

class ClassMethodOutput(BaseModel):
    result : float | list[int] | str | None = None
    operation_performed : str = ""
    status : bool = True
    error_message : str = ""