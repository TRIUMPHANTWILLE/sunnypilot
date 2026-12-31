import os
import threading
from collections.abc import Callable
from typing import NamedTuple

import raylib_nb as rl
from openpilot.common.basedir import BASEDIR
from openpilot.system.ui.lib.application import FontWeight, gui_app
from openpilot.system.ui.lib.multilang import tr, tr_noop
from openpilot.system.ui.lib.text_measure import measure_text_cached
from openpilot.system.ui.widgets import Widget
from openpilot.system.ui.widgets.button import Button

ASSETS = "training"
MARGIN = 112

TITLE_SIZE = 78
TITLE_LINE = 98
BODY_GAP = 48
INTRO_SIZE = 62
INTRO_LINE = 90

# step background, next button
NAVY = (rl.Color(11, 16, 55, 255), rl.Color(70, 91, 234, 255))
GREEN = (rl.Color(7, 104, 58, 255), rl.Color(35, 154, 97, 255))
GRAY = (rl.Color(40, 40, 40, 255), rl.Color(101, 101, 101, 255))
BLUE = (rl.Color(9, 76, 90, 255), rl.Color(4, 140, 170, 255))
RED = (rl.Color(154, 35, 35, 255), rl.Color(220, 56, 56, 255))

# tap targets
NEXT_RECT = rl.Rectangle(1840, 0, 320, 1080)
BACK_RECT = rl.Rectangle(0, 980, 220, 80)
BEGIN_RECT = rl.Rectangle(MARGIN, 804, 618, 163)
RESTART_RECT = rl.Rectangle(MARGIN, 804, 422, 163)
FINISH_RECT = rl.Rectangle(630, 804, 626, 163)

# what goes to the next step, for tests
STEP_RECTS = [BEGIN_RECT, NEXT_RECT, NEXT_RECT, NEXT_RECT, FINISH_RECT]


def _shade(color: rl.Color, factor: float) -> rl.Color:
  """factor > 0 lightens towards white, < 0 darkens towards black"""
  def ch(c):
    return int(c + (255 - c) * factor) if factor > 0 else int(c * (1 + factor))
  return rl.Color(ch(color.r), ch(color.g), ch(color.b), color.a)


class Span(NamedTuple):
  text: str
  bold: bool = False
  underline: bool = False


Paragraph = str | Span | tuple[str | Span, ...]


def _font(bold: bool) -> rl.Font:
  return gui_app.font(FontWeight.BOLD if bold else FontWeight.NORMAL)


def _wrap(paragraph: Paragraph, font_size: int, max_width: float) -> list[list[tuple[str, Span]]]:
  """Word wrap a paragraph of space separated styled spans into lines of (text, span) runs."""
  parts = paragraph if isinstance(paragraph, tuple) and not isinstance(paragraph, Span) else (paragraph,)
  spans = [Span(p) if isinstance(p, str) else p for p in parts]
  words = [(word, span) for span in spans for word in tr(span.text).split()]

  def width(text: str, span: Span) -> float:
    return measure_text_cached(_font(span.bold), text, font_size).x

  lines: list[list[tuple[str, Span]]] = []
  line: list[tuple[str, Span]] = []
  line_width = 0.
  for text, span in words:
    w = width(text, span)
    if line:
      # spaces between words of one span take its style, e.g. continuous underline
      space = (" ", span if line[-1][1] is span else Span(" "))
      if line_width + width(*space) + w <= max_width:
        line += [space, (text, span)]
        line_width += width(*space) + w
        continue
      lines.append(line)
    line = [(text, span)]
    line_width = w
  if line:
    lines.append(line)
  return lines


def draw_paragraphs(paragraphs: tuple[Paragraph, ...], x: float, y: float, max_width: float, font_size: int,
                    line_height: float, paragraph_gap: float = 0) -> float:
  """Draws left aligned paragraphs top down, returns the y below the last line."""
  for paragraph in paragraphs:
    for line in _wrap(paragraph, font_size, max_width):
      run_x = x
      for text, span in line:
        size = measure_text_cached(_font(span.bold), text, font_size)
        rl.draw_text_ex(_font(span.bold), text, rl.Vector2(run_x, y), font_size, 0, rl.WHITE)
        if span.underline:
          rl.draw_rectangle_rec(rl.Rectangle(run_x, y + font_size * 1.05, size.x, 4), rl.WHITE)
        run_x += size.x
      y += line_height
    y += paragraph_gap
  return y - paragraph_gap


class TextureLoader:
  """PNG loading is slow in raylib, so load images in a thread and make the textures on the main thread."""

  def __init__(self):
    self._images: dict[str, rl.Image] = {}
    self._textures: dict[str, rl.Texture] = {}
    self._lock = threading.Lock()

  def queue(self, paths: list[str]):
    threading.Thread(target=self._load, args=(paths,), daemon=True).start()

  def _load(self, paths: list[str]):
    for path in paths:
      image = gui_app._load_image_from_path(os.path.join(BASEDIR, "openpilot/selfdrive/assets", path))
      with self._lock:
        self._images[path] = image

  def get(self, path: str) -> rl.Texture:
    if path not in self._textures:
      with self._lock:
        image = self._images.pop(path, None)
      # tapped through faster than the thread, load it now
      self._textures[path] = gui_app._load_texture_from_image(image) if image is not None else gui_app.texture(path)
    return self._textures[path]


