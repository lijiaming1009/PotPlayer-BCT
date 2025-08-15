import sys
import random
import win32gui
import win32con
from collections import namedtuple
from PyQt5.QtWidgets import QApplication, QOpenGLWidget
from PyQt5.QtGui import QColor, QFont, QFontMetrics, QPainter, QPainterPath, QPen
from PyQt5.QtCore import Qt, QTimer
from OpenGL.GL import *
from OpenGL.GLU import *

Danmaku = namedtuple('Danmaku', ['time', 'mode', 'size', 'color', 'text'])

class DanmakuItem:
    def __init__(self, danmaku, parent_width, speed_multiplier=1.0, font_size=25):
        self.text = danmaku.text
        self.color = QColor(danmaku.color)
        self.size = font_size
        self.is_ghost = False # 用于平滑过渡
        font = QFont("SimHei", self.size, QFont.Bold)
        metrics = QFontMetrics(font)
        self.width = metrics.horizontalAdvance(self.text)
        self.x = parent_width
        self.y = 0
        base_speed = self.width / 1000.0 
        self.speed = (base_speed + 0.8) * speed_multiplier

    def move(self):
        self.x -= self.speed

class DanmakuWidget(QOpenGLWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_AlwaysStackOnTop)
        
        self.danmakus = []
        self.active_danmakus = []
        self.danmaku_pointer = 0
        self.playback_time = 0.0

        self.density = 0.5
        self.speed_multiplier = 1.0
        self.display_area_ratio = (0.0, 1.0)
        self.max_danmaku_count = 100
        self.max_lines = 0
        self.top_margin_ratio = 0.0
        self.font_size_map = {"小": 18, "中": 25, "大": 32}
        self.current_font_size_str = "中"
        self.allowed_danmaku_types = {1, 4, 5}
        self.track_tails = []

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_danmakus)
        self.playback_timer = QTimer(self)
        self.playback_timer.timeout.connect(self.update_playback_time)

    def showEvent(self, event):
        super().showEvent(event)
        hwnd = self.winId()
        style = win32gui.GetWindowLong(hwnd, win32con.GWL_EXSTYLE)
        win32gui.SetWindowLong(hwnd, win32con.GWL_EXSTYLE, style | win32con.WS_EX_TRANSPARENT)

    def initializeGL(self):
        glClearColor(0.0, 0.0, 0.0, 0.0)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

    def resizeGL(self, w, h):
        glViewport(0, 0, w, h)
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluOrtho2D(0, w, h, 0)
        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()

    def paintGL(self):
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        painter = QPainter(self)
        for item in self.active_danmakus:
            font = QFont("SimHei", item.size, QFont.Bold)
            path = QPainterPath()
            # 修复顶部裁切，y坐标增加一个安全边距
            safe_margin = 2
            path.addText(int(item.x), int(item.y) + item.size + safe_margin, font, item.text)
            pen = QPen(QColor(0, 0, 0, 200), 1.5)
            painter.setPen(pen)
            painter.setRenderHint(QPainter.Antialiasing)
            painter.drawPath(path)
            painter.fillPath(path, item.color)
        painter.end()

    def _smooth_reset(self):
        """平滑重置，标记不合规弹幕为幽灵"""
        for item in self.active_danmakus:
            item.is_ghost = True

    def set_density(self, value): self.density = value / 100.0
    def set_speed(self, value): self.speed_multiplier = value / 100.0
    def set_display_area(self, index):
        ratios = [(0.0, 1.0), (0.0, 0.5), (0.0, 0.25), (0.5, 1.0), (0.75, 1.0)]
        self.display_area_ratio = ratios[index]
        self._smooth_reset()
    def set_max_danmaku_count(self, count): self.max_danmaku_count = count
    def set_font_size(self, size_str): 
        self.current_font_size_str = size_str
        self._smooth_reset()
    def set_max_lines(self, count): 
        self.max_lines = count
        self._smooth_reset()
    def set_top_margin(self, value): 
        self.top_margin_ratio = value / 100.0
        self._smooth_reset()
    def set_danmaku_type_filter(self, scroll, top, bottom):
        self.allowed_danmaku_types.clear()
        if scroll: self.allowed_danmaku_types.add(1)
        if top: self.allowed_danmaku_types.add(5)
        if bottom: self.allowed_danmaku_types.add(4)
        self._smooth_reset()

    def load_danmakus(self, danmaku_list):
        self.danmakus = sorted(danmaku_list, key=lambda d: d.time)

    def start_playback(self):
        self.playback_time = 0.0
        self.danmaku_pointer = 0
        self.active_danmakus.clear()
        self.timer.start(1000 // 60)
        self.playback_timer.start(100)

    def set_render_fps(self, fps_str):
        fps_map = {"自动": 60, "30": 30, "60": 60, "90": 90, "120": 120}
        fps = fps_map.get(fps_str, 60)
        self.timer.setInterval(1000 // fps)

    def update_playback_time(self):
        self.playback_time += 0.1

    def update_danmakus(self):
        while (self.danmaku_pointer < len(self.danmakus) and
               self.danmakus[self.danmaku_pointer].time <= self.playback_time and
               len(self.active_danmakus) < self.max_danmaku_count):
            new_danmaku_data = self.danmakus[self.danmaku_pointer]
            self.danmaku_pointer += 1
            if new_danmaku_data.mode not in self.allowed_danmaku_types: continue
            if random.random() > self.density: continue
            if new_danmaku_data.mode == 1:
                font_size = self.font_size_map.get(self.current_font_size_str, 25)
                item = DanmakuItem(new_danmaku_data, self.width(), self.speed_multiplier, font_size)
                if self.assign_track(item):
                    self.active_danmakus.append(item)
        self.active_danmakus = [d for d in self.active_danmakus if d.x + d.width > 0]
        for item in self.active_danmakus: item.move()
        self.update()

    def assign_track(self, item):
        track_height = item.size + 5
        base_start_y = int(self.height() * self.top_margin_ratio)
        display_height = self.height() * (self.display_area_ratio[1] - self.display_area_ratio[0])
        area_start_y = base_start_y + int(display_height * self.display_area_ratio[0])
        area_end_y = base_start_y + int(display_height * self.display_area_ratio[1])
        num_tracks = (area_end_y - area_start_y) // track_height
        if self.max_lines > 0 and num_tracks > self.max_lines:
            num_tracks = self.max_lines
        if num_tracks <= 0: return False

        if len(self.track_tails) != num_tracks:
            self.track_tails = [None] * num_tracks

        best_track, earliest_finish_time = -1, float('inf')

        for i in range(num_tracks):
            tail = self.track_tails[i]
            finish_time = 0
            if tail and tail.x + tail.width > 0: # 如果轨道上有弹幕
                # 弹幕完全离开屏幕的时间点
                finish_time = self.playback_time + (tail.x + tail.width) / tail.speed * (1/60.0)
            
            if finish_time < earliest_finish_time:
                earliest_finish_time = finish_time
                best_track = i

        # 计算新弹幕何时可以发射
        launch_time = self.playback_time
        tail_item = self.track_tails[best_track]
        if tail_item and tail_item.x + tail_item.width > self.width():
             # 如果轨道尾部弹幕还没完全进入，需要等待
             launch_time = max(launch_time, self.playback_time + (tail_item.x + tail_item.width - self.width()) / tail_item.speed * (1/60.0))

        if launch_time > self.playback_time + 0.1: # 如果需要等待超过0.1秒，就放弃
            return False

        item.y = area_start_y + best_track * track_height
        self.track_tails[best_track] = item
        return True

if __name__ == '__main__':
    app = QApplication(sys.argv)
    widget = DanmakuWidget()
    widget.resize(800, 600)
    dummy_data = [Danmaku(i*0.2, 1, 25, random.randint(0, 0xFFFFFF), f"这是第 {i+1} 条滚动弹幕") for i in range(1000)]
    widget.load_danmakus(dummy_data)
    widget.show()
    widget.start_playback()
    sys.exit(app.exec_())