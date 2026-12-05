# -*- coding: utf-8 -*-
"""实验4补充测试：正确的中文广播/私聊 + 异常断开（用剪贴板输入）"""
import os, time, subprocess, win32gui, win32process, pyautogui
import _chat_gui as g

RUN = r"D:\c\QT\Exp4_ChatRoom\run"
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
    g.paste(text)              # 剪贴板粘贴，支持中文
    pyautogui.press("enter")
    time.sleep(0.7)


# 启动两个新客户端
for _ in range(2):
    subprocess.Popen([os.path.join(RUN, "ChatClient.exe")], cwd=RUN)
    time.sleep(1.2)
time.sleep(1)
close_dialogs()

s = g.find("服务器")
ws = g.windows()
c1 = [h for h, t in ws if t.startswith("多线程聊天室 - 罗汝佳（")][0]
new = [h for h, t in ws if "聊天室" in t and "服务器" not in t and h != c1]
print("server", s, "c1", c1, "new clients", new)
assert len(new) == 2

# 排列新窗口
g.move(new[0], 1740, 40, 853, 656)
g.move(new[1], 880, 720, 853, 656)

# 新客户端设置昵称并连接
for h, name in zip(new, ["张三", "李四"]):
    g.activate(h)
    g.click(h, 515, 155)
    g.paste(name)
    g.click(h, 635, 155)
    time.sleep(1.5)
    close_dialogs()

# 截图三客户端在线
snap(s, "f01_three_users.png")
for h, name in [(c1, "罗汝佳"), (new[0], "张三"), (new[1], "李四")]:
    snap(h, "f02_%s_online.png" % name)

# --- 广播消息 ---
send(c1, "大家好，我是罗汝佳！")
send(new[0], "大家好，我是张三")
send(new[1], "大家好，我是李四")
time.sleep(0.6)
snap(c1, "f03_c1_broadcast.png")
snap(new[0], "f04_c2_broadcast.png")
snap(new[1], "f05_c3_broadcast.png")
snap(s, "f06_server_broadcast.png")
print("broadcast done")

# --- 私聊：罗汝佳 -> 张三 ---
g.activate(c1)
g.click(c1, 150, 555)          # 目标下拉
time.sleep(0.4)
pyautogui.press("down")        # 第一项=罗汝佳? 需看列表
time.sleep(0.2)
pyautogui.press("down")        # 第二项=张三
time.sleep(0.2)
pyautogui.press("enter")
time.sleep(0.3)
snap(c1, "f07_select_target.png")
send(c1, "张三，这是 private 私聊消息")
time.sleep(0.8)
snap(c1, "f08_private_sent.png")
snap(new[0], "f09_private_recv.png")
snap(s, "f10_server_private.png")
print("private done")

# --- 异常断开：强杀李四 ---
pid = win32process.GetWindowThreadProcessId(new[1])[1]
subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True)
time.sleep(1.5)
close_dialogs()
snap(c1, "f11_after_crash.png")
snap(s, "f12_server_after_crash.png")
print("crash done, pid", pid)

# --- 张三主动退出 ---
g.activate(new[0])
g.click(new[0], 635, 155)
time.sleep(1.2)
close_dialogs()
snap(c1, "f13_after_quit.png")
snap(s, "f14_server_after_quit.png")
print("quit done")
print("ALL DONE")
