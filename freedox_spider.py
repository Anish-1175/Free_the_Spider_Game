from __future__ import annotations

import math
import random
import sys
import tkinter as tk
from dataclasses import dataclass
from typing import Optional


# ------------------------- Maze and stack / DFS -------------------------

# Name, change in row, change in column, opposite wall.
DIRECTIONS = (
    ("N", -1, 0, "S"),
    ("E", 0, 1, "W"),
    ("S", 1, 0, "N"),
    ("W", 0, -1, "E"),
)

Cell = tuple[int, int]


class Maze:
    """Perfect square maze: every cell is reachable and paths are unique."""

    def __init__(self, size: int, rng: Optional[random.Random] = None):
        if size < 3:
            raise ValueError("Maze size must be at least 3")
        self.size = size
        self.start = (0, 0)
        self.exit = (size - 1, size - 1)
        self.walls = [[set("NESW") for _ in range(size)] for _ in range(size)]
        self._rng = rng if rng is not None else random.Random()
        self._generate()

    def _generate(self) -> None:
        """Iterative recursive-backtracker maze generation (no recursion)."""
        seen = {self.start}
        to_visit = [self.start]
        while to_visit:
            r, c = to_visit[-1]
            choices = []
            for wall, dr, dc, opposite in DIRECTIONS:
                nr, nc = r + dr, c + dc
                if 0 <= nr < self.size and 0 <= nc < self.size and (nr, nc) not in seen:
                    choices.append((wall, opposite, nr, nc))
            if not choices:
                to_visit.pop()
                continue
            wall, opposite, nr, nc = self._rng.choice(choices)
            self.walls[r][c].remove(wall)
            self.walls[nr][nc].remove(opposite)
            seen.add((nr, nc))
            to_visit.append((nr, nc))

    def open_neighbors(self, cell: Cell):
        """Neighbors with no wall, in a consistent DFS search order."""
        r, c = cell
        for wall, dr, dc, _ in DIRECTIONS:
            nr, nc = r + dr, c + dc
            if (
                0 <= nr < self.size
                and 0 <= nc < self.size
                and wall not in self.walls[r][c]
            ):
                yield (nr, nc)


@dataclass(frozen=True)
class Move:
    operation: str
    source: Cell
    destination: Cell
    entry: Cell
    won: bool = False


class DepthFirstSpider:
    """Each step performs exactly one explicit stack PUSH or POP."""

    def __init__(self, maze: Maze):
        self.maze = maze
        self.stack: list[Cell] = [maze.start]  # PUSH A as required
        self.visited: set[Cell] = {maze.start}
        self.popped: set[Cell] = set()
        self.total_moves = 0  # Physical cell-to-cell movements, forward + backward
        self.pushes = 1       # The starting cell A is the first push
        self.pop_count = 0
        self.won = maze.start == maze.exit

    @property
    def current(self) -> Cell:
        return self.stack[-1]

    def step(self) -> Optional[Move]:
        if self.won:
            return None
        current = self.current
        for nxt in self.maze.open_neighbors(current):
            if nxt not in self.visited:
                self.visited.add(nxt)
                self.stack.append(nxt)  # PUSH
                self.pushes += 1
                self.total_moves += 1
                self.won = nxt == self.maze.exit
                return Move("PUSH", current, nxt, nxt, self.won)

        # All neighbors are blocked or previously visited: backtrack.
        if len(self.stack) == 1:
            raise RuntimeError("Maze unexpectedly has no path to B")
        dead_end = self.stack.pop()  # POP
        self.popped.add(dead_end)
        self.pop_count += 1
        self.total_moves += 1
        return Move("POP", dead_end, self.current, dead_end)


