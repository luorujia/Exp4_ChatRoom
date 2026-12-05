#ifndef SERVERCORE_H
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
