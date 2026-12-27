from collections.abc import Generator
from dataclasses import dataclass

import time
import numpy as np
from .dokutypes import Board, Step
from .rules import Rules
from rich import print



@dataclass
class SolveStats:
    did_solve: bool
    steps: int
    start_time: float
    end_time: float
    cats: int
    wasted_attempts: int
    hit_attempts: int

    def __str__(self) -> str:
        return f"""---Solve Stats
did_solve: {self.did_solve}
steps: {self.steps}
end_time: {self.end_time}
cats: {self.cats}
wasted_attempts: {self.wasted_attempts}
hit_attempts: {self.hit_attempts}"""

def solve(board: Board) -> tuple[Board, SolveStats]: # returns as a solution board
    rules = Rules.get_all_rules()
    succeeds = 0
    fails = 0
    steps = 0
    start_time = time.time()
    stuck = False
    while not board.is_filled():
        before = (board.killed.sum(), board.cats.sum())
        # nothing worked last time, so guess
        if stuck:
            rules_to_run = (Rules.bruteforce,)
        else:
            rules_to_run = rules

        for rule in rules_to_run:
            print(f"Running rule {rule.__name__}")
            res = rule(board)
            if res is True: 
                succeeds += 1
                print("[green]Success[/]")
            else:
                fails += 1
                print("[red]Fail[/]")
            steps += 1

        after = (board.killed.sum(), board.cats.sum())
        if after == before:
            if stuck: # even bruteforce couldn't
                raise ValueError("Stuck: this board has no solution")
            stuck = True
        else:
            stuck = False
    end = time.time()

    finalstats = SolveStats(
        did_solve=True,
        steps=steps,
        start_time=start_time,
        end_time=end,
        cats=int(board.cats.sum()),
        wasted_attempts=fails,
        hit_attempts=succeeds
    )
    return (Board(board.cats.astype(int), is_solution_board=True), finalstats)



def dbg_solve(board: Board) -> Generator[Step, None, tuple[Board, SolveStats]]:
    """
    Like func solve, although has yields in it live carrying out information,
    while solving.

    This allows for the visualizer to work in realtime.
    It also is slower, and more annoying to deal with.

    You have to run the function, but keep nexting it,
    making it annoying to deal with (and slow!)
    """
    rules = Rules.get_all_rules()
    succeeds = 0
    fails = 0
    steps = 0
    start_time = time.time()
    stuck = False
    while not board.is_filled():
        before = (board.killed.sum(), board.cats.sum())
        # nothing worked last time, so guess
        if stuck:
            rules_to_run = (Rules.bruteforce,)
        else:
            rules_to_run = rules

        for rule in rules_to_run:
            print(f"Running rule {rule.__name__}")
            yield Step(
                anything_changed=False,
                step_type="rulestarting",
                rule=rule.__name__,
                new_board=None
            )
            rule_before = (board.killed.sum(), board.cats.sum())
            res = rule(board)
            if res is True: 
                succeeds += 1
                print("[green]Success[/]")
            else:
                fails += 1
                print("[red]Fail[/]")
            steps += 1
            # copy it, the solver keeps changing the board
            snapshot = Board(board.board)
            snapshot.killed = board.killed.copy()
            snapshot.cats = board.cats.copy()
            rule_after = (board.killed.sum(), board.cats.sum())
            yield Step(
                anything_changed=rule_after != rule_before,
                step_type="rulehit" if res is True else "rulemiss",
                rule=rule.__name__,
                new_board=snapshot
            )

        after = (board.killed.sum(), board.cats.sum())
        if after == before:
            if stuck: # even bruteforce couldn't
                raise ValueError("Stuck: this board has no solution")
            stuck = True
        else:
            stuck = False
    end = time.time()

    finalstats = SolveStats(
        did_solve=True,
        steps=steps,
        start_time=start_time,
        end_time=end,
        cats=int(board.cats.sum()),
        wasted_attempts=fails,
        hit_attempts=succeeds
    )
    return (Board(board.cats.astype(int), is_solution_board=True), finalstats)