"""Common desktop controls."""
from qt import *


def label(text,name=''):
    q=QLabel(text)
    q.setTextFormat(Qt.PlainText)
    q.setObjectName(name)
    return q


def button(text,fn,style='',height=43):
    q=QPushButton(text)
    q.setObjectName(style)
    q.setFixedHeight(height)
    q.setCursor(Qt.PointingHandCursor)
    q.clicked.connect(lambda _:fn())
    return q


def layout(parent,padding=0,gap=10,h=False):
    box=(QHBoxLayout if h else QVBoxLayout)(parent)
    box.setContentsMargins(padding,padding,padding,padding)
    box.setSpacing(gap)
    return box


def row(box):
    bar=QWidget()
    box.addWidget(bar)
    return layout(bar,0,9,True)


def line(box):
    bar=QFrame();bar.setObjectName('rule');bar.setFixedHeight(1)
    box.addWidget(bar)
