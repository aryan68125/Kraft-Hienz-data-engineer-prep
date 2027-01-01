from data_models.output_data_model import ClassMethodOutput

RUN_MODES = {"1": "foreground", "2": "background"}


# This class asks how a number series should run: in the foreground or in the background
class RunModeChoice():
    # result = "foreground" or "background"
    def ask(self) -> ClassMethodOutput:
        answer = input("How do you want to run it? \n Press 1 for foreground (wait for the answer) \n Press 2 for background (keep using the program) \n").strip().lower()
        run_mode = RUN_MODES.get(answer, answer)  # "1" becomes "foreground", and typing "foreground" works too

        if run_mode not in RUN_MODES.values():
            return ClassMethodOutput(status=False, error_message=f"Unknown choice {answer!r}. Choose 1 or 2")
        return ClassMethodOutput(result=run_mode)