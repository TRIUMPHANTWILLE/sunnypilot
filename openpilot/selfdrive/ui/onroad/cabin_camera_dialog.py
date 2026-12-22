import numpy as np
import raylib_nb as rl
from openpilot.cereal.visionipc import VisionStreamType
from openpilot.selfdrive.ui.onroad.cameraview import CameraView
from openpilot.selfdrive.ui.ui_state import ui_state, device
from openpilot.system.ui.lib.application import gui_app, FontWeight, TextAlignment
from openpilot.system.ui.lib.multilang import tr
from openpilot.system.ui.widgets.label import gui_label


class CabinCameraDialog(CameraView):
  def __init__(self):
    super().__init__("camerad", VisionStreamType.VISION_STREAM_CABIN)
    # TODO: this can grow unbounded, should be given some thought
    device.add_interactive_timeout_callback(gui_app.pop_widget)

  def hide_event(self):
    super().hide_event()
    self.close()

  def _handle_mouse_release(self, _):
    super()._handle_mouse_release(_)
    gui_app.pop_widget()

  def __del__(self):
    self.close()

  def _render(self, rect):
    super()._render(rect)

    if not self.frame:
      gui_label(
        rect,
        tr("camera starting"),
        font_size=100,
        font_weight=FontWeight.BOLD,
        alignment=TextAlignment.CENTER,
      )
      return -1

    return -1

  def _calc_frame_matrix(self, rect: rl.Rectangle) -> np.ndarray:
    driver_view_ratio = 2.0

    # Get stream dimensions
    if self.frame:
      stream_width = self.frame.width
      stream_height = self.frame.height
    else:
      # Default values if frame not available
      stream_width = 1928
      stream_height = 1208

    yscale = stream_height * driver_view_ratio / stream_width
    xscale = yscale * rect.height / rect.width * stream_width / stream_height

    return np.array([
      [xscale, 0.0, 0.0],
      [0.0, yscale, 0.0],
      [0.0, 0.0, 1.0]
    ])


if __name__ == "__main__":
  gui_app.init_window("Cabin Camera View")

  cabin_camera_view = CabinCameraDialog()
  gui_app.push_widget(cabin_camera_view)
  try:
    for _ in gui_app.render():
      ui_state.update()
  finally:
    cabin_camera_view.close()
