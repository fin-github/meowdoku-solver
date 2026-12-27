from .board_gen import board_from_file, load_board
from .solver import solve, SolveStats
from .dokutypes import Board
from datetime import datetime
from pathlib import Path
import argparse
import json
import numpy as np
import time

LOG_FILE = Path(__file__).with_name("solves.log")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("options", nargs="*", help="image=PATH and/or multi_solve=N")
    args = parser.parse_args()

    args.image, args.multi_solve = None, 1
    for option in args.options:
        if option.startswith("multi_solve=") or option.isdigit():
            args.multi_solve = int(option.removeprefix("multi_solve="))
        else:
            args.image = option.removeprefix("image=")

    solve_board(args)

def solve_board(args):
    """
    Solves the board from the image, clipboard or cache
    """
    image_path = args.image
    solve_times = args.multi_solve

    
    if image_path is None:
        board, source = load_board()
        print(f"There is no passed image arg!\nAutomatically solving the {source}.")
        if source == "clipboard":
            image_path = source
    else:
        print(f"Found passed image at path {image_path}")
        board = board_from_file(image_path)

    if board is None:
        print("Could not read a board")
        return
    print("Processed board as:")
    print(board.board)
    print(f"Solving {solve_times} times")
    solves: list[SolveStats] = []
    for i in range(0, solve_times):
        res, stats = solve(Board(board.board))
        total_time = stats.end_time - stats.start_time
        print("---------------SOLVE---------------")
        print(f"Solved!\nTime:{round(total_time, 5)}")
        print(stats)
        print("-----Solution:-----")
        print(res.board)
        solves.append(stats)


    print("Solves Finished")

    # get average times
    times = []
    for solvestat in solves:
        times.append(solvestat.end_time - solvestat.start_time)
    avg_time = np.average(times)
    del times


    print(f"""
------TOTAL SOLVE STATS------
Solves: {solve_times}
Avg Time: {round(avg_time, 5)}""")

    log_solve(image_path, board, res, solves, avg_time)

def log_solve(image_path, board, solution, solves, avg_time):
    """
    Adds one line of JSON to the log file for this run
    """
    if not solves:
        return
    entry = {
        "time": datetime.now().isoformat(timespec="seconds"),
        "image": image_path,  # "clipboard", or null if it came from the cache
        "board": board.board.tolist(),
        "solution": solution.board.tolist(),
        "solves": len(solves),
        "avg_seconds": round(float(avg_time), 5),
        "steps": solves[-1].steps,
    }
    with LOG_FILE.open("a") as log:
        log.write(json.dumps(entry) + "\n")
    print(f"Logged to {LOG_FILE}")