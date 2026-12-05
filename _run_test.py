# -*- coding: utf-8 -*-
"""实验4聊天室：启动程序、连接客户端、执行测试并截图"""
import subprocess, os, time, win32gui, pyautogui
import _chat_gui as g

RUN = r"D:\c\QT\Exp4_ChatRoom\run"
SHOT = r"D:\c\QT\Exp4_ChatRoom\screenshots"
os.makedirs(SHOT, exist_ok=True)


def close_dialogs():
    """关闭可能出现的模态提示框"""
    names = ("连接错误", "启动失败", "提示", "参数错误", "未连接", "Windows 安全中心")
    for _ in range(6):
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
        print("closed dialogs:", len(found))


def snap(h, name):
    g.activate(h)
    time.sleep(0.2)
    g.shot(h, os.path.join(SHOT, name))


# 1. 启动程序
for name in ["ChatServer.exe", "ChatClient.exe", "ChatClient.exe", "ChatClient.exe"]:
    subprocess.Popen([os.path.join(RUN, name)], cwd=RUN)
    time.sleep(1.0)
time.sleep(1.5)
close_dialogs()

s = g.find("服务器")
cs = g.all_clients()
print("server:", s, "clients:", cs)
assert s and len(cs) == 3, "窗口数量异常"

# 2. 排列窗口
g.move(s, 40, 40, 793, 616)
for i, c in enumerate(cs):
    g.move(c, 880 if i % 2 == 0 else 1740, 40 if i < 2 else 720, 853, 656)

# 3. 启动服务器
g.activate(s)
g.click(s, 475, 155)
time.sleep(1.2)
close_dialogs()
snap(s, "s01_started.png")

# 4. 客户端依次连接
names = ["罗汝佳", "张三", "李四"]
for i, c in enumerate(cs):
    g.activate(c)
    if i > 0:
        g.click(c, 515, 155)
        g.paste(names[i])
    g.click(c, 635, 155)
    time.sleep(1.5)
    close_dialogs()
    print("client", i + 1, "connected")

# 5. 截图：服务器 + 三客户端
snap(s, "s02_three_users.png")
for i, c in enumerate(cs):
    snap(c, "c%d_three_users.png" % (i + 1))

print("PHASE1 DONE")
