#ifndef MAINWINDOW_H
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
