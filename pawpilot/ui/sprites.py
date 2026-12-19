"""Sprite-sheet loading and animation frames for the desktop pet."""
from pathlib import Path

from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QPixmap, QTransform

STATES = {"walk": 4, "sit": 2, "sleep": 2, "bark": 2, "happy": 3}
MOOD_STATES = {"sad": 4, "angry": 4, "playful": 4, "sassy": 4}
ALL_STATES = {**STATES, **MOOD_STATES}
STATE_ALIASES = {
    "idle": "sit",
    "walking": "walk",
    "sitting": "sit",
    "sleeping": "sleep",
    "barking": "bark",
    "annoyed": "angry",
}
SHEET_NAMES = ("spritesheet.png", "sprite_sheet.png", "dog_spritesheet.png")
MOOD_SHEET_NAME = "moods_spritesheet.png"


class SpriteBank:
    """Load either a combined sheet, per-state strips, or the legacy frame PNGs."""

    def __init__(self, assets_dir, scale: float = 1.0):
        self.dir, self.scale, self.frames = Path(assets_dir), scale, {}
        sources = self._combined_sheet_frames()
        for state, count in STATES.items():
            images = sources.get(state) or self._state_sheet_frames(state, count)
            if images is None:
                images = self._individual_frames(state, count)
            scaled = [self._scale(image) for image in images]
            self._add_orientations(state, scaled)

        mood_frames = self._mood_sheet_frames()
        if mood_frames:
            canvas = self.frames[("sit", 1)][0].size()
            for state, images in mood_frames.items():
                aligned = [self._fit_to_canvas(image, canvas) for image in images]
                self._add_orientations(state, aligned)

        max_width = max(frame.width() for frames in self.frames.values() for frame in frames)
        max_height = max(frame.height() for frames in self.frames.values() for frame in frames)
        self.size = QSize(max_width, max_height)

    def _combined_sheet_frames(self):
        path = next((self.dir / name for name in SHEET_NAMES if (self.dir / name).is_file()), None)
        if path is None:
            return {}
        sheet = QPixmap(str(path))
        if sheet.isNull() or sheet.width() % 4 or sheet.height() % len(STATES):
            raise ValueError(f"{path} must be a 4-column by {len(STATES)}-row sprite sheet")
        cell_width, cell_height = sheet.width() // 4, sheet.height() // len(STATES)
        frames = {}
        for row, (state, count) in enumerate(STATES.items()):
            frames[state] = [
                sheet.copy(column * cell_width, row * cell_height, cell_width, cell_height)
                for column in range(count)
            ]
        return frames

    def _mood_sheet_frames(self):
        path = self.dir / MOOD_SHEET_NAME
        if not path.is_file():
            return {}
        sheet = QPixmap(str(path))
        if sheet.isNull() or sheet.width() % 4 or sheet.height() % 4:
            raise ValueError(f"{path} must be a 4-column by 4-row mood sprite sheet")
        cell_width, cell_height = sheet.width() // 4, sheet.height() // 4
        return {
            state: [
                sheet.copy(column * cell_width, row * cell_height, cell_width, cell_height)
                for column in range(4)
            ]
            for row, state in enumerate(MOOD_STATES)
        }

    def _state_sheet_frames(self, state, count):
        candidates = (
            self.dir / f"{state}_sheet.png",
            self.dir / f"{state}-spritesheet.png",
            self.dir / f"{state}.png",
        )
        path = next((candidate for candidate in candidates if candidate.is_file()), None)
        if path is None:
            return None
        sheet = QPixmap(str(path))
        if sheet.isNull() or sheet.width() % count:
            raise ValueError(f"{path} must contain {count} equal-width frames in one row")
        cell_width = sheet.width() // count
        return [sheet.copy(i * cell_width, 0, cell_width, sheet.height()) for i in range(count)]

    def _individual_frames(self, state, count):
        frames = []
        for index in range(count):
            path = self.dir / f"{state}_{index}.png"
            image = QPixmap(str(path))
            if image.isNull():
                raise FileNotFoundError(f"missing sprite frame {path}")
            frames.append(image)
        return frames

    def _scale(self, image):
        if self.scale == 1.0:
            return image
        return image.scaled(
            max(1, round(image.width() * self.scale)),
            max(1, round(image.height() * self.scale)),
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation,
        )

    @staticmethod
    def _fit_to_canvas(image, size):
        scaled = image.scaled(size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        canvas = QPixmap(size)
        canvas.fill(Qt.transparent)
        from PySide6.QtGui import QPainter
        painter = QPainter(canvas)
        painter.drawPixmap((size.width() - scaled.width()) // 2,
                           size.height() - scaled.height(), scaled)
        painter.end()
        return canvas

    def _add_orientations(self, state, images):
        self.frames[(state, 1)] = images
        self.frames[(state, -1)] = [self._mirror(image) for image in images]
        self.frames[(state, 2)] = [self._transform(image, 90) for image in images]
        self.frames[(state, -2)] = [self._transform(image, -90) for image in images]

    @staticmethod
    def _transform(image, degrees):
        return image.transformed(QTransform().rotate(degrees), Qt.SmoothTransformation)

    @staticmethod
    def _mirror(image):
        return image.transformed(QTransform().scale(-1, 1), Qt.FastTransformation)

    @staticmethod
    def normalize_state(state):
        return STATE_ALIASES.get(state, state)

    def get(self, state, facing, idx):
        state = self.normalize_state(state)
        if state not in ALL_STATES or (state in MOOD_STATES and (state, 1) not in self.frames):
            raise ValueError(f"unknown pet animation state: {state}")
        if facing not in (1, -1, 2, -2):
            raise ValueError(f"unknown sprite orientation: {facing}")
        frames = self.frames[(state, facing)]
        return frames[idx % len(frames)]
