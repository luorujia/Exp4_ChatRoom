QT += core gui network widgets
greaterThan(QT_MAJOR_VERSION, 4): QT += widgets
CONFIG += c++17
TARGET = ChatServer
TEMPLATE = app
SOURCES += main.cpp mainwindow.cpp servercore.cpp clientthread.cpp logtask.cpp
HEADERS += mainwindow.h servercore.h clientthread.h logtask.h
