"""
Copyright (c) 2021-, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.md file in the root directory for more details.
"""
import raylib_nb as rl
from openpilot.selfdrive.ui.layouts.training_guide import (
  BACK_RECT, BEGIN_RECT, BLUE, BODY_GAP, FINISH_RECT, GREEN, NAVY, NEXT_RECT, RESTART_RECT,
  BackButton, ChecklistStep, GuideButton, HeroStep, SectionStep, Span, Step, TextureLoader,
)
from openpilot.system.ui.lib.application import gui_app
from openpilot.system.ui.lib.multilang import tr_noop
from openpilot.system.ui.widgets import Widget

STEP_RECTS_SP = [BEGIN_RECT, NEXT_RECT, NEXT_RECT, NEXT_RECT, FINISH_RECT]


class TrainingGuideSP(Widget):
  def __init__(self, completed_callback=None):
    super().__init__()
    self._completed_callback = completed_callback
    self._step = 0

    nxt = self._next
    loader = TextureLoader()

    welcome = HeroStep(
      "bg_welcome",
      tr_noop("Welcome to sunnypilot"),
      tr_noop("Let's review the functionality and limitations of sunnypilot before getting started."),
      loader,
    )
    welcome.add_control(GuideButton(tr_noop("Begin Training"), nxt, rl.WHITE), BEGIN_RECT)

    finish = HeroStep(
      "bg_finish",
      tr_noop("Congratulations! You have completed sunnypilot training."),
      (
        tr_noop("This guide can be replayed at any time from Device settings."),
        tr_noop("Learn more at docs.sunnypilot.ai and community.sunnypilot.ai."),
      ),
      loader,
    )
    finish.add_control(GuideButton(tr_noop("Restart"), self._restart, rl.Color(64, 64, 64, 255), rl.WHITE), RESTART_RECT)
    finish.add_control(GuideButton(tr_noop("Finish Training"), nxt, rl.WHITE), FINISH_RECT)

    self._steps: list[Step] = [
      welcome,
      SectionStep(1, tr_noop("What is sunnypilot?"), (
        tr_noop("sunnypilot is an advanced driver assistance system."),
        Span(tr_noop("A driver assistance system is not a self-driving car."), underline=True),
        (
          tr_noop("This means sunnypilot is designed to work with you, not without you."),
          tr_noop("Your attention is required at all times to drive with sunnypilot."),
        ),
      ), NAVY, nxt),
      ChecklistStep(tr_noop("Before we continue, please confirm the following:"), (
        tr_noop("I will keep my eyes on the road."),
        tr_noop("I will be ready to take over at any time."),
      ), "check", GREEN, nxt),
      SectionStep("limited", tr_noop("Limited Features"), (
        tr_noop("sunnypilot will not recognize scenarios like construction zones, close cut-ins, or pedestrians."),
        tr_noop("Speed control may not stop for red lights or stop signs, and MADS steering may stay on after braking. Always be ready to take over."),
        tr_noop("You must stay alert and be ready to retake control of the vehicle at all times."),
        tr_noop("Read more at docs.sunnypilot.ai and docs.comma.ai/limitations."),
      ), BLUE, nxt, BODY_GAP),
      finish,
    ]
    assert len(self._steps) == len(STEP_RECTS_SP)

    for step in self._steps:
      self._child(step)
    self._back_button = self._child(BackButton(self._back))
    self._back_button.set_visible(lambda: self._step > 0)
    loader.queue(list(dict.fromkeys(t for step in self._steps for t in step.textures())))

  def _next(self):
    self._step += 1
    if self._step >= len(self._steps):
      self._step = 0
      if self._completed_callback:
        self._completed_callback()

      gui_app.pop_widget()

  def _back(self):
    self._step = max(self._step - 1, 0)

  def _restart(self):
    self._step = 0

  def _render(self, rect: rl.Rectangle):
    self._steps[self._step].render(rect)

    if 0 < self._step < len(self._steps) - 1:
      h = 20
      w = int((self._step / (len(self._steps) - 1)) * rect.width)
      rl.draw_rectangle(int(rect.x), int(rect.y + rect.height - h), w, h, rl.Color(70, 91, 234, 255))

    self._back_button.render(rl.Rectangle(rect.x + BACK_RECT.x, rect.y + BACK_RECT.y, BACK_RECT.width, BACK_RECT.height))
    return -1
