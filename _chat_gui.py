# -*- coding: utf-8 -*-
"""聊天室 GUI 自动化辅助：排列窗口、点击、输入、截图"""
import win32gui
import pyautogui
import pyperclip
import time

pyautogui.PAUSE = 0.08


def windows():
    res = []

    def cb(h, _):
        if win32gui.IsWindowVisible(h):
            t = win32gui.GetWindowText(h)
            if "聊天室" in t:
                res.append((h, t))

    win32gui.EnumWindows(cb, None)
    return res


def find(kind):
    for h, t in windows():
        if kind in t:
            return h
    return None


def all_clients():
    return [h for h, t in windows() if "聊天室" in t and "服务器" not in t]


def move(h, x, y, w, hgt):
    win32gui.SetWindowPos(h, 0, x, y, w, hgt, 0x0040)


def activate(h):
    win32gui.ShowWindow(h, 9)
    try:
        win32gui.SetForegroundWindow(h)
    except Exception:
        import ctypes
        ctypes.windll.user32.SetForegroundWindow(h)
    time.sleep(0.25)


def click(h, rx, ry):
    l, t, r, b = win32gui.GetWindowRect(h)
    pyautogui.click(l + rx, t + ry)
    time.sleep(0.2)


def paste(text):
    pyperclip.copy(text)
    pyautogui.hotkey("ctrl", "a")
    pyautogui.hotkey("ctrl", "v")
    time.sleep(0.2)


def type_text(text):
    pyautogui.write(text, interval=0.02)
    time.sleep(0.1)


def shot(h, path):
    l, t, r, b = win32gui.GetWindowRect(h)
    img = pyautogui.screenshot(region=(l, t, r - l, b - t))
    img.save(path)
    print("shot:", path, img.size)
