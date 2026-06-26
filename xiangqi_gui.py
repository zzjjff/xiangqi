"""Chinese Chess Master - GUI"""

import tkinter as tk
from tkinter import messagebox, simpledialog
from xiangqi_engine import (
    Board, RED, BLK, generate_legal_moves, Searcher, move_to_chinese_notation, opposite
)

BG = "#F0C070"
LINE = "#3B2A1A"
RED_COLOR = "#C00000"
BLK_COLOR = "#1A1A1A"
HIGHLIGHT = "#00CC44"
LASTMOVE = "#FFD700"

CELL = 56
MARGIN = 36
BOARD_W = MARGIN*2 + CELL*8
BOARD_H = MARGIN*2 + CELL*9

RED_CHAR = {"K":"\u5e33","A":"\u4ed5","E":"\u76f8","H":"\u508c","R":"\u4fe5","C":"\u70ae","P":"\u5175"}
BLK_CHAR = {"K":"\u5c07","A":"\u58eb","E":"\u8c61","H":"\u99ac","R":"\u8eca","C":"\u7832","P":"\u5352"}

RIVER_L = "\u695a \u6cb3"
RIVER_R = "\u6f22 \u754c"

T_MY_FIRST = "\u6211(\u8f6f\u4ef6)\u5148\u8d70(\u7ea2)"
T_OPP_FIRST = "\u5bf9\u624b\u5148\u8d70(\u9ed1)"
T_THINK = "\u8f6f\u4ef6\u601d\u8003"
T_INPUT = "\u8f93\u5165\u5bf9\u624b\u8d70\u6cd5"
T_UNDO = "\u6094\u68cb"
T_NEW = "\u65b0\u5c40"
T_DEPTH = "\u641c\u7d22\u6df1\u5ea6:"
T_TITLE = "\u8c61\u68cb\u5927\u5e08 - Xiangqi Master"
T_BIG = "\u8c61\u68cb\u5927\u5e08"
T_LOG = "\u8d70\u6cd5\u8bb0\u5f55"
T_HINT = "\u63d0\u793a"
T_ERR = "\u9519\u8bef"
T_GAMEOVER = "\u5bf9\u5c40\u7ed3\u675f"
T_ENGINE = "\u8f6f\u4ef6"
T_OPP = "\u5bf9\u624b"
T_RED = "\u7ea2"
T_BLK = "\u9ed1"

S_CHOOSE = "\u8bf7\u9009\u62e9\u5148\u540e\u624b"
S_THINKING = "\u8f6f\u4ef6\u601d\u8003\u4e2d..."
S_OPP_FIRST_MSG = "\u5bf9\u624b(\u7ea2)\u5148\u8d70\uff0c\u8bf7\u8f93\u5165\u5bf9\u624b\u7684\u8d70\u6cd5"
S_MY_FIRST_MSG = "\u8f6f\u4ef6(\u7ea2)\u5148\u8d70\uff0c\u70b9\u51fb\u201c\u8f6f\u4ef6\u601d\u8003\u201d\u5f00\u59cb"
S_MY_TURN = "\u8f6e\u5230\u8f6f\u4ef6({})\u8d70\uff0c\u70b9\u51fb\u201c\u8f6f\u4ef6\u601d\u8003\u201d"
S_OPP_TURN = "\u8f6e\u5230\u5bf9\u624b({})\u8d70\uff0c\u8bf7\u8f93\u5165\u8d70\u6cd5\u6216\u70b9\u51fb\u68cb\u76d8"
S_NO_MOVE = "\u8f6f\u4ef6\u65e0\u68cb\u53ef\u8d70(\u88ab\u5c06\u6b7b)"
S_WIN = "{}\u83b7\u80dc!"
S_HINT_CHOOSE = "\u8bf7\u5148\u9009\u62e9\u5148\u540e\u624b"
S_HINT_MY = "\u8f6e\u5230\u8f6f\u4ef6\u8d70\uff0c\u8bf7\u70b9\u51fb\u201c\u8f6f\u4ef6\u601d\u8003\u201d"
S_HINT_OPP = "\u5f53\u524d\u8f6e\u5230\u5bf9\u624b\u8d70\uff0c\u8bf7\u8f93\u5165\u5bf9\u624b\u8d70\u6cd5"
S_INPUT_TITLE = "\u8f93\u5165\u5bf9\u624b\u8d70\u6cd5"
S_INPUT_PROMPT = "\u683c\u5f0f: from_row,from_col,to_row,to_col  (0-9, 0-8)\n\u4f8b\u5982: 9,0,7,0"
S_ERR_FMT = "\u683c\u5f0f\u4e0d\u5bf9"
S_ERR_ILLEGAL = "\u8be5\u8d70\u6cd5\u4e0d\u5408\u6cd5"


