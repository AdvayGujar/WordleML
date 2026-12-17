"""Interactive Manim version of play_wordle.py with live information-theory panels.

WHY THIS SCRIPT EXISTS: the terminal game prints the entropy suggestion and the feedback,
but not how much information a guess was expected to give versus how much it actually
gave. This scene puts the board in the centre, ranks the top ten entropy guesses on the
left, shows each played guess's expected bits before the guess on the left of its row and
the actual bits from the observed pattern on the right of its row, and updates the ranking
from the surviving viable words after every turn.

Run from the repository root:

    .venv/bin/manim render --renderer=opengl -l scripts/play_wordle_manim.py PlayWordle

Optional environment variables:
    WORDLE_SECRET=tares   fix the secret (must be in data/answers.txt)
    WORDLE_SEED=42        fix the random secret selection
"""

from __future__ import annotations

import sys
import threading
import time
from pathlib import Path
from random import Random

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import numpy as np  # noqa: E402
from manim import *  # noqa: E402
from pyglet.window import key  # noqa: E402

from ml import config as ml_config  # noqa: E402
from scripts.wordle_manim_logic import (  # noqa: E402
    PATTERN_LENGTH,
    TOP_GUESS_COUNT,
    WordleGame,
    _parallel_entropy_scores,
    fixed_secret_from_environment,
    format_bits,
    seed_from_environment,
    top_guesses,
)
from wordle.game import check_guess  # noqa: E402
from wordle.vocabulary import load_answers, load_words  # noqa: E402

# ---------------------------------------------------------------------------
# Manim visual constants
# ---------------------------------------------------------------------------

FONT = "Helvetica Neue"
BACKGROUND = "#121213"
TEXT_COLOR = "#ffffff"
MUTED_COLOR = "#a1a1a1"
ACCENT_COLOR = "#c9b458"
ACTUAL_COLOR = "#8ecdf5"
WIN_COLOR = "#6aaa64"
ERROR_COLOR = "#e05d5d"
PANEL_COLOR = "#1a1a1b"
PANEL_BORDER_COLOR = "#2f2f31"
TILE_EMPTY = "#121213"
TILE_EMPTY_BORDER = "#3a3a3c"
TILE_TYPED_BORDER = "#6b6b6d"
TILE_COLORS = {0: "#787c7e", 1: "#c9b458", 2: "#6aaa64"}

TILE_SIZE = 0.62
TILE_PITCH = 0.70
TILE_RADIUS = 0.07
BOARD_CENTER_X = 0.0
ROW_TOP_Y = 2.05
ROW_PITCH = 0.68
BOARD_TITLE_Y = 3.35
HEADER_Y = 2.72
EXPECTED_EDGE_X = -1.95
ACTUAL_EDGE_X = 1.95
EXPECTED_HEADER_X = -2.75
ACTUAL_HEADER_X = 2.80

PANEL_CENTER_X = -5.25
PANEL_WIDTH = 2.95
PANEL_HEIGHT = 5.2
PANEL_CENTER_Y = 1.05
PANEL_TITLE_Y = 3.30
PANEL_SUBTITLE_Y = 3.02
PANEL_LIST_START_Y = 2.60
PANEL_LIST_STEP = 0.35
PANEL_RANK_X = -6.55
PANEL_WORD_X = -5.95
PANEL_BITS_X = -3.95
PANEL_VIABLE_Y = -1.05

STATUS_Y = -2.35
CONTROLS_Y = -3.05
IDLE_SLEEP_SECONDS = 0.005
DEFAULT_PROMPT = "Type a 5-letter word and press Enter."
CONTROLS_TEXT = (
    "Type a 5-letter word  |  Enter: submit  |  Backspace: delete  |  "
    "R: new game after game over  |  Esc: quit"
)


def _text(content, font_size, color=TEXT_COLOR, weight="NORMAL"):
    return Text(
        content,
        font=FONT,
        font_size=font_size,
        color=color,
        weight=weight,
    )


def _fit_width(mobject, max_width):
    if mobject.width > max_width:
        mobject.scale_to_fit_width(max_width)
    return mobject


def _row_y(row_index):
    return ROW_TOP_Y - row_index * ROW_PITCH


def _tile_center(row_index, column_index):
    x = BOARD_CENTER_X + (column_index - 2) * TILE_PITCH
    return np.array([x, _row_y(row_index), 0.0])


