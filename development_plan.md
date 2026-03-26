# 3-Day Game Jam Development Plan

Game concept: a top-down puzzle game where a goblin escapes a dungeon.

Core loop (high level):
Explore small rooms, solve grid-based puzzles (push boxes, activate plates, rotate objects, open doors), reach the exit, and transition to the next room.

## Day 1: Planning and Setup
### Goals
- Lock down the puzzle rules and level flow.
- Establish the project structure and baseline gameplay loop.

### Tasks
1. Define gameplay pillars
   - Movement model: grid-constrained movement (reduces physics edge cases).
   - Interactions: pushing boxes, activating pressure plates, rotating objects, doors, and level exits.
   - Win condition: reach `E` exit tile; doors block when closed.
2. Write a simple “spec sheet”
   - Controls mapping (e.g., WASD + `E` for interactions).
   - Win/lose states and reset behavior.
3. Prototype the smallest playable slice
   - Render a single room from a grid/tile layout.
   - Implement player movement + walls.
   - Add a minimal interactable object (box pushing or pressure plate).
4. Set up tooling
   - Install dependencies (e.g., `pygame`).
   - Create the basic entry point and module organization.
5. Level design draft
   - Sketch 2–3 rooms that demonstrate each mechanic:
     - Room 1: box + plate + door opening.
     - Room 2: add rotatable object requirement.
     - Room 3: more layout variations and pacing toward the escape.

### AI Tools Used
- Cursor (for code generation, refactors, and iterating on game mechanics quickly).

## Day 2: Core Systems
### Goals
- Fully implement all gameplay systems end-to-end.
- Ensure puzzle logic is deterministic and testable.

### Tasks
1. Level management
   - Support multiple room layouts (`LEVELS`) loaded on demand.
   - Add exit transition: when player steps on exit tile, load the next layout.
2. Tile/object system
   - Walls (solid blocking).
   - Boxes (pushable; cannot pass through walls/other boxes).
   - Pressure plates (activate when a box is on top; store active/inactive state).
   - Doors (solid when closed; passable when open).
   - Rotatable object (rotate 90 degrees via interaction key when adjacent).
3. Door logic: combined conditions
   - Door opens only when:
     - all plates are active, AND
     - all rotatable objects match their stored “correct rotation”.
4. Collision and interaction rules
   - Keep collision grid-based (tile-to-tile) to avoid tunneling/physics bugs.
   - Ensure pushing is strictly forward (no pulling).
5. Basic HUD / debug visibility (lightweight)
   - Optional: show door open/closed state or plate active count for testing.

### AI Tools Used
- Cursor (implementing systems and verifying logic flows; generating modular classes and updating parsing/rendering).

## Day 3: Polish
### Goals
- Make the game feel cohesive and readable.
- Improve iteration speed and reduce bugs.

### Tasks
1. Visual polish
   - Distinct colors for:
     - inactive vs active plates
     - closed vs open doors
     - rotatable object direction indicator (reflect rotation state)
     - exit tile highlight
   - Improve entity layering (draw plates under boxes, etc.).
2. Controls and UX
   - Add clear interaction feedback:
     - rotate prompt only when near object (optional)
     - ensure `E` doesn’t rotate when not eligible
   - Prevent accidental rapid interactions with a small cooldown or tile-step gating.
3. Gameplay tuning
   - Adjust movement timing (step interval) so puzzles are readable but responsive.
   - Ensure level transitions feel immediate and the player spawn is consistent.
4. Robustness & test passes
   - Smoke test each room:
     - can you reach doors?
     - can you solve plate activation?
     - can you solve rotation requirements?
     - can you reach exit reliably?
   - Add small internal checks (asserts for required tiles like `P` and `E`).
5. Packaging / presentation
   - Update `README` with install/run instructions.
   - Optionally add short “instructions” text in-game (how to play + goal).

### AI Tools Used
- Cursor (final pass for bug fixes, refactors, and writing concise comments/README updates).

## Acceptance Checklist (Jam-Ready)
- [ ] Player can move with WASD and collide with walls/solid tiles
- [ ] Player can push boxes forward only
- [ ] Plates activate when boxes are on them and stay stateful
- [ ] Doors open only when plates are active AND rotation puzzle is solved
- [ ] Rotatable object rotates 90 degrees and stores state correctly
- [ ] Exits transition to the next level/room
- [ ] Visual states communicate puzzle progress clearly

