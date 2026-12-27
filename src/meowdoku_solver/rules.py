from collections.abc import Callable
from itertools import combinations

from .dokutypes import Board


class Rules:
    @staticmethod
    def cat_last_square_alive(board: Board) -> bool:
        """
        If there is a square that is the last one alive, cat it
        """
        did_something = False
        for color, many_left in board.tiles_left().items():
            if color != -1 and many_left == 1:
                tile = board.query(color=color, alive=True)
                board.cat(tile[0])
                did_something = True
        return did_something

    @staticmethod
    def cat_last_square_in_row(board: Board) -> bool:
        did_something = False
        row_index = 0

        for row in board.board:
            res = board.query(row=row_index, alive=True)
            if len(res) == 1:
                board.cat(res[0])
                did_something = True

            row_index+=1
        return did_something

    @staticmethod
    def cat_last_square_in_col(board: Board) -> bool:
        did_something = False
        col_index = 0
        
        for col in board.board.T:
            res = board.query(col=col_index, alive=True)
            if len(res) == 1:
                 board.cat(res[0])
                 did_something = True
        
            col_index+=1
        return did_something

    @staticmethod
    def kill_cat_neighbors(board: Board) -> bool:
        did_something = False
        for tile in board.query(cat=True):
            board.kill((tile[0]-1, tile[1]+1), fix_offset_bug=True) # top left
            board.kill((tile[0]-1, tile[1]), fix_offset_bug=True) # left
            board.kill((tile[0]-1, tile[1]-1), fix_offset_bug=True) # bottom left

            board.kill((tile[0], tile[1]+1), fix_offset_bug=True) # up
            board.kill((tile[0], tile[1]-1), fix_offset_bug=True) # down

            board.kill((tile[0]+1, tile[1]+1), fix_offset_bug=True) # top right
            board.kill((tile[0]+1, tile[1]), fix_offset_bug=True) # right
            board.kill((tile[0]+1, tile[1]-1), fix_offset_bug=True) # bottom right
            did_something = True
        return did_something

    @staticmethod
    def kill_cat_rows(board: Board) -> bool:
        """
        Kills all other tiles in a row if there is already a cat
        """
        did_something = False
        for cat in board.query(cat=True):
            for tile in board.query(row=cat[0]):
                if tile != cat:
                    board.kill(tile)
                    did_something = True
        return did_something

    @staticmethod
    def kill_cat_cols(board: Board) -> bool:
        """
        Kills all other tiles in a column if there is already a cat
        """
        did_something = False
        for cat in board.query(cat=True):
            for tile in board.query(col=cat[1]):
                if tile != cat:
                    board.kill(tile)
                    did_something = True
        return did_something

    @staticmethod
    def get_all_rules() -> tuple[Callable[[Board], bool], ...]:
        """
        Returns every rule in this class, except bruteforce
        """
        rules = []

        for name, attr in vars(Rules).items():
            if isinstance(attr, staticmethod) and name not in ("get_all_rules", "bruteforce"):
                rules.append(getattr(Rules, name))

        return tuple(rules)

    @staticmethod
    def kill_in_the_way_row(board: Board) -> bool:
        """
        If a color has all of its tiles in a single row file,
        kill all of the other colors in the way
        """
        did_something = False
        for color in board.get_colors():
            if board.query(color=color, cat=True):  # non-empty list means it has a cat
                continue


        
            example_tile = board.query(color=color)[0]
            exp_row = example_tile[0]

            alive_tiles = board.query(row=exp_row, color=color, alive=True)
            if len(alive_tiles) == len(board.query(color=color, alive=True)): # all alive tiles are in one row
                # are there even any in the way
                if len(alive_tiles) == len(board.query(row=exp_row, alive=True)):
                    continue
                # ok there are some in the way
                board.kill_multiple(board.query(row=exp_row, alive=True, not_color=color))
                did_something = True
        return did_something

    @staticmethod
    def kill_in_the_way_col(board: Board) -> bool:
        """
        If a color has all of its tiles in a single col file,
        kill all of the other colors in the way
        """
        did_something = False
        for color in board.get_colors():
            if board.query(color=color, cat=True):  # non-empty list means it has a cat
                continue


        
            example_tile = board.query(color=color)[0]
            exp_col = example_tile[1]

            alive_tiles = board.query(col=exp_col, color=color, alive=True)
            if len(alive_tiles) == len(board.query(color=color, alive=True)): # all alive tiles are in one col
                # are there even any in the way
                if len(alive_tiles) == len(board.query(col=exp_col, alive=True)):
                    continue
                # ok there are some in the way
                board.kill_multiple(board.query(col=exp_col, alive=True, not_color=color))
                did_something = True
        return did_something

    @staticmethod
    def kill_neighbors(board: Board) -> bool:
        """
        Kill tiles that touch every alive tile of a color
        """
        did_something = False
        for color in board.get_colors():
            if board.query(color=color, cat=True):  # kill_cat_neighbors does these
                continue

            alive_tiles = board.query(color=color, alive=True)
            if len(alive_tiles) == 0:
                continue

            # only need to check around one tile, a mutual neighbor has to touch it too
            for neighbor in board.get_neighbors(alive_tiles[0]):
                touches_all = True
                for tile in alive_tiles:
                    if neighbor not in board.get_neighbors(tile):
                        touches_all = False

                if touches_all and board.is_alive(neighbor):
                    board.kill(neighbor)
                    did_something = True
        return did_something

    @staticmethod
    def kill_k_colors_in_k_rows(board: Board) -> bool:
        """
        If k colors only have alive tiles in the same k rows,
        kill all of the other colors in those rows.
        (k = 1 is kill_in_the_way_row)
        """
        did_something = False

        color_rows = {}
        for color in board.get_colors():
            if board.query(color=color, cat=True):
                continue

            rows = set()
            for tile in board.query(color=color, alive=True):
                rows.add(tile[0])
            if len(rows) > 0:
                color_rows[color] = rows

        for k in range(2, len(color_rows)):
            for colors in combinations(color_rows, k):
                # every row these colors can still be in
                rows = set()
                for color in colors:
                    rows.update(color_rows[color])
                if len(rows) != k:
                    continue

                # they need all of these rows, so nobody else gets them
                for row in rows:
                    for tile in board.query(row=row, alive=True):
                        if board.board[tile] not in colors:
                            board.kill(tile)
                            did_something = True
        return did_something

    @staticmethod
    def kill_k_colors_in_k_cols(board: Board) -> bool:
        """
        If k colors only have alive tiles in the same k cols,
        kill all of the other colors in those cols.
        (k = 1 is kill_in_the_way_col)
        """
        did_something = False

        color_cols = {}
        for color in board.get_colors():
            if board.query(color=color, cat=True):
                continue

            cols = set()
            for tile in board.query(color=color, alive=True):
                cols.add(tile[1])
            if len(cols) > 0:
                color_cols[color] = cols

        for k in range(2, len(color_cols)):
            for colors in combinations(color_cols, k):
                # every col these colors can still be in
                cols = set()
                for color in colors:
                    cols.update(color_cols[color])
                if len(cols) != k:
                    continue

                # they need all of these cols, so nobody else gets them
                for col in cols:
                    for tile in board.query(col=col, alive=True):
                        if board.board[tile] not in colors:
                            board.kill(tile)
                            did_something = True
        return did_something

    @staticmethod
    def kill_already_catted_tiles(board: Board) -> bool:
        """
        Kill the rest of a color once it has a cat
        """

        did_something = False

        colors_w_cats = []
        for cat_tile in board.query(cat=True):
            colors_w_cats.append(board.get_color(cat_tile))

        for color in colors_w_cats:
            targets = board.query(alive=True, color=color, cat=False)
            if len(targets) >= 1: did_something = True
            board.kill_multiple(targets)

        return did_something

    @staticmethod
    def bruteforce(board: Board) -> bool:
        """
        Only for when every other rule is stuck.
        It finds the whole solution but only places one cat, so the other rules can keep going
        """
        # where each color's cat could go
        options = []
        for color in board.get_colors():
            tiles = board.query(color=color, cat=True)
            if len(tiles) == 0: # no cat yet, so it could be any alive one
                tiles = board.query(color=color, alive=True)
            options.append(tiles)

        if len(options) != len(board.board):
            return False
        options.sort(key=len) # smallest colors first, less guessing

        def can_place(tile, cats):
            for cat in cats:
                if tile[0] == cat[0]: # same row
                    return False
                if tile[1] == cat[1]: # same col
                    return False
                if tile in board.get_neighbors(cat):
                    return False
            return True

        def search(cats):
            # one cat per color, so we are done
            if len(cats) == len(options):
                return cats

            for tile in options[len(cats)]:
                if not can_place(tile, cats):
                    continue
                solution = search(cats + [tile])
                if solution is not None:
                    return solution
            return None # dead end, go back and try another tile

        solution = search([])
        if solution is None:
            return False

        for tile in solution:
            if not board.is_cat(tile):
                board.cat(tile)
                return True
        return False
