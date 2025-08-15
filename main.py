import sys
import win32gui
import logging
import traceback
from PyQt5.QtWidgets import QApplication, QMessageBox
from PyQt5.QtCore import QTimer

from gui.danmaku_widget import DanmakuWidget
from gui.settings_window import SettingsWindow
from danmaku.parser import parse_bilibili_xml

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    filename='app.log',
    filemode='w'
)

def handle_exception(exc_type, exc_value, exc_traceback):
    if issubclass(exc_type, KeyboardInterrupt):
        sys.__excepthook__(exc_type, exc_value, exc_traceback)
        return
    error_msg = "".join(traceback.format_exception(exc_type, exc_value, exc_traceback))
    logging.error(f"未捕获的异常:\n{error_msg}")
    msg_box = QMessageBox()
    msg_box.setIcon(QMessageBox.Critical)
    msg_box.setText("程序遇到严重错误！")
    msg_box.setInformativeText("详细信息已记录在 app.log 文件中。")
    msg_box.setWindowTitle("错误")
    msg_box.exec_()

sys.excepthook = handle_exception

class MainApplication:
    def __init__(self):
        self.app = QApplication(sys.argv)
        self.potplayer_hwnd = None
        self.danmaku_widget = DanmakuWidget()
        self.settings_window = SettingsWindow()

        self.connect_signals()
        self.init_settings()

        self.find_potplayer_window()
        if self.potplayer_hwnd:
            print(f"找到 PotPlayer 窗口，句柄: {self.potplayer_hwnd}")
            self.setup_danmaku_widget()
            self.sync_timer = QTimer()
            self.sync_timer.timeout.connect(self.sync_window_position)
            self.sync_timer.start(100)
        else:
            print("未找到 PotPlayer 窗口，弹幕窗口将独立显示。")
            self.danmaku_widget.resize(800, 600)
        
        self.danmaku_widget.show()
        self.settings_window.show()

    def connect_signals(self):
        sw = self.settings_window
        dw = self.danmaku_widget
        sw.load_button.clicked.connect(self.load_danmaku_file)
        sw.opacity_slider.valueChanged.connect(self.change_opacity)
        sw.density_slider.valueChanged.connect(dw.set_density)
        sw.speed_slider.valueChanged.connect(dw.set_speed)
        sw.area_combo.currentIndexChanged.connect(dw.set_display_area)
        sw.max_danmaku_spinbox.valueChanged.connect(dw.set_max_danmaku_count)
        sw.font_size_group.buttonClicked.connect(self.update_font_size)
        sw.scroll_checkbox.stateChanged.connect(self.update_type_filter)
        sw.top_checkbox.stateChanged.connect(self.update_type_filter)
        sw.bottom_checkbox.stateChanged.connect(self.update_type_filter)
        sw.max_lines_spinbox.valueChanged.connect(dw.set_max_lines)
        sw.top_margin_slider.valueChanged.connect(dw.set_top_margin)
        sw.fps_combo.currentTextChanged.connect(dw.set_render_fps)

    def init_settings(self):
        sw = self.settings_window
        dw = self.danmaku_widget
        self.change_opacity(sw.opacity_slider.value())
        dw.set_density(sw.density_slider.value())
        dw.set_speed(sw.speed_slider.value())
        dw.set_display_area(sw.area_combo.currentIndex())
        dw.set_max_danmaku_count(sw.max_danmaku_spinbox.value())
        self.update_font_size()
        self.update_type_filter()
        dw.set_max_lines(sw.max_lines_spinbox.value())
        dw.set_top_margin(sw.top_margin_slider.value())
        dw.set_render_fps(sw.fps_combo.currentText())

    def find_potplayer_window(self):
        self.potplayer_hwnd = win32gui.FindWindow("PotPlayer", None)
        if not self.potplayer_hwnd:
            self.potplayer_hwnd = win32gui.FindWindow("PotPlayer64", None)

    def setup_danmaku_widget(self):
        self.sync_window_position()

    def load_danmaku_file(self):
        if self.settings_window.danmaku_file_path:
            try:
                logging.info(f"加载弹幕文件: {self.settings_window.danmaku_file_path}")
                danmakus = parse_bilibili_xml(self.settings_window.danmaku_file_path)
                if not danmakus:
                    logging.warning("弹幕文件为空或解析失败。")
                    return
                self.danmaku_widget.load_danmakus(danmakus)
                self.danmaku_widget.start_playback()
                logging.info("弹幕加载并播放成功。")
            except Exception as e:
                logging.error(f"加载或播放弹幕时发生错误: {e}", exc_info=True)

    def change_opacity(self, value):
        self.danmaku_widget.setWindowOpacity(value / 100.0)

    def update_font_size(self):
        size_str = self.settings_window.font_size_group.checkedButton().text()
        self.danmaku_widget.set_font_size(size_str)

    def update_type_filter(self):
        sw = self.settings_window
        self.danmaku_widget.set_danmaku_type_filter(sw.scroll_checkbox.isChecked(), 
                                                   sw.top_checkbox.isChecked(), 
                                                   sw.bottom_checkbox.isChecked())

    def sync_window_position(self):
        if not win32gui.IsWindow(self.potplayer_hwnd):
            print("PotPlayer 窗口已关闭。")
            self.app.quit()
            return
        rect = win32gui.GetClientRect(self.potplayer_hwnd)
        client_left, client_top = win32gui.ClientToScreen(self.potplayer_hwnd, (0, 0))
        self.danmaku_widget.move(client_left, client_top)
        self.danmaku_widget.resize(rect[2], rect[3])

    def run(self):
        sys.exit(self.app.exec_())

if __name__ == '__main__':
    main_app = MainApplication()
    main_app.run()