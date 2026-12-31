from enum import Enum


class ErrorMessages(Enum):
    # Plain strings, not f-strings: the {placeholders} are filled later by format()
    GPU_IMPORT_ERROR = "GPU cannot be used, CuPy is not installed correctly: {error}"

    # Fills the placeholders, for example ErrorMessages.GPU_IMPORT_ERROR.format(error=e)
    def format(self, **values) -> str:
        return self.value.format(**values)
