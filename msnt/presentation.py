import time

import pygame

from . import config


def _monotonic():
    return time.monotonic()


class Presentation:
    def __init__(self, fullscreen=True, size=config.WINDOW_SIZE):
        pygame.init()
        flags = pygame.FULLSCREEN if fullscreen else 0
        self.screen = pygame.display.set_mode(size, flags)
        pygame.display.set_caption("MS Naming Task (CZ)")
        self.font_big = pygame.font.Font(None, 58)
        self.font_small = pygame.font.Font(None, 40)
        self.clock = pygame.time.Clock()
        self.size = self.screen.get_size()

    def close(self):
        pygame.quit()

    def _draw_wrapped(self, text, font, center_y, max_width):
        words = text.split(" ")
        lines, current = [], ""
        for word in words:
            attempt = f"{current} {word}".strip()
            if font.size(attempt)[0] <= max_width:
                current = attempt
            else:
                lines.append(current)
                current = word
        if current:
            lines.append(current)
        line_height = font.get_linesize()
        total_height = line_height * len(lines)
        y = center_y - total_height // 2
        for line in lines:
            for raw_line in line.split("\n"):
                surface = font.render(raw_line, True, config.TEXT_COLOR)
                rect = surface.get_rect(center=(self.size[0] // 2, y + line_height // 2))
                self.screen.blit(surface, rect)
                y += line_height

    def show_text(self, text, hint=""):
        self.screen.fill(config.BACKGROUND_COLOR)
        self._draw_wrapped(text, self.font_big, self.size[1] // 2 - 60, self.size[0] - 200)
        self._draw_wrapped(hint, self.font_small, self.size[1] - 120, self.size[0] - 200)
        pygame.display.flip()
        return self.wait_for_events()

    def wait_for_events(self, timeout=None):
        start = _monotonic()
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return "quit"
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        return "escape"
                    if event.key == pygame.K_SPACE:
                        return "space"
            if timeout is not None and _monotonic() - start >= timeout:
                return "timeout"
            self.clock.tick(60)

    def show_image(self, image_path, caption=None):
        image = pygame.image.load(str(image_path))
        max_w, max_h = int(self.size[0] * 0.8), int(self.size[1] * 0.7)
        if image.get_width() > max_w or image.get_height() > max_h:
            scale = min(max_w / image.get_width(), max_h / image.get_height())
            new_size = (int(image.get_width() * scale), int(image.get_height() * scale))
            image = pygame.transform.smoothscale(image, new_size)
        self.screen.fill(config.BACKGROUND_COLOR)
        rect = image.get_rect(center=(self.size[0] // 2, self.size[1] // 2 - 40))
        self.screen.blit(image, rect)
        if caption:
            surface = self.font_big.render(str(caption), True, config.TEXT_COLOR)
            self.screen.blit(
                surface,
                surface.get_rect(center=(self.size[0] // 2, rect.bottom + 90)),
            )
        pygame.display.flip()
        return _monotonic()

    def run_trial(self, image_path, caption=None, timeout=config.TRIAL_TIMEOUT_S, on_onset=None):
        onset = self.show_image(image_path, caption=caption)
        if on_onset is not None:
            on_onset()
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return onset, None, False, "quit"
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        return onset, None, False, "escape"
                    if event.key == pygame.K_SPACE:
                        return onset, _monotonic() - onset, False, "space"
            if timeout is not None and _monotonic() - onset >= timeout:
                return onset, None, True, "timeout"
            self.clock.tick(60)

    def countdown(self, start=config.COUNTDOWN_FROM):
        for value in range(start, 0, -1):
            self.screen.fill(config.BACKGROUND_COLOR)
            surface = self.font_big.render(str(value), True, config.TEXT_COLOR)
            self.screen.blit(
                surface, surface.get_rect(center=(self.size[0] // 2, self.size[1] // 2))
            )
            pygame.display.flip()
            if self.wait_for_events(timeout=1.0) in ("escape", "quit"):
                return False
        return True