class BackButton(Widget):
  """Small "< Back" in the bottom left corner."""

  def __init__(self, click_callback: Callable[[], None]):
    super().__init__()
    self._click_callback = click_callback

  def _render(self, rect: rl.Rectangle):
    color = rl.Color(255, 255, 255, 140 if self.is_pressed else 200)
    font = gui_app.font(FontWeight.MEDIUM)
    text_size = measure_text_cached(font, tr("Back"), 30)
    chevron = gui_app.texture(f"{ASSETS}/chevron.png", 22, 26, flip_x=True)
    y = rect.y + rect.height / 2
    rl.draw_texture_v(chevron, rl.Vector2(rect.x + 40, y - chevron.height / 2), color)
    rl.draw_text_ex(font, tr("Back"), rl.Vector2(rect.x + 72, y - text_size.y / 2), 30, 0, color)


class NextButton(Widget):
  """Colored column on the right with a chevron."""

  def __init__(self, color: rl.Color, click_callback: Callable[[], None]):
    super().__init__()
    self._color = color
    self._pressed_color = _shade(color, -0.2)
    self._click_callback = click_callback

  def _render(self, rect: rl.Rectangle):
    rl.draw_rectangle_rec(rect, self._pressed_color if self.is_pressed else self._color)
    chevron = gui_app.texture(f"{ASSETS}/chevron.png")
    rl.draw_texture_v(chevron, rl.Vector2(rect.x + (rect.width - chevron.width) / 2, rect.y + (rect.height - chevron.height) / 2), rl.WHITE)


class GuideButton(Button):
  def __init__(self, text: str, click_callback: Callable[[], None], color: rl.Color, text_color: rl.Color = rl.BLACK):
    super().__init__(lambda: tr(text), click_callback, font_size=55, font_weight=FontWeight.BOLD, border_radius=24)
    self._color = color
    self._pressed_color = _shade(color, -0.25 if color.r > 128 else 0.15)
    self._text_color = text_color

  def _update_state(self):
    self._background_color = self._pressed_color if self.is_pressed else self._color
    self._label.set_text_color(self._text_color)


class Step(Widget):
  def __init__(self, bg: rl.Color):
    super().__init__()
    self._bg = bg
    self._controls: list[tuple[Widget, rl.Rectangle]] = []

  def textures(self) -> list[str]:
    """Big textures to preload"""
    return []

  def add_control(self, widget: Widget, rect: rl.Rectangle):
    self._controls.append((self._child(widget), rect))

  def _render(self, rect: rl.Rectangle):
    rl.draw_rectangle_rec(rect, self._bg)
    self._draw(rect)
    for widget, r in self._controls:
      widget.render(rl.Rectangle(rect.x + r.x, rect.y + r.y, r.width, r.height))

  def _draw(self, rect: rl.Rectangle):
    pass


class SectionStep(Step):
  """Text only step with a section number or an icon."""

  def __init__(self, badge: int | str, title: str, body: tuple[Paragraph, ...], colors, on_next, paragraph_gap: int = 0):
    super().__init__(colors[0])
    self._badge = badge
    self._title = title
    self._body = body
    self._paragraph_gap = paragraph_gap
    self.add_control(NextButton(colors[1], on_next), NEXT_RECT)

  def _draw(self, rect: rl.Rectangle):
    if isinstance(self._badge, int):
      center = rl.Vector2(rect.x + MARGIN + 64, rect.y + 176)
      rl.draw_circle_v(center, 64, rl.Color(255, 255, 255, 64))
      number = str(self._badge)
      size = measure_text_cached(_font(True), number, TITLE_SIZE)
      rl.draw_text_ex(_font(True), number, rl.Vector2(center.x - size.x / 2, center.y - size.y / 2), TITLE_SIZE, 0, rl.WHITE)
      title_x = 288
    else:
      rl.draw_texture_v(gui_app.texture(f"{ASSETS}/icon_{self._badge}.png"), rl.Vector2(rect.x + MARGIN, rect.y + 112), rl.WHITE)
      title_x = MARGIN + 196
    draw_paragraphs((Span(self._title, bold=True),), rect.x + title_x, rect.y + 127, NEXT_RECT.x - title_x - MARGIN, TITLE_SIZE, TITLE_LINE)
    draw_paragraphs(self._body, rect.x + MARGIN, rect.y + 294, 1640, INTRO_SIZE, INTRO_LINE, self._paragraph_gap)


