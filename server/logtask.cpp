#include "logtask.h"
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
