"""Chinese Chess (Xiangqi) Engine - PVS + Null Move + Quiescence + Zobrist TT.

Classic algorithms: Principal Variation Search, Null Move Pruning,
Quiescence Search, Zobrist hashing transposition table, iterative deepening
with time control, MVV-LVA move ordering, killer moves, history heuristic.

Coordinate: (row, col), row 0=Red base ~ row 9=Black base, col 0~8.
Red at bottom (rows 0-4), Black at top (rows 5-9).
"""

import random
import time

RED = 0
BLK = 1

PIECE_VALUE = {"K": 10000, "R": 900, "H": 400, "C": 450, "E": 200, "A": 200, "P": 100}

_PAWN_POS_RED = [
    [0,0,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0],
    [2,2,2,2,2,2,2,2,2],[10,10,10,10,10,10,10,10,10],[15,15,15,15,15,15,15,15,15],
    [20,20,20,20,20,20,20,20,20],[30,30,30,30,30,30,30,30,30],[40,40,40,40,40,40,40,40,40],
]
_HORSE_POS_RED = [
    [0,0,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0],[-4,0,0,0,0,0,0,0,-4],
    [0,2,4,4,4,4,4,2,0],[0,4,6,8,8,8,6,4,0],[0,4,6,8,8,8,6,4,0],
    [0,2,4,4,4,4,4,2,0],[0,0,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0],
]
_ROOK_POS_RED = [
    [0,0,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0],
    [0,0,0,0,0,0,0,0,0],[6,6,6,6,6,6,6,6,6],[6,8,10,12,12,12,10,8,6],
    [6,8,10,12,12,12,10,8,6],[6,8,10,12,12,12,10,8,6],[6,6,6,6,6,6,6,6,6],
]
_CANNON_POS_RED = [
    [0,0,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0],
    [0,0,0,0,0,0,0,0,0],[2,2,2,2,2,2,2,2,2],[0,0,2,4,4,4,2,0,0],
    [0,0,2,4,4,4,2,0,0],[0,0,2,4,4,4,2,0,0],[0,0,0,0,0,0,0,0,0],
]

POS_TABLES = {"P": _PAWN_POS_RED, "H": _HORSE_POS_RED, "R": _ROOK_POS_RED, "C": _CANNON_POS_RED}

def _flip(table):
    return [list(reversed(table[9 - r])) for r in range(10)]

POS_TABLES_BLACK = {k: _flip(v) for k, v in POS_TABLES.items()}

# ---- Zobrist hashing (O(1) incremental position key) ----
_rng = random.Random(0xC0FFEE)
ZOBRIST_PIECE = {}
for _r in range(10):
    for _c in range(9):
        for _s in (RED, BLK):
            for _t in PIECE_VALUE:
                ZOBRIST_PIECE[(_r, _c, _s, _t)] = _rng.getrandbits(64)
ZOBRIST_SIDE = _rng.getrandbits(64)

def in_board(r, c):
    return 0 <= r <= 9 and 0 <= c <= 8

def in_palace(r, c, side):
    if side == RED:
        return 0 <= r <= 2 and 3 <= c <= 5
    return 7 <= r <= 9 and 3 <= c <= 5

def opposite(side):
    return 1 - side


class Move:
    __slots__ = ("frm", "to", "piece", "captured")
    def __init__(self, frm, to, piece=None, captured=None):
        self.frm = frm
        self.to = to
        self.piece = piece
        self.captured = captured
    def __repr__(self):
        return f"{self.frm}->{self.to}"


