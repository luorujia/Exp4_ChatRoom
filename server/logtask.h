#ifndef LOGTASK_H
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
