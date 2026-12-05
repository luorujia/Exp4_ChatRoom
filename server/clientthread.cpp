#include "clientthread.h"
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
