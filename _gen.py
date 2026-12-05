# -*- coding: utf-8 -*-
"""生成实验4多线程聊天室项目的全部源码文件"""
import os

BASE = r"D:\c\QT\Exp4_ChatRoom"

FILES = {}

FILES["ChatRoom.pro"] = r'''TEMPLATE = subdirs
SUBDIRS = server client
CONFIG += ordered
'''

FILES["server/server.pro"] = r'''QT += core gui network widgets
greaterThan(QT_MAJOR_VERSION, 4): QT += widgets
CONFIG += c++17
TARGET = ChatServer
TEMPLATE = app
SOURCES += main.cpp mainwindow.cpp servercore.cpp clientthread.cpp logtask.cpp
HEADERS += mainwindow.h servercore.h clientthread.h logtask.h
'''

FILES["server/main.cpp"] = r'''#include "mainwindow.h"
#include <QApplication>

int main(int argc, char *argv[])
{
    QApplication a(argc, argv);
    a.setApplicationName("ChatServer");
    MainWindow w;
    w.show();
    return a.exec();
}
'''

FILES["server/clientthread.h"] = r'''#ifndef CLIENTTHREAD_H
#define CLIENTTHREAD_H

#include <QThread>
#include <QTcpSocket>
#include <QMutex>

// 每个客户端连接由一个独立工作线程负责收发，socket 对象归属于该线程
class ClientThread : public QThread
{
    Q_OBJECT
public:
    explicit ClientThread(qintptr descriptor, int id, QObject *parent = nullptr);
    ~ClientThread();

    // 线程安全的跨线程发送：通过事件队列投递到本线程执行
    void sendMessage(const QByteArray &data);
    void stop();
    int id() const { return m_id; }

signals:
    void messageReceived(int id, QByteArray data);
    void clientDisconnected(int id);
    void threadError(int id, QString error);

public slots:
    void doSend(const QByteArray &data);

protected:
    void run() override;

private:
    qintptr m_descriptor;
    int m_id;
    QTcpSocket *m_socket;   // 在 run() 内创建，属于工作线程
    volatile bool m_stop;
    QMutex m_sendMutex;
};

#endif // CLIENTTHREAD_H
'''

FILES["server/clientthread.cpp"] = r'''#include "clientthread.h"
#include <QMetaObject>

ClientThread::ClientThread(qintptr descriptor, int id, QObject *parent)
    : QThread(parent), m_descriptor(descriptor), m_id(id),
      m_socket(nullptr), m_stop(false)
{
}

ClientThread::~ClientThread()
{
    stop();
    wait(2000);
}

void ClientThread::stop()
{
    m_stop = true;
}

void ClientThread::sendMessage(const QByteArray &data)
{
    // Qt::QueuedConnection 保证 write 发生在 socket 所属的线程
    QMetaObject::invokeMethod(this, "doSend", Qt::QueuedConnection,
                              Q_ARG(QByteArray, data));
}

void ClientThread::doSend(const QByteArray &data)
{
    if (!m_socket || m_socket->state() != QAbstractSocket::ConnectedState)
        return;
    QMutexLocker locker(&m_sendMutex);
    m_socket->write(data);
    m_socket->write("\n");
    m_socket->flush();
}

void ClientThread::run()
{
    // 关键：socket 在本工作线程内创建并接管描述符
    m_socket = new QTcpSocket();
    if (!m_socket->setSocketDescriptor(m_descriptor)) {
        emit threadError(m_id, m_socket->errorString());
        m_socket->deleteLater();
        m_socket = nullptr;
        return;
    }

    QByteArray buffer;
    while (!m_stop) {
        if (!m_socket->waitForReadyRead(100)) {
            if (m_socket->state() != QAbstractSocket::ConnectedState)
                break;
            continue;
        }
        buffer.append(m_socket->readAll());

        // 按换行符分帧，处理粘包；一帧即一个 JSON 消息
        int idx;
        while ((idx = buffer.indexOf('\n')) >= 0) {
            QByteArray line = buffer.left(idx);
            buffer.remove(0, idx + 1);
            if (!line.isEmpty())
                emit messageReceived(m_id, line);
        }
        if (buffer.size() > 1024 * 1024)
            buffer.clear();   // 防止异常超大包占用内存
    }

    emit clientDisconnected(m_id);
    if (m_socket) {
        m_socket->close();
        m_socket->deleteLater();
        m_socket = nullptr;
    }
}
'''

