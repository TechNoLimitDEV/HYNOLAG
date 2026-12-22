"""Finite network jobs, outside the UI thread."""
import threading
from qt import QThread, Signal
from geography import COORDS
from windscribe import Client, Unavailable, RestoreError, candidates
from routes import Series, COUNT, INTERVAL, compare
import network


class Cancelled(Exception):
    pass


class Job(QThread):
    progress=Signal(str)
    outcome=Signal(object)

    def __init__(self,task,nodes=(),parent=None):
        super().__init__(parent)
        self.task,self.nodes=task,nodes
        self.stop=threading.Event()
        self.rows=[]

    def wait_or_cancel(self,seconds=0):
        if self.stop.wait(seconds):
            raise Cancelled

    def series(self,ip,label,node=None):
        samples=[]
        for i in range(COUNT):
            self.wait_or_cancel(INTERVAL if i else 0)
            self.progress.emit(f'{label}   ·   {i+1} / {COUNT}')
            samples.append(network.probe(ip))
        item=Series(label,samples,node)
        return item

    def perform(self):
        if self.task=='current':
            row=self.series(network.resolve(),'Текущая сеть')
            self.rows.append(row)
            return 'Готово' if row.ok else 'Мало ответов от Hypixel. Проверь подключение.'
        client=Client()
        if self.task=='disconnect':
            client.check(self.nodes[0])
            client.restore()
            return 'Запрос на отключение выполнен.'
        client.check()
        available=candidates(client.call('locations'))
        if not available:
            raise Unavailable('Нет доступных узлов. Проверь тариф и версию Windscribe.')
        if self.task=='list':
            return available
        if not self.nodes or any(n not in available for n in self.nodes):
            raise Unavailable('Доступные узлы изменились. Обнови список.')
        if self.task=='connect':
            self.wait_or_cancel()
            try:
                client.connect(self.nodes[0])
                self.wait_or_cancel()
            except BaseException:
                client.restore()
                raise
            return 'Подключение подтверждено в Windscribe.'
        ip=network.resolve()
        base=self.series(ip,'Напрямую')
        self.rows.append(base)
        client.check()
        if not base.ok:
            return 'Не хватает прямых ответов. VPN не включался.'
        for node in self.nodes:
            self.wait_or_cancel(INTERVAL)
            self.progress.emit('Подключение · '+node.city)
            try:
                with client.temporary(node):
                    row=self.series(ip,str(node),node)
                    client.check(node)
                    self.rows.append(row)
            except Unavailable:
                self.progress.emit('Узел недоступен · '+node.city)
            client.check()
        self.wait_or_cancel(INTERVAL)
        tail=self.series(ip,'Контроль')
        client.check()
        self.rows.append(tail)
        return compare(self.rows)[1] if len(self.rows)>2 else 'Ни один VPN-узел не подтвердил подключение.'

    def run(self):
        try:
            self.outcome.emit((True,self.perform()))
        except Cancelled:
            self.outcome.emit((False,'Проверка остановлена.'))
        except (Unavailable,RestoreError) as e:
            self.outcome.emit((False,str(e)))
        except OSError:
            self.outcome.emit((False,'Не удалось связаться с Hypixel. Проверь DNS и подключение.'))
        except Exception as e:
            self.outcome.emit((False,'Ошибка '+type(e).__name__+'. Проверь состояние VPN.'))
