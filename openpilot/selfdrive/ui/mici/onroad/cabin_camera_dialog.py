import raylib_nb as rl
from openpilot.cereal.visionipc import VisionStreamType
from openpilot.selfdrive.ui.mici.onroad.cameraview import CameraView
from openpilot.selfdrive.ui.ui_state import ui_state, device
from openpilot.system.ui.lib.application import gui_app, FontWeight, TextAlignment
from openpilot.system.ui.lib.multilang import tr
from openpilot.system.ui.widgets import Widget
from openpilot.system.ui.widgets.nav_widget import NavWidget
from openpilot.system.ui.widgets.label import gui_label


class CabinCameraView(CameraView):
  def _calc_frame_matrix(self, rect: rl.Rectangle):
    base = super()._calc_frame_matrix(rect)
    driver_view_ratio = 1.5
    base[0, 0] *= driver_view_ratio
    base[1, 1] *= driver_view_ratio
    return base


class BaseCabinCameraDialog(Widget):
  # Not a NavWidget so training guide can use this without back navigation
  def __init__(self):
    super().__init__()
    self._camera_view = CabinCameraView("camerad", VisionStreamType.VISION_STREAM_CABIN)

  def show_event(self):
    super().show_event()
    device.set_override_interactive_timeout(300)

  def hide_event(self):
    super().hide_event()
    device.set_override_interactive_timeout(None)

  def __del__(self):
    self.close()

  def close(self):
    if self._camera_view:
      self._camera_view.close()

  def _update_state(self):
    if self._camera_view:
      self._camera_view._update_state()
    super()._update_state()

  def _render(self, rect):
    rl.draw_rectangle_rec(rect, rl.BLACK)
    rl.begin_scissor_mode(int(rect.x), int(rect.y), int(rect.width), int(rect.height))
    self._camera_view._render(rect)

    if not self._camera_view.frame:
      gui_label(rect, tr("camera starting"), font_size=54, font_weight=FontWeight.BOLD,
                alignment=TextAlignment.CENTER)
    else:
      # round the camera's corners
      rl.draw_rectangle_rounded_lines_ex(rect, 0.2 * 1.02, 10, 50, rl.BLACK)
    rl.end_scissor_mode()


class CabinCameraDialog(NavWidget, BaseCabinCameraDialog):
  def __init__(self):
    super().__init__()
    # TODO: this can grow unbounded, should be given some thought
    device.add_interactive_timeout_callback(gui_app.pop_widget)


if __name__ == "__main__":
  gui_app.init_window("Cabin Camera View (mici)")

  cabin_camera_view = CabinCameraDialog()
  gui_app.push_widget(cabin_camera_view)
  try:
    for _ in gui_app.render():
      ui_state.update()
  finally:
    cabin_camera_view.close()
