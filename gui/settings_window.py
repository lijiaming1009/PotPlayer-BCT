import sys
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QPushButton, QFileDialog, 
                             QLabel, QSlider, QApplication, QComboBox, QGridLayout,
                             QTabWidget, QCheckBox, QLineEdit, QListWidget,
                             QHBoxLayout, QSpinBox, QButtonGroup, QRadioButton)
from PyQt5.QtCore import Qt

class SettingsWindow(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("弹幕设置 v2.1")
        self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint) # 保持窗口在最前
        self.resize(400, 300)
        
        # --- 主布局 ---
        main_layout = QVBoxLayout(self)
        self.tabs = QTabWidget()
        main_layout.addWidget(self.tabs)

        # --- 创建各个标签页 ---
        self.create_display_tab()
        self.create_filter_tab()
        self.create_advanced_tab()

        self.danmaku_file_path = None

    def create_display_tab(self):
        """创建“显示效果”标签页"""
        tab = QWidget()
        layout = QGridLayout(tab)
        self.tabs.addTab(tab, "显示效果")

        # 文件选择
        self.file_label = QLabel("当前弹幕: 未选择")
        layout.addWidget(self.file_label, 0, 0, 1, 2)
        self.load_button = QPushButton("加载本地弹幕文件")
        self.load_button.clicked.connect(self.load_file)
        layout.addWidget(self.load_button, 1, 0, 1, 2)

        # 不透明度
        layout.addWidget(QLabel("不透明度:"), 2, 0)
        self.opacity_slider = QSlider(Qt.Horizontal)
        self.opacity_slider.setRange(10, 100)
        self.opacity_slider.setValue(100)
        layout.addWidget(self.opacity_slider, 2, 1)

        # 显示区域
        layout.addWidget(QLabel("显示区域:"), 3, 0)
        self.area_combo = QComboBox()
        self.area_combo.addItems(["全屏", "顶部 1/2", "顶部 1/4", "底部 1/2", "底部 1/4"])
        layout.addWidget(self.area_combo, 3, 1)
        
        # 弹幕密度
        layout.addWidget(QLabel("弹幕密度:"), 4, 0)
        self.density_slider = QSlider(Qt.Horizontal)
        self.density_slider.setRange(1, 100)
        self.density_slider.setValue(50)
        layout.addWidget(self.density_slider, 4, 1)

        # 同屏数量
        layout.addWidget(QLabel("同屏数量上限:"), 5, 0)
        self.max_danmaku_spinbox = QSpinBox()
        self.max_danmaku_spinbox.setRange(10, 1000)
        self.max_danmaku_spinbox.setValue(100)
        layout.addWidget(self.max_danmaku_spinbox, 5, 1)

        # 滚动速度
        layout.addWidget(QLabel("滚动速度:"), 6, 0)
        self.speed_slider = QSlider(Qt.Horizontal)
        self.speed_slider.setRange(1, 200)
        self.speed_slider.setValue(100)
        layout.addWidget(self.speed_slider, 6, 1)

        # 字体大小
        layout.addWidget(QLabel("字体大小:"), 7, 0)
        font_size_layout = QHBoxLayout()
        self.font_size_group = QButtonGroup(self)
        for size in ["小", "中", "大"]:
            radio = QRadioButton(size)
            font_size_layout.addWidget(radio)
            self.font_size_group.addButton(radio)
            if size == "中":
                radio.setChecked(True)
        layout.addLayout(font_size_layout, 7, 1)
        
        # 新增：最大显示行数
        layout.addWidget(QLabel("最大显示行数:"), 8, 0)
        self.max_lines_spinbox = QSpinBox()
        self.max_lines_spinbox.setRange(1, 100)
        self.max_lines_spinbox.setValue(20)
        layout.addWidget(self.max_lines_spinbox, 8, 1)

        # 新增：顶部边距
        layout.addWidget(QLabel("顶部边距 (%):"), 9, 0)
        self.top_margin_slider = QSlider(Qt.Horizontal)
        self.top_margin_slider.setRange(0, 50) # 0% to 50%
        self.top_margin_slider.setValue(0)
        layout.addWidget(self.top_margin_slider, 9, 1)

    def create_filter_tab(self):
        """创建“内容过滤”标签页"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        self.tabs.addTab(tab, "内容过滤")

        # 类型屏蔽
        type_filter_layout = QHBoxLayout()
        layout.addLayout(type_filter_layout)
        self.scroll_checkbox = QCheckBox("滚动")
        self.scroll_checkbox.setChecked(True)
        self.top_checkbox = QCheckBox("顶部")
        self.top_checkbox.setChecked(True)
        self.bottom_checkbox = QCheckBox("底部")
        self.bottom_checkbox.setChecked(True)
        type_filter_layout.addWidget(self.scroll_checkbox)
        type_filter_layout.addWidget(self.top_checkbox)
        type_filter_layout.addWidget(self.bottom_checkbox)

        # 关键词屏蔽
        layout.addWidget(QLabel("关键词屏蔽 (一行一个):"))
        self.keyword_list = QListWidget()
        layout.addWidget(self.keyword_list)
        keyword_input_layout = QHBoxLayout()
        self.keyword_input = QLineEdit()
        self.add_keyword_button = QPushButton("添加")
        keyword_input_layout.addWidget(self.keyword_input)
        keyword_input_layout.addWidget(self.add_keyword_button)
        layout.addLayout(keyword_input_layout)

    def create_advanced_tab(self):
        """创建“高级”标签页"""
        tab = QWidget()
        layout = QGridLayout(tab)
        self.tabs.addTab(tab, "高级")

        # 新增：渲染帧率
        layout.addWidget(QLabel("渲染帧率 (FPS):"), 0, 0)
        self.fps_combo = QComboBox()
        self.fps_combo.addItems(["自动", "30", "60", "90", "120"])
        self.fps_combo.setCurrentText("60")
        layout.addWidget(self.fps_combo, 0, 1)

    def load_file(self):
        options = QFileDialog.Options()
        file_name, _ = QFileDialog.getOpenFileName(self, "选择弹幕文件", "", 
                                                   "XML Files (*.xml);;All Files (*)", 
                                                   options=options)
        if file_name:
            self.danmaku_file_path = file_name
            self.file_label.setText(f"当前: {file_name.split('/')[-1]}")

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = SettingsWindow()
    window.show()
    sys.exit(app.exec_())