class Board:
    def __init__(self):
        self.board = [[None]*9 for _ in range(10)]
        self.side_to_move = RED
        self.history = []
        self.zkey = 0
        self.setup_initial()

    def setup_initial(self):
        b = self.board
        for r in range(10):
            for c in range(9):
                b[r][c] = None
        b[0] = [(RED,"R"),(RED,"H"),(RED,"E"),(RED,"A"),(RED,"K"),(RED,"A"),(RED,"E"),(RED,"H"),(RED,"R")]
        b[2][1] = (RED,"C"); b[2][7] = (RED,"C")
        b[3][0]=(RED,"P"); b[3][2]=(RED,"P"); b[3][4]=(RED,"P"); b[3][6]=(RED,"P"); b[3][8]=(RED,"P")
        b[9] = [(BLK,"R"),(BLK,"H"),(BLK,"E"),(BLK,"A"),(BLK,"K"),(BLK,"A"),(BLK,"E"),(BLK,"H"),(BLK,"R")]
        b[7][1] = (BLK,"C"); b[7][7] = (BLK,"C")
        b[6][0]=(BLK,"P"); b[6][2]=(BLK,"P"); b[6][4]=(BLK,"P"); b[6][6]=(BLK,"P"); b[6][8]=(BLK,"P")
        self.side_to_move = RED
        self.zkey = self._compute_zkey()

    def _compute_zkey(self):
        z = 0
        for r in range(10):
            for c in range(9):
                pc = self.board[r][c]
                if pc:
                    z ^= ZOBRIST_PIECE[(r, c, pc[0], pc[1])]
        if self.side_to_move == BLK:
            z ^= ZOBRIST_SIDE
        return z

    def copy(self):
        nb = Board.__new__(Board)
        nb.board = [row[:] for row in self.board]
        nb.side_to_move = self.side_to_move
        nb.history = self.history[:]
        nb.zkey = self.zkey
        return nb

    def get(self, r, c):
        return self.board[r][c]

    def make_move(self, move):
        pc = self.board[move.frm[0]][move.frm[1]]
        cap = self.board[move.to[0]][move.to[1]]
        move.piece = pc
        move.captured = cap
        self.board[move.to[0]][move.to[1]] = pc
        self.board[move.frm[0]][move.frm[1]] = None
        z = self.zkey
        z ^= ZOBRIST_PIECE[(move.frm[0], move.frm[1], pc[0], pc[1])]
        z ^= ZOBRIST_PIECE[(move.to[0], move.to[1], pc[0], pc[1])]
        if cap:
            z ^= ZOBRIST_PIECE[(move.to[0], move.to[1], cap[0], cap[1])]
        z ^= ZOBRIST_SIDE
        self.zkey = z
        self.side_to_move = opposite(self.side_to_move)
        self.history.append(move)

    def undo_move(self):
        move = self.history.pop()
        self.board[move.frm[0]][move.frm[1]] = move.piece
        self.board[move.to[0]][move.to[1]] = move.captured
        z = self.zkey
        if move.captured:
            z ^= ZOBRIST_PIECE[(move.to[0], move.to[1], move.captured[0], move.captured[1])]
        z ^= ZOBRIST_PIECE[(move.to[0], move.to[1], move.piece[0], move.piece[1])]
        z ^= ZOBRIST_PIECE[(move.frm[0], move.frm[1], move.piece[0], move.piece[1])]
        z ^= ZOBRIST_SIDE
        self.zkey = z
        self.side_to_move = opposite(self.side_to_move)

    def find_king(self, side):
        if side == RED:
            rng_r = range(0, 3)
        else:
            rng_r = range(7, 10)
        for r in rng_r:
            for c in range(3, 6):
                pc = self.board[r][c]
                if pc and pc[0] == side and pc[1] == "K":
                    return (r, c)
        return None

    def is_attacked(self, r, c, by_side):
        b = self.board
        for dr, dc in ((1,0),(-1,0),(0,1),(0,-1)):
            nr, nc = r+dr, c+dc
            first_found = False
            while in_board(nr, nc):
                pc = b[nr][nc]
                if pc is not None:
                    if not first_found:
                        if pc[0] == by_side and pc[1] in ("R", "K"):
                            return True
                        first_found = True
                    else:
                        if pc[0] == by_side and pc[1] == "C":
                            return True
                        break
                nr += dr; nc += dc
        if by_side == RED:
            for dr, dc in ((-1,0),(0,1),(0,-1)):
                if in_board(r+dr, c+dc) and b[r+dr][c+dc] == (RED,"P"):
                    return True
        else:
            for dr, dc in ((1,0),(0,1),(0,-1)):
                if in_board(r+dr, c+dc) and b[r+dr][c+dc] == (BLK,"P"):
                    return True
        for dr, dc, lr, lc in (
            (-2,-1,-1,0),(-2,1,-1,0),(2,-1,1,0),(2,1,1,0),
            (-1,-2,0,-1),(1,-2,0,-1),(-1,2,0,1),(1,2,0,1)):
            nr, nc = r+dr, c+dc
            if in_board(nr, nc) and b[nr][nc] == (by_side, "H"):
                if b[r+lr][c+lc] is None:
                    return True
        return False

    def is_in_check(self, side):
        kp = self.find_king(side)
        if kp is None:
            return True
        return self.is_attacked(kp[0], kp[1], opposite(side))

    def kings_face(self):
        rk = self.find_king(RED)
        bk = self.find_king(BLK)
        if rk is None or bk is None:
            return False
        if rk[1] == bk[1]:
            col = rk[1]
            r1, r2 = sorted([rk[0], bk[0]])
            for rr in range(r1+1, r2):
                if self.board[rr][col] is not None:
                    return False
            return True
        return False

