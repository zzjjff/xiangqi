"""Chinese Chess (Xiangqi) Engine - optimized board, move gen, fast attack check, alpha-beta search.

Coordinate: (row, col), row 0=Red base ~ row 9=Black base, col 0~8.
Red at bottom (rows 0-4), Black at top (rows 5-9).
"""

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

    def copy(self):
        nb = Board.__new__(Board)
        nb.board = [row[:] for row in self.board]
        nb.side_to_move = self.side_to_move
        nb.history = self.history[:]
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
        self.side_to_move = opposite(self.side_to_move)
        self.history.append(move)

    def undo_move(self):
        move = self.history.pop()
        self.board[move.frm[0]][move.frm[1]] = move.piece
        self.board[move.to[0]][move.to[1]] = move.captured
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
        """Fast: is square (r,c) attacked by by_side? Scan outward from target."""
        b = self.board
        # Rook/Cannon/King along orthogonal lines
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
        # Pawn attacks
        if by_side == RED:
            for dr, dc in ((-1,0),(0,1),(0,-1)):
                if in_board(r+dr, c+dc) and b[r+dr][c+dc] == (RED,"P"):
                    return True
        else:
            for dr, dc in ((1,0),(0,1),(0,-1)):
                if in_board(r+dr, c+dc) and b[r+dr][c+dc] == (BLK,"P"):
                    return True
        # Horse attacks (reverse: find horse positions that can jump to r,c)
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
                    in_chk = board.is_in_check(side)
                    face = board.kings_face()
                    board.undo_move()
                    if not in_chk and not face:
                        legal.append(mv)
    return legal

def generate_pseudo_moves(board, side):
    moves = []
    for r in range(10):
        for c in range(9):
            pc = board.board[r][c]
            if pc and pc[0] == side:
                moves.extend(_gen_piece_moves(board, r, c, pc))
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


class Searcher:
    def __init__(self, max_depth=4):
        self.max_depth = max_depth
        self.nodes = 0
        self.best_move = None
        self.killers = {}
        self.tt = {}

    def search(self, board, side):
        self.nodes = 0
        self.best_move = None
        self.killers = {}
        self.tt = {}
        best = None
        # Iterative deepening
        for d in range(1, self.max_depth + 1):
            score = self._alphabeta(board, d, -999999, 999999, side, True)
            if self.best_move is not None:
                best = (self.best_move, score)
            if abs(score) > 90000:
                break
        return best if best else (None, 0)

    def _key(self, board, side):
        h = []
        for r in range(10):
            for c in range(9):
                pc = board.board[r][c]
                h.append(pc if pc is None else (pc[0], pc[1]))
        return (tuple(h), side)

    def _alphabeta(self, board, depth, alpha, beta, side, is_root):
        self.nodes += 1
        key = self._key(board, side) if depth >= 2 else None
        tt_score = None
        if key is not None and key in self.tt:
            tt_depth, tt_score, tt_move = self.tt[key]
            if tt_depth >= depth:
                if is_root and tt_move is not None:
                    self.best_move = tt_move
                return tt_score

        if board.is_in_check(side):
            moves = generate_legal_moves(board, side)
        else:
            moves = generate_pseudo_moves(board, side)

        if not moves:
            return -99999

        if depth == 0:
            return evaluate(board, side)

        def mv_order(m):
            cap = board.board[m.to[0]][m.to[1]]
            base = PIECE_VALUE.get(cap[1], 0) if cap else 0
            if m in self.killers.get(depth, []):
                base += 500
            return base
        moves.sort(key=mv_order, reverse=True)

        best = -999999
        local_best = None
        for mv in moves:
            board.make_move(mv)
            in_chk = board.is_in_check(side)
            face = board.kings_face()
            if in_chk or face:
                board.undo_move()
                continue
            score = -self._alphabeta(board, depth-1, -beta, -alpha, opposite(side), False)
            board.undo_move()
            if score > best:
                best = score
                local_best = mv
            if best > alpha:
                alpha = best
            if alpha >= beta:
                if mv not in self.killers.get(depth, []):
                    kl = self.killers.setdefault(depth, [])
                    kl.append(mv)
                    if len(kl) > 2:
                        kl.pop(0)
                break
        if local_best is not None and key is not None:
            self.tt[key] = (depth, best, local_best)
        if is_root:
            self.best_move = local_best
        return best if local_best is not None else -99999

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
