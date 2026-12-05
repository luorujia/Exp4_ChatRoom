# -*- coding: utf-8 -*-
"""实验4补充测试（续）：重排窗口、连接3客户端、广播、私聊、异常断开"""
import os, time, subprocess, win32gui, win32process, pyautogui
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
    g.paste(text)
    pyautogui.press("enter")
    time.sleep(0.7)


s = g.find("服务器")
ws = g.windows()
c1 = [h for h, t in ws if t.startswith("多线程聊天室 - 罗汝佳（")][0]
c2 = [h for h, t in ws if t.startswith("多线程聊天室 - 张三（")][0]
fresh = [h for h, t in ws if t.startswith("多线程聊天室 - 客户端")]
print("s", s, "c1", c1, "c2", c2, "fresh", fresh)

# 关掉多余的新客户端窗口
for h in fresh[1:]:
    win32gui.PostMessage(h, 0x0010, 0, 0)
time.sleep(0.5)
c3 = fresh[0]

# 重排窗口并恢复尺寸
g.move(s, 40, 40, 793, 616)
g.move(c1, 880, 40, 853, 656)
g.move(c2, 1740, 40, 853, 656)
g.move(c3, 880, 720, 853, 656)
time.sleep(0.5)

# 张三重连、新客户端设李四并连接
g.activate(c2)
g.click(c2, 635, 155)
time.sleep(1.5)
close_dialogs()

g.activate(c3)
g.click(c3, 515, 155)
g.paste("李四")
g.click(c3, 635, 155)
time.sleep(1.5)
close_dialogs()

snap(s, "f01_three_users.png")
snap(c1, "f02_c1_online.png")
snap(c2, "f03_c2_online.png")
snap(c3, "f04_c3_online.png")
print("three users ready")

# 广播消息
send(c1, "大家好，我是罗汝佳！")
send(c2, "大家好，我是张三")
send(c3, "大家好，我是李四")
time.sleep(0.6)
snap(c1, "f05_c1_broadcast.png")
snap(c2, "f06_c2_broadcast.png")
snap(c3, "f07_c3_broadcast.png")
snap(s, "f08_server_broadcast.png")
print("broadcast done")

# 私聊：罗汝佳 -> 张三（目标下拉：广播=0, 罗汝佳=1, 张三=2, 李四=3）
g.activate(c1)
g.click(c1, 150, 555)
time.sleep(0.4)
pyautogui.press("down"); time.sleep(0.15)
pyautogui.press("down"); time.sleep(0.15)
pyautogui.press("down"); time.sleep(0.15)
pyautogui.press("enter")
time.sleep(0.3)
snap(c1, "f09_select_target.png")
send(c1, "张三，这是私聊消息")
time.sleep(0.8)
snap(c1, "f10_private_sent.png")
snap(c2, "f11_private_recv.png")
snap(s, "f12_server_private.png")
print("private done")

# 异常断开：强杀李四
pid = win32process.GetWindowThreadProcessId(c3)[1]
subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True)
time.sleep(1.5)
close_dialogs()
snap(c1, "f13_after_crash.png")
snap(s, "f14_server_after_crash.png")
print("crash done, pid", pid)

# 张三主动退出
g.activate(c2)
g.click(c2, 635, 155)
time.sleep(1.2)
close_dialogs()
snap(c1, "f15_after_quit.png")
snap(s, "f16_server_after_quit.png")
print("quit done")
print("ALL DONE")