FILES["server/logtask.h"] = r'''#ifndef LOGTASK_H
#define LOGTASK_H

#include <QRunnable>
#include <QString>
#include <QSemaphore>

// 日志写入任务交给线程池执行，QSemaphore 限制同时写文件的线程数
class LogTask : public QRunnable
{
public:
    explicit LogTask(const QString &line, QSemaphore *sem);
    void run() override;

private:
    QString m_line;
    QSemaphore *m_sem;
};

#endif // LOGTASK_H
'''

FILES["server/logtask.cpp"] = r'''#include "logtask.h"
#include <QFile>
#include <QTextStream>
#include <QDateTime>
#include <QCoreApplication>

LogTask::LogTask(const QString &line, QSemaphore *sem)
    : m_line(line), m_sem(sem)
{
}

void LogTask::run()
{
    if (m_sem)
        m_sem->acquire();          // 信号量同步：最多 2 个线程同时写日志

    const QString path = QCoreApplication::applicationDirPath() + "/server.log";
    QFile f(path);
    if (f.open(QIODevice::Append | QIODevice::WriteOnly | QIODevice::Text)) {
        QTextStream out(&f);
        out << QDateTime::currentDateTime().toString("yyyy-MM-dd hh:mm:ss")
            << "  " << m_line << "\n";
        f.close();
    }

    if (m_sem)
        m_sem->release();
}
'''

FILES["server/servercore.h"] = r'''#ifndef SERVERCORE_H
#define SERVERCORE_H

#include <QTcpServer>
#include <QMap>
#include <QMutex>
#include <QThreadPool>
#include <QSemaphore>

class ClientThread;

// 服务器核心：继承 QTcpServer，负责接受连接、维护用户表、广播/私聊路由
class ServerCore : public QTcpServer
{
    Q_OBJECT
public:
    explicit ServerCore(QObject *parent = nullptr);
    ~ServerCore();

    bool startServer(quint16 port, QString *err);
    void stopServer();
    QStringList onlineUsers() const;

signals:
    void logMessage(const QString &text);
    void usersChanged(const QStringList &users);
    void serverStateChanged(bool running);

public slots:
    void onClientMessage(int id, QByteArray data);
    void onClientGone(int id);

protected:
    void incomingConnection(qintptr handle) override;

private:
    void broadcast(const QByteArray &msg);
    void sendTo(int id, const QByteArray &msg);
    void addLog(const QString &text);
    int findIdByName(const QString &name) const;

    QMap<int, ClientThread *> m_clients;   // id -> 工作线程
    QMap<int, QString> m_names;            // id -> 昵称
    mutable QMutex m_mutex;                // 保护上述共享容器
    int m_nextId;
    QThreadPool m_pool;                    // 日志任务线程池
    QSemaphore m_logSem;                   // 写日志并发控制
};

#endif // SERVERCORE_H
'''

