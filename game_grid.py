from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict, Optional, Set, Tuple

import random
import pygame

from assets_manager import AssetManager, play_sound
from assets_manager import Settings
GridCell = Tuple[int, int]  # (col, row)


@dataclass
class Wall:
    """Wall cell, stored as a Rect for drawing but collision uses grid cells."""

    rect: pygame.Rect
    image: Optional[pygame.Surface] = None
    color: Tuple[int, int, int] = (60, 60, 60)

    def draw(self, screen: pygame.Surface) -> None:
        if self.image is not None:
            screen.blit(self.image, self.rect)
            return
        pygame.draw.rect(screen, self.color, self.rect)


class Box:
    """Pushable box aligned to the tile grid."""

    def __init__(
        self,
        cell: GridCell,
        rect: pygame.Rect,
        color=(240, 200, 70),
        image: Optional[pygame.Surface] = None,
    ):
        self.cell = cell
        self.rect = rect
        self.color = color
        self.image = image

    def draw(self, screen: pygame.Surface) -> None:
        if self.image is not None:
            screen.blit(self.image, self.rect)
            return
        pygame.draw.rect(screen, self.color, self.rect)


class Plate:
    """Pressure plate that becomes active when a box is on top."""

    def __init__(
        self,
        cell: GridCell,
        rect: pygame.Rect,
        color_inactive=(120, 120, 120),
        color_active=(70, 200, 90),
    ):
        self.cell = cell
        self.rect = rect
        self.color_inactive = color_inactive
        self.color_active = color_active
        self.active: bool = False  # Stored state (updated by Game each frame).
        self.was_active: bool = False

    def draw(self, screen: pygame.Surface) -> None:
        color = self.color_active if self.active else self.color_inactive
        pygame.draw.rect(screen, color, self.rect)
        # Simple visual outline so plates are readable even when inactive.
        pygame.draw.rect(screen, (30, 30, 30), self.rect, width=2)


class Door:
    """Door that blocks movement when closed, and becomes passable when open."""

    def __init__(
        self,
        cell: GridCell,
        rect: pygame.Rect,
        locked_image: Optional[pygame.Surface] = None,
        unlocked_image: Optional[pygame.Surface] = None,
        color_closed=(120, 90, 50),
        color_open=(90, 200, 160),
    ):
        self.cell = cell
        self.rect = rect
        self.locked_image = locked_image
        self.unlocked_image = unlocked_image
        self.color_closed = color_closed
        self.color_open = color_open
        self.open: bool = False  # Stored state (updated by Game each frame).

    @property
    def is_open(self) -> bool:
        """Compatibility with the requested naming."""
        return self.open

    def draw(self, screen: pygame.Surface) -> None:
        # Select the correct sprite first, then draw it.
        selected_image = self.unlocked_image if self.is_open else self.locked_image
        if selected_image is not None:
            screen.blit(selected_image, self.rect)
            return

        # Fallback to placeholder rectangles when sprites are missing.
        color = self.color_open if self.open else self.color_closed
        pygame.draw.rect(screen, color, self.rect)
        pygame.draw.rect(screen, (30, 30, 30), self.rect, width=2)


class Exit:
    """Level exit tile. When the player reaches it, the game transitions."""

    def __init__(self, cell: GridCell, rect: pygame.Rect, color=(110, 120, 230)):
        self.cell = cell
        self.rect = rect
        self.color = color

    def draw(self, screen: pygame.Surface) -> None:
        # Draw a filled rect with an outline for visibility.
        pygame.draw.rect(screen, self.color, self.rect)
        pygame.draw.rect(screen, (30, 30, 30), self.rect, width=2)