def make_interesting_maze(size: int) -> Maze:
    """Prefer a maze where the DFS animation actually demonstrates POPs."""
    rng = random.Random(random.SystemRandom().getrandbits(64))
    best_maze = None
    best_pop_count = -1
    desired = max(4, size // 2)
    for _ in range(36):
        maze = Maze(size, rng)
        spider = DepthFirstSpider(maze)
        while not spider.won:
            spider.step()
        if spider.pop_count >= desired:
            return maze
        if spider.pop_count > best_pop_count:
            best_pop_count, best_maze = spider.pop_count, maze
    assert best_maze is not None
    return best_maze


# ------------------------------- Appearance -----------------------------

BG = "#0A101D"
SURFACE = "#111D30"
SURFACE_2 = "#182941"
CARD = "#14243A"
STROKE = "#28415B"
TEXT = "#EDF6FE"
MUTED = "#90A9C3"
CYAN = "#58E2ED"
TEAL = "#2EC3AF"
YELLOW = "#F7C869"
RED = "#F77B91"
RED_DARK = "#44243A"
BLUE = "#233C55"


def rounded_rectangle(canvas: tk.Canvas, x1, y1, x2, y2, radius=12, **kwargs):
    """Draw a rounded rectangle without relying on external image assets."""
    radius = max(0, min(radius, (x2-x1)/2, (y2-y1)/2))
    pts = [
        x1+radius, y1, x2-radius, y1, x2, y1, x2, y1+radius,
        x2, y2-radius, x2, y2, x2-radius, y2, x1+radius, y2,
        x1, y2, x1, y2-radius, x1, y1+radius, x1, y1,
    ]
    return canvas.create_polygon(pts, smooth=True, splinesteps=12, **kwargs)


def new_button(parent, text, action, *, accent=False, width=13):
    default = CYAN if accent else SURFACE_2
    fg = BG if accent else TEXT
    hover = "#90F2F1" if accent else "#24415F"
    b = tk.Button(
        parent, text=text, command=action, font=("DejaVu Sans", 10, "bold"),
        bg=default, fg=fg, activebackground=hover, activeforeground=BG if accent else TEXT,
        width=width, height=2, bd=0, highlightthickness=0,
        relief="flat", cursor="hand2", disabledforeground=MUTED,
    )
    b.bind("<Enter>", lambda e: b.config(bg=hover) if b["state"] == "normal" else None)
    b.bind("<Leave>", lambda e: b.config(bg=default) if b["state"] == "normal" else None)
    return b


def draw_spider(canvas: tk.Canvas, x: float, y: float, scale: float = 1.0,
                tag: str = "spider") -> None:
    """A recognizable cartoon spider, all drawn with Tk Canvas primitives."""
    s = scale
    # Subtle glow under the spider.
    canvas.create_oval(x-17*s, y-16*s, x+17*s, y+17*s,
                       fill="#206B82", outline="", tags=tag)
    # Four legs on each side, each with a bend.
    for side in (-1, 1):
        for index, spread in enumerate((-1.3, -0.45, 0.45, 1.3)):
            sx, sy = x+side*7*s, y+spread*5*s
            knee_x, knee_y = x+side*(14+index%2*2)*s, y+spread*10*s
            end_x, end_y = x+side*(19+index%2*2)*s, y+spread*15*s
            canvas.create_line(sx, sy, knee_x, knee_y, end_x, end_y,
                               fill="#FFB5D5", width=max(1.3, 2.5*s),
                               smooth=True, capstyle="round", tags=tag)
    canvas.create_oval(x-10*s, y-9*s, x+10*s, y+11*s,
                       fill="#9A79EB", outline="#D6BCFF", width=max(1, 1.4*s), tags=tag)
    canvas.create_oval(x-8*s, y-11*s, x+8*s, y+5*s,
                       fill="#B99BFF", outline="", tags=tag)
    for dx in (-3.3, 3.3):
        canvas.create_oval(x+(dx-2)*s, y-5*s, x+(dx+2)*s, y-1*s,
                           fill="#FFFFFF", outline="", tags=tag)
        canvas.create_oval(x+(dx-0.3)*s, y-3.6*s, x+(dx+1.3)*s, y-2*s,
                           fill=BG, outline="", tags=tag)
    canvas.create_arc(x-3*s, y-3*s, x+3*s, y+5*s,
                      start=210, extent=120, style="arc",
                      outline="#4B315F", width=max(1, 1.2*s), tags=tag)


# ------------------------------- Tkinter app ----------------------------

class FreedoxApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        root.title("FREEDOX  |  Free the Spider")
        root.configure(bg=BG)
        root.geometry("1230x790")
        root.minsize(980, 660)

        self.maze_size = 11
        self.maze: Optional[Maze] = None
        self.solver: Optional[DepthFirstSpider] = None
        self.playing = False
        self.animating = False
        self.display_position: tuple[float, float] = (0.0, 0.0)
        self.animation_job = None
        self.next_job = None
        self.speed_value = tk.DoubleVar(value=6.0)
        self.log: list[str] = []
        self.last_operation = "PUSH A (0,0)"
        self.screen: Optional[tk.Frame] = None

        root.bind("<space>", self._key_play)
        root.bind("<Right>", self._key_step)
        root.bind("<n>", self._key_new)
        root.bind("<r>", self._key_restart)
        root.bind("<Escape>", self._key_home)
        root.protocol("WM_DELETE_WINDOW", self._close)
        self.show_home()

    def _close(self):
        self.cancel_jobs()
        self.root.destroy()

    def _key_play(self, event=None):
        if self.solver is not None and self.screen_mode == "game":
            self.toggle_play()

    def _key_step(self, event=None):
        if self.solver is not None and self.screen_mode == "game":
            self.step_once()

    def _key_new(self, event=None):
        if self.screen_mode == "game":
            self.new_maze()

    def _key_restart(self, event=None):
        if self.screen_mode == "game":
            self.restart_maze()

    def _key_home(self, event=None):
        if self.screen_mode == "game":
            self.show_home()

    def cancel_jobs(self) -> None:
        for name in ("animation_job", "next_job"):
            job = getattr(self, name)
            if job is not None:
                try:
                    self.root.after_cancel(job)
                except tk.TclError:
                    pass
                setattr(self, name, None)
        self.playing = False
        self.animating = False

    def _clear_screen(self, mode: str):
        self.cancel_jobs()
        if self.screen is not None:
            self.screen.destroy()
        self.screen_mode = mode
        self.screen = tk.Frame(self.root, bg=BG)
        self.screen.pack(fill="both", expand=True)

    def show_home(self):
        self._clear_screen("home")
        self.solver = None
        page = self.screen

        top = tk.Frame(page, bg=BG)
        top.pack(fill="x", padx=50, pady=(35, 0))
        tk.Label(top, text="◈  FREEDOX", bg=BG, fg=CYAN,
                 font=("DejaVu Sans", 17, "bold")).pack(side="left")
        tk.Label(top, text="DSA GAME 01     /     STACK + DFS",
                 bg=BG, fg=MUTED, font=("DejaVu Sans", 10, "bold")).pack(side="right")

        hero = tk.Frame(page, bg=BG)
        hero.pack(fill="both", expand=True, padx=48, pady=(18, 22))
        hero.grid_columnconfigure(0, weight=4)
        hero.grid_columnconfigure(1, weight=5)
        hero.grid_rowconfigure(0, weight=1)
        left = tk.Frame(hero, bg=BG)
        left.grid(row=0, column=0, sticky="nsew", padx=(8, 24))
        right = tk.Frame(hero, bg=SURFACE, highlightbackground=STROKE,
                         highlightthickness=1)
        right.grid(row=0, column=1, sticky="nsew")

        tk.Label(left, text="A LITTLE SPIDER.\nA BIG MAZE.",
                 justify="left", bg=BG, fg=TEXT,
                 font=("DejaVu Sans", 31, "bold")).pack(anchor="w", pady=(56, 14))
        tk.Label(left, text="Help our eight-legged friend find the exit.\nWatch a real stack guide every move —\nand undo every dead end.",
                 justify="left", bg=BG, fg=MUTED,
                 font=("DejaVu Sans", 12),
                 wraplength=400).pack(anchor="w", pady=(0, 30))
        tk.Label(left, text="CHOOSE YOUR MAZE", bg=BG, fg=CYAN,
                 font=("DejaVu Sans", 10, "bold")).pack(anchor="w", pady=(0, 11))

        choices = tk.Frame(left, bg=BG)
        choices.pack(anchor="w", pady=(0, 26))
        self.size_buttons = {}
        for n, label in ((9, "9 × 9"), (11, "11 × 11"), (13, "13 × 13")):
            b = new_button(choices, label, lambda s=n: self.choose_size(s), width=8)
            b.pack(side="left", padx=(0, 8))
            self.size_buttons[n] = b
        self._style_size_buttons()

        new_button(left, "▶   START GAME", self.start_game, accent=True,
                   width=23).pack(anchor="w")
        tk.Label(left, text="Automatic exploration or step-by-step controls.",
                 bg=BG, fg=MUTED, font=("DejaVu Sans", 9)).pack(anchor="w", pady=(16, 0))
        tk.Label(left, text="PUSH forward   /   POP to backtrack   /   Reach B to win",
                 bg=BG, fg="#647F9A", font=("DejaVu Sans", 9)).pack(anchor="w", pady=(9, 0))

        self.home_preview = tk.Canvas(right, bg=SURFACE, highlightthickness=0)
        self.home_preview.pack(fill="both", expand=True, padx=15, pady=15)
        self.home_preview.bind("<Configure>", self.draw_preview)

        foot = tk.Frame(page, bg=BG)
        foot.pack(fill="x", padx=54, pady=(0, 25))
        tk.Label(foot, text="HOW IT WORKS", bg=BG, fg=CYAN,
                 font=("DejaVu Sans", 10, "bold")).pack(side="left", padx=(0, 20))
        tk.Label(foot, text="01  Start at A       02  Explore neighbors       03  POP dead ends       04  Escape at B",
                 bg=BG, fg=MUTED, font=("DejaVu Sans", 10)).pack(side="left")

    def choose_size(self, size: int):
        self.maze_size = size
        self._style_size_buttons()

    def _style_size_buttons(self):
        for size, button in self.size_buttons.items():
            button.config(
                bg=CYAN if size == self.maze_size else SURFACE_2,
                fg=BG if size == self.maze_size else TEXT,
                activebackground=CYAN,
            )

    def draw_preview(self, event=None):
        c = self.home_preview
        if not c.winfo_exists():
            return
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if w < 80 or h < 80:
            return
        c.create_text(30, 32, text="THE ESCAPE ROUTE", anchor="w",
                      fill=TEXT, font=("DejaVu Sans", 12, "bold"))
        c.create_text(30, 56, text="Every dead end is a lesson in backtracking.",
                      anchor="w", fill=MUTED, font=("DejaVu Sans", 9))
        n = 7
        cell = min((w-76)/n, (h-125)/n)
        left = (w - n*cell)/2
        top = 95 + max(0, (h-125-n*cell)/2)
        # Fixed visual example of a maze, solved using the same real DFS engine.
        preview = Maze(n, random.Random(272))
        bot = DepthFirstSpider(preview)
        while not bot.won:
            bot.step()
        for r in range(n):
            for col in range(n):
                x, y = left+col*cell, top+r*cell
                fill = RED_DARK if (r, col) in bot.popped else (
                    BLUE if (r, col) in bot.stack else SURFACE_2)
                c.create_rectangle(x+1, y+1, x+cell-1, y+cell-1,
                                   fill=fill, outline="")
                walls = preview.walls[r][col]
                if "N" in walls:
                    c.create_line(x, y, x+cell, y, fill="#7F9AB5", width=2)
                if "W" in walls:
                    c.create_line(x, y, x, y+cell, fill="#7F9AB5", width=2)
                if r == n-1 and "S" in walls:
                    c.create_line(x, y+cell, x+cell, y+cell, fill="#7F9AB5", width=2)
                if col == n-1 and "E" in walls:
                    c.create_line(x+cell, y, x+cell, y+cell, fill="#7F9AB5", width=2)
        pts = []
        for r, col in bot.stack:
            pts.extend((left+(col+.5)*cell, top+(r+.5)*cell))
        if len(pts) >= 4:
            c.create_line(*pts, fill=CYAN, width=max(2, cell*.11),
                          capstyle="round", joinstyle="round")
        sr, sc = preview.start
        er, ec = preview.exit
        c.create_text(left+(sc+.5)*cell, top+(sr+.5)*cell, text="A",
                      fill=YELLOW, font=("DejaVu Sans", 13, "bold"))
        c.create_text(left+(ec+.5)*cell, top+(er+.5)*cell, text="B",
                      fill=TEAL, font=("DejaVu Sans", 13, "bold"))
        if len(bot.stack) > 3:
            r, col = bot.stack[len(bot.stack)//2]
            draw_spider(c, left+(col+.5)*cell, top+(r+.5)*cell,
                        scale=min(1.15, cell/36), tag="preview_spider")

    def start_game(self):
        self._clear_screen("game")
        page = self.screen
        top = tk.Frame(page, bg=BG)
        top.pack(fill="x", padx=26, pady=(16, 12))
        left_heading = tk.Frame(top, bg=BG)
        left_heading.pack(side="left")
        tk.Label(left_heading, text="◈  FREEDOX", bg=BG, fg=TEXT,
                 font=("DejaVu Sans", 22, "bold")).pack(anchor="w")
        tk.Label(left_heading, text="FREE THE SPIDER   /   DEPTH-FIRST SEARCH",
                 bg=BG, fg=MUTED, font=("DejaVu Sans", 9, "bold")).pack(anchor="w")
        new_button(top, "⌂   HOME", self.show_home, width=11).pack(side="right", padx=(10, 0))
        self.banner_text = tk.StringVar(value="Ready to explore. Press AUTO PLAY or STEP.")
        tk.Label(top, textvariable=self.banner_text, bg=BG, fg=CYAN,
                 font=("DejaVu Sans", 10), anchor="e").pack(side="right")

        body = tk.Frame(page, bg=BG)
        body.pack(fill="both", expand=True, padx=24)
        body.grid_columnconfigure(0, weight=1)
        body.grid_columnconfigure(1, weight=0)
        body.grid_rowconfigure(0, weight=1)

        board_frame = tk.Frame(body, bg=SURFACE,
                               highlightbackground=STROKE, highlightthickness=1)
        board_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        self.board = tk.Canvas(board_frame, bg=SURFACE, highlightthickness=0)
        self.board.pack(fill="both", expand=True, padx=10, pady=10)
        self.board.bind("<Configure>", lambda ev: self.draw_board())

        side = tk.Frame(body, bg=SURFACE, width=315,
                        highlightbackground=STROKE, highlightthickness=1)
        side.grid(row=0, column=1, sticky="nsew")
        side.grid_propagate(False)
        side.grid_columnconfigure(0, weight=1)
        side.grid_rowconfigure(3, weight=1)

        tk.Label(side, text="LIVE STACK", bg=SURFACE, fg=TEXT,
                 font=("DejaVu Sans", 15, "bold")).grid(row=0, column=0,
                                                        sticky="w", padx=18, pady=(18, 3))
        tk.Label(side, text="LIFO   •   TOP = SPIDER'S CURRENT CELL",
                 bg=SURFACE, fg=MUTED, font=("DejaVu Sans", 9)).grid(
                     row=1, column=0, sticky="w", padx=18, pady=(0, 12))

        stats = tk.Frame(side, bg=SURFACE)
        stats.grid(row=2, column=0, sticky="ew", padx=14)
        for idx in range(3):
            stats.grid_columnconfigure(idx, weight=1)
        self.moves_text = tk.StringVar()
        self.pops_text = tk.StringVar()
        self.depth_text = tk.StringVar()
        for idx, (label, variable, colour) in enumerate((
            ("MOVES", self.moves_text, TEXT),
            ("POPPED", self.pops_text, RED),
            ("STACK", self.depth_text, CYAN),
        )):
            tile = tk.Frame(stats, bg=SURFACE_2)
            tile.grid(row=0, column=idx, sticky="ew", padx=3)
            tk.Label(tile, text=label, bg=SURFACE_2, fg=MUTED,
                     font=("DejaVu Sans", 8, "bold")).pack(pady=(8, 1))
            tk.Label(tile, textvariable=variable, bg=SURFACE_2, fg=colour,
                     font=("DejaVu Sans", 18, "bold")).pack(pady=(0, 8))

        self.stack_canvas = tk.Canvas(side, bg=SURFACE, highlightthickness=0)
        self.stack_canvas.grid(row=3, column=0, sticky="nsew", padx=13, pady=(13, 4))
        self.stack_canvas.bind("<Configure>", lambda ev: self.draw_stack())

        bottom_side = tk.Frame(side, bg=SURFACE)
        bottom_side.grid(row=4, column=0, sticky="ew", padx=18, pady=(4, 15))
        tk.Label(bottom_side, text="LATEST OPERATION", bg=SURFACE, fg=MUTED,
                 font=("DejaVu Sans", 9, "bold")).pack(anchor="w")
        self.operation_text = tk.StringVar()
        tk.Label(bottom_side, textvariable=self.operation_text, bg=SURFACE, fg=YELLOW,
                 font=("DejaVu Sans", 10, "bold"), anchor="w").pack(
                     fill="x", anchor="w", pady=(5, 10))
        self.history_text = tk.StringVar()
        tk.Label(bottom_side, textvariable=self.history_text, bg=SURFACE,
                 fg=MUTED, justify="left", anchor="nw",
                 font=("DejaVu Sans Mono", 9), height=4).pack(fill="x")

        controls = tk.Frame(page, bg=BG)
        controls.pack(fill="x", padx=24, pady=(13, 15))
        self.play_button = new_button(controls, "▶  AUTO PLAY", self.toggle_play,
                                      accent=True, width=15)
        self.play_button.pack(side="left", padx=(0, 8))
        self.step_button = new_button(controls, "→  STEP", self.step_once, width=10)
        self.step_button.pack(side="left", padx=(0, 8))
        new_button(controls, "↺  RESTART", self.restart_maze, width=12).pack(
            side="left", padx=(0, 8))
        new_button(controls, "+  NEW MAZE", self.new_maze, width=13).pack(side="left")
        speed_box = tk.Frame(controls, bg=BG)
        speed_box.pack(side="right", padx=(12, 0))
        tk.Label(speed_box, text="ANIMATION SPEED", bg=BG, fg=MUTED,
                 font=("DejaVu Sans", 9, "bold")).pack(anchor="e")
        tk.Scale(speed_box, from_=1, to=10, resolution=1, orient="horizontal",
                 showvalue=False, variable=self.speed_value, length=160,
                 bg=BG, fg=TEXT, troughcolor=SURFACE_2, activebackground=CYAN,
                 highlightthickness=0, bd=0).pack(anchor="e")
        tk.Label(controls, text="SPACE  play/pause     →  step     R  restart     N  new",
                 bg=BG, fg=MUTED, font=("DejaVu Sans", 9)).pack(
                     side="right", padx=(5, 10))

        self.new_maze()

    def new_maze(self):
        self.cancel_jobs()
        self.maze = make_interesting_maze(self.maze_size)
        self.restart_maze()

    def restart_maze(self):
        self.cancel_jobs()
        if self.maze is None:
            return
        self.solver = DepthFirstSpider(self.maze)
        self.display_position = (0.0, 0.0)
        self.last_operation = "PUSH A  (0,0)"
        self.log = ["PUSH A  (0,0)"]
        self.banner_text.set("Spider at A. Find an open, unvisited neighbor.")
        self._refresh_ui()
        self.draw_board()

    def _refresh_ui(self):
        if self.solver is None or self.screen_mode != "game":
            return
        spider = self.solver
        self.moves_text.set(str(spider.total_moves))
        self.pops_text.set(str(spider.pop_count))
        self.depth_text.set(str(len(spider.stack)))
        self.operation_text.set(self.last_operation)
        self.history_text.set("\n".join(self.log[-4:][::-1]))
        self.play_button.config(text="Ⅱ  PAUSE" if self.playing else "▶  AUTO PLAY",
                                state="disabled" if spider.won else "normal")
        self.step_button.config(
            state="disabled" if (spider.won or self.playing or self.animating) else "normal"
        )
        self.draw_stack()

    def toggle_play(self):
        if self.solver is None or self.solver.won:
            return
        self.playing = not self.playing
        if not self.playing and self.next_job is not None:
            self.root.after_cancel(self.next_job)
            self.next_job = None
        self._refresh_ui()
        if self.playing and not self.animating:
            self._advance()

    def step_once(self):
        if self.solver is None or self.solver.won or self.animating:
            return
        self.playing = False
        if self.next_job is not None:
            self.root.after_cancel(self.next_job)
            self.next_job = None
        self._advance()

    def _advance(self):
        self.next_job = None
        if self.solver is None or self.animating or self.solver.won:
            return
        event = self.solver.step()
        assert event is not None
        r, col = event.entry
        label = "B" if event.entry == self.maze.exit else (
            "A" if event.entry == self.maze.start else f"({r},{col})"
        )
        self.last_operation = f"{event.operation}  {label}"
        self.log.append(self.last_operation)
        if event.operation == "PUSH":
            self.banner_text.set(f"PUSH {label}  — exploring an unvisited cell")
        else:
            self.banner_text.set(f"POP {label}  — dead end, backtracking!")
        self.animating = True
        self._refresh_ui()
        self._animate_event(event)

    def _animate_event(self, event: Move):
        frames = 12
        # Slider 1 = slow, 10 = fast.
        duration_ms = max(90, 490 - int(self.speed_value.get()) * 40)
        frame_delay = max(8, duration_ms // frames)
        fr, fc = event.source
        tr, tc = event.destination

        def frame(index: int):
            self.animation_job = None
            amount = index / frames
            # Ease in/out; never overshoots the destination.
            smooth = amount * amount * (3 - 2 * amount)
            self.display_position = (
                fr + (tr-fr)*smooth,
                fc + (tc-fc)*smooth,
            )
            self.draw_board()
            if index < frames:
                self.animation_job = self.root.after(frame_delay, frame, index+1)
            else:
                self.animating = False
                if event.won:
                    self.playing = False
                    self.banner_text.set("FREEDOM!  The stack is the final A → B path.")
                    self.draw_board()
                elif self.playing:
                    self.next_job = self.root.after(60, self._advance)
                self._refresh_ui()

        frame(0)

    def draw_stack(self):
        if self.solver is None or self.screen_mode != "game":
            return
        c = self.stack_canvas
        if not c.winfo_exists():
            return
        c.delete("all")
        width, height = c.winfo_width(), c.winfo_height()
        if width < 50:
            return
        c.create_text(10, 10, text="TOP ↓", anchor="nw", fill=CYAN,
                      font=("DejaVu Sans", 9, "bold"))
        stack = self.solver.stack
        visible = max(1, int((height - 35) // 31))
        for i, (r, col) in enumerate(reversed(stack[-visible:])):
            top = i == 0
            y = 33 + i*31
            rounded_rectangle(c, 7, y, width-7, y+26, 7,
                              fill="#1C5261" if top else SURFACE_2, outline="")
            text = "A   START" if (r, col) == self.maze.start else (
                "B   EXIT" if (r, col) == self.maze.exit else f"CELL   ({r}, {col})"
            )
            c.create_text(19, y+13, text=text, anchor="w", fill=TEXT,
                          font=("DejaVu Sans Mono", 9, "bold" if top else "normal"))
            c.create_text(width-19, y+13, text=str(len(stack)-i),
                          anchor="e", fill=CYAN if top else MUTED,
                          font=("DejaVu Sans Mono", 9))
        if len(stack) > visible:
            c.create_text(width/2, height-4, text=f"+ {len(stack)-visible} older entries",
                          anchor="s", fill=MUTED, font=("DejaVu Sans", 9))

    def draw_board(self):
        if self.solver is None or self.maze is None or self.screen_mode != "game":
            return
        c = self.board
        if not c.winfo_exists():
            return
        c.delete("all")
        width, height = c.winfo_width(), c.winfo_height()
        if width < 100 or height < 100:
            return
        n = self.maze.size
        # Leave a footer to display the legend and completed stats.
        available_w = width - 55
        available_h = height - 103
        cell = min(available_w/n, available_h/n)
        if cell < 5:
            return
        span = cell*n
        x0 = (width - span) / 2
        y0 = max(38, (height - 48 - span) / 2)
        c.create_text(24, 17, text="MAZE GRID   /   A → B", anchor="nw",
                      fill=MUTED, font=("DejaVu Sans", 10, "bold"))
        c.create_text(width-23, 17, text=f"{n} × {n} CELLS", anchor="ne",
                      fill=MUTED, font=("DejaVu Sans", 10, "bold"))
        rounded_rectangle(c, x0-11, y0-11, x0+span+11, y0+span+11, 12,
                          fill="#0D1727", outline=STROKE, width=2)

        current_path = set(self.solver.stack)
        for row in range(n):
            for col in range(n):
                pos = (row, col)
                x, y = x0+col*cell, y0+row*cell
                if pos in self.solver.popped:
                    fill = RED_DARK
                elif pos in current_path:
                    fill = "#1E4451"
                elif pos in self.solver.visited:
                    fill = BLUE
                else:
                    fill = "#16243A" if (row+col)%2 else "#182840"
                c.create_rectangle(x+0.5, y+0.5, x+cell-0.5, y+cell-0.5,
                                   fill=fill, outline="")
                if pos in self.solver.popped:
                    inset = cell*.34
                    c.create_line(x+inset, y+inset, x+cell-inset, y+cell-inset,
                                  fill=RED, width=max(1, cell*.052))
                    c.create_line(x+cell-inset, y+inset, x+inset, y+cell-inset,
                                  fill=RED, width=max(1, cell*.052))

        # The stack itself IS the current path; on success it is the final path.
        coords = []
        for row, col in self.solver.stack:
            coords.extend([x0+(col+.5)*cell, y0+(row+.5)*cell])
        if len(coords) >= 4:
            c.create_line(*coords, fill="#143E4D", width=max(6, cell*.31),
                          capstyle="round", joinstyle="round")
            c.create_line(*coords, fill=CYAN if self.solver.won else TEAL,
                          width=max(2, cell*.11), capstyle="round", joinstyle="round")

        # Draw walls after path so passage edges remain clearly visible.
        wall_width = max(2, min(4, cell*.09))
        for row in range(n):
            for col in range(n):
                x, y = x0+col*cell, y0+row*cell
                walls = self.maze.walls[row][col]
                if "N" in walls:
                    c.create_line(x, y, x+cell, y, fill="#9AB6CF", width=wall_width)
                if "W" in walls:
                    c.create_line(x, y, x, y+cell, fill="#9AB6CF", width=wall_width)
                if row == n-1 and "S" in walls:
                    c.create_line(x, y+cell, x+cell, y+cell,
                                  fill="#9AB6CF", width=wall_width)
                if col == n-1 and "E" in walls:
                    c.create_line(x+cell, y, x+cell, y+cell,
                                  fill="#9AB6CF", width=wall_width)

        # Start and exit markers.
        for pos, text, color in ((self.maze.start, "A", YELLOW),
                                 (self.maze.exit, "B", TEAL)):
            r, col = pos
            px, py = x0+(col+.5)*cell, y0+(r+.5)*cell
            marker_size = min(12.5, cell*.23)
            c.create_oval(px-marker_size, py-marker_size,
                          px+marker_size, py+marker_size,
                          fill=SURFACE, outline=color, width=2)
            c.create_text(px, py, text=text, fill=color,
                          font=("DejaVu Sans", max(9, int(cell*.26)), "bold"))

        # The moving spider follows the actual DFS state, including POP moves.
        rr, cc = self.display_position
        sx, sy = x0+(cc+.5)*cell, y0+(rr+.5)*cell
        draw_spider(c, sx, sy, scale=max(.35, min(1.15, cell/42)))

        legend_y = min(height-28, y0+span+27)
        c.create_oval(28, legend_y-5, 38, legend_y+5, fill=TEAL, outline="")
        c.create_text(45, legend_y, text="Current path", anchor="w", fill=MUTED,
                      font=("DejaVu Sans", 9))
        c.create_oval(182, legend_y-5, 192, legend_y+5, fill=RED, outline="")
        c.create_text(199, legend_y, text="Popped (dead end)", anchor="w",
                      fill=MUTED, font=("DejaVu Sans", 9))
        c.create_oval(390, legend_y-5, 400, legend_y+5,
                      fill=YELLOW, outline="")
        c.create_text(407, legend_y, text="Start A", anchor="w", fill=MUTED,
                      font=("DejaVu Sans", 9))

        if self.solver.won and not self.animating:
            # Compact victory banner leaves the entire solved maze visible.
            box_w = min(385, width-32)
            x1, x2 = (width-box_w)/2, (width+box_w)/2
            y1 = max(2, y0-13)
            rounded_rectangle(c, x1, y1, x2, y1+51, 10,
                              fill="#13483F", outline=TEAL, width=2)
            c.create_text(width/2, y1+17, text="✦  THE SPIDER IS FREE!",
                          fill="#E1FFF8", font=("DejaVu Sans", 13, "bold"))
            c.create_text(width/2, y1+38,
                          text=f"Path: {len(self.solver.stack)} cells    •    "
                               f"Moves: {self.solver.total_moves}    •    "
                               f"Popped: {self.solver.pop_count}",
                          fill="#A8F2D8", font=("DejaVu Sans", 9))


def run_self_tests():
    """Tests the algorithm, walls, stack states and win condition without GUI."""
    for size in (3, 5, 9, 11, 13, 17):
        for seed in range(24):
            maze = Maze(size, random.Random(seed))
            assert len(maze.walls) == size
            assert all(len(row) == size for row in maze.walls)
            # Adjacent walls must agree on both sides of the passage.
            for r in range(size):
                for c in range(size):
                    for wall, dr, dc, opposite in DIRECTIONS:
                        nr, nc = r+dr, c+dc
                        if 0 <= nr < size and 0 <= nc < size:
                            assert (wall in maze.walls[r][c]) == (
                                opposite in maze.walls[nr][nc]
                            )
                        else:
                            assert wall in maze.walls[r][c]
            solver = DepthFirstSpider(maze)
            events = []
            assert solver.stack == [(0, 0)] and solver.pushes == 1
            while not solver.won:
                before = list(solver.stack)
                event = solver.step()
                assert event is not None
                events.append(event)
                assert event.destination == solver.current
                assert event.destination in set(maze.open_neighbors(event.source))
                assert len(solver.stack) == len(before) + (1 if event.operation == "PUSH" else -1)
                if event.operation == "PUSH":
                    assert solver.stack[:-1] == before
                else:
                    assert before[:-1] == solver.stack
                    assert event.entry == before[-1]
                    assert event.entry in solver.popped
                    assert event.entry not in solver.stack
                assert len(events) <= 2*size*size
            assert solver.stack[0] == maze.start
            assert solver.stack[-1] == maze.exit
            assert solver.total_moves == len(events)
            assert solver.pushes == len(solver.visited)
            assert solver.pop_count == len(solver.popped)
            assert solver.pushes == len(solver.stack) + solver.pop_count
            assert solver.total_moves == solver.pushes - 1 + solver.pop_count
            assert solver.step() is None
    for n in (9, 11, 13):
        maze = make_interesting_maze(n)
        solver = DepthFirstSpider(maze)
        while not solver.won:
            solver.step()
        assert solver.pop_count >= max(4, n//2)
    print("PASS: 144 generated mazes + 3 backtracking mazes; all DFS/stack checks succeeded.")


def main():
    if "--self-test" in sys.argv:
        run_self_tests()
        return
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        print(f"Cannot open a graphical desktop: {exc}", file=sys.stderr)
        print("Run this game in Windows, macOS, or a Linux graphical session.", file=sys.stderr)
        raise SystemExit(1) from exc
    FreedoxApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