FILES["server/servercore.cpp"] = r'''#include "servercore.h"
#include "clientthread.h"
#include "logtask.h"
#include <QJsonDocument>
#include <QJsonObject>
#include <QJsonArray>
#include <QHostAddress>

ServerCore::ServerCore(QObject *parent)
    : QTcpServer(parent), m_nextId(1), m_logSem(2)
{
    m_pool.setMaxThreadCount(4);
}

ServerCore::~ServerCore()
{
    stopServer();
}

bool ServerCore::startServer(quint16 port, QString *err)
{
    if (isListening()) {
        if (err) *err = "服务器已在运行";
        return false;
    }
    if (!listen(QHostAddress::Any, port)) {
        if (err) *err = errorString();
        return false;
    }
    addLog(QString("服务器启动，监听端口 %1").arg(port));
    emit serverStateChanged(true);
    return true;
}

void ServerCore::stopServer()
{
    if (isListening()) {
        close();
        addLog("服务器已停止监听");
    }

    QMutexLocker locker(&m_mutex);
    QList<ClientThread *> threads = m_clients.values();
    m_clients.clear();
    m_names.clear();
    locker.unlock();

    for (ClientThread *t : threads) {
        t->stop();
        t->wait(500);
        delete t;
    }
    emit serverStateChanged(false);
    emit usersChanged(QStringList());
}

void ServerCore::incomingConnection(qintptr handle)
{
    QMutexLocker locker(&m_mutex);
    const int id = m_nextId++;
    ClientThread *t = new ClientThread(handle, id, this);
    connect(t, &ClientThread::messageReceived, this, &ServerCore::onClientMessage);
    connect(t, &ClientThread::clientDisconnected, this, &ServerCore::onClientGone);
    m_clients.insert(id, t);
    locker.unlock();

    addLog(QString("新连接 #%1，已分配独立工作线程").arg(id));
    t->start();
}

void ServerCore::onClientMessage(int id, QByteArray data)
{
    QJsonParseError pe;
    QJsonDocument doc = QJsonDocument::fromJson(data, &pe);
    if (pe.error != QJsonParseError::NoError || !doc.isObject()) {
        addLog(QString("来自 #%1 的数据不是合法 JSON，已忽略").arg(id));
        return;
    }

    QJsonObject obj = doc.object();
    const QString type = obj.value("type").toString();

    if (type == "login") {
        QString name = obj.value("name").toString().trimmed();
        if (name.isEmpty())
            name = QString("guest%1").arg(id);
        {
            QMutexLocker locker(&m_mutex);
            if (m_names.values().contains(name))
                name = name + "_" + QString::number(id);
            m_names[id] = name;
        }
        addLog(QString("客户端 #%1 以昵称“%2”登录").arg(id).arg(name));

        QJsonObject ack;
        ack["type"] = "login_ack";
        ack["ok"] = true;
        ack["id"] = id;
        ack["name"] = name;
        ack["users"] = QJsonArray::fromStringList(onlineUsers());
        sendTo(id, QJsonDocument(ack).toJson(QJsonDocument::Compact));

        QJsonObject join;
        join["type"] = "user_join";
        join["name"] = name;
        join["users"] = QJsonArray::fromStringList(onlineUsers());
        broadcast(QJsonDocument(join).toJson(QJsonDocument::Compact));
        emit usersChanged(onlineUsers());
        return;
    }

    QString name;
    {
        QMutexLocker locker(&m_mutex);
        name = m_names.value(id, QString("#%1").arg(id));
    }

    if (type == "broadcast") {
        const QString text = obj.value("text").toString();
        addLog(QString("广播 [%1]: %2").arg(name, text));
        QJsonObject msg;
        msg["type"] = "chat";
        msg["from"] = name;
        msg["text"] = text;
        broadcast(QJsonDocument(msg).toJson(QJsonDocument::Compact));
    } else if (type == "private") {
        const QString to = obj.value("to").toString();
        const QString text = obj.value("text").toString();
        const int target = findIdByName(to);
        if (target > 0) {
            QJsonObject msg;
            msg["type"] = "private";
            msg["from"] = name;
            msg["text"] = text;
            sendTo(target, QJsonDocument(msg).toJson(QJsonDocument::Compact));
            addLog(QString("私聊 [%1 -> %2]: %3").arg(name, to, text));
        } else {
            QJsonObject msg;
            msg["type"] = "system";
            msg["text"] = QString("私聊失败：用户“%1”不在线").arg(to);
            sendTo(id, QJsonDocument(msg).toJson(QJsonDocument::Compact));
            addLog(QString("私聊失败：目标“%1”不在线").arg(to));
        }
    } else if (type == "ping") {
        QJsonObject msg;
        msg["type"] = "pong";
        sendTo(id, QJsonDocument(msg).toJson(QJsonDocument::Compact));
    }
}

void ServerCore::onClientGone(int id)
{
    QString name;
    ClientThread *t = nullptr;
    {
        QMutexLocker locker(&m_mutex);
        name = m_names.value(id);
        t = m_clients.take(id);
        m_names.remove(id);
    }
    if (t) {
        t->stop();
        t->wait(500);
        delete t;
    }
    addLog(QString("客户端 #%1（%2）断开连接").arg(id).arg(name));

    QJsonObject msg;
    msg["type"] = "user_leave";
    msg["name"] = name;
    msg["users"] = QJsonArray::fromStringList(onlineUsers());
    broadcast(QJsonDocument(msg).toJson(QJsonDocument::Compact));
    emit usersChanged(onlineUsers());
}

void ServerCore::broadcast(const QByteArray &msg)
{
    QMutexLocker locker(&m_mutex);
    QList<ClientThread *> list = m_clients.values();
    locker.unlock();
    for (ClientThread *t : list)
        t->sendMessage(msg);
}

void ServerCore::sendTo(int id, const QByteArray &msg)
{
    QMutexLocker locker(&m_mutex);
    ClientThread *t = m_clients.value(id, nullptr);
    locker.unlock();
    if (t)
        t->sendMessage(msg);
}

int ServerCore::findIdByName(const QString &name) const
{
    QMutexLocker locker(&m_mutex);
    return m_names.key(name, -1);
}

QStringList ServerCore::onlineUsers() const
{
    QMutexLocker locker(&m_mutex);
    return m_names.values();
}

void ServerCore::addLog(const QString &text)
{
    emit logMessage(text);
    m_pool.start(new LogTask(text, &m_logSem));
}
'''

