from user_input.take_user_input import ArithematicTakeUserInputClass
import operations.arithematic_operations 
import operations.number_series
from operations.operations_registry import OPERATION_REGISTRY
from data_models.output_data_model import MainClassMethodOutput

# operation history maintiainer related imports
from multi_core_processing.series_base import NumberSeries 
from operation_history_maintainer.operation_history_maintainer import OperationHistoryMaintainer
from utils.number_formatter import NumberFormatter

# tells the user at the start if the gpu can be used
from gpu_processing.gpu_device import GpuDevice

#import related to time counter 
from time import perf_counter

# imports related to background processing
import os
from multiprocessing import active_children
from background_processing.background_runner import BackgroundRunner
from data_models.operation_data_model import NumberSeriesDataModel

# MAin class 
class Main():
    # the same BackgroundRunner is handed over in every round of the while loop
    def __init__(self, background_runner : BackgroundRunner):
        self.background_runner = background_runner

    #actual main class method runner for the application
    def app(self) -> MainClassMethodOutput:
        try:
            take_user_input_class = ArithematicTakeUserInputClass()
            self.user_input = take_user_input_class.input_taker()
            if not self.user_input.status:
                return MainClassMethodOutput(error_message=self.user_input.error_message)
            
            result = self.operation_choice()
            if not result.error_message == "": 
                return MainClassMethodOutput(error_message = result.error_message)
            return result
        except Exception as e:
            return MainClassMethodOutput(error_message = str(e))

    # operation selector method 
    def operation_choice(self) -> MainClassMethodOutput:
        try:
            operator = self.user_input.operator
            if operator.lower() == "q":
                return MainClassMethodOutput(result_message="Program terminated", should_exit=True)

            # in here the class will be returned based on the operator symbol entered by the user in the terminal window 
            operation_class = OPERATION_REGISTRY.get(operator)
            if operation_class is None:
                return MainClassMethodOutput(error_message=f"Unknown operator {operator!r}. Choose from: {', '.join(OPERATION_REGISTRY)}")

            # a number series in the background: start it and go straight back to the menu
            if issubclass(operation_class, NumberSeries) and self.user_input.run_mode == "background":
                # a wrong number, for example 10.5, is reported here, before anything is started
                last_number = NumberSeriesDataModel(last_number=self.user_input.num1).last_number
                formatted_last_number = NumberFormatter(number=last_number).indian_number_format()
                job_name = f"{operation_class.series_name} till {formatted_last_number}"
                # printed before the start, because a fast job can be finished within a millisecond
                self.print_results(f"The process is now being executed in the background : {job_name}")
                self.background_runner.start(job_name, lambda: self.calculate(operation_class))
                return MainClassMethodOutput()

            # everything else runs in the foreground: the user waits for the answer
            return self.calculate(operation_class)

        except Exception as e:
            return MainClassMethodOutput(error_message = str(e))

    # does the calculation and saves it in the history, for the foreground and for the background
    def calculate(self, operation_class : type) -> MainClassMethodOutput:
        try:
            operator = self.user_input.operator
            num1 , num2 = self.user_input.num1 , self.user_input.num2
            run_mode = self.user_input.run_mode

            # start the timer : this will allow us to calculate the time taken to perform a number series operation
            start_time = perf_counter()

            #selecting number series operation class
            if issubclass(operation_class, NumberSeries):                
                operation = operation_class(num1=num1)
                operation.processor = self.user_input.processor
                formatted_last_number = NumberFormatter(number=operation.last_number).indian_number_format()
                label = f"The list of {operation.series_name.lower()} till {formatted_last_number} : "
            # selecting the arithematic operation class
            else :
                operation = operation_class(num1=num1,num2=num2)
                label = f"{num1} {operator} {num2}"
            operation_result = operation.execute()
            
            # calculate the time taken for an operation
            seconds_taken = perf_counter() - start_time

            if not operation_result.status:
                return MainClassMethodOutput(error_message=operation_result.error_message)

            # saving the operation in the history file
            history = OperationHistoryMaintainer()
            if isinstance(operation, NumberSeries):
                history_output = history.save_number_series(operation.series_name, operation.last_number, operation_result.result, seconds_taken, operation.workers_used, operation.gpu_usage, run_mode)
            else:
                history_output = history.save_arithmetic(num1, operator, num2, operation_result.result)
            result_message = f"{label} = {operation_result.result}"
            if isinstance(operation, NumberSeries):
                result_message += f"\nProcessed in the {run_mode}"
            # a history problem must not hide the answer, but the user should know about it
            if not history_output.status:
                result_message += f"\nHistory was not saved: {history_output.error_message}"
            
            return MainClassMethodOutput(result_message=result_message)
            
        except Exception as e:
            return MainClassMethodOutput(error_message = str(e))

    def print_results(self,  result_message : str):
        print(result_message)

if __name__ == "__main__":
    gpu = GpuDevice().check()
    if gpu.status:
        print(f"GPU available for use : {gpu.result}")
    else:
        print(f"GPU not available, only the CPU can be used : {gpu.error_message}")

    background_runner = BackgroundRunner()
    try:
        while True:
            main = Main(background_runner)
            final = main.app()
            print(final.result_message or final.error_message)
            if final.should_exit:
                still_running = background_runner.running_count()
                if still_running:
                    print(f"Waiting for {still_running} background process(es) to finish. Press Ctrl+C to stop them")
                    background_runner.wait_for_all()
                break
    except KeyboardInterrupt:
        # Ctrl+C: stop the CPU workers and end the program at once, without waiting for anything
        for worker in active_children():
            worker.kill()
        print("\nProgram stopped with Ctrl+C, unfinished processes are not saved", flush=True)
        os._exit(1)