# -*- coding: utf-8 -*-
"""实验4第四阶段：补异常断开截图 + 快速消息 + 服务器关闭重连"""
import os, time, win32gui, pyautogui
import _chat_gui as g

SHOT = r"D:\c\QT\Exp4_ChatRoom\screenshots"


def close_dialogs():
    names = ("连接错误", "启动失败", "提示", "参数错误", "未连接", "Windows 安全中心")
    for _ in range(5):
        found = []

        def cb(h, _):
            t = win32gui.GetWindowText(h)
            if t in names and win32gui.IsWindowVisible(h):
                found.append(h)

        win32gui.EnumWindows(cb, None)
        if not found:
            return
        for h in found:
            try:
                win32gui.SetForegroundWindow(h)
            except Exception:
                pass
            time.sleep(0.2)
            pyautogui.press("enter")
            time.sleep(0.3)


def snap(h, name):
    g.activate(h)
    time.sleep(0.25)
    g.shot(h, os.path.join(SHOT, name))


def send(c, text):
    g.activate(c)
    g.click(c, 450, 555)
    pyautogui.write(text, interval=0.01)
    pyautogui.press("enter")
    time.sleep(0.5)


s = g.find("服务器")
c1 = [h for h, t in g.windows() if t.startswith("多线程聊天室 - 罗汝佳（")][0]
print("server", s, "c1", c1)

# 补：异常断开后的服务器与客户端截图
snap(c1, "c1_after_crash.png")
snap(s, "s06_after_crash.png")
print("crash snapshots done")

# 连续快速发送 5 条
for i in range(5):
    send(c1, "快速消息 %d" % (i + 1))
    time.sleep(0.12)
time.sleep(1)
snap(c1, "c1_fast_msgs.png")
snap(s, "s07_fast_msgs.png")
print("fast messages done")

# 服务器关闭后重连
g.activate(s)
g.click(s, 475, 155)
time.sleep(1.5)
close_dialogs()
snap(c1, "c1_server_stopped.png")
snap(s, "s08_stopped.png")

g.activate(s)
g.click(s, 475, 155)
time.sleep(1.2)
g.activate(c1)
g.click(c1, 635, 155)
time.sleep(1.8)
close_dialogs()
snap(c1, "c1_reconnected.png")
snap(s, "s09_reconnected.png")
print("reconnect done")
print("ALL DONE")
