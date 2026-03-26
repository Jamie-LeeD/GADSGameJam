from __future__ import annotations

from typing import List, Optional

import pygame


class Wall:
    """Axis-aligned wall made from a pygame.Rect."""

    def __init__(self, rect: pygame.Rect, color=(60, 60, 60)):
        self.rect = rect
        self.color = color

    def draw(self, screen: pygame.Surface) -> None:
        pygame.draw.rect(screen, self.color, self.rect)


class Player:
    """Top-down player with simple axis-separated collision."""

    def __init__(
        self,
        pos: pygame.Vector2,
        size: int = 24,
        speed: float = 160.0,
        color=(220, 70, 70),
    ):
        self.pos = pygame.Vector2(pos)
        self.size = size
        self.speed = speed
        self.color = color

        self.rect = pygame.Rect(0, 0, size, size)
        self._sync_rect()

        # Current movement direction (unit-ish vector).
        self.move_dir = pygame.Vector2(0, 0)

    def _sync_rect(self) -> None:
        # Position represents the player's top-left corner (for simpler collision).
        self.rect.topleft = (int(self.pos.x), int(self.pos.y))

    def update(self, keys, dt: float, walls: List[Wall]) -> None:
        """Read WASD, compute delta, and resolve collisions."""

        move_x = 0
        move_y = 0

        if keys[pygame.K_a]:
            move_x -= 1
        if keys[pygame.K_d]:
            move_x += 1
        if keys[pygame.K_w]:
            move_y -= 1
        if keys[pygame.K_s]:
            move_y += 1

        self.move_dir = pygame.Vector2(move_x, move_y)
        if self.move_dir.length_squared() > 0:
            # Normalize so diagonal speed doesn't exceed straight-line speed.
            self.move_dir = self.move_dir.normalize()

        delta = self.move_dir * self.speed * dt
        self.move_and_collide(walls, delta)

    def move_and_collide(self, walls: List[Wall], delta: pygame.Vector2) -> None:
        """Move by delta, resolving collisions against walls on X then Y."""

        # X-axis move and resolve.
        self.pos.x += delta.x
        self._sync_rect()
        for wall in walls:
            if self.rect.colliderect(wall.rect):
                if delta.x > 0:
                    # Moving right; snap to left edge of wall.
                    self.rect.right = wall.rect.left
                elif delta.x < 0:
                    # Moving left; snap to right edge of wall.
                    self.rect.left = wall.rect.right
                self.pos.x = self.rect.x

        # Y-axis move and resolve.
        self.pos.y += delta.y
        self._sync_rect()
        for wall in walls:
            if self.rect.colliderect(wall.rect):
                if delta.y > 0:
                    self.rect.bottom = wall.rect.top
                elif delta.y < 0:
                    self.rect.top = wall.rect.bottom
                self.pos.y = self.rect.y

    def draw(self, screen: pygame.Surface) -> None:
        pygame.draw.rect(screen, self.color, self.rect)


class Game:
    """Main game loop + level parsing + rendering."""

    # Grid characters:
    #   '#' = wall
    #   '.' = empty
    #   'P' = player spawn
    LEVEL = [
        "####################",
        "#P........#........#",
        "#.######...#..####.#",
        "#......#...#.......#",
        "#..##..#...#..##...#",
        "#......#####..##...#",
        "#..##########..#...#",
        "#..........#...#...#",
        "#######....#...###.#",
        "#...........#......#",
        "#..#######..######.#",
        "#.................##",
        "#..#####.#####....##",
        "#......#.....#....##",
        "####################",
    ]

    def __init__(
        self,
        tile_size: int = 32,
        fps: int = 60,
        window_margin: int = 0,
    ):
        self.tile_size = tile_size
        self.fps = fps

        self.level_rows = len(self.LEVEL)
        self.level_cols = len(self.LEVEL[0])
        self.window_width = self.level_cols * tile_size + window_margin * 2
        self.window_height = self.level_rows * tile_size + window_margin * 2
        self.window_margin = window_margin

        self.screen: Optional[pygame.Surface] = None
        self.clock = pygame.time.Clock()

        self.walls: List[Wall] = []
        self.player: Optional[Player] = None

    def _parse_level(self) -> None:
        self.walls = []
        spawn_pos = pygame.Vector2(0, 0)

        for row_i, row in enumerate(self.LEVEL):
            if len(row) != self.level_cols:
                raise ValueError("All LEVEL rows must be the same length.")

            for col_i, ch in enumerate(row):
                x = self.window_margin + col_i * self.tile_size
                y = self.window_margin + row_i * self.tile_size

                if ch == "#":
                    rect = pygame.Rect(x, y, self.tile_size, self.tile_size)
                    self.walls.append(Wall(rect))
                elif ch == "P":
                    # Player top-left for collision simplicity.
                    spawn_pos = pygame.Vector2(x, y)

        self.player = Player(spawn_pos)

    def run(self) -> None:
        pygame.init()
        pygame.display.set_caption("Simple Top-Down Pygame (WASD + Collision)")
        self.screen = pygame.display.set_mode((self.window_width, self.window_height))

        self._parse_level()

        running = True
        while running:
            dt = self.clock.tick(self.fps) / 1000.0

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False

            # Update
            assert self.player is not None
            keys = pygame.key.get_pressed()
            self._update_player(keys, dt)

            # Render
            self._render()

        pygame.quit()

    def _update_player(self, keys, dt: float) -> None:
        assert self.player is not None
        self.player.update(keys, dt, self.walls)

    def _render(self) -> None:
        assert self.screen is not None

        # Background
        self.screen.fill((18, 18, 24))

        # Walls
        for wall in self.walls:
            wall.draw(self.screen)

        # Player
        assert self.player is not None
        self.player.draw(self.screen)

        pygame.display.flip()


if __name__ == "__main__":
    Game().run()

