import importlib

_DEMO = False


def set_demo_mode(on: bool = True):
    global _DEMO
    _DEMO = on


def __getattr__(name: str):
    if name.startswith("_"):
        raise AttributeError(name)
    mod = importlib.import_module(
        "database.demo_data" if _DEMO else "database.connection"
    )
    return getattr(mod, name)
