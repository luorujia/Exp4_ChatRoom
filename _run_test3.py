# -*- coding: utf-8 -*-
"""实验4第三阶段：异常断开、快速消息、服务器关闭重连"""
import os, time, win32gui, win32process, pyautogui, subprocess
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
ws = g.windows()
c1 = [h for h, t in ws if "罗汝佳" in t and "服务器" not in t][0]
c3 = [h for h, t in ws if "李四" in t][0]

# --- 客户端3异常断开（强杀进程） ---
pid3 = win32process.GetWindowThreadProcessId(c3)[1]
subprocess.run(["taskkill", "/PID", str(pid3), "/F"], capture_output=True)
time.sleep(1.5)
close_dialogs()
snap(c1, "c1_after_crash.png")
snap(s, "s06_after_crash.png")
print("crash done, killed pid", pid3)

# --- 连续快速发送 5 条 ---
for i in range(5):
    send(c1, "快速消息 %d" % (i + 1))
    time.sleep(0.12)
time.sleep(1)
snap(c1, "c1_fast_msgs.png")
snap(s, "s07_fast_msgs.png")
print("fast messages done")

# --- 服务器关闭后重连 ---
g.activate(s)
g.click(s, 475, 155)           # 停止服务器
time.sleep(1.5)
close_dialogs()
snap(c1, "c1_server_stopped.png")
snap(s, "s08_stopped.png")

g.activate(s)
g.click(s, 475, 155)           # 重启服务器
time.sleep(1.2)
g.activate(c1)
g.click(c1, 635, 155)          # 客户端重新连接
time.sleep(1.8)
close_dialogs()
snap(c1, "c1_reconnected.png")
snap(s, "s09_reconnected.png")
print("reconnect done")
print("ALL DONE")