class SpikeTile:
    """A time-toggled spike tile.

    is_active=True means spikes are out (solid blocker).
    is_active=False means spikes are retracted (passable).
    """

    def __init__(
        self,
        cell: GridCell,
        rect: pygame.Rect,
        *,
        is_active: bool = False,
        toggle_seconds: float = 2.0,
    ):
        self.cell = cell
        self.rect = rect
        self.is_active = is_active

        # Time-based toggling (ms) so it is independent of frame rate.
        self.toggle_seconds: float = float(toggle_seconds)
        self.toggle_ms: int = max(1, int(self.toggle_seconds * 1000))
        self.last_toggle_ms: int = pygame.time.get_ticks()
        # Incremented each time the spikes transition from retracted->active.
        self.activation_counter: int = 0

    def update(self, dt: float) -> None:
        """Toggle spikes every `toggle_ms` based on pygame time."""
        # `dt` is intentionally unused: the timer source is pygame time.
        now_ms = pygame.time.get_ticks()
        # If frames stutter, flip multiple times to keep timing consistent.
        while now_ms - self.last_toggle_ms >= self.toggle_ms:
            self.last_toggle_ms += self.toggle_ms
            self.is_active = not self.is_active
            # If we just became active, bump activation id.
            if self.is_active:
                self.activation_counter += 1

    def draw(self, screen: pygame.Surface) -> None:
        w = self.rect.width
        h = self.rect.height

        if self.is_active:
            # Danger state: red raised spikes.
            base_col = (110, 30, 30)
            spike_col = (255, 70, 70)
            outline_col = (60, 10, 10)
            pygame.draw.rect(screen, base_col, self.rect)
            pygame.draw.rect(screen, outline_col, self.rect, width=1)

            # Upward-pointing triangles near the top of the tile.
            tri_w = max(6, w // 6)
            apex_y = self.rect.top + 6
            base_y = self.rect.top + h // 2
            x = self.rect.left + (w - (tri_w * 5)) // 2
            for _ in range(5):
                points = [
                    (x, base_y),
                    (x + tri_w // 2, apex_y),
                    (x + tri_w, base_y),
                ]
                pygame.draw.polygon(screen, spike_col, points)
                x += tri_w
        else:
            # Safe state: flat grey "deactivated spikes".
            base_col = (95, 95, 105)
            flat_col = (70, 70, 80)
            outline_col = (35, 35, 40)
            pygame.draw.rect(screen, base_col, self.rect)
            pygame.draw.rect(screen, outline_col, self.rect, width=1)

            # Draw low flat bumps on the top edge to indicate this tile is spikes,
            # but without the raised danger effect.
            tri_w = max(6, w // 6)
            top = self.rect.top
            bump_h = max(3, h // 10)
            x = self.rect.left + (w - (tri_w * 5)) // 2
            for _ in range(5):
                pygame.draw.rect(screen, flat_col, pygame.Rect(x, top + 6, tri_w, bump_h))
                x += tri_w


class RotatableObject:
    """A solid object that can be rotated by the player in 90-degree steps."""

    def __init__(
        self,
        cell: GridCell,
        rect: pygame.Rect,
        image: Optional[pygame.Surface] = None,
        current_rotation: int = 0,
        correct_rotation: int = 0,
    ):
        self.cell = cell
        self.rect = rect
        self.image = image
        # Rotation values are stored in degrees (0, 90, 180, 270).
        self.current_rotation = int(current_rotation) % 360
        self.correct_rotation = int(correct_rotation) % 360

        # Ensure we always snap to 90-degree increments.
        self.current_rotation = (self.current_rotation // 90) * 90
        self.correct_rotation = (self.correct_rotation // 90) * 90

        # Tracks whether the object was correct before the most recent rotation.
        # Used to trigger SFX only on incorrect -> correct transitions.
        self.was_correct: bool = self.is_correct

    def rotate_clockwise_90(self) -> None:
        self.current_rotation = (self.current_rotation + 90) % 360

    @property
    def is_correct(self) -> bool:
        return self.current_rotation == self.correct_rotation

    def draw(self, screen: pygame.Surface) -> None:
        if self.image is not None:
            screen.blit(self.image, self.rect)
        else:
            # Base tile placeholder.
            pygame.draw.rect(screen, (90, 90, 110), self.rect)
            pygame.draw.rect(screen, (30, 30, 30), self.rect, width=2)

        # Direction indicator: a line rotated in 90-degree steps.
        cx = self.rect.centerx
        cy = self.rect.centery
        dirs = [(0, -1), (1, 0), (0, 1), (-1, 0)]  # up, right, down, left
        quadrant = (self.current_rotation // 90) % 4
        dx, dy = dirs[quadrant]
        length = max(6, self.rect.width // 2 - 4)
        end_x = cx + dx * length
        end_y = cy + dy * length
        pygame.draw.line(screen, (220, 220, 240), (cx, cy), (end_x, end_y), width=3)


class Button:
    """Reusable UI button (rectangular, hover highlight, click callback)."""

    def __init__(
        self,
        rect: pygame.Rect,
        label: str,
        on_click: Callable[[], None],
        *,
        base_color: Tuple[int, int, int] = (70, 120, 170),
        hover_color: Tuple[int, int, int] = (100, 160, 210),
        border_color: Tuple[int, int, int] = (40, 70, 100),
        text_color: Tuple[int, int, int] = (240, 240, 245),
        border_radius: int = 10,
    ):
        self.rect = rect
        self.label = label
        self.on_click = on_click
        self.base_color = base_color
        self.hover_color = hover_color
        self.border_color = border_color
        self.text_color = text_color
        self.border_radius = border_radius

    def is_hovered(self, mouse_pos: Tuple[int, int]) -> bool:
        return self.rect.collidepoint(mouse_pos)

    def handle_event(self, event: pygame.event.Event) -> bool:
        """If clicked, triggers on_click and returns True. Otherwise returns False."""
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.is_hovered(event.pos):
                play_sound("button")
                self.on_click()
                return True
        return False

    def draw(self, screen: pygame.Surface, font: pygame.font.Font) -> None:
        mouse_pos = pygame.mouse.get_pos()
        hovered = self.is_hovered(mouse_pos)
        bg = self.hover_color if hovered else self.base_color

        pygame.draw.rect(
            screen, bg, self.rect, border_radius=self.border_radius
        )
        pygame.draw.rect(
            screen,
            self.border_color,
            self.rect,
            width=3,
            border_radius=self.border_radius,
        )

        text_surf = font.render(self.label, True, self.text_color)
        screen.blit(
            text_surf,
            (
                self.rect.x + (self.rect.width - text_surf.get_width()) // 2,
                self.rect.y + (self.rect.height - text_surf.get_height()) // 2,
            ),
        )


class PanelRenderer:
    """Renders the fixed centered panel (UI-only)."""

    def __init__(
        self,
        panel_left: int,
        panel_top: int,
        panel_width: int,
        panel_height: int,
        *,
        outer_bg=(12, 12, 18),
        panel_bg=(18, 18, 24),
        panel_border=(40, 40, 60),
    ):
        self.panel_left = panel_left
        self.panel_top = panel_top
        self.panel_width = panel_width
        self.panel_height = panel_height
        self.outer_bg = outer_bg
        self.panel_bg = panel_bg
        self.panel_border = panel_border

    def draw_background(self, screen: pygame.Surface) -> None:
        # Do not clear the entire screen here: outer background is handled by Game,
        # so menus don't overwrite the game's background image.
        panel_rect = pygame.Rect(self.panel_left, self.panel_top, self.panel_width, self.panel_height)
        pygame.draw.rect(screen, self.panel_bg, panel_rect)
        pygame.draw.rect(screen, self.panel_border, panel_rect, width=3)


class VerticalMenu:
    """A reusable vertically-stacked menu with centered title + buttons.

    UI-only: it calls provided callbacks through Button instances.
    """

    def __init__(
        self,
        *,
        panel_renderer: PanelRenderer,
        title: str,
        title_font: pygame.font.Font,
        button_font: pygame.font.Font,
        button_size: Tuple[int, int],
        spacing: int,
        title_to_buttons_spacing: int,
        items: list[Tuple[str, Callable[[], None]]],
        dim_alpha: Optional[int] = None,
    ):
        self.panel_renderer = panel_renderer
        self.title = title
        self.title_font = title_font
        self.button_font = button_font
        self.button_w, self.button_h = button_size
        self.spacing = spacing
        self.title_to_buttons_spacing = title_to_buttons_spacing
        self.items = items
        self.dim_alpha = dim_alpha

        self.buttons: list[Button] = []
        self._layout_buttons()

    def _layout_buttons(self) -> None:
        # Compute centered layout based on panel + fonts.
        title_surf = self.title_font.render(self.title, True, (220, 220, 240))
        title_h = title_surf.get_height()
        title_w = title_surf.get_width()

        total_buttons_h = len(self.items) * self.button_h + max(0, len(self.items) - 1) * self.spacing
        block_h = title_h + self.title_to_buttons_spacing + total_buttons_h

        start_y = self.panel_renderer.panel_top + (self.panel_renderer.panel_height - block_h) // 2
        title_x = self.panel_renderer.panel_left + (self.panel_renderer.panel_width - title_w) // 2
        self._title_pos_x = title_x
        self._title_pos_y = start_y

        button_x = self.panel_renderer.panel_left + (self.panel_renderer.panel_width - self.button_w) // 2
        button_y = start_y + title_h + self.title_to_buttons_spacing

        self.buttons = []
        for i, (label, callback) in enumerate(self.items):
            rect = pygame.Rect(button_x, button_y + i * (self.button_h + self.spacing), self.button_w, self.button_h)
            self.buttons.append(Button(rect=rect, label=label, on_click=callback))

    def handle_event(self, event: pygame.event.Event) -> bool:
        for btn in self.buttons:
            if btn.handle_event(event):
                return True
        return False

    def draw(self, screen: pygame.Surface) -> None:
        self.panel_renderer.draw_background(screen)

        if self.dim_alpha is not None:
            overlay = pygame.Surface((self.panel_renderer.panel_width, self.panel_renderer.panel_height), flags=pygame.SRCALPHA)
            overlay.fill((0, 0, 0, self.dim_alpha))
            screen.blit(overlay, (self.panel_renderer.panel_left, self.panel_renderer.panel_top))

        title_surf = self.title_font.render(self.title, True, (220, 220, 240))
        screen.blit(title_surf, (self._title_pos_x, self._title_pos_y))

        for btn in self.buttons:
            btn.draw(screen, self.button_font)


class Player:
    """Grid-constrained top-down player.

    Movement is tile-to-tile (pushable boxes supported).
    """

    def __init__(
        self,
        cell: GridCell,
        rect: pygame.Rect,
        tile_size: int,
        move_interval: float = 0.12,
        color=(220, 70, 70),
        max_hp: int = 3,
        image: Optional[pygame.Surface] = None,
    ):
        self.cell = cell
        self.rect = rect
        self.tile_size = tile_size
        self.move_interval = move_interval
        self.color = color
        self.image = image

        self._move_timer = 0.0

        # Health (goblin HP)
        self.max_hp = int(max_hp)
        self.hp = int(max_hp)

        # Damage cooldown to prevent rapid HP drains.
        self.damage_cooldown_seconds: float = 1.0
        self.damage_cooldown_timer: float = 0.0

    def update_damage_cooldown(self, dt: float) -> None:
        if self.damage_cooldown_timer > 0:
            self.damage_cooldown_timer = max(0.0, self.damage_cooldown_timer - dt)

    def can_take_damage(self) -> bool:
        return self.damage_cooldown_timer <= 0

    def take_damage(self, amount: int) -> bool:
        """Reduce HP. Returns True if player has reached 0 HP."""
        if amount <= 0:
            return self.hp <= 0
        prev_hp = self.hp
        self.hp = max(0, self.hp - int(amount))
        if self.hp < prev_hp:
            # SFX is gated centrally by the audio system settings.
            play_sound("damage")
        return self.hp <= 0

    def try_take_damage(self, amount: int) -> bool:
        """Take damage only if the cooldown allows it."""
        if not self.can_take_damage():
            return False
        game_over = self.take_damage(amount)
        self.damage_cooldown_timer = float(self.damage_cooldown_seconds)
        return game_over

    def _input_to_dir(self, keys) -> Optional[Tuple[int, int]]:
        # Deterministic priority: W, A, S, D (only one direction per step).
        if keys[pygame.K_w]:
            return (0, -1)
        if keys[pygame.K_a]:
            return (-1, 0)
        if keys[pygame.K_s]:
            return (0, 1)
        if keys[pygame.K_d]:
            return (1, 0)
        return None

    def _sync_rect(self, cell_to_rect) -> None:
        self.rect = cell_to_rect(self.cell)

    def update(
        self,
        keys,
        dt: float,
        wall_cells: Set[GridCell],
        boxes: Dict[GridCell, Box],
        cell_to_rect,
    ) -> None:
        self._move_timer -= dt
        if self._move_timer > 0:
            return

        dir_ = self._input_to_dir(keys)
        if dir_ is None:
            return

        dx, dy = dir_
        next_cell = (self.cell[0] + dx, self.cell[1] + dy)

        # Blocked by a wall.
        if next_cell in wall_cells:
            self._move_timer = self.move_interval
            return

        # If there's a box, attempt to push it forward.
        if next_cell in boxes:
            box = boxes[next_cell]
            box_next = (box.cell[0] + dx, box.cell[1] + dy)

            # Box cannot move into a wall or another box.
            if box_next in wall_cells or box_next in boxes:
                self._move_timer = self.move_interval
                return

            # Push: move box first, then move player.
            del boxes[next_cell]
            box.cell = box_next
            boxes[box_next] = box

            # Update box rects after cell change.
            box.rect = cell_to_rect(box_next)

        # Move player into the new cell (either empty or box was pushed).
        self.cell = next_cell
        self._sync_rect(cell_to_rect)
        self._move_timer = self.move_interval

    def draw(self, screen: pygame.Surface) -> None:
        if self.image is not None:
            screen.blit(self.image, self.rect)
            return
        pygame.draw.rect(screen, self.color, self.rect)


class HeroNPC:
    """NPC hero that moves randomly through the room.

    It can push boxes forward (like the player does) and cannot enter walls,
    closed doors, other solid objects, or other boxes. It is allowed to move
    onto the player's tile; if that happens, the player takes damage.
    """

    def __init__(
        self,
        cell: GridCell,
        rect: pygame.Rect,
        move_interval: float = 0.5,
        color=(90, 170, 255),
        image: Optional[pygame.Surface] = None,
    ):
        self.cell = cell
        self.rect = rect
        self.move_interval = move_interval
        self.color = color
        self.image = image

        self._move_timer = 0.0

    def _sync_rect(self, cell_to_rect) -> None:
        self.rect = cell_to_rect(self.cell)

    def update(
        self,
        dt: float,
        wall_cells: Set[GridCell],
        boxes: Dict[GridCell, Box],
        cell_to_rect,
    ) -> None:
        self._move_timer -= dt
        if self._move_timer > 0:
            return

        # Pick exactly one random direction per movement attempt.
        dx, dy = random.choice([(0, -1), (1, 0), (0, 1), (-1, 0)])
        next_cell = (self.cell[0] + dx, self.cell[1] + dy)

        # Blocked by solids / closed doors / other objects / player (passed in via wall_cells).
        if next_cell in wall_cells:
            self._move_timer = self.move_interval
            return

        # If we hit a box, try to push it forward.
        if next_cell in boxes:
            box = boxes[next_cell]
            box_next = (box.cell[0] + dx, box.cell[1] + dy)

            if box_next in wall_cells or box_next in boxes:
                self._move_timer = self.move_interval
                return

            del boxes[next_cell]
            box.cell = box_next
            boxes[box_next] = box
            box.rect = cell_to_rect(box_next)

        # Move into the new cell (empty, or just after pushing the box).
        self.cell = next_cell
        self._sync_rect(cell_to_rect)

        # Stop briefly between movements by waiting for the next interval.
        self._move_timer = self.move_interval

    def draw(self, screen: pygame.Surface) -> None:
        if self.image is not None:
            screen.blit(self.image, self.rect)
            return
        pygame.draw.rect(screen, self.color, self.rect)


class Game:
    """Main loop + grid parsing + rendering."""

    # Grid characters:
    #   '#' = wall
    #   '.' = empty
    #   'P' = player spawn
    #   'B' = box spawn
    #   'T' = pressure plate
    #   'D' = door (opens when all plates are active)
    #   'E' = exit (load next level when player reaches it)
    #   'O' = rotatable object (press E nearby)
    #   'H' = NPC hero (random movement + can push boxes)
    LEVELS = [
        # Level 0: simple bordered room with an exit.
        [
            "#######",
            "#P....#",
            "#.....#",
            "#....E#",
            "#######",
        ],

        [
            "##########",
            "#P.......#",
            "#........#",
            "#...B....#",
            "#........#",
            "#........#",
            "#...T....#",
            "#.......D#",
            "##########",
        ],

        [
            "##########",
            "#P.......#",
            "#........#",
            "#...B....#",
            "##.#######",
            "#........#",
            "#..BT....#",
            "#...T...D#",
            "##########",
        ],

        [
            "#######",
            "#..P..#",
            "#.....#",
            "#O.D.O#",
            "#######",
        ],

        [
            "##########",
            "#.....B.P#",
            "##.#######",
            "#....#..##",
            "#......BO#",
            "#......B.#",
            "####.#..##",
            "#T..B#...#",
            "#........#",
            "#T......D#",
            "##########",
        ],

        [ 
            "############",
            "#T......B.P#",
            "#..#########",
            "#.#....#O..#",
            "#...H..#...#",
            "#......##..#",
            "####.......#",
            "#...###....#",
            "##.B.......#",
            "#..##.....D#",
            "#.....T.#..#",
            "############",

        ],

        [
            "#######",
            "#..P..#",
            "#.....#",
            "#SSSSS#",
            "#.....#",
            "#..D..#",
            "#######",
        ],
        # Level 1: original boxed/plate/door setup plus an exit on the left side.
        [
            "####################",
            "#....B...T#.......D#",
            "#S##.......#S#####T#",
            "#..#####...#.......#",
            "#..##.O#.P.#..##...#",
            "#......#####..##...#",
            "#..##########B.#...#",
            "#..........#...#...#",
            "#######....B...###S#",
            "#...........#......#",
            "#..#######..#####.##",
            "#.................##",
            "#..#####.#####..H.##",
            "#O.....#.....#....##",
            "####################",
        ],
    ]

    # Optional per-level message shown during gameplay (HUD). Missing -> show nothing.
    LEVEL_MESSAGES: Dict[int, str] = {
        0: "Use WASD to move around.",
        1: "Push the crate onto the pressure plate to unlock the door.",
        2: "If you get stuck, you can always reset the level in the pause menu. Press ESC",
        3: "Sometimes you need to rotate the object to unlock the door. Press E to rotate.",
        4: "Some puzzles need you rotate objects and to activate pressure plates.",
        5: "The hero will try to stop you. Avoid him!",
        6: "Watch out for spikes!",
        7: "This one is hard but we are almost done!",
    }

    def __init__(self, tile_size: int = 32, fps: int = 60, window_margin: int = 0):
        self.tile_size = tile_size
        self.fps = fps
        self.window_margin = window_margin

        # Fixed rendering panel (does not change with level size).
        self.screen_width = 1024
        self.screen_height = 768
        self.panel_width = 800
        self.panel_height = 600
        self.panel_left = (self.screen_width - self.panel_width) // 2
        self.panel_top = (self.screen_height - self.panel_height) // 2

        # Fixed bottom UI panel (separate from the main game panel).
        # Sized to fit in the bottom margin area below the 800x600 panel.
        self.ui_panel_height = 72
        self.ui_panel_width = self.panel_width
        self.ui_panel_left = self.panel_left
        self.ui_panel_top = self.screen_height - self.ui_panel_height  # bottom-anchored

        self.level_index = 0
        self.current_level_message: Optional[str] = None

        # Typewriter effect for the level message (fast + readable).
        self.typewriter_cps: float = 90.0  # characters per second
        self._typewriter_timer: float = 0.0
        self._typewriter_chars: int = 0
        # Dimensions are calculated per-loaded level.
        self.level_rows: int = 0
        self.level_cols: int = 0
        self.level_pixel_width: int = 0
        self.level_pixel_height: int = 0
        # Render origin (top-left) for the grid, in screen coordinates.
        self.render_origin_x: int = 0
        self.render_origin_y: int = 0

        # Visual size inside each tile.
        # Sprites are scaled to full tiles, so visual_size matches tile_size.
        self.visual_size = int(tile_size)

        # Cached, pre-scaled tile sprites (set in run() after assets are loaded).
        self._img_player_surf: Optional[pygame.Surface] = None
        self._img_hero_surf: Optional[pygame.Surface] = None
        self._img_wall_surf: Optional[pygame.Surface] = None
        self._img_ground_surf: Optional[pygame.Surface] = None
        self._img_box_surf: Optional[pygame.Surface] = None
        self._img_rotate_surf: Optional[pygame.Surface] = None

        # Precomputed ground rects for fast rendering.
        self.ground_rects: list[pygame.Rect] = []

        self.screen: Optional[pygame.Surface] = None
        self.clock = pygame.time.Clock()

        self.wall_cells: Set[GridCell] = set()
        self.walls_for_draw: list[Wall] = []
        self.boxes: Dict[GridCell, Box] = {}
        self.plates: Dict[GridCell, Plate] = {}
        self.spikes: Dict[GridCell, SpikeTile] = {}
        self.doors: Dict[GridCell, Door] = {}
        self.exits: Dict[GridCell, Exit] = {}
        self.objects: Dict[GridCell, RotatableObject] = {}
        self.player: Optional[Player] = None
        self.hero: Optional[HeroNPC] = None
        self.door_cells: Set[GridCell] = set()

        # Debug throttling for door state reporting.
        self._last_plate_active_count: Optional[int] = None
        self._last_plate_total_count: Optional[int] = None
        self._last_correct_object_count: Optional[int] = None
        self._last_object_total_count: Optional[int] = None
        self._last_door_open: Optional[bool] = None

        # Game state machine (easy to extend).
        self.state: str = "menu"  # "menu" | "playing" | "paused"
        self._settings_return_state: str = "menu"  # where to go when pressing Back

        # Small UI font cache (initialized in run()).
        self._font: Optional[pygame.font.Font] = None
        self._menu_title_font: Optional[pygame.font.Font] = None

        # Menu buttons (initialized in run()).
        self.menu_buttons: list[Button] = []
        self._want_quit: bool = False

        # Pause menu buttons (initialized in run()).
        self.pause_buttons: list[Button] = []

        # Proximity-based damage from hero.
        self.hero_damage_range_tiles: int = 1  # Manhattan distance <= this deals damage

        # Spike tile damage cooldown.
        self.spike_damage_cooldown_seconds: float = 1.0
        self._spike_damage_cooldown_timer: float = 0.0
        # Track the last spike activation that damaged the player per spike cell.
        self._spike_last_damaged_activation: Dict[GridCell, int] = {}

        # Game over is a state (no auto-reset).
        self.gameover_delay_seconds: float = 1.25
        self._gameover_timer: float = 0.0

        # Assets (loaded once at startup).
        self.assets = AssetManager()
        # Global settings shared with the audio subsystem.
        self.settings = Settings(music_enabled=True, sfx_enabled=True)
        self.assets.bind_settings(self.settings)

        # Cached scaled background to avoid re-scaling every frame.
        self._background_cache_key: Optional[Tuple[int, int]] = None  # (screen_w, screen_h)
        self._background_cache_surf: Optional[pygame.Surface] = None

        # Cached, pre-scaled door sprites.
        self._door_locked_surf: Optional[pygame.Surface] = None
        self._door_unlocked_surf: Optional[pygame.Surface] = None

        # Cached, scaled title image for the start screen.
        self._title_image_surf: Optional[pygame.Surface] = None
        self._title_image_cache_key: Optional[Tuple[int, int]] = None  # (max_w, max_h)

    def _cache_door_sprites(self) -> None:
        """Load and pre-scale door sprites once (no per-frame work)."""
        locked = self.assets.get_image("door_locked")
        unlocked = self.assets.get_image("door_unlocked")

        # Pre-scale to the current visual rect size.
        size = (self.tile_size, self.tile_size)
        if locked is not None:
            self._door_locked_surf = pygame.transform.scale(locked, size)
        else:
            self._door_locked_surf = None

        if unlocked is not None:
            self._door_unlocked_surf = pygame.transform.scale(unlocked, size)
        else:
            self._door_unlocked_surf = None

    def _cache_tile_sprites(self) -> None:
        """Load and pre-scale tile sprites once (no per-frame scaling)."""
        size = (self.tile_size, self.tile_size)

        def scale(name: str) -> Optional[pygame.Surface]:
            img = self.assets.get_image(name)
            if img is None:
                return None
            return pygame.transform.scale(img, size)

        self._img_player_surf = scale("player")
        self._img_hero_surf = scale("hero")
        self._img_wall_surf = scale("wall")
        self._img_ground_surf = scale("ground")
        self._img_box_surf = scale("box")
        self._img_rotate_surf = scale("rotate")

    def _cache_title_image_for_start_menu(self) -> None:
        """Cache a scaled title image so it doesn't overlap the buttons."""
        if not hasattr(self, "start_menu"):
            return
        if not self.start_menu.buttons:
            return

        title_img = self.assets.get_image("title")
        if title_img is None:
            self._title_image_surf = None
            self._title_image_cache_key = None
            return

        # Compute available space above the first button.
        first_btn_top = self.start_menu.buttons[0].rect.top
        max_w = self.panel_width - 80
        max_h = max(40, first_btn_top - self.panel_top - 32)

        key = (max_w, max_h)
        if self._title_image_cache_key == key and self._title_image_surf is not None:
            return

        img_w, img_h = title_img.get_width(), title_img.get_height()
        if img_w <= 0 or img_h <= 0:
            self._title_image_surf = None
            self._title_image_cache_key = key
            return

        scale = min(max_w / img_w, max_h / img_h, 1.0)
        new_w = max(1, int(img_w * scale))
        new_h = max(1, int(img_h * scale))
        self._title_image_surf = pygame.transform.scale(title_img, (new_w, new_h))
        self._title_image_cache_key = key

    def _level_message(self) -> Optional[str]:
        msg = self.LEVEL_MESSAGES.get(self.level_index, "")
        msg = msg.strip()
        return msg or None

    def _reset_typewriter(self) -> None:
        self._typewriter_timer = 0.0
        self._typewriter_chars = 0

    def _update_typewriter(self, dt: float) -> None:
        msg = self.current_level_message
        if not msg:
            self._typewriter_timer = 0.0
            self._typewriter_chars = 0
            return

        self._typewriter_timer += dt
        target_chars = int(self._typewriter_timer * self.typewriter_cps)
        self._typewriter_chars = max(0, min(len(msg), target_chars))

    def _typed_level_message(self) -> Optional[str]:
        msg = self.current_level_message
        if not msg:
            return None
        return msg[: self._typewriter_chars]

    def _draw_bottom_ui_panel(self, text: Optional[str], *, align: str = "left") -> None:
        """Draw a fixed bottom UI panel styled as a chat bubble."""
        assert self.screen is not None
        if self._font is None:
            return

        rect = pygame.Rect(self.ui_panel_left, self.ui_panel_top, self.ui_panel_width, self.ui_panel_height)
        bubble_bg = (28, 28, 40)
        bubble_border = (70, 70, 95)
        radius = 16
        pygame.draw.rect(self.screen, bubble_bg, rect, border_radius=radius)
        pygame.draw.rect(self.screen, bubble_border, rect, width=2, border_radius=radius)

        # Small "tail" on the left side to sell the bubble look.
        tail = [
            (rect.left + 26, rect.bottom - 18),
            (rect.left + 12, rect.bottom - 6),
            (rect.left + 30, rect.bottom - 6),
        ]
        pygame.draw.polygon(self.screen, bubble_bg, tail)
        pygame.draw.polygon(self.screen, bubble_border, tail, width=2)

        pad_x = 18
        pad_y = 12

        # Optional "Goblin says:" label + icon (kept subtle).
        label = "Goblin says:"
        label_color = (170, 210, 170)
        label_surf = self._font.render(label, True, label_color)
        icon_r = 8
        icon_cx = rect.left + pad_x + icon_r
        icon_cy = rect.top + pad_y + label_surf.get_height() // 2
        pygame.draw.circle(self.screen, (90, 190, 120), (icon_cx, icon_cy), icon_r)
        pygame.draw.circle(self.screen, (30, 60, 40), (icon_cx, icon_cy), icon_r, width=2)
        self.screen.blit(label_surf, (rect.left + pad_x + icon_r * 2 + 8, rect.top + pad_y))

        if not text:
            return

        # Render message text below the label, with simple wrapping.
        text_color = (235, 235, 245)
        max_w = rect.width - pad_x * 2
        lines: list[str] = []
        for word in text.split():
            candidate = (lines[-1] + " " + word) if lines else word
            if self._font.size(candidate)[0] <= max_w:
                if lines:
                    lines[-1] = candidate
                else:
                    lines.append(candidate)
            else:
                lines.append(word)

        start_y = rect.top + pad_y + label_surf.get_height() + 6
        y = start_y
        for line in lines[:2]:  # keep it clean: max 2 lines
            surf = self._font.render(line, True, text_color)
            if align == "center":
                x = rect.x + (rect.width - surf.get_width()) // 2
            else:
                x = rect.x + pad_x
            self.screen.blit(surf, (x, y))
            y += surf.get_height() + 2

    def _are_all_pressure_plates_active(self) -> Tuple[bool, int, int]:
        """Check all pressure plates are active.

        Safe for empty lists (no plates -> returns True, not blocking doors).
        Returns: (plates_ok, active_count, total_plates)
        """
        total = len(self.plates)
        active_count = sum(1 for plate in self.plates.values() if plate.active)
        plates_ok = active_count == total
        return plates_ok, active_count, total

    def _are_all_rotatable_objects_correct(self) -> Tuple[bool, int, int]:
        """Check all rotatable objects match their correct rotation.

        Safe for empty lists (no objects -> returns True, not blocking doors).
        Returns: (objects_ok, correct_count, total_objects)
        """
        total = len(self.objects)
        correct_count = sum(1 for obj in self.objects.values() if obj.is_correct)
        objects_ok = correct_count == total
        return objects_ok, correct_count, total

    def _layout_size(self, layout: list[str]) -> Tuple[int, int]:
        """Compute (cols, rows) for a level layout.

        Each row in a single layout must be the same width; layouts themselves may vary.
        """
        rows = len(layout)
        if rows == 0:
            raise ValueError("Level layout must have at least 1 row.")

        cols = len(layout[0])
        if cols == 0:
            raise ValueError("Level layout must have at least 1 column.")

        for row in layout:
            if len(row) != cols:
                raise ValueError("All rows in a level layout must have the same width.")

        return cols, rows

    def _apply_level_dimensions(self, layout: list[str]) -> None:
        cols, rows = self._layout_size(layout)
        self.level_cols = cols
        self.level_rows = rows
        self.level_pixel_width = cols * self.tile_size
        self.level_pixel_height = rows * self.tile_size

        # Center level inside the fixed-size panel, without scaling.
        inner_panel_w = self.panel_width - self.window_margin * 2
        inner_panel_h = self.panel_height - self.window_margin * 2

        # Where to draw the top-left corner of tile (0,0) in screen coordinates.
        self.render_origin_x = self.panel_left + self.window_margin + (inner_panel_w - self.level_pixel_width) // 2
        self.render_origin_y = self.panel_top + self.window_margin + (inner_panel_h - self.level_pixel_height) // 2

    def _ensure_screen_size(self) -> None:
        """Screen size is fixed; no resizing per level."""
        return

    def _cell_to_rect(self, cell: GridCell) -> pygame.Rect:
        col, row = cell
        tile_x = self.render_origin_x + col * self.tile_size
        tile_y = self.render_origin_y + row * self.tile_size
        return pygame.Rect(tile_x, tile_y, self.tile_size, self.tile_size)

    def _in_bounds(self, cell: GridCell) -> bool:
        col, row = cell
        return 0 <= col < self.level_cols and 0 <= row < self.level_rows

    def load_level(self, level_index: int) -> None:
        """Load and parse a given level layout."""
        self.level_index = level_index
        layout = self.LEVELS[self.level_index]
        self._apply_level_dimensions(layout)
        self._parse_level(layout)
        self._gameover_timer = 0.0
        self.current_level_message = self._level_message()
        self._reset_typewriter()

    def load_next_level(self) -> bool:
        """Advance to the next level.

        Returns True if a new level was loaded, False if we're already on the last level.
        """
        last_index = len(self.LEVELS) - 1
        if self.level_index >= last_index:
            return False

        self.load_level(self.level_index + 1)
        return True

    def restart_level(self) -> None:
        """Reload the current level layout to its original state."""
        self.load_level(self.level_index)

    def restart_from_start(self) -> None:
        """Reset full progress to the first level and restore player HP."""
        self.load_level(0)

    def _trigger_gameover(self) -> None:
        """Switch to game_over state (no auto-restart)."""
        self.state = "game_over"

    def _parse_level(self, layout: list[str]) -> None:
        self.wall_cells.clear()
        self.walls_for_draw.clear()
        self.boxes.clear()
        self.plates.clear()
        self.spikes.clear()
        self.doors.clear()
        self.exits.clear()
        self.objects.clear()
        self.hero = None
        self.door_cells.clear()
        self.player = None
        self._spike_damage_cooldown_timer = 0.0
        self._spike_last_damaged_activation.clear()

        player_cell: Optional[GridCell] = None
        hero_cell: Optional[GridCell] = None

        for row_i, row in enumerate(layout):
            if len(row) != self.level_cols:
                raise ValueError("Each row in a level layout must match the computed width.")

            for col_i, ch in enumerate(row):
                cell = (col_i, row_i)

                if ch == "#":
                    self.wall_cells.add(cell)
                elif ch == "P":
                    player_cell = cell
                elif ch == "B":
                    self.boxes[cell] = Box(cell=cell, rect=self._cell_to_rect(cell), image=self._img_box_surf)
                elif ch == "T":
                    self.plates[cell] = Plate(cell=cell, rect=self._cell_to_rect(cell))
                elif ch == "S":
                    self.spikes[cell] = SpikeTile(cell=cell, rect=self._cell_to_rect(cell), is_active=False)
                elif ch == "D":
                    self.doors[cell] = Door(
                        cell=cell,
                        rect=self._cell_to_rect(cell),
                        locked_image=self._door_locked_surf,
                        unlocked_image=self._door_unlocked_surf,
                    )
                elif ch == "E":
                    self.exits[cell] = Exit(cell=cell, rect=self._cell_to_rect(cell))
                elif ch == "O":
                    # Randomize orientations so the puzzle starts UNSOLVED.
                    # - correct_rotation is random among [0, 90, 180, 270]
                    # - current_rotation is random but NOT equal to correct_rotation
                    correct = random.choice([0, 90, 180, 270])
                    current_choices = [v for v in [0, 90, 180, 270] if v != correct]
                    current = random.choice(current_choices)

                    print(
                        f"[RotatableObject Init] cell={cell} "
                        f"correct_rotation={correct} current_rotation={current}"
                    )

                    self.objects[cell] = RotatableObject(
                        cell=cell,
                        rect=self._cell_to_rect(cell),
                        image=self._img_rotate_surf,
                        current_rotation=current,
                        correct_rotation=correct,
                    )
                elif ch == "H":
                    hero_cell = cell

        if player_cell is None:
            raise ValueError("LEVEL must contain a 'P' spawn.")

        self.door_cells = set(self.doors.keys())

        # Prebuild wall rects for drawing.
        for cell in self.wall_cells:
            self.walls_for_draw.append(Wall(rect=self._cell_to_rect(cell), image=self._img_wall_surf))

        # Precompute ground tiles (everything that's not a wall).
        self.ground_rects.clear()
        for row_i in range(self.level_rows):
            for col_i in range(self.level_cols):
                cell = (col_i, row_i)
                if cell not in self.wall_cells:
                    self.ground_rects.append(self._cell_to_rect(cell))

        self.player = Player(
            cell=player_cell,
            rect=self._cell_to_rect(player_cell),
            tile_size=self.tile_size,
            image=self._img_player_surf,
        )

        if hero_cell is not None:
            self.hero = HeroNPC(
                cell=hero_cell,
                rect=self._cell_to_rect(hero_cell),
                # NPC moves at a fixed cadence; it waits between attempts.
                move_interval=0.5,
                image=self._img_hero_surf,
            )

        # Treat out-of-bounds as walls by expanding wall_cells.
        # This keeps movement logic simple: just check `in wall_cells`.
        for col in range(-1, self.level_cols + 1):
            self.wall_cells.add((col, -1))
            self.wall_cells.add((col, self.level_rows))
        for row in range(-1, self.level_rows + 1):
            self.wall_cells.add((-1, row))
            self.wall_cells.add((self.level_cols, row))

        # Initialize plate/door state from the parsed boxes.
        self._update_plates()
        self._update_doors()

    def _update_plates(self) -> None:
        # A plate is active when at least one box occupies its cell.
        for cell, plate in self.plates.items():
            was_active = plate.was_active
            is_active = cell in self.boxes
            plate.active = is_active

            if was_active is False and is_active is True:
                # Trigger once when the plate becomes active.
                play_sound("success")

            plate.was_active = is_active

    def _update_spikes(self, dt: float) -> None:
        for spike in self.spikes.values():
            spike.update(dt)

    def _update_doors(self) -> None:
        # Doors open only when:
        # 1) ALL pressure plates are active
        # 2) ALL rotatable objects are in their correct rotation state
        plates_ok, active_count, total_plates = self._are_all_pressure_plates_active()
        objects_ok, correct_count, total_objects = self._are_all_rotatable_objects_correct()
        door_open = plates_ok and objects_ok

        # Update all doors each frame based on these conditions.
        for door in self.doors.values():
            door.open = door_open

        # Debug output (throttled): print only when values change.
        if (
            self._last_plate_active_count != active_count
            or self._last_plate_total_count != total_plates
            or self._last_correct_object_count != correct_count
            or self._last_object_total_count != total_objects
            or self._last_door_open != door_open
        ):
            print(
                f"[Door Debug] active plates: {active_count}/{total_plates}, "
                f"correct objects: {correct_count}/{total_objects}, door_open={door_open}"
            )
            self._last_plate_active_count = active_count
            self._last_plate_total_count = total_plates
            self._last_correct_object_count = correct_count
            self._last_object_total_count = total_objects
            self._last_door_open = door_open

    def _try_rotate_nearby_object(self) -> None:
        """Rotate the first adjacent rotatable object (90 degrees clockwise)."""
        assert self.player is not None
        if not self.objects:
            return

        px, py = self.player.cell
        for (cell, obj) in sorted(self.objects.items()):
            ox, oy = cell
            # "Near" means grid-adjacent (Manhattan distance 1).
            if abs(ox - px) + abs(oy - py) == 1:
                # Play SFX only when transitioning from incorrect -> correct.
                # `obj.was_correct` stores the previous correctness state.
                was_correct = obj.was_correct
                obj.rotate_clockwise_90()
                is_correct = obj.is_correct

                if was_correct is False and is_correct is True:
                    # Prefer a dedicated "success" SFX; fall back to "rotate".
                    if self.assets.sounds.get("success") is not None:
                        self.assets.play_sound("success")
                    else:
                        self.assets.play_sound("rotate")
                # Update stored previous state for next interaction.
                obj.was_correct = is_correct
                return

    def _draw_panel_background(self) -> None:
        """Draw outer background + centered fixed-size panel."""
        assert self.screen is not None

        # Draw background image (scaled/centered) behind the panel.
        # Falls back to a solid color if the image is missing.
        bg_img = self.assets.get_image("background") if hasattr(self, "assets") else None
        if bg_img is not None:
            sw, sh = self.screen_width, self.screen_height
            if self._background_cache_key != (sw, sh) or self._background_cache_surf is None:
                img_w, img_h = bg_img.get_width(), bg_img.get_height()
                if img_w > 0 and img_h > 0:
                    scale = min(sw / img_w, sh / img_h)
                    new_w = max(1, int(img_w * scale))
                    new_h = max(1, int(img_h * scale))
                    self._background_cache_surf = pygame.transform.smoothscale(bg_img, (new_w, new_h))
                    self._background_cache_key = (sw, sh)
                else:
                    self._background_cache_surf = None
                    self._background_cache_key = (sw, sh)

            if self._background_cache_surf is not None:
                bg_surf = self._background_cache_surf
                self.screen.blit(bg_surf, ((sw - bg_surf.get_width()) // 2, (sh - bg_surf.get_height()) // 2))
            else:
                self.screen.fill((12, 12, 18))
        else:
            self.screen.fill((12, 12, 18))

        panel_rect = pygame.Rect(self.panel_left, self.panel_top, self.panel_width, self.panel_height)
        pygame.draw.rect(self.screen, (18, 18, 24), panel_rect)
        pygame.draw.rect(self.screen, (40, 40, 60), panel_rect, width=3)

    def _render_menu(self) -> None:
        """Render menu screen only."""
        assert self.screen is not None
        self._draw_panel_background()
        self._draw_bottom_ui_panel("Click Play to begin. Esc quits.", align="center")

        if self._menu_title_font is None:
            return

        title_surf = self._menu_title_font.render("Goblin Escape", True, (220, 220, 240))
        self.screen.blit(
            title_surf,
            (self.panel_left + (self.panel_width - title_surf.get_width()) // 2, self.panel_top + 170),
        )

        if self._font is None:
            return

        for btn in self.menu_buttons:
            btn.draw(self.screen, self._font)

    def _on_menu_play(self) -> None:
        """Start game from menu."""
        self.load_level(0)
        self.state = "playing"

    def _on_menu_exit(self) -> None:
        """Request application quit from menu."""
        self._want_quit = True

    def _on_menu_settings(self) -> None:
        """Enter settings from the start menu."""
        self._settings_return_state = "menu"
        self.state = "settings"

    def _on_pause_resume(self) -> None:
        self.state = "playing"

    def _on_pause_settings(self) -> None:
        """Enter settings from the pause menu."""
        self._settings_return_state = "paused"
        self.state = "settings"

    def _on_pause_restart(self) -> None:
        # Reload the current level and continue playing.
        self.restart_level()
        self.state = "playing"

    def _on_pause_exit(self) -> None:
        self._want_quit = True

    def _on_settings_back(self) -> None:
        """Return from settings to the previous menu state."""
        self.state = self._settings_return_state

    def _refresh_settings_button_labels(self) -> None:
        """Update toggle button labels to match current settings state."""
        if not hasattr(self, "_settings_music_btn") or self._settings_music_btn is None:
            return
        if not hasattr(self, "_settings_sfx_btn") or self._settings_sfx_btn is None:
            return

        music_label = f"Music: {'ON' if self.settings.music_enabled else 'OFF'}"
        sfx_label = f"Sound Effects: {'ON' if self.settings.sfx_enabled else 'OFF'}"
        self._settings_music_btn.label = music_label
        self._settings_sfx_btn.label = sfx_label

    def _on_settings_toggle_music(self) -> None:
        self.settings.music_enabled = not self.settings.music_enabled
        if not self.settings.music_enabled:
            # Pause immediately so toggling back on resumes without restarting.
            self.assets.pause_music()
        else:
            # If we're currently in active gameplay, resume immediately.
            self._sync_music()
        self._refresh_settings_button_labels()

    def _on_settings_toggle_sfx(self) -> None:
        self.settings.sfx_enabled = not self.settings.sfx_enabled
        if not self.settings.sfx_enabled:
            # Stop any currently playing SFX so the mute feels immediate.
            for snd in self.assets.sounds.values():
                if snd is None:
                    continue
                try:
                    snd.stop()
                except pygame.error:
                    pass
        self._refresh_settings_button_labels()

    def _on_completion_play_again(self) -> None:
        # Restart the game from the first level.
        self.restart_from_start()
        self.state = "playing"

    def _on_completion_exit(self) -> None:
        self._want_quit = True

    def _on_game_over_retry(self) -> None:
        # Retry from the first level.
        self.load_level(0)
        self.state = "playing"

    def _on_game_over_menu(self) -> None:
        self.state = "menu"

    def _on_game_over_exit(self) -> None:
        self._want_quit = True

    def _draw_pause_overlay(self) -> None:
        """Draw a semi-transparent pause overlay on top of the scene."""
        assert self.screen is not None
        overlay = pygame.Surface((self.panel_width, self.panel_height), flags=pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 120))
        self.screen.blit(overlay, (self.panel_left, self.panel_top))
        # Kept for backward compatibility (older pause UI).

    def _render_pause_menu(self) -> None:
        """Render the pause menu (buttons only, no gameplay updates)."""
        assert self.screen is not None
        self._draw_panel_background()
        self._draw_bottom_ui_panel("Paused. Resume, restart, or exit.", align="center")

        # Dim the panel to emphasize pause.
        overlay = pygame.Surface((self.panel_width, self.panel_height), flags=pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 120))
        self.screen.blit(overlay, (self.panel_left, self.panel_top))

        if self._menu_title_font is not None:
            title_surf = self._menu_title_font.render("Paused", True, (220, 220, 240))
            self.screen.blit(
                title_surf,
                (
                    self.panel_left + (self.panel_width - title_surf.get_width()) // 2,
                    self.panel_top + 160,
                ),
            )

        if self._font is not None:
            for btn in self.pause_buttons:
                btn.draw(self.screen, self._font)

    def _render_gameover(self) -> None:
        """Render a simple game over screen (no gameplay updates)."""
        assert self.screen is not None
        self._draw_panel_background()
        self._draw_bottom_ui_panel("Game Over", align="center")

        if self._menu_title_font is not None:
            title_surf = self._menu_title_font.render("Game Over", True, (235, 120, 120))
            self.screen.blit(
                title_surf,
                (
                    self.panel_left + (self.panel_width - title_surf.get_width()) // 2,
                    self.panel_top + 170,
                ),
            )

        if self._font is not None:
            hint = self._font.render("Choose an option below.", True, (200, 200, 220))
            self.screen.blit(
                hint,
                (
                    self.panel_left + (self.panel_width - hint.get_width()) // 2,
                    self.panel_top + 250,
                ),
            )

    def _render_completed(self) -> None:
        """Render a simple completion screen (no gameplay updates)."""
        assert self.screen is not None
        self._draw_panel_background()
        self._draw_bottom_ui_panel("You escaped! Play again or exit.", align="center")

        if self._menu_title_font is not None:
            title_surf = self._menu_title_font.render("Dungeon Cleared!", True, (90, 220, 160))
            self.screen.blit(
                title_surf,
                (
                    self.panel_left + (self.panel_width - title_surf.get_width()) // 2,
                    self.panel_top + 170,
                ),
            )

        if self._font is not None:
            hint = self._font.render("Enter/Space: Menu   Esc: Menu", True, (200, 200, 220))
            self.screen.blit(
                hint,
                (
                    self.panel_left + (self.panel_width - hint.get_width()) // 2,
                    self.panel_top + 260,
                ),
            )

    def _update_playing(self, dt: float) -> None:
        """Update gameplay state for one tick (movement, NPC, puzzles, transitions)."""
        assert self.player is not None

        # Update typewriter effect for the current level message.
        self._update_typewriter(dt)

        if self.player.hp <= 0:
            self._trigger_gameover()
            return

        # Decrement player damage cooldown.
        self.player.update_damage_cooldown(dt)
        # Decrement spike damage cooldown (separate from hero damage).
        if self._spike_damage_cooldown_timer > 0:
            self._spike_damage_cooldown_timer = max(0.0, self._spike_damage_cooldown_timer - dt)

        # Used to detect "entering" an open door this frame.
        prev_player_cell = self.player.cell

        keys = pygame.key.get_pressed()

        # Time-based environment updates (must happen before collision checks).
        self._update_spikes(dt)

        # Update NPC hero first (random movement + pushing).
        if self.hero is not None:
            # Allow hero to step onto the player's tile; we'll handle collision damage below.
            hero_wall_cells = self._get_blocked_cells(extra_blocked=None)
            self.hero.update(
                dt=dt,
                wall_cells=hero_wall_cells,
                boxes=self.boxes,
                cell_to_rect=self._cell_to_rect,
            )

        # Update player (WASD movement + pushing).
        player_wall_cells = self._get_blocked_cells(
            # Keep the player from stepping onto the hero.
            extra_blocked={self.hero.cell} if self.hero is not None else None
        )
        self.player.update(
            keys=keys,
            dt=dt,
            wall_cells=player_wall_cells,
            boxes=self.boxes,
            cell_to_rect=self._cell_to_rect,
        )

        # Proximity damage (within 1 tile Manhattan distance) from the hero.
        # Keep it simple and grid-based.
        if self.hero is not None and self.player.can_take_damage():
            dx = abs(self.hero.cell[0] - self.player.cell[0])
            dy = abs(self.hero.cell[1] - self.player.cell[1])
            if dx + dy <= self.hero_damage_range_tiles:
                game_over = self.player.try_take_damage(1)
                if game_over:
                    self._trigger_gameover()
                    return

        # Spike tile damage when standing on an active spike.
        spike = self.spikes.get(self.player.cell)
        if spike is not None and spike.is_active:
            already_damaged_this_activation = (
                self._spike_last_damaged_activation.get(spike.cell) == spike.activation_counter
            )
            can_spike_damage = self._spike_damage_cooldown_timer <= 0.0
            if (not already_damaged_this_activation) and can_spike_damage and self.player.can_take_damage():
                game_over = self.player.try_take_damage(1)
                if game_over:
                    self._trigger_gameover()
                    return
                self._spike_damage_cooldown_timer = float(self.spike_damage_cooldown_seconds)
                self._spike_last_damaged_activation[spike.cell] = spike.activation_counter

        self._update_plates()
        self._update_doors()

        # Transition when the player enters an OPEN door.
        if self.player.cell != prev_player_cell and self.player.cell in self.doors:
            door = self.doors[self.player.cell]
            if door.open:
                # If this is the last level, don't try to load a non-existent room.
                last_index = len(self.LEVELS) - 1
                if self.level_index >= last_index:
                    self.state = "completed"
                else:
                    self.load_next_level()
                return

        # Backwards-compatible: still transition from the old exit tile if present.
        if self.player.cell != prev_player_cell and self.player.cell in self.exits:
            if not self.load_next_level():
                self.state = "completed"
            return

    def run(self) -> None:
        pygame.init()
        pygame.display.set_caption("Top-Down Pygame (WASD + Pushing Boxes, Levels)")
        self.screen = pygame.display.set_mode((self.screen_width, self.screen_height))
        self._font = pygame.font.SysFont(None, 28)
        self._menu_title_font = pygame.font.SysFont(None, 56)

        # Load all assets once at startup (includes sound init/loading).
        self.assets.load_all()
        # Pre-scale sprites that depend on tile/visual size.
        self._cache_door_sprites()
        self._cache_tile_sprites()

        self.state = "menu"
        self._want_quit = False

        # UI setup (menu objects are UI-only; game logic stays in callbacks).
        self.panel_renderer = PanelRenderer(
            self.panel_left,
            self.panel_top,
            self.panel_width,
            self.panel_height,
        )

        self.start_menu = VerticalMenu(
            panel_renderer=self.panel_renderer,
            title="Goblin Escape",
            title_font=self._menu_title_font,
            button_font=self._font,
            button_size=(220, 70),
            spacing=24,
            title_to_buttons_spacing=38,
            items=[
                ("Play", self._on_menu_play),
                ("Settings", self._on_menu_settings),
                ("Exit", self._on_menu_exit),
            ],
        )
        self._cache_title_image_for_start_menu()

        self.pause_menu = VerticalMenu(
            panel_renderer=self.panel_renderer,
            title="Paused",
            title_font=self._menu_title_font,
            button_font=self._font,
            button_size=(280, 70),
            spacing=22,
            title_to_buttons_spacing=32,
            items=[
                ("Resume", self._on_pause_resume),
                ("Settings", self._on_pause_settings),
                ("Restart Level", self._on_pause_restart),
                ("Exit Game", self._on_pause_exit),
            ],
            dim_alpha=120,
        )

        self.settings_menu = VerticalMenu(
            panel_renderer=self.panel_renderer,
            title="Settings",
            title_font=self._menu_title_font,
            button_font=self._font,
            button_size=(320, 70),
            spacing=22,
            title_to_buttons_spacing=44,
            items=[
                ("Music: ON", self._on_settings_toggle_music),
                ("Sound Effects: ON", self._on_settings_toggle_sfx),
                ("Back", self._on_settings_back),
            ],
        )

        # Keep references to toggle buttons so we can update their labels in-place.
        self._settings_music_btn = self.settings_menu.buttons[0]
        self._settings_sfx_btn = self.settings_menu.buttons[1]

        self.game_over_menu = VerticalMenu(
            panel_renderer=self.panel_renderer,
            title="Game Over",
            title_font=self._menu_title_font,
            button_font=self._font,
            button_size=(280, 70),
            spacing=22,
            title_to_buttons_spacing=38,
            items=[
                ("Retry", self._on_game_over_retry),
                ("Main Menu", self._on_game_over_menu),
                ("Exit", self._on_game_over_exit),
            ],
        )

        self.completion_menu = VerticalMenu(
            panel_renderer=self.panel_renderer,
            title="You Escaped!",
            title_font=self._menu_title_font,
            button_font=self._font,
            button_size=(260, 70),
            spacing=22,
            title_to_buttons_spacing=38,
            items=[
                ("Play Again", self._on_completion_play_again),
                ("Exit", self._on_completion_exit),
            ],
        )

        running = True
        while running:
            dt = self.clock.tick(self.fps) / 1000.0

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if self.state == "menu":
                        if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                            self.load_level(0)
                            self.state = "playing"
                        elif event.key == pygame.K_ESCAPE:
                            running = False
                    elif self.state == "playing":
                        if event.key == pygame.K_ESCAPE:
                            self.state = "paused"
                        elif event.key == pygame.K_e:
                            self._try_rotate_nearby_object()
                    elif self.state == "paused":
                        if event.key == pygame.K_ESCAPE:
                            self.state = "playing"
                    elif self.state == "settings":
                        if event.key == pygame.K_ESCAPE:
                            self._on_settings_back()
                    elif self.state == "game_over":
                        if event.key == pygame.K_ESCAPE:
                            self.state = "menu"
                    elif self.state == "completed":
                        if event.key == pygame.K_ESCAPE:
                            self.state = "menu"
                        elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                            self.restart_from_start()
                            self.state = "playing"
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if self.state == "menu":
                        self.start_menu.handle_event(event)
                    elif self.state == "paused":
                        self.pause_menu.handle_event(event)
                    elif self.state == "settings":
                        self.settings_menu.handle_event(event)
                    elif self.state == "game_over":
                        self.game_over_menu.handle_event(event)
                    elif self.state == "completed":
                        self.completion_menu.handle_event(event)

            if self._want_quit:
                running = False

            # Sync background music with the current state.
            self._sync_music()

            if self.state == "menu":
                self._draw_panel_background()
                self._draw_bottom_ui_panel("Click Play to begin. Esc quits.", align="center")
                # If a title image exists, render it instead of the text title (buttons remain interactive).
                if self._title_image_surf is not None:
                    img = self._title_image_surf
                    x = self.panel_left + (self.panel_width - img.get_width()) // 2
                    y = self.panel_top + 32
                    self.screen.blit(img, (x, y))
                    if self._font is not None:
                        for btn in self.start_menu.buttons:
                            btn.draw(self.screen, self._font)
                else:
                    self.start_menu.draw(self.screen)
                pygame.display.flip()
            elif self.state == "paused":
                self._draw_panel_background()
                self._draw_bottom_ui_panel("Paused. Resume, restart, or exit.", align="center")
                self.pause_menu.draw(self.screen)
                pygame.display.flip()
            elif self.state == "settings":
                self._draw_panel_background()
                # Keep bottom bubble blank in settings.
                self._draw_bottom_ui_panel(None, align="left")
                self._refresh_settings_button_labels()
                self.settings_menu.draw(self.screen)
                pygame.display.flip()
            elif self.state == "game_over":
                self._draw_panel_background()
                self._draw_bottom_ui_panel("You got caught! What now?", align="center")
                self.game_over_menu.draw(self.screen)
                pygame.display.flip()
            elif self.state == "completed":
                self._draw_panel_background()
                self._draw_bottom_ui_panel("You escaped! Play again or exit.", align="center")
                self.completion_menu.draw(self.screen)
                pygame.display.flip()
            else:
                self._update_playing(dt)
                self._sync_music()
                if self.state == "playing":
                    self._render()

        pygame.quit()

    def _get_blocked_cells(self, extra_blocked: Optional[Set[GridCell]] = None) -> Set[GridCell]:
        """Solid tiles that cannot be entered (player/box/hero movement blockers)."""
        blocked = set(self.wall_cells) | set(self.objects.keys())

        # Spikes are damage tiles (not solid blockers): the player can stand
        # on them, and takes HP loss only when `spike.is_active` is True.

        if self.doors:
            any_closed = any(not door.open for door in self.doors.values())
            if any_closed:
                blocked |= self.door_cells

        if extra_blocked:
            blocked |= extra_blocked

        return blocked

    def _render(self) -> None:
        assert self.screen is not None

        # Background + centered fixed-size panel.
        self._draw_panel_background()

        # Ground tiles behind all entities.
        if self._img_ground_surf is not None:
            for rect in self.ground_rects:
                self.screen.blit(self._img_ground_surf, rect)
        else:
            for rect in self.ground_rects:
                pygame.draw.rect(self.screen, (60, 60, 60), rect)

        for wall in self.walls_for_draw:
            wall.draw(self.screen)

        for spike in self.spikes.values():
            spike.draw(self.screen)

        for exit_tile in self.exits.values():
            exit_tile.draw(self.screen)

        # Draw plates under boxes, so boxes sit "on top".
        for plate in self.plates.values():
            plate.draw(self.screen)

        # Draw doors under boxes (and above walls) so state is visible.
        for door in self.doors.values():
            door.draw(self.screen)

        # Draw rotatable objects.
        for obj in self.objects.values():
            obj.draw(self.screen)

        for box in self.boxes.values():
            box.draw(self.screen)

        if self.hero is not None:
            self.hero.draw(self.screen)

        assert self.player is not None
        self.player.draw(self.screen)

        # HUD: health
        if self._font is not None and self.player is not None:
            hp_text = self._font.render(f"HP: {self.player.hp}/{self.player.max_hp}", True, (240, 240, 245))
            self.screen.blit(hp_text, (self.panel_left + 16, self.panel_top + 12))
            # Bottom UI panel shows the level message (if any).
            self._draw_bottom_ui_panel(self._typed_level_message(), align="left")

        pygame.display.flip()

    def _sync_music(self) -> None:
        """Keep background music in sync with current game state."""
        # Loop only during active gameplay.
        if self.state == "playing" and self.settings.music_enabled:
            self.assets.play_music(loop=True)
        else:
            # Pause when not actively playing so music resumes without restarting.
            self.assets.pause_music()


if __name__ == "__main__":
    Game().run()

