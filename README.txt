=== Xiangqi Master / 象棋大师 ===

A Chinese Chess (Xiangqi) assistant with a built-in AI engine.

--- Files ---
xiangqi_engine.py  - Engine: board, move generation, evaluation, alpha-beta search
xiangqi_gui.py     - GUI: visual board, click to input opponent moves
run.bat            - One-click launcher (Windows)

--- How to run ---
Double-click run.bat, or in a terminal:
    cd xiangqi_master
    python xiangqi_gui.py

--- How to use ---
1. Choose who moves first:
   - "I (engine) move first (Red)" = you are Red, engine plays for you
   - "Opponent moves first (Black)" = opponent is Red, you enter their moves

2. When it is the engine turn:
   - Click "Engine Think" button -> engine finds best move and plays it

3. When it is the opponent turn:
   - Method A: click the opponent piece you want to move, legal targets show as
     green dots, click the target square to make the move
   - Method B: click "Input Opponent Move" and type from_row,from_col,to_row,to_col
     (0-9, 0-8), e.g. 9,0,7,0 means move piece at (9,0) to (7,0)

4. Controls:
   - Search Depth: 2=fast/weak, 4=balanced (default), 5-6=strong/slow
   - Undo: take back 2 plies (your move + opponent reply)
   - New Game: reset board

--- Coordinate system ---
row 0 = Red side base, row 9 = Black side base, col 0-8 left to right.
Red is at the bottom, Black at the top.

--- Engine strength ---
Depth 4: ~1 sec per move, solid club level
Depth 5: ~5 sec per move, stronger

Requires: Python 3.x with tkinter (standard library only, no pip needed).