FILES["server/mainwindow.h"] = r'''#ifndef MAINWINDOW_H
#define MAINWINDOW_H

#include <QMainWindow>
#include <QStringList>

class ServerCore;
class QListWidget;
class QTextEdit;
class QLabel;
class QLineEdit;
class QPushButton;
class QGroupBox;

class MainWindow : public QMainWindow
{
    Q_OBJECT
public:
    explicit MainWindow(QWidget *parent = nullptr);

private slots:
    void onStartStop();
    void appendLog(const QString &text);
    void updateUsers(const QStringList &users);
    void onStateChanged(bool running);

private:
    ServerCore *m_core;
    QLineEdit *m_portEdit;
    QPushButton *m_startBtn;
    QLabel *m_status;
    QGroupBox *m_userGroup;
    QListWidget *m_userList;
    QTextEdit *m_log;
};

#endif // MAINWINDOW_H
'''

FILES["server/mainwindow.cpp"] = r'''#include "mainwindow.h"
#include "servercore.h"
#include <QWidget>
#include <QVBoxLayout>
#include <QHBoxLayout>
#include <QGroupBox>
#include <QListWidget>
#include <QTextEdit>
#include <QLabel>
#include <QLineEdit>
#include <QPushButton>
#include <QMessageBox>
#include <QDateTime>

MainWindow::MainWindow(QWidget *parent) : QMainWindow(parent)
{
    setWindowTitle("多线程聊天室 - 服务器（罗汝佳 2024414290424）");
    resize(780, 580);

    QWidget *central = new QWidget(this);
    setCentralWidget(central);
    QVBoxLayout *root = new QVBoxLayout(central);

    QGroupBox *ctrl = new QGroupBox("服务器控制", central);
    QHBoxLayout *cl = new QHBoxLayout(ctrl);
    cl->addWidget(new QLabel("监听端口：", ctrl));
    m_portEdit = new QLineEdit("8080", ctrl);
    m_portEdit->setMaximumWidth(100);
    cl->addWidget(m_portEdit);
    m_startBtn = new QPushButton("启动服务器", ctrl);
    cl->addWidget(m_startBtn);
    m_status = new QLabel("状态：未启动", ctrl);
    cl->addWidget(m_status);
    cl->addStretch();
    root->addWidget(ctrl);

    QHBoxLayout *mid = new QHBoxLayout();
    m_userGroup = new QGroupBox("在线用户（0）", central);
    QVBoxLayout *ul = new QVBoxLayout(m_userGroup);
    m_userList = new QListWidget(m_userGroup);
    ul->addWidget(m_userList);
    mid->addWidget(m_userGroup, 1);

    QGroupBox *lg = new QGroupBox("服务器日志", central);
    QVBoxLayout *ll = new QVBoxLayout(lg);
    m_log = new QTextEdit(lg);
    m_log->setReadOnly(true);
    ll->addWidget(m_log);
    mid->addWidget(lg, 3);
    root->addLayout(mid);

    QLabel *info = new QLabel("开发者：罗汝佳   学号：2024414290424   班级：24软件工程4班", central);
    root->addWidget(info);

    m_core = new ServerCore(this);
    connect(m_startBtn, &QPushButton::clicked, this, &MainWindow::onStartStop);
    connect(m_core, &ServerCore::logMessage, this, &MainWindow::appendLog);
    connect(m_core, &ServerCore::usersChanged, this, &MainWindow::updateUsers);
    connect(m_core, &ServerCore::serverStateChanged, this, &MainWindow::onStateChanged);
    appendLog("服务器就绪，点击“启动服务器”开始监听。");
}

void MainWindow::onStartStop()
{
    if (m_core->isListening()) {
        m_core->stopServer();
        m_startBtn->setText("启动服务器");
    } else {
        bool ok = false;
        quint16 port = m_portEdit->text().toUShort(&ok);
        if (!ok || port == 0) {
            QMessageBox::warning(this, "参数错误", "请输入 1-65535 之间的端口号。");
            return;
        }
        QString err;
        if (!m_core->startServer(port, &err)) {
            QMessageBox::critical(this, "启动失败", "服务器启动失败：" + err);
        } else {
            m_startBtn->setText("停止服务器");
        }
    }
}

void MainWindow::appendLog(const QString &text)
{
    m_log->append(QDateTime::currentDateTime().toString("hh:mm:ss") + "  " + text);
}

void MainWindow::updateUsers(const QStringList &users)
{
    m_userList->clear();
    m_userList->addItems(users);
    m_userGroup->setTitle(QString("在线用户（%1）").arg(users.size()));
}

void MainWindow::onStateChanged(bool running)
{
    m_status->setText(running ? "状态：运行中" : "状态：未启动/已停止");
    m_status->setStyleSheet(running ? "color: green;" : "color: red;");
}
'''

