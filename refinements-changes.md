# Refinements / Changes Log

## Recent refinements (2026-03-25)
- Added a pressure plate system (`T` tiles): plates become active when a box occupies them, and render differently when active.
- Modified door logic (`D` tiles) to support multiple conditions:
  - Doors require all pressure plates to be active.
  - Doors additionally require all rotatable objects (`O`) to match their stored correct rotation state.

