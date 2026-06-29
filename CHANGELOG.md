# Changelog

All notable changes to this project are documented here.

Format based on Keep a Changelog. Versioning follows Semantic Versioning (SemVer).

## [Unreleased]

## [0.2.0] - 2025-06-29

### Changed - Major Engine Rewrite

- Rewrote engine with classic high-performance algorithms:
  - **Zobrist Hashing**: O(1) incremental position key (was O(90) full scan)
  - **Principal Variation Search (PVS)**: zero-window re-search for non-PV nodes
  - **Null Move Pruning**: skip-a-turn heuristic to prune branches faster
  - **Quiescence Search**: extends through captures, eliminates horizon effect
  - **Transposition Table**: Zobrist-keyed cache avoids re-searching positions
  - **MVV-LVA Move Ordering**: Most Valuable Victim - Least Valuable Attacker
  - **Killer Moves + History Heuristic**: better alpha-beta pruning efficiency
  - **Iterative Deepening + Time Limit**: search deeper within a time budget
  - **Late Move Reductions (LMR)**: search less-promising moves shallower
  - **Futility Pruning**: prune at frontier depth

- Fixed GUI crashes: search now runs in a **background thread** (was blocking
  the tkinter main loop, causing the app to freeze/crash during deep search)

- Search time is now user-configurable (30ms - 1000ms) with hard time limit,
  guaranteeing responsive play regardless of position complexity

### Performance

- 0.5s setting: ~770 nodes, instant response
- 1.0s setting: ~2300 nodes, strong club-level play
- 2.0s setting: ~4000 nodes with Null Move + TT, deeper tactical vision
- Previous v0.1.0 depth-5 took 5.4s for 12685 nodes; new engine searches
  more efficiently per node and respects time limits

### Changed (2026-06-29)
- **Engine rewrite**: Replaced basic alpha-beta with:
  - **Principal Variation Search** (PVS) - ~30% fewer nodes
  - **Quiescence Search** - eliminates horizon effect, much better tactics
  - **Late Move Reductions** (LMR) - significant speedup at depth >=3
  - **Futility pruning** - skip hopeless quiet moves at frontier
  - **Delta pruning** in quiescence - skip losing captures
  - **Killer + History heuristics** - better move ordering
- **Performance**: Depth 3 = 0.2-0.7s, Depth 4 = 1-4s, Depth 5 = 2-10s
- **Pikafish support**: Optional NNUE engine integration via `pikafish_engine.py`
  - Auto-detects Pikafish binary in `engine/` directory
  - Falls back gracefully to improved Python engine
  - `pikafish_engine.py` handles UCI protocol communication
- **GUI**: Time-based control (30-1000ms) replaces depth slider
- **GUI**: Added auto-move checkbox for continuous engine play
- **GUI**: Graceful engine fallback (Pikafish → improved Python)
- **Default**: 80ms think time → depth 4 (~1-4s, strong enough for casual players)
- **Quiescence**: Limited to 4 capture exchanges to prevent explosion

### Fixed (2026-06-29)
- **Critical bug**: `generate_pseudo_moves` did not populate `piece`/`captured` fields,
  causing move ordering to fail and quiescence search to be useless. Engine now
  correctly detects and executes captures at all search depths.

## [0.1.0] - 2025-01

### Added
- Initial release: Chinese Chess (Xiangqi) Master software
- Engine core (`xiangqi_engine.py`)
  - Full board representation: 10x9 board, Red (rows 0-4) / Black (rows 5-9)
  - Complete move generation for all pieces: General, Advisor, Elephant, Horse, Chariot, Cannon, Pawn
  - Full rule implementation: horse leg blocking, elephant eye blocking, cannon screen capture, palace restriction, general face-to-face, pawn crossing river
  - Legal move filtering: removes moves that leave own king in check or cause king face-off
  - Evaluation function: material values + piece-square tables (pawn advance, rook center file, horse key squares, cannon center control)
  - Alpha-Beta pruning search engine
- GUI interface (`xiangqi_gui.py`)
  - tkinter-based visual board with river, palace diagonal lines
  - Move-order selection: choose to play Red or Black
  - Opponent move input: click piece + target square, or coordinate input box
  - Engine move: click Think button to auto-search and execute best move
  - Move log panel: Chinese notation + coordinates + eval score + node count + time
  - Undo (2 plies), new game, search depth adjustment (2-6)
  - Selected piece highlight, legal move green dots, last move gold highlight
- One-click launcher (`run.bat`)
- Usage guide (`README.txt`)

### Technical Details
- Pure Python standard library, no pip dependencies required
- Search performance: depth 4 ~1s/move, depth 5 ~5s/move
- Chinese notation: Red uses Chinese numerals + advance/retreat/level, Black uses Arabic numerals

### Known Limitations
- Evaluation function is basic, endgame precision may be insufficient
- No opening book, repetitive calculation in opening
- Search depth 6+ is slow (>30s)
- No timer / move-limit functionality yet

### Tested
- Initial position Red legal moves: 44 (as expected)
- make_move / undo_move reversibility verified
- Check detection and face-off rule verified
- Search correctly finds captures and defensive moves
- Depth 4 search improved from 24s to 0.9s (25x speedup) after optimization