FILES["client/client.pro"] = r'''QT += core gui network widgets
greaterThan(QT_MAJOR_VERSION, 4): QT += widgets
CONFIG += c++17
TARGET = ChatClient
TEMPLATE = app
SOURCES += main.cpp mainwindow.cpp
HEADERS += mainwindow.h
'''

FILES["client/main.cpp"] = r'''#include "mainwindow.h"
#include <QApplication>

int main(int argc, char *argv[])
{
    QApplication a(argc, argv);
    a.setApplicationName("ChatClient");
    MainWindow w;
    w.show();
    return a.exec();
}
'''

FILES["client/mainwindow.h"] = r'''#ifndef MAINWINDOW_H
#define MAINWINDOW_H

#include <QMainWindow>
#include <QByteArray>

class QTcpSocket;
class QTextEdit;
class QListWidget;
class QLineEdit;
class QPushButton;
class QComboBox;
class QLabel;
class QAbstractSocket;

class MainWindow : public QMainWindow
{
    Q_OBJECT
public:
    explicit MainWindow(QWidget *parent = nullptr);

private slots:
    void onConnect();
    void onSend();
    void onReadyRead();
    void onConnected();
    void onDisconnected();
    void onSocketError(QAbstractSocket::SocketError e);

private:
    void appendChat(const QString &text, const QString &color = "#000000");
    void handleJson(const QByteArray &data);

    QTcpSocket *m_socket;
    QByteArray m_buffer;
    QString m_name;
    QLineEdit *m_hostEdit;
    QLineEdit *m_portEdit;
    QLineEdit *m_nameEdit;
    QPushButton *m_connBtn;
    QTextEdit *m_chat;
    QListWidget *m_users;
    QComboBox *m_target;
    QLineEdit *m_input;
    QLabel *m_status;
};

#endif // MAINWINDOW_H
'''