class ChecklistStep(Step):
  ITEM_SIZE = 59
  BODY_LINE = 73

  def __init__(self, title: str, items: tuple[str, ...], mark: str, colors, on_next):
    super().__init__(colors[0])
    self._title = title
    self._items = items
    self._mark = f"{ASSETS}/{mark}.png"
    self.add_control(NextButton(colors[1], on_next), NEXT_RECT)

  def _draw(self, rect: rl.Rectangle):
    width = NEXT_RECT.x - 288 - MARGIN
    y = draw_paragraphs((Span(self._title, bold=True),), rect.x + MARGIN, rect.y + 112, width, TITLE_SIZE, TITLE_LINE) + 107
    mark = gui_app.texture(self._mark)
    for item in self._items:
      # items are centered on rows
      lines = len(_wrap(item, self.ITEM_SIZE, width))
      item_y = y - (lines - 1) * self.BODY_LINE / 4
      rl.draw_texture_v(mark, rl.Vector2(rect.x + 100, item_y + (lines * self.BODY_LINE - mark.height) / 2 - 6), rl.WHITE)
      draw_paragraphs((item,), rect.x + 288, item_y - 8, width, self.ITEM_SIZE, self.BODY_LINE)
      y += 166 + (lines - 1) * self.BODY_LINE


class HeroStep(Step):
  """Full screen photo with text and buttons."""

  def __init__(self, photo: str, title: str, body: Paragraph, loader: TextureLoader):
    super().__init__(rl.BLACK)
    self._photo = f"{ASSETS}/{photo}.png"
    self._title = title
    self._body = body
    self._loader = loader

  def textures(self) -> list[str]:
    return [self._photo]

  def _draw(self, rect: rl.Rectangle):
    rl.draw_texture_v(self._loader.get(self._photo), rl.Vector2(rect.x, rect.y), rl.WHITE)
    y = draw_paragraphs((Span(self._title, bold=True),), rect.x + MARGIN, rect.y + 112, 1180, TITLE_SIZE, TITLE_LINE)
    draw_paragraphs((self._body,), rect.x + MARGIN, y + 52, 1440, INTRO_SIZE, INTRO_LINE)


class TrainingGuide(Widget):
  def __init__(self, completed_callback=None):
    super().__init__()
    self._completed_callback = completed_callback
    self._step = 0

    nxt = self._next
    loader = TextureLoader()

    welcome = HeroStep("bg_welcome", tr_noop("Welcome to openpilot"),
                       tr_noop("Let's review the functionality and limitations of openpilot before getting started."),
                       loader)
    welcome.add_control(GuideButton(tr_noop("Begin Training"), nxt, rl.WHITE), BEGIN_RECT)

    finish = HeroStep("bg_finish", tr_noop("Congratulations! You have completed openpilot training."),
                      (
                        tr_noop("This guide can be replayed at any time from the device settings."),
                        tr_noop("To read more about openpilot, visit github.com/commaai/openpilot and join the community at discord.comma.ai."),
                      ),
                      loader)
    finish.add_control(GuideButton(tr_noop("Restart"), self._restart, rl.Color(64, 64, 64, 255), rl.WHITE), RESTART_RECT)
    finish.add_control(GuideButton(tr_noop("Finish Training"), nxt, rl.WHITE), FINISH_RECT)

    self._steps: list[Step] = [
      welcome,
      SectionStep(1, tr_noop("What is openpilot?"), (
        tr_noop("openpilot is an advanced driver assistance system."),
        Span(tr_noop("A driver assistance system is not a self-driving car."), underline=True),
        (
          tr_noop("This means openpilot is designed to work with you, not without you."),
          tr_noop("Your attention is required at all times to drive with openpilot."),
        ),
      ), NAVY, nxt),
      ChecklistStep(tr_noop("Before we continue, please confirm the following:"), (
        tr_noop("I will keep my eyes on the road."),
        tr_noop("I will be ready to take over at any time."),
      ), "check", GREEN, nxt),
      SectionStep("limited", tr_noop("Limited Features"), (
        tr_noop("openpilot will not recognize certain scenarios including construction zones, close cut-ins, or pedestrians."),
        tr_noop("You must stay alert and be ready to retake control of the vehicle at all times."),
        tr_noop("Read more at docs.comma.ai/limitations."),
      ), BLUE, nxt, BODY_GAP),
      finish,
    ]
    assert len(self._steps) == len(STEP_RECTS)

    for step in self._steps:
      self._child(step)
    self._back_button = self._child(BackButton(self._back))
    self._back_button.set_visible(lambda: self._step > 0)
    loader.queue([t for step in self._steps for t in step.textures()])

  def _next(self):
    self._step += 1
    if self._step >= len(self._steps):
      self._step = 0
      if self._completed_callback:
        self._completed_callback()

      # NOTE: this pops OnboardingWindow during real onboarding
      gui_app.pop_widget()

  def _back(self):
    self._step = max(self._step - 1, 0)

  def _restart(self):
    self._step = 0

  def _render(self, rect: rl.Rectangle):
    self._steps[self._step].render(rect)

    # progress bar
    if 0 < self._step < len(self._steps) - 1:
      h = 20
      w = int((self._step / (len(self._steps) - 1)) * rect.width)
      rl.draw_rectangle(int(rect.x), int(rect.y + rect.height - h), w, h, rl.Color(70, 91, 234, 255))

    self._back_button.render(rl.Rectangle(rect.x + BACK_RECT.x, rect.y + BACK_RECT.y, BACK_RECT.width, BACK_RECT.height))
    return -1