class BoardTile:
    """One Wordle tile: a rounded square plus its current letter."""

    def __init__(self, scene, center):
        self._scene = scene
        self._center = np.array(center, dtype=float)
        self._letter = ""
        self._text = None
        self.rect = RoundedRectangle(
            width=TILE_SIZE,
            height=TILE_SIZE,
            corner_radius=TILE_RADIUS,
            fill_color=TILE_EMPTY,
            fill_opacity=1,
            stroke_color=TILE_EMPTY_BORDER,
            stroke_width=2.5,
        ).move_to(self._center)
        scene.add(self.rect)

    def set_letter(self, letter):
        normalized = letter.upper() if letter else ""
        if normalized == self._letter:
            return
        if self._text is not None:
            self._scene.remove(self._text)
            self._text = None
        self._letter = normalized
        if normalized:
            self._text = _text(normalized, 32, TEXT_COLOR, "BOLD").move_to(self._center)
            self._scene.add(self._text)
            self.rect.set_stroke(TILE_TYPED_BORDER, width=2.5)
        else:
            self.rect.set_stroke(TILE_EMPTY_BORDER, width=2.5)

    def reveal(self, color):
        self.rect.set_fill(color, opacity=1)
        self.rect.set_stroke(color, width=2.5)

    def reset(self):
        self.set_letter("")
        self.rect.set_fill(TILE_EMPTY, opacity=1)
        self.rect.set_stroke(TILE_EMPTY_BORDER, width=2.5)


# ---------------------------------------------------------------------------
# Interactive OpenGL scene
# ---------------------------------------------------------------------------