FILES["client/mainwindow.cpp"] = r'''#include "mainwindow.h"
#include <QTcpSocket>
#include <QHostAddress>
#include <QAbstractSocket>
#include <QJsonDocument>
#include <QJsonObject>
#include <QJsonArray>
#include <QWidget>
#include <QVBoxLayout>
#include <QHBoxLayout>
#include <QGroupBox>
#include <QTextEdit>
#include <QListWidget>
#include <QLineEdit>
#include <QPushButton>
#include <QComboBox>
#include <QLabel>
#include <QMessageBox>
#include <QDateTime>

MainWindow::MainWindow(QWidget *parent) : QMainWindow(parent)
{
    setWindowTitle("多线程聊天室 - 客户端（罗汝佳 2024414290424）");
    resize(840, 620);

    QWidget *central = new QWidget(this);
    setCentralWidget(central);
    QVBoxLayout *root = new QVBoxLayout(central);

    QGroupBox *conn = new QGroupBox("连接设置", central);
    QHBoxLayout *cl = new QHBoxLayout(conn);
    cl->addWidget(new QLabel("服务器：", conn));
    m_hostEdit = new QLineEdit("127.0.0.1", conn);
    m_hostEdit->setMaximumWidth(120);
    cl->addWidget(m_hostEdit);
    cl->addWidget(new QLabel("端口：", conn));
    m_portEdit = new QLineEdit("8080", conn);
    m_portEdit->setMaximumWidth(70);
    cl->addWidget(m_portEdit);
    cl->addWidget(new QLabel("昵称：", conn));
    m_nameEdit = new QLineEdit("罗汝佳", conn);
    m_nameEdit->setMaximumWidth(110);
    cl->addWidget(m_nameEdit);
    m_connBtn = new QPushButton("连接", conn);
    cl->addWidget(m_connBtn);
    m_status = new QLabel("未连接", conn);
    cl->addWidget(m_status);
    cl->addStretch();
    root->addWidget(conn);

    QHBoxLayout *mid = new QHBoxLayout();
    QGroupBox *cg = new QGroupBox("聊天记录", central);
    QVBoxLayout *ctl = new QVBoxLayout(cg);
    m_chat = new QTextEdit(cg);
    m_chat->setReadOnly(true);
    ctl->addWidget(m_chat);
    mid->addWidget(cg, 3);

    QGroupBox *ug = new QGroupBox("在线用户（选择后私聊）", central);
    QVBoxLayout *ul = new QVBoxLayout(ug);
    m_users = new QListWidget(ug);
    ul->addWidget(m_users);
    mid->addWidget(ug, 1);
    root->addLayout(mid);

    QHBoxLayout *bottom = new QHBoxLayout();
    m_target = new QComboBox(central);
    m_target->addItem("所有人（广播）");
    bottom->addWidget(m_target);
    m_input = new QLineEdit(central);
    m_input->setPlaceholderText("输入消息，按回车发送");
    bottom->addWidget(m_input, 1);
    QPushButton *send = new QPushButton("发送", central);
    bottom->addWidget(send);
    root->addLayout(bottom);

    QLabel *info = new QLabel("开发者：罗汝佳   学号：2024414290424   班级：24软件工程4班", central);
    root->addWidget(info);

    m_socket = new QTcpSocket(this);
    connect(m_connBtn, &QPushButton::clicked, this, &MainWindow::onConnect);
    connect(send, &QPushButton::clicked, this, &MainWindow::onSend);
    connect(m_input, &QLineEdit::returnPressed, this, &MainWindow::onSend);
    connect(m_socket, &QTcpSocket::readyRead, this, &MainWindow::onReadyRead);
    connect(m_socket, &QTcpSocket::connected, this, &MainWindow::onConnected);
    connect(m_socket, &QTcpSocket::disconnected, this, &MainWindow::onDisconnected);
    connect(m_socket, &QTcpSocket::errorOccurred, this, &MainWindow::onSocketError);

    appendChat("系统：填写昵称后点击“连接”加入聊天室。", "#888888");
}

void MainWindow::onConnect()
{
    if (m_socket->state() == QAbstractSocket::ConnectedState) {
        m_socket->disconnectFromHost();
        return;
    }
    m_name = m_nameEdit->text().trimmed();
    if (m_name.isEmpty()) {
        QMessageBox::warning(this, "提示", "请先输入昵称。");
        return;
    }
    bool ok = false;
    quint16 port = m_portEdit->text().toUShort(&ok);
    if (!ok || port == 0) {
        QMessageBox::warning(this, "参数错误", "端口必须是 1-65535。");
        return;
    }
    m_socket->abort();
    m_status->setText("正在连接…");
    m_socket->connectToHost(QHostAddress(m_hostEdit->text().trimmed()), port);
}

void MainWindow::onConnected()
{
    m_status->setText("已连接");
    m_status->setStyleSheet("color: green;");
    m_connBtn->setText("断开");
    appendChat("系统：已连接服务器，正在登录…", "#008800");

    QJsonObject obj;
    obj["type"] = "login";
    obj["name"] = m_name;
    m_socket->write(QJsonDocument(obj).toJson(QJsonDocument::Compact) + "\n");
    m_socket->flush();
}

void MainWindow::onDisconnected()
{
    m_status->setText("已断开");
    m_status->setStyleSheet("color: red;");
    m_connBtn->setText("连接");
    appendChat("系统：与服务器的连接已断开。", "#cc0000");
    m_users->clear();
    m_target->clear();
    m_target->addItem("所有人（广播）");
}

void MainWindow::onSocketError(QAbstractSocket::SocketError e)
{
    Q_UNUSED(e);
    QMessageBox::warning(this, "连接错误", "网络错误：" + m_socket->errorString());
    m_status->setText("连接失败");
    m_status->setStyleSheet("color: red;");
}

void MainWindow::onReadyRead()
{
    m_buffer.append(m_socket->readAll());
    int idx;
    while ((idx = m_buffer.indexOf('\n')) >= 0) {
        QByteArray line = m_buffer.left(idx);
        m_buffer.remove(0, idx + 1);
        if (!line.isEmpty())
            handleJson(line);
    }
}

void MainWindow::handleJson(const QByteArray &data)
{
    QJsonParseError pe;
    QJsonDocument doc = QJsonDocument::fromJson(data, &pe);
    if (pe.error != QJsonParseError::NoError || !doc.isObject())
        return;

    QJsonObject obj = doc.object();
    const QString type = obj.value("type").toString();

    if (type == "login_ack") {
        m_name = obj.value("name").toString();
        setWindowTitle(QString("多线程聊天室 - %1（罗汝佳 2024414290424）").arg(m_name));
        appendChat("系统：登录成功，你的昵称是 " + m_name, "#008800");
    } else if (type == "chat") {
        appendChat(QString("[%1] %2").arg(obj.value("from").toString(),
                                          obj.value("text").toString()));
    } else if (type == "private") {
        appendChat(QString("[私聊] %1：%2").arg(obj.value("from").toString(),
                                               obj.value("text").toString()), "#cc6600");
    } else if (type == "system") {
        appendChat("系统：" + obj.value("text").toString(), "#cc0000");
    } else if (type == "user_join") {
        appendChat("系统：" + obj.value("name").toString() + " 加入了聊天室", "#888888");
    } else if (type == "user_leave") {
        appendChat("系统：" + obj.value("name").toString() + " 离开了聊天室", "#888888");
    }

    if (obj.contains("users")) {
        QStringList users;
        QJsonArray arr = obj.value("users").toArray();
        for (const QJsonValue &v : arr)
            users << v.toString();
        m_users->clear();
        m_users->addItems(users);

        const QString cur = m_target->currentText();
        m_target->clear();
        m_target->addItem("所有人（广播）");
        m_target->addItems(users);
        const int i = m_target->findText(cur);
        if (i >= 0)
            m_target->setCurrentIndex(i);
    }
}

void MainWindow::onSend()
{
    const QString text = m_input->text().trimmed();
    if (text.isEmpty())
        return;
    if (m_socket->state() != QAbstractSocket::ConnectedState) {
        QMessageBox::warning(this, "未连接", "请先连接服务器。");
        return;
    }

    QJsonObject obj;
    const QString to = m_target->currentText();
    if (to == "所有人（广播）") {
        obj["type"] = "broadcast";
    } else {
        obj["type"] = "private";
        obj["to"] = to;
    }
    obj["text"] = text;
    m_socket->write(QJsonDocument(obj).toJson(QJsonDocument::Compact) + "\n");
    m_socket->flush();

    appendChat("我：" + text, "#0000cc");
    m_input->clear();
}

void MainWindow::appendChat(const QString &text, const QString &color)
{
    const QString html = QString("<font color='%1'>%2</font>")
                             .arg(color, text.toHtmlEscaped());
    m_chat->append(QDateTime::currentDateTime().toString("hh:mm:ss") + " " + html);
}
'''

for rel, content in FILES.items():
    path = os.path.join(BASE, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print("written:", rel, len(content), "chars")

print("TOTAL", len(FILES), "files")
