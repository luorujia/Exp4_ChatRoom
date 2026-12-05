#include "mainwindow.h"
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
    m_portEdit = new QLineEdit("8088", ctrl);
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
