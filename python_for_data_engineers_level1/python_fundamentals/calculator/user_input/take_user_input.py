from data_models.input_data_model import ArithematicTakeUserInput
from multi_core_processing.series_base import NumberSeries
from operations.operations_registry import OPERATION_REGISTRY
# gpu support 
from user_input.take_processor_choice import ProcessorChoice
# adding support for background processing
from user_input.take_run_mode_choice import RunModeChoice

# This class is the one that takes user input and then passes it on to the main class 
class ArithematicTakeUserInputClass():
    def input_taker(self) -> ArithematicTakeUserInput:
        try:
            operator = input(f"Enter the operation that you want to perform (+, -, /, *,) \n{self.series_menu()} or press 'q' to terminate the program : \n").strip().lower()
            operation_class = OPERATION_REGISTRY.get(operator)

            # 'q' or an unknown operator: there is nothing more to ask, main.py handles both
            if operation_class is None:
                return ArithematicTakeUserInput(operator=operator)

            # every number series needs one number
            if issubclass(operation_class, NumberSeries):
                # sub menu: 1 for CPU, 2 for GPU
                choice = ProcessorChoice().ask(operation_class)
                if not choice.status:
                    return ArithematicTakeUserInput(status=False, error_message=choice.error_message)
                # sub menu: 1 for foreground, 2 for background
                run_mode_choice = RunModeChoice().ask()
                if not run_mode_choice.status:
                    return ArithematicTakeUserInput(status=False, error_message=run_mode_choice.error_message)
                last_number = float(input(f"Enter the number up to which you want to generate the series :\n"))
                return ArithematicTakeUserInput(num1=last_number,operator=operator,processor=choice.result,run_mode=run_mode_choice.result)

            
            # + - * / need two numbers
            num1 = float(input(f"Enter the first number :\n"))
            num2 = float(input(f"Enter the second number :\n"))
            return ArithematicTakeUserInput(num1=num1,num2=num2,operator=operator)
        except Exception as e:
            return ArithematicTakeUserInput(status=False, error_message=str(e))
        
    # one menu line for every number series in the registry, so a new series shows up by itself
    def series_menu(self) -> str:
        menu = ""
        for symbol, operation_class in OPERATION_REGISTRY.items():
            if issubclass(operation_class, NumberSeries):
                menu += f" {symbol.upper()} for {operation_class.series_name.lower()} \n"
        return menu