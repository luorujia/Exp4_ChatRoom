#include "mainwindow.h"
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
    m_portEdit = new QLineEdit("8088", conn);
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
