import argparse
import random
import time

from rich.style import Style
from rich.text import Text
from textual import work
from textual.app import App
from textual.color import Color
from textual.containers import Horizontal
from textual.widget import Widget
from textual.widgets import * # type: ignore
from textual.worker import get_current_worker

from ..board_gen import board_from_file, load_board
from ..dokutypes import Board
from ..solver import dbg_solve

DEFAULT_STEP_DELAY = 0.18 # seconds


class BoardView(Widget):
    board: Board | None = None

    def show(self, board: Board):
        self.board = board
        self.refresh()

    def render(self):
        if self.board is None:
            return Text()
        rows, cols = self.board.board.shape

        # use big tiles if they fit
        width = 2
        height = 1
        if self.size.height >= rows * 2 and self.size.width >= cols * 4:
            width = 4
            height = 2

        colors = self.board.get_colors()

        text = Text(no_wrap=True)
        for x in range(rows):
            for line in range(height):
                for y in range(cols):
                    tile = (x, y)
                    color_index = colors.index(self.board.board[tile])
                    # every other color is lighter, so they are easier to tell apart
                    light = 0.5
                    if color_index % 2 == 1:
                        light = 0.7
                    color = Color.from_hsl(color_index / len(colors), 0.7, light)

                    mark = ""
                    if self.board.is_cat(tile):
                        mark = "🐱"
                    elif not self.board.is_alive(tile):
                        color = color.darken(0.25)
                        mark = "x"
                    if line != 0: # only the top line gets the mark
                        mark = ""

                    cell = Text(mark)
                    cell.align("center", width)
                    cell.stylize(Style(color="white", bgcolor=color.hex))
                    text.append_text(cell)

                # no newline after the very last line
                is_last_line = x == rows-1 and line == height-1
                if not is_last_line:
                    text.append("\n")
        return text

class SolverVisualizerApp(App):
    CSS_PATH = "visualizer.tcss"
    BINDINGS = [("q", "quit", "Quit")]

    def __init__(self, image_path: str | None = None, step_delay: float = DEFAULT_STEP_DELAY):
        super().__init__()
        self.image_path = image_path
        self.step_delay = step_delay

    def compose(self):
        yield Label("Solver Visualizer", id="title")
        yield Label("Starting...", id="status")
        with Horizontal(id="stats"):
            yield Label("Tiles left: -", id="tiles-left")
            yield ProgressBar(id="progress", show_eta=False)
        yield BoardView(id="board")

    def on_mount(self):
        self.query_one("#title").styles.color = Color.from_hsl(random.random(), 0.9, 0.7)
        self.load_board()

    def show_board(self, board: Board):
        self.query_one(BoardView).show(board)

        tiles_left = sum(board.tiles_left().values())
        self.query_one("#tiles-left", Label).update(f"Tiles left: {tiles_left}")

        # one cat per row, so the total is just how many rows there are
        progress = self.query_one("#progress", ProgressBar)
        progress.update(total=len(board.board), progress=int(board.cats.sum()))

    @work(thread=True)
    def load_board(self):
        status = self.query_one("#status", Label)
        try:
            if self.image_path:
                board = board_from_file(self.image_path)
                source = self.image_path
            else:
                board, source = load_board()
        except (ValueError, OSError) as error:
            self.call_from_thread(status.update, str(error))
            return

        if board is None:
            self.call_from_thread(status.update, "Could not read a board")
            return

        # textual only lets you change widgets from its own thread
        self.call_from_thread(status.update, f"Loaded board from {source}")
        self.call_from_thread(self.show_board, board)
        self.call_from_thread(self.solve_board, board)

    @work(thread=True)
    def solve_board(self, board: Board):
        worker = get_current_worker()
        status = self.query_one("#status", Label)
        time.sleep(self.step_delay)
        try:
            for step in dbg_solve(Board(board.board)):
                if worker.is_cancelled:
                    return
                # some rules say they hit even if nothing changed
                if step.anything_changed and step.new_board is not None:
                    self.call_from_thread(status.update, f"{step.rule} changed the board")
                    self.call_from_thread(self.show_board, step.new_board)
                    time.sleep(self.step_delay)
        except ValueError as error:
            if not worker.is_cancelled:
                self.call_from_thread(status.update, str(error))
            return
        if not worker.is_cancelled:
            self.call_from_thread(status.update, "Solved!")


def seconds(value: str) -> float:
    delay = float(value)
    if delay >= 0 and delay < float("inf"):
        return delay
    raise argparse.ArgumentTypeError("must be 0 or more")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("image", nargs="?", help="image=PATH, uses the clipboard or board cache if left out")
    parser.add_argument("--step-delay", type=seconds, default=DEFAULT_STEP_DELAY, help="seconds to pause between steps (default: %(default)s)")
    args = parser.parse_args()

    image_path = args.image
    if image_path is not None:
        image_path = image_path.removeprefix("image=")

    print("Starting visualizer app...")
    app = SolverVisualizerApp(image_path, args.step_delay)
    app.run()