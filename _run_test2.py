# -*- coding: utf-8 -*-
"""实验4第二阶段：广播、私聊、退出、异常断开、快速消息、重连"""
import os, time, win32gui, pyautogui, subprocess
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
    time.sleep(0.6)


s = g.find("服务器")
cs = g.all_clients()
assert len(cs) == 3

# --- 广播消息 ---
send(cs[0], "大家好，我是罗汝佳！")
time.sleep(0.5)
send(cs[1], "大家好，我是张三")
time.sleep(0.5)
snap(cs[0], "c1_broadcast.png")
snap(cs[1], "c2_broadcast.png")
snap(cs[2], "c3_broadcast.png")
snap(s, "s03_broadcast.png")
print("broadcast done")

# --- 私聊：客户端3 -> 客户端1 ---
g.activate(cs[2])
g.click(cs[2], 150, 555)       # 目标下拉框
time.sleep(0.4)
pyautogui.press("down")        # 选中第一项 = 罗汝佳
time.sleep(0.2)
pyautogui.press("enter")
time.sleep(0.3)
snap(cs[2], "c3_select_target.png")
send(cs[2], "罗汝佳，这是一条私聊消息")
time.sleep(0.8)
snap(cs[2], "c3_private_sent.png")
snap(cs[0], "c1_private_recv.png")
snap(s, "s04_private.png")
print("private done")

# --- 客户端2主动退出 ---
g.activate(cs[1])
g.click(cs[1], 635, 155)       # 断开
time.sleep(1.2)
close_dialogs()
snap(cs[1], "c2_quit.png")
snap(cs[0], "c1_after_quit.png")
snap(s, "s05_after_quit.png")
print("quit done")

# --- 客户端3异常断开（强杀进程） ---
pid3 = win32gui.GetWindowThreadProcessId(cs[2], None)[1]
subprocess.run(["taskkill", "/PID", str(pid3), "/F"], capture_output=True)
time.sleep(1.5)
close_dialogs()
snap(cs[0], "c1_after_crash.png")
snap(s, "s06_after_crash.png")
print("crash done, killed pid", pid3)

# --- 连续快速发送 5 条 ---
for i in range(5):
    send(cs[0], "快速消息 %d" % (i + 1))
    time.sleep(0.15)
time.sleep(1)
snap(cs[0], "c1_fast_msgs.png")
snap(s, "s07_fast_msgs.png")
print("fast messages done")

# --- 服务器关闭后重连 ---
g.activate(s)
g.click(s, 475, 155)           # 停止服务器
time.sleep(1.5)
close_dialogs()
snap(cs[0], "c1_server_stopped.png")
snap(s, "s08_stopped.png")

g.activate(s)
g.click(s, 475, 155)           # 重启服务器
time.sleep(1.2)
g.activate(cs[0])
g.click(cs[0], 635, 155)       # 客户端重新连接
time.sleep(1.8)
close_dialogs()
snap(cs[0], "c1_reconnected.png")
snap(s, "s09_reconnected.png")
print("reconnect done")

print("ALL DONE")
