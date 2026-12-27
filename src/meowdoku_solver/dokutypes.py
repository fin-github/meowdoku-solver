import numpy as np
from dataclasses import dataclass
from typing import Literal


"""
Board is organized like this
No color has a designated color
Solutions are organized by a board with 0 (not cat) or 1 (is cat)
and has the paramter (self.)is_solution_board = True
"""

class Board:
    def __init__(self, board_vals: np.ndarray, is_solution_board: bool = False):
        self.board = board_vals
        self.is_solution_board = is_solution_board
        self.killed: np.ndarray = np.zeros(self.board.shape, dtype=bool)
        self.cats: np.ndarray = np.zeros(self.board.shape, dtype=bool)

    def get_colors(self) -> tuple[int]:
        """
        Returns what colors are on the board in a tuple, regardless of if they are alive
        """
        colors = []
        for (x, y), value in np.ndenumerate(self.board):
            if not value in colors:
                colors.append(value)

        return tuple(colors)

    def tiles_left(self) -> dict[int,int]:
        """
        Returns what colors have how many tiles left.
        Also returns a total

        {1: 7, 2: 4, 3: 1, -1: 12}
        {color: how many left}
        if the color is -1, that is the total
        """
        whats_left: dict[int, int] = {}
        for color in self.get_colors():
            whats_left[color] = 0

        for (x, y), value in np.ndenumerate(self.board):
            if self.killed[x, y] != 1:
                whats_left[value] += 1

        return whats_left

    def is_alive(self, tile: tuple[int, int]) -> bool:
        """
        Returns if the given tile is killed
        """
        return not bool(self.killed[tile])

    def is_cat(self, tile: tuple[int, int]) -> bool:
        """
        Returns if the given tile is a cat
        """
        return bool(self.cats[tile])

    def kill(self, tile: tuple[int, int], fix_offset_bug: bool = False) -> None:
        """
        Eliminates a tile from being a cat

        tile: tuple[x, y]
        fix_offset_bug: bool
        ignores tiles that are off the board (numpy wraps -1 to the other side)
        """

        if fix_offset_bug:
            rows, cols = self.board.shape
            if not (0 <= tile[0] < rows and 0 <= tile[1] < cols):
                return
        self.killed[tile[0], tile[1]] = 1

    def kill_multiple(self, tiles: list[tuple[int, int]], fix_offset_bug: bool = False) -> None:
        """
        Kills every tile in the list
        """
        for tile in tiles:
            self.kill(tile, fix_offset_bug)


    def cat(self, tile: tuple[int, int]) -> None:
        """
        Make a tile known as a cat
        """

        self.cats[tile[0], tile[1]] = 1
        return None

    def query(
        self,
        color: int | None = None,
        row: int | None = None,
        col: int | None = None,
        alive: bool | None = True,
        cat: bool | None = None,
        not_color: int | None = None,
        not_row: int | None = None,
        not_col: int | None = None
    ) -> list[tuple[int, int]]:
        """
        Returns the tiles that match your query
        """

        results = []

        for (x, y), tilecolor in np.ndenumerate(self.board):
            if color is not None and tilecolor != color:
                continue
            if row is not None and x != row:
                continue
            if col is not None and y != col:
                continue
            if not_color is not None and tilecolor == not_color:
                continue
            if not_row is not None and x == not_row:
                continue
            if not_col is not None and y == not_col:
                continue
            if alive is not None and self.is_alive((x, y)) != alive:
                continue
            if cat is not None and self.is_cat((x, y)) != cat:
                continue
            results.append((x, y))

        return results

    def is_filled(self):
        """
        This only goes through the rows, and makes sure that a cat is in each row.
        This does NOT confirm if it is correct!!!
        """

        for i in range(0,len(self.board)):
            if len(self.query(row=i, cat=True)) == 0:
                return False
        return True

    def get_neighbors(self, tile: tuple[int, int]) -> tuple[tuple[int, int], ...]:
        """
        Returns the neighbors around a tile, including diagonals
        """
        rows, cols = self.board.shape
        x, y = tile

        neighbors = []
        for nx in range(x-1, x+2):
            for ny in range(y-1, y+2):
                if (nx, ny) == (x, y): # thats the tile itself
                    continue
                if nx < 0 or ny < 0 or nx >= rows or ny >= cols: # off the board
                    continue
                neighbors.append((nx, ny))

        return tuple(neighbors)

    def get_color(self, tile: tuple[int, int]) -> int:
        """
        Get the color of the given tile from the current
        board.
        """

        return self.board[tile]



def sample_board() -> Board:
    # Only solution, as the cat's column in each row: 3, 0, 4, 2, 5, 1
    return Board(np.array([
        [1, 1, 0, 0, 2, 2],
        [1, 3, 3, 0, 2, 2],
        [3, 3, 3, 3, 2, 4],
        [3, 3, 3, 4, 4, 4],
        [5, 5, 5, 4, 4, 4],
        [5, 5, 4, 4, 4, 4],
    ]))


@dataclass
class Step:
    anything_changed: bool 
    step_type: Literal["rulestarting", "rulehit", "rulemiss", "boardstuck"]
    rule: str | None = None
    new_board: Board | None = None