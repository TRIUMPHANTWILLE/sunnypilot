"""
Copyright (c) 2021-, Haibin Wen, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.md file in the root directory for more details.
"""
from collections.abc import Callable

from openpilot.selfdrive.ui.mici.widgets.button import BigPillButton, GreyBigButton
from openpilot.selfdrive.ui.mici.widgets.dialog import BigConfirmationCircleButton
from openpilot.selfdrive.ui.ui_state import device, ui_state
from openpilot.system.ui.lib.application import gui_app
from openpilot.system.ui.widgets import Widget
from openpilot.system.ui.widgets.nav_widget import NavWidget
from openpilot.system.ui.widgets.scroller import NavScroller, Scroller


class SunnylinkConsentPage(NavScroller):
  def __init__(self, on_accept: Callable | None = None, on_decline: Callable | None = None):
    super().__init__()

    assert on_accept is not None and callable(on_accept)
    assert on_decline is not None and callable(on_decline)

    self._accept_button = BigConfirmationCircleButton("enable\nsunnylink", gui_app.texture("icons_mici/setup/driver_monitoring/dm_check.png", 64, 64),
                                                      on_accept, exit_on_confirm=False)

    self._decline_button = BigConfirmationCircleButton("disable\nsunnylink", gui_app.texture("icons_mici/setup/cancel.png", 64, 64),
                                                       on_decline, red=True, exit_on_confirm=False)

    self._scroller.add_widgets([
      GreyBigButton("sunnylink", "scroll to continue",
                    gui_app.texture("../../sunnypilot/selfdrive/assets/logo.png", 64, 64)),
      GreyBigButton("", "sunnylink enables remote access to your device, plus settings backup and restore."),
      self._accept_button,
      self._decline_button,
    ])


class TrainingGuideAttentionNoticeSP(Scroller):
  def __init__(self, continue_callback: Callable[[], None]):
    super().__init__()

    continue_button = BigPillButton("next")
    continue_button.set_click_callback(continue_callback)

    self._scroller.add_widgets([
      GreyBigButton("welcome to sunnypilot", "scroll to continue",
                    gui_app.texture("icons_mici/setup/green_info.png", 64, 64)),
      GreyBigButton("", "sunnypilot is a driver assistance system."),
      GreyBigButton("", "It can assist with steering and, on supported cars, accelerating and braking."),
      GreyBigButton("", "It works with an attentive driver, not without one. You must be ready to take over at all times."),
      GreyBigButton("", "sunnypilot is not a self-driving car. You are fully responsible for driving the car.",
                    underline="not a self-driving car"),
      continue_button,
    ])


class TrainingGuideSP(NavWidget):
  def __init__(self, completed_callback: Callable[[], None], skip_dm: bool = False):
    super().__init__()

    def next_step(i: int) -> Callable[[], None]:
      return lambda: gui_app.push_widget(self._steps[i]) if i < len(self._steps) else completed_callback()

    # Keep only the safety acknowledgment. Informational tutorial pages are intentionally skipped.
    steps: list[Callable[..., Widget]] = [TrainingGuideAttentionNoticeSP]
    self._steps: list[Widget] = [step(continue_callback=next_step(i + 1)) for i, step in enumerate(steps)]

    self._child(self._steps[0])
    self._steps[0].set_enabled(lambda: self.enabled and not self.is_dismissing)

  @property
  def first_step(self) -> Widget:
    return self._steps[0]

  def _render(self, _):
    self._steps[0].render(self._rect)


class ReviewTrainingGuideSP(TrainingGuideSP):
  def show_event(self):
    super().show_event()
    device.set_override_interactive_timeout(300)

  def hide_event(self):
    super().hide_event()
    device.set_override_interactive_timeout(None)
    ui_state.params.put_bool("IsDriverViewEnabled", False)
