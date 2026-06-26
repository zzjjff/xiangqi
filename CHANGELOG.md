# Changelog

All notable changes to this project are documented here.

Format based on Keep a Changelog. Versioning follows Semantic Versioning (SemVer).

## [Unreleased]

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
