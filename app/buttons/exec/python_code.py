"""Runs the Python code of "Execute python code" buttons, inside NeoDeck."""
import os


def run(source, filename="<button>", **names):
    """Run code the way a script runs: with one namespace of its own, so that
    its functions see its imports and each other. `source` is text or the bytes
    of a file."""
    code = compile(source, filename, "exec")
    exec(code, {"__name__": "__main__", **names})


def execute(file_path):
    # Read as bytes: Python then takes the encoding the script declares, or UTF-8.
    with open(file_path, "rb") as file:
        source = file.read()

    run(source, file_path, __file__=os.path.abspath(file_path))
