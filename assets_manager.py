from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import sys
from typing import Dict, Optional

import pygame


def _runtime_base_dir() -> Path:
    """Return the correct base path for dev runs and PyInstaller builds."""
    # PyInstaller onefile extracts data to a temp folder exposed as sys._MEIPASS.
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(getattr(sys, "_MEIPASS")).resolve()
    # Normal Python execution: use this file's directory.
    return Path(__file__).resolve().parent


@dataclass
class Settings:
    """Global audio settings shared by the game and audio helpers."""

    music_enabled: bool = True
    sfx_enabled: bool = True


@dataclass
class AssetManager:
    """Loads images and sounds once and stores them in dictionaries.

    Missing files are handled gracefully: the entry is set to None and a warning is printed.
    """

    base_dir: Path = field(default_factory=_runtime_base_dir)

    image_paths: Dict[str, str] = field(
        default_factory=lambda: {
            # Sprites (used by tile rendering).
            "player": "assets/images/goblin.png",
            "hero": "assets/images/hero.png",
            "wall": "assets/images/wall.png",
            "ground": "assets/images/ground.png",
            # box/block mapping
            "box": "assets/images/block.png",
            "rotate": "assets/images/rotate.png",
            # UI
            "title": "assets/images/title.png",
            # Background for the whole screen (drawn behind the panel).
            "background": "assets/images/background.png",
            # Door sprites (used by Door rendering).
            "door_locked": "assets/images/door_locked.png",
            "door_unlocked": "assets/images/door_unlocked.png",
        }
    )
    sound_paths: Dict[str, str] = field(
        default_factory=lambda: {
            # Update these paths when you add real assets.
            "rotate": "assets/sounds/rotate.wav",
            "success": "assets/sounds/success.wav",
            "damage": "assets/sounds/damage.wav",
            "button": "assets/sounds/button.wav",
        }
    )

    images: Dict[str, Optional[pygame.Surface]] = field(default_factory=dict)
    sounds: Dict[str, Optional[pygame.mixer.Sound]] = field(default_factory=dict)

    # Global volume for all loaded sounds (0.0 - 1.0).
    volume: float = 0.5
    music_volume: float = 0.5

    music_path: str = "assets/sounds/music.mp3"
    _settings: Optional[Settings] = None

    _music_paused: bool = False

    def load_all(self) -> None:
        self.images.clear()
        self.sounds.clear()
        self._init_mixer()
        self.load_images()
        self.load_sounds()
        self.load_music()
        # Make module-level helpers (play_sound/stop_sound) work everywhere.
        bind_assets(self)

    def bind_settings(self, settings: Settings) -> None:
        """Provide shared settings so audio helpers can respect toggles."""
        self._settings = settings

    def _init_mixer(self) -> None:
        """Initialize pygame.mixer (errors handled gracefully)."""
        try:
            # If mixer is already initialized, this is a no-op.
            if pygame.mixer.get_init() is None:
                pygame.mixer.init()
        except pygame.error as e:
            print(f"[Audio] Mixer init failed: {e}")

    def load_images(self) -> None:
        for name, rel_path in self.image_paths.items():
            path = (self.base_dir / rel_path).resolve()
            try:
                img = pygame.image.load(str(path))
                # convert_alpha is optional; it requires a display mode.
                try:
                    img = img.convert_alpha()
                except pygame.error:
                    pass
                self.images[name] = img
            except (FileNotFoundError, pygame.error, OSError) as e:
                print(f"[Asset] Missing image '{name}' at {path}: {e}")
                # Optional fallback: keep existing art working if you rename assets.
                fallback_rel: Optional[str] = None
                if name == "door_locked":
                    fallback_rel = "assets/images/locked.png"
                elif name == "door_unlocked":
                    fallback_rel = "assets/images/unlocked.png"

                if fallback_rel is not None:
                    fallback_path = (self.base_dir / fallback_rel).resolve()
                    try:
                        img = pygame.image.load(str(fallback_path))
                        try:
                            img = img.convert_alpha()
                        except pygame.error:
                            pass
                        self.images[name] = img
                        print(f"[Asset] Loaded fallback image '{name}' from {fallback_path}")
                        continue
                    except (FileNotFoundError, pygame.error, OSError):
                        pass

                self.images[name] = None

    def load_sounds(self) -> None:
        for name, rel_path in self.sound_paths.items():
            path = (self.base_dir / rel_path).resolve()
            try:
                snd = pygame.mixer.Sound(str(path))
                try:
                    snd.set_volume(self.volume)
                except pygame.error:
                    pass
                self.sounds[name] = snd
            except (FileNotFoundError, pygame.error, OSError) as e:
                print(f"[Asset] Missing sound '{name}' at {path}: {e}")
                self.sounds[name] = None

    def get_image(self, name: str) -> Optional[pygame.Surface]:
        return self.images.get(name)

    def get_sound(self, name: str) -> Optional[pygame.mixer.Sound]:
        return self.sounds.get(name)

    def set_volume(self, volume: float) -> None:
        """Set global volume and apply it to loaded sounds."""
        self.volume = max(0.0, min(1.0, float(volume)))
        for snd in self.sounds.values():
            if snd is None:
                continue
            try:
                snd.set_volume(self.volume)
            except pygame.error:
                pass

    def can_play_sfx(self) -> bool:
        """Return True if SFX are currently allowed by settings."""
        if self._settings is None:
            return True
        return bool(self._settings.sfx_enabled)

    def play_sound(self, name: str) -> None:
        """Play a sound effect by name (no crash if missing)."""
        # Centralized SFX gating: respect settings before playing.
        if not self.can_play_sfx():
            return
        snd = self.sounds.get(name)
        if snd is None:
            return
        try:
            snd.play()
        except pygame.error:
            pass

    def stop_sound(self, name: str) -> None:
        """Stop a sound effect by name (best-effort)."""
        snd = self.sounds.get(name)
        if snd is None:
            return
        try:
            snd.stop()
        except pygame.error:
            pass

    _music_loaded: bool = False

    def load_music(self) -> None:
        """Load background music via pygame.mixer.music."""
        self._music_loaded = False
        self._music_paused = False
        try:
            path = (self.base_dir / self.music_path).resolve()
            pygame.mixer.music.load(str(path))
            try:
                pygame.mixer.music.set_volume(self.music_volume)
            except pygame.error:
                pass
            self._music_loaded = True
        except (pygame.error, FileNotFoundError, OSError) as e:
            print(f"[Music] Missing/failed to load music at '{self.music_path}': {e}")

    def set_music_volume(self, volume: float) -> None:
        self.music_volume = max(0.0, min(1.0, float(volume)))
        try:
            pygame.mixer.music.set_volume(self.music_volume)
        except pygame.error:
            pass

    def music_is_playing(self) -> bool:
        try:
            return pygame.mixer.music.get_busy()
        except pygame.error:
            return False

    def play_music(self, *, loop: bool = True) -> None:
        """Play background music (optionally looping)."""
        if self._settings is not None and not self._settings.music_enabled:
            return
        if not self._music_loaded:
            return
        try:
            # If we've been paused, resume without restarting from the beginning.
            if self._music_paused:
                pygame.mixer.music.unpause()
                self._music_paused = False
                return

            if pygame.mixer.music.get_busy():
                return
            loops = -1 if loop else 0
            pygame.mixer.music.play(loops=loops)
        except pygame.error:
            pass

    def pause_music(self) -> None:
        """Pause background music (does not reset playback position)."""
        if not self._music_loaded:
            return
        try:
            pygame.mixer.music.pause()
            self._music_paused = True
        except pygame.error:
            pass

    def stop_music(self) -> None:
        """Stop background music."""
        try:
            pygame.mixer.music.stop()
            self._music_paused = False
        except pygame.error:
            pass


_GLOBAL_ASSETS: Optional[AssetManager] = None


def bind_assets(manager: AssetManager) -> None:
    """Bind an AssetManager instance for module-level helper functions."""
    global _GLOBAL_ASSETS
    _GLOBAL_ASSETS = manager


def play_sound(name: str) -> None:
    """Module-level helper: play a sound effect by name."""
    if _GLOBAL_ASSETS is None:
        return
    if not _GLOBAL_ASSETS.can_play_sfx():
        return
    _GLOBAL_ASSETS.play_sound(name)


def stop_sound(name: str) -> None:
    """Module-level helper: stop a sound effect by name (best-effort)."""
    if _GLOBAL_ASSETS is None:
        return
    _GLOBAL_ASSETS.stop_sound(name)


def set_sound_volume(volume: float) -> None:
    """Module-level helper: adjust global sound volume (0.0 - 1.0)."""
    if _GLOBAL_ASSETS is None:
        return
    _GLOBAL_ASSETS.set_volume(volume)

