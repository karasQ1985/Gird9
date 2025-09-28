#!/usr/bin/env python
# -*- coding: utf-8 -*-

import sys
from PySide6.QtWidgets import QApplication
from grid9_app.app import Grid9App


def main():
    """Grid9应用程序入口点"""
    app = QApplication(sys.argv)
    app.setApplicationName("Grid9")
    app.setApplicationDisplayName("Grid9 - 九宫格同步绘制工具")
    
    # 创建并显示主应用
    grid9_app = Grid9App()
    grid9_app.show()
    
    # 启动应用程序的事件循环
    sys.exit(app.exec())


if __name__ == "__main__":
    main()