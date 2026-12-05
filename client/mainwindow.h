#ifndef MAINWINDOW_H
#define MAINWINDOW_H

#include <QMainWindow>
#include <QByteArray>
#include <QAbstractSocket>

class QTcpSocket;
class QTextEdit;
class QListWidget;
class QLineEdit;
class QPushButton;
class QComboBox;
class QLabel;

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