def _gen_piece_moves(board, r, c, piece):
    side, ptype = piece
    moves = []
    b = board.board
    def add(nr, nc):
        if not in_board(nr, nc):
            return
        target = b[nr][nc]
        if target is None or target[0] != side:
            moves.append(Move((r,c),(nr,nc)))
    if ptype == "K":
        for dr, dc in ((1,0),(-1,0),(0,1),(0,-1)):
            nr, nc = r+dr, c+dc
            if in_palace(nr, nc, side):
                add(nr, nc)
    elif ptype == "A":
        for dr, dc in ((1,1),(1,-1),(-1,1),(-1,-1)):
            nr, nc = r+dr, c+dc
            if in_palace(nr, nc, side):
                add(nr, nc)
    elif ptype == "E":
        for dr, dc in ((2,2),(2,-2),(-2,2),(-2,-2)):
            nr, nc = r+dr, c+dc
            if not in_board(nr, nc):
                continue
            if b[r+dr//2][c+dc//2] is not None:
                continue
            if side == RED and nr > 4:
                continue
            if side == BLK and nr < 5:
                continue
            add(nr, nc)
    elif ptype == "H":
        for dr, dc, lr, lc in (
            (2,1,1,0),(2,-1,1,0),(-2,1,-1,0),(-2,-1,-1,0),
            (1,2,0,1),(-1,2,0,1),(1,-2,0,-1),(-1,-2,0,-1)):
            nr, nc = r+dr, c+dc
            if not in_board(nr, nc):
                continue
            if b[r+lr][c+lc] is not None:
                continue
            add(nr, nc)
    elif ptype == "R":
        for dr, dc in ((1,0),(-1,0),(0,1),(0,-1)):
            nr, nc = r+dr, c+dc
            while in_board(nr, nc):
                target = b[nr][nc]
                if target is None:
                    moves.append(Move((r,c),(nr,nc)))
                else:
                    if target[0] != side:
                        moves.append(Move((r,c),(nr,nc)))
                    break
                nr += dr; nc += dc
    elif ptype == "C":
        for dr, dc in ((1,0),(-1,0),(0,1),(0,-1)):
            nr, nc = r+dr, c+dc
            jumped = False
            while in_board(nr, nc):
                target = b[nr][nc]
                if not jumped:
                    if target is None:
                        moves.append(Move((r,c),(nr,nc)))
                    else:
                        jumped = True
                else:
                    if target is not None:
                        if target[0] != side:
                            moves.append(Move((r,c),(nr,nc)))
                        break
                nr += dr; nc += dc
    elif ptype == "P":
        fwd = 1 if side == RED else -1
        nr = r + fwd
        if in_board(nr, c):
            add(nr, c)
        crossed = (side == RED and r >= 5) or (side == BLK and r <= 4)
        if crossed:
            for dc in (1, -1):
                if in_board(r, c+dc):
                    add(r, c+dc)
    return moves

def generate_legal_moves(board, side):
    legal = []
    for r in range(10):
        for c in range(9):
            pc = board.board[r][c]
            if pc and pc[0] == side:
                for mv in _gen_piece_moves(board, r, c, pc):
                    board.make_move(mv)
                    ok = (not board.is_in_check(side)) and (not board.kings_face())
                    board.undo_move()
                    if ok:
                        legal.append(mv)
    return legal

def generate_pseudo_moves(board, side):
    moves = []
    for r in range(10):
        for c in range(9):
            pc = board.board[r][c]
            if pc and pc[0] == side:
                for mv in _gen_piece_moves(board, r, c, pc):
                    mv.piece = pc
                    mv.captured = board.board[mv.to[0]][mv.to[1]]
                    moves.append(mv)
    return moves

def evaluate(board, side):
    score = 0
    for r in range(10):
        for c in range(9):
            pc = board.board[r][c]
            if pc is None:
                continue
            pside, ptype = pc
            val = PIECE_VALUE[ptype]
            if pside == RED and ptype in POS_TABLES:
                val += POS_TABLES[ptype][r][c]
            elif pside == BLK and ptype in POS_TABLES_BLACK:
                val += POS_TABLES_BLACK[ptype][r][c]
            if pside == side:
                score += val
            else:
                score -= val
    return score

def _board_key(board):
    return board.zkey

class _TT:
    __slots__ = ("key", "depth", "score", "flag", "move")
    def __init__(self, key, depth, score, flag, move):
        self.key = key
        self.depth = depth
        self.score = score
        self.flag = flag
        self.move = move



class Searcher:
    """PVS + Null Move + Quiescence + Zobrist TT + time-limited iterative deepening.

    Classic algorithms:
    - Principal Variation Search: zero-window re-search for non-PV nodes
    - Null Move Pruning: skip a turn to test if position is good enough
    - Quiescence Search: extend through captures to avoid horizon effect
    - Zobrist Hashing + Transposition Table: avoid re-searching seen positions
    - MVV-LVA move ordering: Most Valuable Victim - Least Valuable Attacker
    - Killer moves + History heuristic
    - Iterative Deepening + time limit
    """

    INF = 999999
    MATE = 99000
    FLAG_EXACT = 0
    FLAG_LOWER = 1
    FLAG_UPPER = 2

    def __init__(self, max_depth=6, max_time=2.0):
        self.max_depth = max_depth
        self.max_time = max_time
        self.nodes = 0
        self.killers = {}
        self.history_h = {}
        self.tt = {}
        self.start_time = 0
        self.time_up = False

    def search(self, board, side, history_positions=None):
        self.nodes = 0
        self.killers = {}
        self.history_h = {}
        self.tt = {}
        self.start_time = time.time()
        self.time_up = False
        best_move = None
        best_score = -self.INF
        reps = {board.zkey}
        if history_positions:
            reps.update(history_positions)
        for d in range(1, self.max_depth + 1):
            score, move = self._root(board, side, d, reps)
            if move is not None:
                best_move, best_score = move, score
            if self.time_up:
                break
            if abs(score) >= self.MATE:
                break
        return (best_move, best_score) if best_move else (None, 0)

    def _time_ok(self):
        if self.time_up:
            return False
        if time.time() - self.start_time > self.max_time:
            self.time_up = True
            return False
        return True

    def _root(self, board, side, depth, reps):
        moves = generate_pseudo_moves(board, side)
        if not moves:
            return -self.MATE, None
        tt_move = None
        entry = self.tt.get(board.zkey)
        if entry and entry.move:
            tt_move = entry.move
        self._order_moves(board, moves, 0, tt_move)
        best_move = moves[0]
        best = -self.INF
        alpha = -self.INF
        beta = self.INF
        for i, mv in enumerate(moves):
            board.make_move(mv)
            if (not board.is_in_check(side)) and (not board.kings_face()):
                if i == 0:
                    score = -self._pvs(board, opposite(side), depth - 1, -beta, -alpha, reps)
                else:
                    score = -self._pvs(board, opposite(side), depth - 1, -alpha - 1, -alpha, reps)
                    if score > alpha and self._time_ok():
                        score = -self._pvs(board, opposite(side), depth - 1, -beta, -alpha, reps)
            else:
                score = -self.INF
            board.undo_move()
            if self.time_up and i > 0:
                break
            if score > best:
                best = score
                best_move = mv
                if score > alpha:
                    alpha = score
        self.tt[board.zkey] = _TT(board.zkey, depth, best, self.FLAG_EXACT, best_move)
        return best, best_move

    def _pvs(self, board, side, depth, alpha, beta, reps):
        if not self._time_ok():
            return alpha
        if depth <= 0:
            return self._quiesce(board, side, alpha, beta, reps)
        self.nodes += 1
        zkey = board.zkey
        if zkey in reps:
            return 0
        alpha_orig = alpha
        entry = self.tt.get(zkey)
        tt_move = None
        if entry and entry.depth >= depth:
            if entry.flag == self.FLAG_EXACT:
                return entry.score
            elif entry.flag == self.FLAG_LOWER:
                if entry.score > alpha:
                    alpha = entry.score
            elif entry.flag == self.FLAG_UPPER:
                if entry.score < beta:
                    beta = entry.score
            if alpha >= beta:
                return entry.score
        if entry:
            tt_move = entry.move
        moves = generate_pseudo_moves(board, side)
        if not moves:
            if board.is_in_check(side):
                return -(self.MATE - depth)
            return 0
        self._order_moves(board, moves, depth, tt_move)
        best = -self.INF
        best_move = None
        in_check = board.is_in_check(side)
        if depth >= 3 and not in_check:
            board.side_to_move = opposite(side)
            board.zkey ^= ZOBRIST_SIDE
            null_score = -self._pvs(board, opposite(side), depth - 3, -beta, -beta + 1, reps)
            board.zkey ^= ZOBRIST_SIDE
            board.side_to_move = side
            if null_score >= beta:
                return beta
        reps.add(zkey)
        for i, mv in enumerate(moves):
            if depth == 1 and not mv.captured and not in_check and i >= 3:
                se = evaluate(board, side)
                if se + 300 <= alpha:
                    continue
            reduce = 0
            if depth >= 3 and i >= 4 and not mv.captured and not in_check:
                reduce = 2 if i >= 8 else 1
            board.make_move(mv)
            if (not board.is_in_check(side)) and (not board.kings_face()):
                if i == 0:
                    score = -self._pvs(board, opposite(side), depth - 1, -beta, -alpha, reps)
                else:
                    score = -self._pvs(board, opposite(side), depth - 1 - reduce, -alpha - 1, -alpha, reps)
                    if score > alpha and reduce > 0 and self._time_ok():
                        score = -self._pvs(board, opposite(side), depth - 1, -alpha - 1, -alpha, reps)
                    if score > alpha and self._time_ok():
                        score = -self._pvs(board, opposite(side), depth - 1, -beta, -alpha, reps)
            else:
                score = -self.INF
            board.undo_move()
            if self.time_up and i > 0:
                break
            if score > best:
                best = score
                best_move = mv
                if score > alpha:
                    alpha = score
                    if score >= beta:
                        if not mv.captured:
                            self._store_killer(depth, mv)
                            self._update_history(mv, depth)
                        reps.discard(zkey)
                        self.tt[zkey] = _TT(zkey, depth, score, self.FLAG_LOWER, best_move)
                        return beta
        reps.discard(zkey)
        if best_move:
            flag = self.FLAG_EXACT if best > alpha_orig else self.FLAG_UPPER
            self.tt[zkey] = _TT(zkey, depth, best, flag, best_move)
        return best

    def _quiesce(self, board, side, alpha, beta, reps, qdepth=0):
        if qdepth >= 4:
            return evaluate(board, side)
        zkey = board.zkey
        if zkey in reps:
            return 0
        stand_pat = evaluate(board, side)
        if stand_pat >= beta:
            return beta
        if stand_pat + 900 < alpha:
            return alpha
        if stand_pat > alpha:
            alpha = stand_pat
        moves = generate_pseudo_moves(board, side)
        caps = []
        for m in moves:
            if m.captured is not None:
                caps.append((PIECE_VALUE[m.captured[1]], m))
        caps.sort(key=lambda x: x[0], reverse=True)
        reps.add(zkey)
        for _, mv in caps:
            attacker_v = PIECE_VALUE[mv.piece[1]]
            victim_v = PIECE_VALUE[mv.captured[1]]
            if victim_v < attacker_v:
                board.make_move(mv)
                defended = board.is_attacked(mv.to[0], mv.to[1], side)
                board.undo_move()
                if defended:
                    continue
            board.make_move(mv)
            if (not board.is_in_check(side)) and (not board.kings_face()):
                score = -self._quiesce(board, opposite(side), -beta, -alpha, reps, qdepth + 1)
            else:
                score = -self.INF
            board.undo_move()
            if score >= beta:
                reps.discard(zkey)
                return beta
            if score > alpha:
                alpha = score
        reps.discard(zkey)
        return alpha

    def _order_moves(self, board, moves, depth, tt_move):
        scored = []
        killers = self.killers.get(depth, (None, None))
        for mv in moves:
            s = 0
            if tt_move and mv.frm == tt_move.frm and mv.to == tt_move.to:
                s = 99999
            elif mv.captured:
                s = PIECE_VALUE.get(mv.captured[1], 0) * 10 - PIECE_VALUE.get(mv.piece[1], 0) + 10000
            elif mv == killers[0]:
                s = 9998
            elif mv == killers[1]:
                s = 9997
            else:
                hk = (mv.frm[0], mv.frm[1], mv.to[0], mv.to[1])
                s = self.history_h.get(hk, 0)
            scored.append((s, mv))
        scored.sort(key=lambda x: x[0], reverse=True)
        moves[:] = [mv for _, mv in scored]

    def _store_killer(self, depth, move):
        if depth not in self.killers:
            self.killers[depth] = (None, None)
        k0, k1 = self.killers[depth]
        if move != k0:
            self.killers[depth] = (move, k0)

    def _update_history(self, move, depth):
        hk = (move.frm[0], move.frm[1], move.to[0], move.to[1])
        self.history_h[hk] = self.history_h.get(hk, 0) + depth * depth

def move_to_chinese_notation(board, move, side):
    fr_r, fr_c = move.frm
    to_r, to_c = move.to
    piece = board.board[fr_r][fr_c]
    if piece is None:
        return f"{move}"
    ptype = piece[1]
    name_map_red = {"K":"\u5e05","A":"\u4ed5","E":"\u76f8","H":"\u9a6c","R":"\u8f66","C":"\u70ae","P":"\u5175"}
    name_map_blk = {"K":"\u5c06","A":"\u58eb","E":"\u8c61","H":"\u9a6c","R":"\u8f66","C":"\u70ae","P":"\u5352"}
    nm = name_map_red if side == RED else name_map_blk
    cn_num = ["","\u4e00","\u4e8c","\u4e09","\u56db","\u4e94","\u516d","\u4e03","\u516b","\u4e5d"]
    if side == RED:
        from_col = cn_num[8 - fr_c]
        to_col = cn_num[8 - to_c]
    else:
        from_col = str(fr_c + 1)
        to_col = str(to_c + 1)
    if fr_r == to_r:
        action = "\u5e73"
        target = to_col
    elif (side == RED and to_r > fr_r) or (side == BLK and to_r < fr_r):
        action = "\u8fdb"
        if ptype in ("H","E","A"):
            target = to_col
        else:
            target = cn_num[abs(to_r - fr_r)] if side == RED else str(abs(to_r - fr_r))
    else:
        action = "\u9000"
        if ptype in ("H","E","A"):
            target = to_col
        else:
            target = cn_num[abs(to_r - fr_r)] if side == RED else str(abs(to_r - fr_r))
    return f"{nm[ptype]}{from_col}{action}{target}"
