import math
import platform
import sys
import time
from PySide6 import QtCore, QtGui, QtWidgets

WEBSITE_URL = "https://nova-in.pages.dev/"


def _ui_font_family() -> str:
    system = platform.system()
    if system == "Darwin":
        return ".AppleSystemUIFont"
    if system == "Windows":
        return "Segoe UI"
    return "Sans Serif"


def _mono_font_family() -> str:
    system = platform.system()
    if system == "Darwin":
        return "Menlo"
    if system == "Windows":
        return "Consolas"
    return "Monospace"


def ease_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def ease_in_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    if t < 0.5:
        return 4.0 * t * t * t
    return 1.0 - ((-2.0 * t + 2.0) ** 3) / 2.0


def ease_out_back(t: float) -> float:
    t = max(0.0, min(1.0, t))
    c1 = 1.70158
    c3 = c1 + 1.0
    return 1.0 + c3 * ((t - 1.0) ** 3) + c1 * ((t - 1.0) ** 2)


class NovaShotSplashScreen(QtWidgets.QWidget):
    """10-second frameless animated splash screen for NovaShot inspired by split-panel studio art."""

    DURATION_MS = 10_000
    LEFT_PANEL_WIDTH = 360

    STAGES = [
        (0.00, "Initializing studio workspace..."),
        (0.18, "Loading geometric N emblem & marks..."),
        (0.42, "Calibrating keyframe & curve engine..."),
        (0.68, "Preparing native FFmpeg render pipeline..."),
        (0.90, "Launching NovaShot..."),
    ]

    def __init__(self, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("NovaShot")
        self.setWindowFlag(QtCore.Qt.WindowType.FramelessWindowHint, True)
        self.resize(1120, 680)
        self.setMinimumSize(820, 500)
        self.setMouseTracking(True)

        self._ui_family = _ui_font_family()
        self._mono_family = _mono_font_family()
        self._url_rect = QtCore.QRectF()
        self._hovering_url = False

        self._elapsed_ms = 0.0
        self._finished = False
        self._last_tick_ns = time.perf_counter_ns()

        self._timer = QtCore.QTimer(self)
        self._timer.setInterval(16)  # ~60 FPS
        self._timer.timeout.connect(self._on_tick)
        self._timer.start()

    def _on_tick(self) -> None:
        now_ns = time.perf_counter_ns()
        dt_ms = (now_ns - self._last_tick_ns) / 1_000_000.0
        self._last_tick_ns = now_ns

        if self._finished:
            return

        self._elapsed_ms += dt_ms
        if self._elapsed_ms >= self.DURATION_MS:
            self._elapsed_ms = float(self.DURATION_MS)
            self._finished = True
            self._timer.stop()
            self.update()
            QtCore.QTimer.singleShot(0, self.close)
            return

        self.update()

    def _current_stage_text(self, progress: float) -> str:
        active = self.STAGES[0][1]
        for threshold, label in self.STAGES:
            if progress >= threshold:
                active = label
        return active

    def _open_website(self) -> None:
        QtGui.QDesktopServices.openUrl(QtCore.QUrl(WEBSITE_URL))

    def mouseMoveEvent(self, event: QtGui.QMouseEvent) -> None:  # noqa: N802
        pos = event.position()
        over_url = self._url_rect.contains(pos)
        if over_url != self._hovering_url:
            self._hovering_url = over_url
            if over_url:
                self.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
            else:
                self.unsetCursor()
            self.update()
        super().mouseMoveEvent(event)

    def mousePressEvent(self, event: QtGui.QMouseEvent) -> None:  # noqa: N802
        if (
            event.button() == QtCore.Qt.MouseButton.LeftButton
            and self._url_rect.contains(event.position())
        ):
            self._open_website()
            event.accept()
            return
        super().mousePressEvent(event)

    def paintEvent(self, event: QtGui.QPaintEvent) -> None:  # noqa: N802
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QtGui.QPainter.RenderHint.TextAntialiasing, True)

        w = float(self.width())
        h = float(self.height())
        t_sec = self._elapsed_ms / 1000.0
        progress = min(1.0, max(0.0, self._elapsed_ms / self.DURATION_MS))

        split_x = min(self.LEFT_PANEL_WIDTH, w * 0.36)

        # 1. Left Sidebar (Deep studio charcoal / obsidian)
        painter.fillRect(QtCore.QRectF(0.0, 0.0, split_x, h), QtGui.QColor("#0B0C10"))

        # Subtle vertical divider line
        painter.setPen(QtGui.QPen(QtGui.QColor("#1E222E"), 1.0))
        painter.drawLine(QtCore.QPointF(split_x, 0.0), QtCore.QPointF(split_x, h))

        # 2. Right Stage (Soft lavender canvas inspired by split-screen splash art)
        right_rect = QtCore.QRectF(split_x, 0.0, w - split_x, h)
        bg_grad = QtGui.QLinearGradient(right_rect.topLeft(), right_rect.bottomRight())
        bg_grad.setColorAt(0.0, QtGui.QColor("#C8BEF5"))
        bg_grad.setColorAt(0.55, QtGui.QColor("#B7ACF0"))
        bg_grad.setColorAt(1.0, QtGui.QColor("#A396E6"))
        painter.fillRect(right_rect, bg_grad)

        self._draw_stipple_texture(painter, right_rect, t_sec)
        self._draw_right_artwork(painter, right_rect, t_sec, progress)
        self._draw_left_sidebar(painter, split_x, h, t_sec, progress)

        painter.end()

    def _draw_stipple_texture(
        self, painter: QtGui.QPainter, rect: QtCore.QRectF, t_sec: float
    ) -> None:
        """Draws subtle graphic grain/stipple dots across the right panel."""
        painter.save()
        painter.setClipRect(rect)

        step = 26.0
        cols = int(rect.width() / step) + 2
        rows = int(rect.height() / step) + 2
        drift_x = math.sin(t_sec * 0.5) * 3.0
        drift_y = math.cos(t_sec * 0.4) * 3.0

        for r in range(rows):
            for c in range(cols):
                idx = r * 73 + c * 37
                px = rect.left() + c * step + ((r % 2) * (step * 0.5)) + drift_x
                py = rect.top() + r * step + drift_y
                alpha = 18 + (idx % 22)
                painter.setPen(QtCore.Qt.PenStyle.NoPen)
                painter.setBrush(QtGui.QColor(54, 43, 98, alpha))
                radius = 1.1 if (idx % 3 == 0) else 0.8
                painter.drawEllipse(QtCore.QPointF(px, py), radius, radius)

        painter.restore()

    def _draw_left_sidebar(
        self,
        painter: QtGui.QPainter,
        split_x: float,
        h: float,
        t_sec: float,
        progress: float,
    ) -> None:
        pad_x = 34.0
        top_y = 54.0

        # Title block ("NovaShot")
        title_font = QtGui.QFont(self._ui_family, 28, QtGui.QFont.Weight.Bold)
        painter.setFont(title_font)
        painter.setPen(QtGui.QColor("#F4F6FB"))
        painter.drawText(
            QtCore.QRectF(pad_x, top_y, split_x - pad_x * 2, 42),
            QtCore.Qt.AlignmentFlag.AlignLeft | QtCore.Qt.AlignmentFlag.AlignVCenter,
            "Nova",
        )

        shot_font = QtGui.QFont(self._ui_family, 28, QtGui.QFont.Weight.Light)
        painter.setFont(shot_font)
        painter.setPen(QtGui.QColor("#7EA6FF"))
        painter.drawText(
            QtCore.QRectF(pad_x + 88.0, top_y, split_x - pad_x - 88.0, 42),
            QtCore.Qt.AlignmentFlag.AlignLeft | QtCore.Qt.AlignmentFlag.AlignVCenter,
            "Shot",
        )

        # Subtitle / build metadata
        meta_font = QtGui.QFont(self._ui_family, 10)
        painter.setFont(meta_font)
        painter.setPen(QtGui.QColor("#8E96AB"))
        painter.drawText(
            QtCore.QRectF(pad_x, top_y + 46, split_x - pad_x * 2, 24),
            QtCore.Qt.AlignmentFlag.AlignLeft | QtCore.Qt.AlignmentFlag.AlignVCenter,
            "Motion & Timeline Studio",
        )

        # Company & clickable website link
        credit_y = top_y + 92.0
        org_font = QtGui.QFont(self._ui_family, 10, QtGui.QFont.Weight.DemiBold)
        painter.setFont(org_font)
        painter.setPen(QtGui.QColor("#D8DCE6"))
        painter.drawText(
            QtCore.QRectF(pad_x, credit_y, split_x - pad_x * 2, 22),
            QtCore.Qt.AlignmentFlag.AlignLeft | QtCore.Qt.AlignmentFlag.AlignVCenter,
            "Nova Ltd.",
        )

        url_font = QtGui.QFont(self._mono_family, 9)
        url_font.setUnderline(self._hovering_url)
        metrics = QtGui.QFontMetricsF(url_font)
        text_w = min(metrics.horizontalAdvance(WEBSITE_URL) + 4.0, split_x - pad_x * 2)
        self._url_rect = QtCore.QRectF(pad_x, credit_y + 22.0, text_w, 22.0)

        painter.setFont(url_font)
        painter.setPen(QtGui.QColor("#A8C4FF" if self._hovering_url else "#7EA6FF"))
        painter.drawText(
            self._url_rect,
            QtCore.Qt.AlignmentFlag.AlignLeft | QtCore.Qt.AlignmentFlag.AlignVCenter,
            WEBSITE_URL,
        )

        # Status readout & percentage
        status_y = h - 136.0
        stage_text = self._current_stage_text(progress)
        pct_text = f"{int(round(progress * 100.0))}%"

        status_font = QtGui.QFont(self._ui_family, 10, QtGui.QFont.Weight.Medium)
        painter.setFont(status_font)
        painter.setPen(QtGui.QColor("#C8CEDE"))
        painter.drawText(
            QtCore.QRectF(pad_x, status_y, split_x - pad_x * 2 - 48, 22),
            QtCore.Qt.AlignmentFlag.AlignLeft | QtCore.Qt.AlignmentFlag.AlignVCenter,
            stage_text,
        )

        pct_font = QtGui.QFont(self._mono_family, 10, QtGui.QFont.Weight.Bold)
        painter.setFont(pct_font)
        painter.setPen(QtGui.QColor("#7EA6FF"))
        painter.drawText(
            QtCore.QRectF(split_x - pad_x - 48, status_y, 48, 22),
            QtCore.Qt.AlignmentFlag.AlignRight | QtCore.Qt.AlignmentFlag.AlignVCenter,
            pct_text,
        )

        # Progress bar track & fill
        bar_y = status_y + 28.0
        bar_h = 6.0
        bar_w = split_x - pad_x * 2
        track_rect = QtCore.QRectF(pad_x, bar_y, bar_w, bar_h)

        painter.setPen(QtCore.Qt.PenStyle.NoPen)
        painter.setBrush(QtGui.QColor("#1B1F2B"))
        painter.drawRoundedRect(track_rect, 3.0, 3.0)

        if progress > 0.0:
            fill_rect = QtCore.QRectF(pad_x, bar_y, bar_w * progress, bar_h)
            bar_grad = QtGui.QLinearGradient(fill_rect.topLeft(), fill_rect.topRight())
            bar_grad.setColorAt(0.0, QtGui.QColor("#4F7CFF"))
            bar_grad.setColorAt(1.0, QtGui.QColor("#8AB4FF"))
            painter.setBrush(bar_grad)
            painter.drawRoundedRect(fill_rect, 3.0, 3.0)

    def _draw_right_artwork(
        self,
        painter: QtGui.QPainter,
        rect: QtCore.QRectF,
        t_sec: float,
        progress: float,
    ) -> None:
        """Draws an animated split-stage composition with geometric N emblem, orbit ring, and floating accents."""
        cx = rect.center().x()
        cy = rect.center().y() - 10.0
        scale = min(rect.width(), rect.height()) / 620.0

        # Entrance animation over first 1.4s
        entry_t = ease_out_back(min(1.0, t_sec / 1.4))
        pulse = 1.0 + 0.018 * math.sin(t_sec * 2.4)

        painter.save()
        painter.translate(cx, cy)
        painter.scale(scale * entry_t * pulse, scale * entry_t * pulse)

        # Back aura / ring
        ring_radius = 178.0
        ring_rect = QtCore.QRectF(-ring_radius, -ring_radius, ring_radius * 2, ring_radius * 2)

        painter.save()
        painter.rotate(math.sin(t_sec * 0.9) * 8.0)
        ring_grad = QtGui.QConicalGradient(0.0, 0.0, -35.0)
        ring_grad.setColorAt(0.0, QtGui.QColor("#FF7A59"))
        ring_grad.setColorAt(0.35, QtGui.QColor("#FFB84D"))
        ring_grad.setColorAt(0.7, QtGui.QColor("#4F7CFF"))
        ring_grad.setColorAt(1.0, QtGui.QColor("#FF7A59"))

        pen = QtGui.QPen(QtGui.QBrush(ring_grad), 18.0)
        pen.setCapStyle(QtCore.Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.setBrush(QtCore.Qt.BrushStyle.NoBrush)
        painter.drawEllipse(ring_rect)
        painter.restore()

        # Inner studio disc
        painter.setPen(QtGui.QPen(QtGui.QColor("#191726"), 3.0))
        painter.setBrush(QtGui.QColor("#F7F5FF"))
        painter.drawEllipse(QtCore.QRectF(-154.0, -154.0, 308.0, 308.0))

        # Animated geometric "N" mark + forward play/speed wedge
        bob_y = math.sin(t_sec * 2.1) * 7.0
        painter.save()
        painter.translate(0.0, bob_y)

        # Left vertical bar of N
        painter.setPen(
            QtGui.QPen(
                QtGui.QColor("#14151F"),
                3.0,
                QtCore.Qt.PenStyle.SolidLine,
                QtCore.Qt.PenCapStyle.RoundCap,
                QtCore.Qt.PenJoinStyle.RoundJoin,
            )
        )
        painter.setBrush(QtGui.QColor("#14151F"))
        left_bar = QtGui.QPolygonF([
            QtCore.QPointF(-78.0, 74.0),
            QtCore.QPointF(-78.0, -74.0),
            QtCore.QPointF(-46.0, -74.0),
            QtCore.QPointF(-46.0, 74.0),
        ])
        painter.drawPolygon(left_bar)

        # Right vertical bar of N
        right_bar = QtGui.QPolygonF([
            QtCore.QPointF(46.0, 74.0),
            QtCore.QPointF(46.0, -74.0),
            QtCore.QPointF(78.0, -74.0),
            QtCore.QPointF(78.0, 74.0),
        ])
        painter.drawPolygon(right_bar)

        # Diagonal beam of N with accent highlight
        diag = QtGui.QPolygonF([
            QtCore.QPointF(-46.0, -74.0),
            QtCore.QPointF(-46.0, -34.0),
            QtCore.QPointF(46.0, 74.0),
            QtCore.QPointF(46.0, 34.0),
        ])
        painter.setBrush(QtGui.QColor("#2A5CFF"))
        painter.drawPolygon(diag)

        # Forward speed chevron / play triangle gliding along the motion path
        glide = 0.5 + 0.5 * math.sin(t_sec * 2.6)
        tri_x = -12.0 + glide * 24.0
        tri_y = -6.0 + glide * 12.0
        triangle = QtGui.QPolygonF([
            QtCore.QPointF(tri_x - 14.0, tri_y - 18.0),
            QtCore.QPointF(tri_x + 20.0, tri_y),
            QtCore.QPointF(tri_x - 14.0, tri_y + 18.0),
        ])
        painter.setBrush(QtGui.QColor("#FF6B4A"))
        painter.drawPolygon(triangle)

        painter.restore()

        # Orbiting accent orbs
        orbits = [
            (215.0, 0.85, 0.3, 18.0, QtGui.QColor("#FF6B4A")),
            (205.0, -0.65, 2.2, 13.0, QtGui.QColor("#3A6BFF")),
            (226.0, 0.55, 4.1, 10.0, QtGui.QColor("#FFB84D")),
        ]
        for radius, ang_speed, phase, orb_r, color in orbits:
            ang = phase + t_sec * ang_speed
            ox = math.cos(ang) * radius
            oy = math.sin(ang) * radius * 0.68
            painter.setPen(QtGui.QPen(QtGui.QColor("#14151F"), 2.5))
            painter.setBrush(color)
            painter.drawEllipse(QtCore.QPointF(ox, oy), orb_r, orb_r)

        # Bottom progress tick strip across the lower stage
        strip_w = 240.0
        strip_h = 6.0
        strip_x = -strip_w * 0.5
        strip_y = 205.0
        painter.setPen(QtCore.Qt.PenStyle.NoPen)
        painter.setBrush(QtGui.QColor(20, 21, 31, 45))
        painter.drawRoundedRect(QtCore.QRectF(strip_x, strip_y, strip_w, strip_h), 3.0, 3.0)

        painter.setBrush(QtGui.QColor("#14151F"))
        painter.drawRoundedRect(
            QtCore.QRectF(strip_x, strip_y, strip_w * ease_in_out_cubic(progress), strip_h),
            3.0,
            3.0,
        )

        painter.restore()


def main() -> None:
    app = QtWidgets.QApplication(sys.argv)
    window = NovaShotSplashScreen()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()