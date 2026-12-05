#include "servercore.h"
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