class PlayWordle(Scene):
    """Live Wordle board with entropy ranking and before/after bits per guess."""

    def construct(self):
        self._require_opengl_renderer()
        self.renderer.background_color = BACKGROUND
        self._answers = load_answers()
        self._rng = Random(seed_from_environment())
        self._fixed_secret = fixed_secret_from_environment()
        self.game = WordleGame(self._next_secret())

        self.quit_interaction = False
        self._dirty = True
        self._ranking_ready = False
        self._opening_ranking_ready = False
        self._opening_ranking = None
        self._preload_error = None
        self._preload_thread = None
        self._loading_text = None
        self._status_text = None
        self._viable_text = None
        self._top_row_objects = []
        self._expected_texts = []
        self._actual_texts = []

        self._build_static_layout()
        self._show_loading_panel()
        self._start_preload()
        if getattr(self.renderer, "window", None) is None:
            return
        self._run_interactive_loop()

    # -- setup ------------------------------------------------------------

    def _require_opengl_renderer(self):
        if config.renderer != RendererType.OPENGL:
            raise RuntimeError(
                "PlayWordle needs the OpenGL renderer; run: "
                ".venv/bin/manim render --renderer=opengl -l "
                "scripts/play_wordle_manim.py PlayWordle"
            )

    def _next_secret(self):
        if self._fixed_secret is not None:
            return self._fixed_secret
        return self._rng.choice(self._answers)

    def _build_static_layout(self):
        self._add_left_panel()
        self._add_board()
        self._add_headers()
        self._add_bottom_text()
        self._update_viable_text()
        self._set_status(DEFAULT_PROMPT, MUTED_COLOR)

    def _add_left_panel(self):
        panel = RoundedRectangle(
            width=PANEL_WIDTH,
            height=PANEL_HEIGHT,
            corner_radius=0.14,
            fill_color=PANEL_COLOR,
            fill_opacity=1,
            stroke_color=PANEL_BORDER_COLOR,
            stroke_width=1.5,
        ).move_to([PANEL_CENTER_X, PANEL_CENTER_Y, 0])
        title = _fit_width(
            _text("TOP 10 NEXT GUESSES", 19, TEXT_COLOR, "BOLD"),
            PANEL_WIDTH - 0.5,
        ).move_to([PANEL_CENTER_X, PANEL_TITLE_Y, 0])
        subtitle = _fit_width(
            _text("expected bits over viable words", 14, MUTED_COLOR),
            PANEL_WIDTH - 0.5,
        ).move_to([PANEL_CENTER_X, PANEL_SUBTITLE_Y, 0])
        self.add(panel, title, subtitle)

    def _add_board(self):
        title = _text("WORDLE", 38, TEXT_COLOR, "BOLD").move_to(
            [BOARD_CENTER_X, BOARD_TITLE_Y, 0]
        )
        self.add(title)
        self._tiles = [
            [BoardTile(self, _tile_center(row, col)) for col in range(PATTERN_LENGTH)]
            for row in range(ml_config.MAX_GUESSES)
        ]

    def _add_headers(self):
        expected_header = _text(
            "EXPECTED\nbefore guess", 15, ACCENT_COLOR
        ).move_to([EXPECTED_HEADER_X, HEADER_Y, 0])
        actual_header = _text(
            "ACTUAL\nafter guess", 15, ACTUAL_COLOR
        ).move_to([ACTUAL_HEADER_X, HEADER_Y, 0])
        self.add(expected_header, actual_header)

    def _add_bottom_text(self):
        controls = _fit_width(
            _text(CONTROLS_TEXT, 15, MUTED_COLOR), 11.5
        ).move_to([BOARD_CENTER_X, CONTROLS_Y, 0])
        self.add(controls)

    # -- opening score preload -------------------------------------------

    def _show_loading_panel(self):
        self._clear_top_rows()
        self._clear_loading_text()
        self._loading_text = _fit_width(
            _text(
                "Computing opening ranking...\n(a few seconds)",
                16,
                MUTED_COLOR,
            ),
            PANEL_WIDTH - 0.5,
        ).move_to([PANEL_CENTER_X, 1.25, 0])
        self.add(self._loading_text)
        self._update_viable_text()
        self._dirty = True

    def _clear_loading_text(self):
        if self._loading_text is not None:
            self.remove(self._loading_text)
            self._loading_text = None

    def _start_preload(self):
        self._preload_thread = threading.Thread(
            target=self._preload_scores,
            daemon=True,
        )
        self._preload_thread.start()

    def _preload_scores(self):
        try:
            words = load_words()
            scores = _parallel_entropy_scores(words)
            self._opening_ranking = top_guesses(
                words, TOP_GUESS_COUNT, scores=scores
            )
        except BaseException as error:  # noqa: BLE001 - surfaced in the scene loop
            self._preload_error = error

    def _poll_preload(self):
        """Check the opening-ranking worker; return True when the scene changed."""
        if self._preload_thread is None or self._preload_thread.is_alive():
            return False
        self._preload_thread = None
        if self._preload_error is not None:
            raise RuntimeError(
                "failed to compute opening ranking: %s" % self._preload_error
            ) from self._preload_error
        self._opening_ranking_ready = True
        if self._ranking_ready:
            return False
        self._ranking_ready = True
        self._refresh_top_panel()
        return True

    # -- panels / text updates -------------------------------------------

    def _clear_top_rows(self):
        for mobject in self._top_row_objects:
            self.remove(mobject)
        self._top_row_objects = []

    def _current_top_guesses(self):
        if (
            self._opening_ranking is not None
            and not self.game.rows
            and self.game.status == "playing"
        ):
            return self._opening_ranking[:TOP_GUESS_COUNT]
        return self.game.top_guesses()

    def _refresh_top_panel(self):
        self._clear_top_rows()
        self._clear_loading_text()
        if self.game.status != "playing":
            message = "Solved!" if self.game.status == "won" else "Out of guesses"
            color = WIN_COLOR if self.game.status == "won" else ERROR_COLOR
            notice = _text(message, 20, color, "BOLD").move_to(
                [PANEL_CENTER_X, 1.2, 0]
            )
            self._top_row_objects.append(notice)
            self.add(notice)
        else:
            for rank, score in enumerate(self._current_top_guesses(), start=1):
                self._add_top_row(rank, score)
        self._update_viable_text()
        self._dirty = True

    def _add_top_row(self, rank, score):
        y = PANEL_LIST_START_Y - (rank - 1) * PANEL_LIST_STEP
        rank_text = _text(f"{rank}.", 17, MUTED_COLOR).move_to(
            [PANEL_RANK_X, y, 0], aligned_edge=LEFT
        )
        word_text = _text(score.word.upper(), 19, TEXT_COLOR, "BOLD").move_to(
            [PANEL_WORD_X, y, 0], aligned_edge=LEFT
        )
        bits_text = _text(format_bits(score.bits), 17, ACCENT_COLOR).move_to(
            [PANEL_BITS_X, y, 0], aligned_edge=RIGHT
        )
        group = VGroup(rank_text, word_text, bits_text)
        self._top_row_objects.append(group)
        self.add(group)

    def _update_viable_text(self):
        if self._viable_text is not None:
            self.remove(self._viable_text)
        self._viable_text = _text(
            f"Viable words: {len(self.game.viable):,}", 15, MUTED_COLOR
        ).move_to([PANEL_RANK_X, PANEL_VIABLE_Y, 0], aligned_edge=LEFT)
        self.add(self._viable_text)

    def _set_status(self, message, color):
        if self._status_text is not None:
            self.remove(self._status_text)
        weight = "BOLD" if color in (WIN_COLOR, ERROR_COLOR) else "NORMAL"
        status = _fit_width(
            _text(message, 21, color, weight), 10.8
        ).move_to([BOARD_CENTER_X, STATUS_Y, 0])
        self._status_text = status
        self.add(status)
        self._dirty = True

    def _show_row_bits(self, row_index, row):
        y = _row_y(row_index)
        expected = _text(format_bits(row.expected_bits), 20, ACCENT_COLOR).move_to(
            [EXPECTED_EDGE_X, y, 0], aligned_edge=RIGHT
        )
        actual = _text(format_bits(row.actual_bits), 20, ACTUAL_COLOR, "BOLD").move_to(
            [ACTUAL_EDGE_X, y, 0], aligned_edge=LEFT
        )
        self._expected_texts.append(expected)
        self._actual_texts.append(actual)
        self.add(expected, actual)
        self._dirty = True

    # -- input handlers ---------------------------------------------------

    def on_key_press(self, symbol, modifiers):
        if modifiers & (key.MOD_COMMAND | key.MOD_CTRL):
            return
        if symbol == key.ESCAPE:
            self.quit_interaction = True
            return
        if symbol in (key.RETURN, key.ENTER):
            self._handle_enter()
            return
        if symbol == key.BACKSPACE:
            self._handle_backspace()
            return
        if key.A <= symbol <= key.Z:
            letter = chr(symbol)
            if letter == "r" and self.game.status != "playing":
                self._restart_game()
                return
            self._handle_letter(letter)

    def _handle_letter(self, letter):
        if self.game.status != "playing":
            return
        if not self.game.append_letter(letter):
            return
        self._render_typed_row()
        self._set_status(DEFAULT_PROMPT, MUTED_COLOR)

    def _handle_backspace(self):
        if not self.game.remove_letter():
            return
        self._render_typed_row()
        self._set_status(DEFAULT_PROMPT, MUTED_COLOR)

    def _handle_enter(self):
        if self.game.status != "playing":
            return
        guess = self.game.current_input
        if len(guess) != PATTERN_LENGTH:
            self._set_status("Need 5 letters.", ERROR_COLOR)
            return
        try:
            check_guess(guess)
        except ValueError:
            self._set_status("Not in word list: %s" % guess.upper(), ERROR_COLOR)
            return
        row = self.game.submit(guess)

        self._ranking_ready = True
        row_index = len(self.game.rows) - 1
        self._reveal_row(row_index, row.pattern)
        self._show_row_bits(row_index, row)
        self._refresh_top_panel()
        self._show_game_status()

    def _render_typed_row(self):
        row_index = len(self.game.rows)
        if row_index >= ml_config.MAX_GUESSES:
            return
        typed = self.game.current_input
        for column in range(PATTERN_LENGTH):
            letter = typed[column] if column < len(typed) else ""
            self._tiles[row_index][column].set_letter(letter)
        self._dirty = True

    def _reveal_row(self, row_index, pattern):
        for column, code in enumerate(pattern):
            self._tiles[row_index][column].reveal(TILE_COLORS[code])
        self._dirty = True

    def _show_game_status(self):
        if self.game.status == "won":
            count = len(self.game.rows)
            suffix = "" if count == 1 else "es"
            self._set_status(
                "You won in %d guess%s!" % (count, suffix), WIN_COLOR
            )
        elif self.game.status == "lost":
            self._set_status(
                "Out of guesses - the secret was %s." % self.game.secret.upper(),
                ERROR_COLOR,
            )
        else:
            self._set_status(
                "Turn %d/%d - type your next guess."
                % (self.game.turn, ml_config.MAX_GUESSES),
                MUTED_COLOR,
            )

    def _restart_game(self):
        self.game.reset(self._next_secret())
        for row in self._tiles:
            for tile in row:
                tile.reset()
        for mobject in self._expected_texts + self._actual_texts:
            self.remove(mobject)
        self._expected_texts = []
        self._actual_texts = []
        if self._opening_ranking_ready:
            self._ranking_ready = True
            self._refresh_top_panel()
        else:
            self._ranking_ready = False
            self._show_loading_panel()
            if self._preload_thread is None:
                self._start_preload()
        self._set_status(DEFAULT_PROMPT, MUTED_COLOR)
        self._dirty = True

    # -- live loop --------------------------------------------------------

    def _run_interactive_loop(self):
        window = self.renderer.window
        if hasattr(window._window, "activate"):
            window._window.activate()
        self.interactive_mode = True
        self._dirty = True
        while not window.is_closing and not self.quit_interaction:
            if self._poll_preload():
                self._dirty = True
            if self._dirty:
                self._dirty = False
                self.renderer.animation_start_time = 0
                self.renderer.render(self, 0.0, self.moving_mobjects)
                self.update_mobjects(0.0)
                self.update_meshes(0.0)
                self.update_self(0.0)
            else:
                window._window.dispatch_events()
                time.sleep(IDLE_SLEEP_SECONDS)
