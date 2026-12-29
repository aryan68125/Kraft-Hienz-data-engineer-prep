OPERATION_REGISTRY : dict[str. type] = {}

def register_operation(symbol : str):
    def decorator(cls : type) -> type:
        if symbol in OPERATION_REGISTRY:
            raise ValueError(f"{symbol!r} is already registered to {OPERATION_REGISTRY[symbol].__name__}")
        OPERATION_REGISTRY[symbol] = cls
        return cls
    return decorator