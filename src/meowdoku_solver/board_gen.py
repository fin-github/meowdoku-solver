import argparse
import ast
import re
import subprocess
from pathlib import Path
from tkinter import Tk, filedialog

import numpy as np
from PIL import Image, ImageGrab

from .dokutypes import Board

CACHE_FILE = Path(__file__).with_name("board_cache.py")
IMAGE_TYPES = (".png", ".jpg", ".jpeg", ".webp")


def find_runs(mask: np.ndarray) -> list[tuple[int, int]]:
    """
    Returns the (start, end) of every group of Trues in a row
    """
    runs = []
    start = None
    for i in range(0, len(mask)):
        if mask[i] and start is None:
            start = i
        if not mask[i] and start is not None:
            runs.append((start, i))
            start = None
    if start is not None: # last one goes to the very end
        runs.append((start, len(mask)))

    # drop the tiny ones, they aren't tiles
    widest = 0
    for run in runs:
        if run[1] - run[0] > widest:
            widest = run[1] - run[0]

    big_runs = []
    for run in runs:
        if run[1] - run[0] > widest / 2:
            big_runs.append(run)
    return big_runs


def get_tile_color(tile: np.ndarray) -> np.ndarray:
    # there can be a cat in the middle, so only look near the edges
    h = tile.shape[0] // 12
    w = tile.shape[1] // 12

    top = tile[h:2*h, w:-w].reshape(-1, 3)
    bottom = tile[-2*h:-h, w:-w].reshape(-1, 3)
    left = tile[h:-h, w:2*w].reshape(-1, 3)
    right = tile[h:-h, -2*w:-w].reshape(-1, 3)

    return np.median(np.concatenate([top, bottom, left, right]), axis=0)


def board_from_image(image: Image.Image) -> Board:
    """
    Turns a screenshot into a board, it has to be cropped to just the board
    """
    pixels = np.asarray(image.convert("RGB"), dtype=float)

    # tiles are colorful, gaps and background are basically white
    colorful = pixels.max(axis=2) - pixels.min(axis=2) > 40
    col_amounts = colorful.mean(axis=0)
    row_amounts = colorful.mean(axis=1)
    cols = find_runs(col_amounts > col_amounts.max() / 2)
    rows = find_runs(row_amounts > row_amounts.max() / 2)
    if len(rows) == 0 or len(rows) != len(cols):
        raise ValueError(f"Found {len(rows)} rows and {len(cols)} columns, crop to just the board")

    colors = [] # the index is the color's number on the board
    board = np.zeros((len(rows), len(cols)), dtype=int)

    for x in range(0, len(rows)):
        for y in range(0, len(cols)):
            tile = pixels[rows[x][0]:rows[x][1], cols[y][0]:cols[y][1]]
            color = get_tile_color(tile)

            color_num = None
            for i in range(0, len(colors)):
                if np.linalg.norm(color - colors[i]) < 20: # close enough
                    color_num = i
                    break

            if color_num is None: # new color
                color_num = len(colors)
                colors.append(color)
            board[x, y] = color_num

    return Board(board)


def save_board(board: Board) -> None:
    text = "[\n"
    for row in board.board.tolist():
        text += f"    {row},\n"
    text += "]\n"
    CACHE_FILE.write_text(text)


def pick_image_file() -> str | None:
    """
    Opens a file picker. Returns None if it is cancelled
    """
    root = Tk()
    root.withdraw() # hides the empty window
    root.attributes("-topmost", True)
    path = filedialog.askopenfilename(
        parent=root,
        title="Pick a screenshot of the board",
        filetypes=[("Images", "*.png *.jpg *.jpeg *.webp")],
    )
    root.destroy()
    return path or None


def board_from_file(path: str | None = None) -> Board | None:
    """
    Reads the board from path, or asks for a file if there is no path.
    Also saves it to the cache
    """
    if not path:
        path = pick_image_file()
    if path is None: # they cancelled it
        return None

    board = board_from_image(Image.open(path))
    save_board(board)
    return board


def board_from_text(text: str) -> Board | None:
    """
    Reads a board from a python list or a printed numpy array
    """
    text = text.strip()
    if not text.startswith("["):
        return None
    # numpy prints without commas
    text = re.sub(r"([\d\]])\s+(?=[\d\[])", r"\1, ", text)
    try:
        values = np.array(ast.literal_eval(text))
    except (SyntaxError, ValueError, TypeError, RecursionError):
        return None

    if values.ndim != 2:
        return None
    if values.shape[0] != values.shape[1]: # has to be a square
        return None
    if values.dtype.kind != "i":
        return None
    return Board(values)


def clipboard_text() -> str:
    try:
        # tkinter can do this too, but it breaks in the visualizer's threads
        return subprocess.run(["pbpaste"], capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError, UnicodeDecodeError):
        return ""


def clipboard_file() -> str | None:
    """
    Path of a file copied in Finder, pillow can't get these on mac
    """
    script = 'if (clipboard info for «class furl») is not {} then POSIX path of (the clipboard as «class furl»)'
    try:
        result = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, check=True)
    except (OSError, subprocess.CalledProcessError, UnicodeDecodeError):
        return None
    return result.stdout.removesuffix("\n") or None


def board_from_clipboard() -> Board | None:
    """
    Reads the board from a copied image, file or array
    """
    # check for a file first, or we get its icon instead
    path = clipboard_file()
    try:
        if path:
            content = [path]
        else:
            content = ImageGrab.grabclipboard()
    except (OSError, NotImplementedError):
        content = None

    if isinstance(content, list): # its a list of file paths
        image_path = None
        for file in content:
            if file.lower().endswith(IMAGE_TYPES):
                image_path = file
                break

        content = None
        if image_path is not None:
            try:
                content = Image.open(image_path)
            except OSError as error:
                print(f"Could not open the copied file: {error}")

    if content is None:
        return board_from_text(clipboard_text())
    try:
        return board_from_image(content)
    except (ValueError, OSError) as error:
        print(f"The copied image is not a board: {error}")
        return None


def load_board() -> tuple[Board, str]:
    """
    Gets the board from the clipboard, or the cache if there isn't one.
    Also returns which one it was
    """
    board = board_from_clipboard()
    if board is not None:
        save_board(board)
        return board, "clipboard"

    cached = ast.literal_eval(CACHE_FILE.read_text())
    return Board(np.array(cached)), "board cache"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("image", nargs="?", help="image=PATH, asks for a file if left out")
    args = parser.parse_args()

    path = args.image
    if path is not None:
        path = path.removeprefix("image=")

    board = board_from_file(path)
    if board is not None:
        print(board.board)


if __name__ == "__main__":
    main()
