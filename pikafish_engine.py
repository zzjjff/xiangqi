"""Pikafish UCI Engine Wrapper - Ultra-fast xiangqi AI via Pikafish NNUE.

Communicates with Pikafish (C++ NNUE engine) via UCI protocol over stdin/stdout.
Provides near-instant moves with configurable thinking time.
"""

import subprocess
import threading
import os
import sys
import time


class PikafishEngine:
    """Persistent Pikafish subprocess wrapper via UCI protocol."""

    def __init__(self, engine_path, movetime=80):
        """
        Args:
            engine_path: Path to pikafish executable
            movetime: Max thinking time in milliseconds (default 80ms for instant feel)
        """

        self.engine_path = engine_path
        self.movetime = movetime
        self.process = None
        self.move_history = []          # list of UCI move strings
        self._lock = threading.Lock()
        self._ready = False
        self._last_score = 0
        self._last_nodes = 0
        self._last_depth = 0
        self._start()

    # ---- lifecycle ----

    def _start(self):
        """Launch Pikafish and complete UCI handshake."""
        if not os.path.exists(self.engine_path):
            raise FileNotFoundError(f"Pikafish not found: {self.engine_path}")

        self.process = subprocess.Popen(
            [self.engine_path],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
            creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
        )

        # drain any initial output
        self._send("uci")
        for line in self.process.stdout:
            if "uciok" in line.lower():
                break

        # set variant explicitly (belt-and-suspenders for xiangqi)
        self._send("setoption name UCI_Variant value xiangqi")
        self._send("isready")
        for line in self.process.stdout:
            if "readyok" in line.lower():
                break

        self._ready = True

    def new_game(self):
        """Reset engine state for a new game."""
        with self._lock:
            self.move_history.clear()
            self._send("ucinewgame")
            self._send("isready")
            for line in self.process.stdout:
                if "readyok" in line.lower():
                    break

    def close(self):
        """Terminate the engine process."""
        with self._lock:
            if self.process:
                try:
                    self._send("quit")
                    self.process.wait(timeout=2)
                except Exception:
                    self.process.terminate()
                self.process = None
                self._ready = False

    # ---- engine query ----

    def get_best_move(self):
        """Ask Pikafish for the best move in current position.

        Returns:
            (uci_move_string, score_cp, nodes, depth_ms) or None if no move.
            uci_move_string example: "a0a1"
            score_cp: centipawn score from engine's perspective
        """
        with self._lock:
            # send position
            if self.move_history:
                moves_str = " ".join(self.move_history)
                self._send(f"position startpos moves {moves_str}")
            else:
                self._send("position startpos")

            self._send(f"go movetime {self.movetime}")

            best_move = None
            self._last_score = 0
            self._last_nodes = 0
            self._last_depth = 0

            for line in self.process.stdout:
                line = line.strip()
                if not line:
                    continue

                # track info
                if line.startswith("info"):
                    self._parse_info(line)

                # bestmove found
                if line.startswith("bestmove"):
                    parts = line.split()
                    if len(parts) >= 2 and parts[1] != "(none)" and parts[1] != "0000":
                        best_move = parts[1]
                    break

            return best_move, self._last_score, self._last_nodes, self._last_depth

    def get_best_move_async(self, callback):
        """Non-blocking version: calls callback(best_move, score, nodes, depth) when done."""
        def _run():
            result = self.get_best_move()
            callback(*result)
        t = threading.Thread(target=_run, daemon=True)
        t.start()

    def push_move(self, uci_move):
        """Record a played move so engine tracks the position."""
        with self._lock:
            self.move_history.append(uci_move)

    def pop_move(self):
        """Remove last move (for undo)."""
        with self._lock:
            if self.move_history:
                self.move_history.pop()

    # ---- helpers ----

    def _send(self, cmd):
        """Send a command to the engine."""
        if self.process and self.process.stdin:
            self.process.stdin.write(cmd + "\n")
            self.process.stdin.flush()

    def _parse_info(self, line):
        """Extract score, nodes, depth from 'info ...' line."""
        parts = line.split()
        try:
            for i, tok in enumerate(parts):
                if tok == "depth" and i + 1 < len(parts):
                    self._last_depth = int(parts[i + 1])
                if tok == "nodes" and i + 1 < len(parts):
                    self._last_nodes = int(parts[i + 1])
                if tok == "score" and i + 2 < len(parts):
                    if parts[i + 1] == "cp":
                        self._last_score = int(parts[i + 2])
                    elif parts[i + 1] == "mate":
                        mate_in = int(parts[i + 2])
                        self._last_score = 99999 if mate_in > 0 else -99999
        except (ValueError, IndexError):
            pass

    @property
    def ready(self):
        return self._ready


# ---- coordinate conversion ----
# Our internal system: (row, col) where row=0 is Red's back rank, row=9 is Black's
# Pikafish UCI: files a-i (col 0→a, ..., col 8→i), ranks 0-9 (row 0→"0", ..., row 9→"9")

def to_uci(r, c):
    """Convert our (row, col) to a UCI square string like 'a0'."""
    return chr(ord("a") + c) + str(r)


def from_uci(sq):
    """Convert a UCI square string like 'a0' to (row, col)."""
    c = ord(sq[0]) - ord("a")
    r = int(sq[1:])
    return (r, c)


def move_to_uci(move):
    """Convert our Move object to UCI string like 'a0a1'."""
    return to_uci(*move.frm) + to_uci(*move.to)


def uci_to_move(uci_str, board, side):
    """Convert UCI move string (e.g. 'a0a1') back to our Move object."""
    from xiangqi_engine import Move

    frm = from_uci(uci_str[:2])
    to = from_uci(uci_str[2:4])
    pc = board.get(*frm)
    cap = board.get(*to)
    return Move(frm, to, piece=pc, captured=cap)
