import argparse

def main() -> None:
    a = """This repository is modular.
To convert your image into something the solver can understand, use the board_gen and pass in an image when it asks for a file.
To solve run `uv run solve` using the image parameter to a path where there is a meowdoku board.

If you run `uv run solve` without any parameters, it will solve the image or array on your clipboard,
or what is in the board cache if there is neither.
"""
    print(a)
    return

if __name__ == "__main__":
    main()