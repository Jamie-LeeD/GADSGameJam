## Simple Top-Down Pygame (WASD + Pushable Box)

### Requirements
- Python 3.x
- `pygame`

### Install
```powershell
pip install -r requirements.txt
```

### Run
```powershell
python main.py
```

### Controls
- `W`, `A`, `S`, `D`: move around the grid.
- Pushing: walk into the box (`B`) to push it; boxes cannot move through walls.
- Pressure plates: tiles marked with `T` activate when a box is on them (they change color).
- Door: tiles marked with `D` stay closed (solid) until all plates are active AND all rotatable objects (`O`) are in the correct rotation; then it opens (becomes passable).
- Level exit: tiles marked with `E` trigger a transition to the next level when the player steps on them.
- Multiple levels are defined in `game_grid.py` as `LEVELS` (the game cycles through them).

Interaction
- Rotatable object: tiles marked with `O` can be rotated by pressing `E` while the player is adjacent (grid-neighbor) to the object.

### NPC Hero
- Tiles marked with `H` spawn a goblin NPC that moves randomly, can push boxes, and blocks the player (you cannot step onto the hero tile).

