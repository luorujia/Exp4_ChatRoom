#ifndef CLIENTTHREAD_H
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