class XiangqiGUI:
    def __init__(self, root):
        self.root = root
        self.root.title(T_TITLE)
        self.board = Board()
        self.player_side = RED
        self.searcher = Searcher(max_depth=4)
        self.selected = None
        self.legal_for_selected = []
        self.last_move = None
        self.thinking = False
        self.move_log = []
        self._build_ui()
        self._draw()

    def _build_ui(self):
        top = tk.Frame(self.root)
        top.pack(side=tk.TOP, fill=tk.X, padx=8, pady=4)
        tk.Label(top, text=T_BIG, font=("Microsoft YaHei", 16, "bold")).pack(side=tk.LEFT)
        self.status_var = tk.StringVar(value=S_CHOOSE)
        tk.Label(top, textvariable=self.status_var, font=("Microsoft YaHei", 11)).pack(side=tk.LEFT, padx=20)

        ctrl = tk.Frame(self.root)
        ctrl.pack(side=tk.TOP, fill=tk.X, padx=8, pady=2)
        tk.Button(ctrl, text=T_MY_FIRST, command=lambda: self._choose_side(RED)).pack(side=tk.LEFT, padx=4)
        tk.Button(ctrl, text=T_OPP_FIRST, command=lambda: self._choose_side(BLK)).pack(side=tk.LEFT, padx=4)
        tk.Button(ctrl, text=T_THINK, command=self._engine_move, bg="#4CAF50", fg="white", font=("Microsoft YaHei",10,"bold")).pack(side=tk.LEFT, padx=4)
        tk.Button(ctrl, text=T_INPUT, command=self._input_opponent_move).pack(side=tk.LEFT, padx=4)
        tk.Button(ctrl, text=T_UNDO, command=self._undo).pack(side=tk.LEFT, padx=4)
        tk.Button(ctrl, text=T_NEW, command=self._new_game).pack(side=tk.LEFT, padx=4)
        tk.Label(ctrl, text=T_DEPTH).pack(side=tk.LEFT, padx=(16,2))
        self.depth_var = tk.IntVar(value=4)
        dep_menu = tk.OptionMenu(ctrl, self.depth_var, 2, 3, 4, 5, 6, command=self._set_depth)
        dep_menu.pack(side=tk.LEFT)

        main = tk.Frame(self.root)
        main.pack(side=tk.TOP, padx=8, pady=4)
        self.canvas = tk.Canvas(main, width=BOARD_W, height=BOARD_H, bg=BG, highlightthickness=0)
        self.canvas.pack(side=tk.LEFT)
        self.canvas.bind("<Button-1>", self._on_click)
        log_frame = tk.Frame(main)
        log_frame.pack(side=tk.LEFT, padx=10, fill=tk.Y)
        tk.Label(log_frame, text=T_LOG, font=("Microsoft YaHei",11,"bold")).pack(anchor=tk.W)
        self.log_text = tk.Text(log_frame, width=30, height=22, font=("Consolas",10))
        self.log_text.pack(fill=tk.Y, expand=True)

    def _set_depth(self, _):
        self.searcher.max_depth = self.depth_var.get()

    def _choose_side(self, side):
        self.player_side = side
        self.board = Board()
        self.board.side_to_move = RED
        self.selected = None
        self.legal_for_selected = []
        self.last_move = None
        self.move_log = []
        self._update_log()
        self._update_status()
        self._draw()
        if side == BLK:
            self.status_var.set(S_OPP_FIRST_MSG)
        else:
            self.status_var.set(S_MY_FIRST_MSG)

    def _new_game(self):
        self.board = Board()
        self.selected = None
        self.legal_for_selected = []
        self.last_move = None
        self.move_log = []
        self._update_log()
        self.status_var.set(S_CHOOSE)
        self._draw()

    def _undo(self):
        if len(self.board.history) < 1:
            return
        steps = 2 if len(self.board.history) >= 2 else 1
        for _ in range(steps):
            self.board.undo_move()
        if self.move_log:
            self.move_log.pop()
            if self.move_log:
                self.move_log.pop()
        self.selected = None
        self.legal_for_selected = []
        self.last_move = self.board.history[-1] if self.board.history else None
        self._update_log()
        self._update_status()
        self._draw()

    def _update_log(self):
        self.log_text.delete("1.0", tk.END)
        for i, entry in enumerate(self.move_log):
            self.log_text.insert(tk.END, f"{i+1}. {entry}\n")

    def _update_status(self):
        side = self.board.side_to_move
        sc = T_RED if side == RED else T_BLK
        if side == self.player_side:
            self.status_var.set(S_MY_TURN.format(sc))
        else:
            self.status_var.set(S_OPP_TURN.format(sc))

    def _rc_to_xy(self, r, c):
        return MARGIN + c * CELL, MARGIN + r * CELL

    def _xy_to_rc(self, x, y):
        c = round((x - MARGIN) / CELL)
        r = round((y - MARGIN) / CELL)
        if 0 <= r <= 9 and 0 <= c <= 8:
            return r, c
        return None

    def _draw(self):
        c = self.canvas
        c.delete("all")
        for r in range(10):
            y = MARGIN + r*CELL
            c.create_line(MARGIN, y, MARGIN+8*CELL, y, fill=LINE)
        for col in range(9):
            x = MARGIN + col*CELL
            if col == 0 or col == 8:
                c.create_line(x, MARGIN, x, MARGIN+9*CELL, fill=LINE)
            else:
                c.create_line(x, MARGIN, x, MARGIN+4*CELL, fill=LINE)
                c.create_line(x, MARGIN+5*CELL, x, MARGIN+9*CELL, fill=LINE)
        c.create_line(MARGIN+3*CELL, MARGIN, MARGIN+5*CELL, MARGIN+2*CELL, fill=LINE)
        c.create_line(MARGIN+5*CELL, MARGIN, MARGIN+3*CELL, MARGIN+2*CELL, fill=LINE)
        c.create_line(MARGIN+3*CELL, MARGIN+7*CELL, MARGIN+5*CELL, MARGIN+9*CELL, fill=LINE)
        c.create_line(MARGIN+5*CELL, MARGIN+7*CELL, MARGIN+3*CELL, MARGIN+9*CELL, fill=LINE)
        c.create_text(MARGIN+2*CELL, MARGIN+4.5*CELL, text=RIVER_L, font=("Microsoft YaHei",14), fill=LINE)
        c.create_text(MARGIN+6*CELL, MARGIN+4.5*CELL, text=RIVER_R, font=("Microsoft YaHei",14), fill=LINE)

        if self.last_move:
            for (rr, cc) in (self.last_move.frm, self.last_move.to):
                x, y = self._rc_to_xy(rr, cc)
                c.create_rectangle(x-26, y-26, x+26, y+26, outline=LASTMOVE, width=3)

        if self.selected:
            sr, sc = self.selected
            x, y = self._rc_to_xy(sr, sc)
            c.create_rectangle(x-27, y-27, x+27, y+27, outline=HIGHLIGHT, width=3)
            for mv in self.legal_for_selected:
                mx, my = self._rc_to_xy(*mv.to)
                c.create_oval(mx-7, my-7, mx+7, my+7, fill=HIGHLIGHT, outline="")

        for r in range(10):
            for col in range(9):
                pc = self.board.board[r][col]
                if pc is None:
                    continue
                x, y = self._rc_to_xy(r, col)
                self._draw_piece(x, y, pc)

    def _draw_piece(self, x, y, piece):
        side, ptype = piece
        color = RED_COLOR if side == RED else BLK_COLOR
        char = RED_CHAR[ptype] if side == RED else BLK_CHAR[ptype]
        self.canvas.create_oval(x-23, y-23, x+23, y+23, fill="#F5E6C8", outline=color, width=2)
        self.canvas.create_oval(x-19, y-19, x+19, y+19, outline=color, width=1)
        self.canvas.create_text(x, y, text=char, fill=color, font=("Microsoft YaHei", 16, "bold"))

    def _on_click(self, event):
        if self.thinking:
            return
        if not self.move_log and self.player_side is None:
            messagebox.showinfo(T_HINT, S_HINT_CHOOSE)
            return
        rc = self._xy_to_rc(event.x, event.y)
        if rc is None:
            return
        r, c = rc
        cur_side = self.board.side_to_move
        if cur_side == self.player_side:
            messagebox.showinfo(T_HINT, S_HINT_MY)
            return
        pc = self.board.board[r][c]
        if self.selected is None:
            if pc and pc[0] == cur_side:
                self.selected = (r, c)
                self.legal_for_selected = [m for m in generate_legal_moves(self.board, cur_side) if m.frm == (r,c)]
                self._draw()
        else:
            sr, sc = self.selected
            if (r, c) == (sr, sc):
                self.selected = None
                self.legal_for_selected = []
                self._draw()
                return
            legal = generate_legal_moves(self.board, cur_side)
            mv = None
            for m in legal:
                if m.frm == (sr, sc) and m.to == (r, c):
                    mv = m
                    break
            if mv:
                notation = move_to_chinese_notation(self.board, mv, cur_side)
                self.board.make_move(mv)
                self.last_move = mv
                self.move_log.append(f"{T_OPP}: {notation}  ({mv.frm}->{mv.to})")
                self.selected = None
                self.legal_for_selected = []
                self._update_log()
                self._update_status()
                self._draw()
                self._check_game_over()
            else:
                if pc and pc[0] == cur_side:
                    self.selected = (r, c)
                    self.legal_for_selected = [m for m in generate_legal_moves(self.board, cur_side) if m.frm == (r,c)]
                else:
                    self.selected = None
                    self.legal_for_selected = []
                self._draw()

    def _input_opponent_move(self):
        if self.thinking:
            return
        cur_side = self.board.side_to_move
        if cur_side == self.player_side:
            messagebox.showinfo(T_HINT, S_HINT_OPP)
            return
        s = simpledialog.askstring(S_INPUT_TITLE, S_INPUT_PROMPT, parent=self.root)
        if not s:
            return
        try:
            parts = s.replace(" ", "").split(",")
            fr = (int(parts[0]), int(parts[1]))
            to = (int(parts[2]), int(parts[3]))
        except Exception:
            messagebox.showerror(T_ERR, S_ERR_FMT)
            return
        legal = generate_legal_moves(self.board, cur_side)
        mv = None
        for m in legal:
            if m.frm == fr and m.to == to:
                mv = m
                break
        if mv is None:
            messagebox.showerror(T_ERR, S_ERR_ILLEGAL)
            return
        notation = move_to_chinese_notation(self.board, mv, cur_side)
        self.board.make_move(mv)
        self.last_move = mv
        self.move_log.append(f"{T_OPP}: {notation}  ({mv.frm}->{mv.to})")
        self._update_log()
        self._update_status()
        self._draw()
        self._check_game_over()

    def _engine_move(self):
        if self.thinking:
            return
        cur_side = self.board.side_to_move
        if cur_side != self.player_side:
            messagebox.showinfo(T_HINT, S_HINT_OPP)
            return
        self.thinking = True
        self.status_var.set(S_THINKING)
        self.root.update()
        import time
        t0 = time.time()
        mv, score = self.searcher.search(self.board, cur_side)
        t1 = time.time()
        if mv is None:
            self.status_var.set(S_NO_MOVE)
            self.thinking = False
            return
        notation = move_to_chinese_notation(self.board, mv, cur_side)
        self.board.make_move(mv)
        self.last_move = mv
        self.move_log.append(f"{T_ENGINE}: {notation}  ({mv.frm}->{mv.to})  [score {score}, {self.searcher.nodes} nodes, {t1-t0:.1f}s]")
        self._update_log()
        self.thinking = False
        self._update_status()
        self._draw()
        self._check_game_over()

    def _check_game_over(self):
        cur = self.board.side_to_move
        legal = generate_legal_moves(self.board, cur)
        if not legal or self.board.find_king(RED) is None or self.board.find_king(BLK) is None:
            winner = T_ENGINE if cur != self.player_side else T_OPP
            messagebox.showinfo(T_GAMEOVER, S_WIN.format(winner))
            self.status_var.set(S_WIN.format(winner))


def main():
    root = tk.Tk()
    root.resizable(False, False)
    app = XiangqiGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
