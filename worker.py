"""Finite network jobs, outside the UI thread."""
from language import tr
import threading
from qt import QThread, Signal
import locate
from tunnel import Client, Unavailable, RestoreError, directory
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
        self.client=getattr(parent,'tunnel',None) or Client()
        self.before=self.after=None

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
        if self.task=='locate':
            try:
                return locate.lookup()
            except Exception:
                raise Unavailable(tr('Location unavailable. Enter a city or coordinates.',
                                     'Не удалось определить регион. Введи город или координаты.')) from None
        if self.task=='current':
            row=self.series(network.resolve(),tr('Current network', 'Текущая сеть'))
            self.rows.append(row)
            return tr('Done', 'Готово') if row.ok else tr('Too few replies from Hypixel. Check your connection.', 'Мало ответов от Hypixel. Проверь подключение.')
        client=self.client
        if self.task=='disconnect':
            client.restore()
            return tr('VPN disconnected.', 'VPN отключён.')
        client.check()
        if self.task=='list':
            return directory()
        if not self.nodes:
            raise Unavailable(tr('Select a relay.', 'Выбери узел.'))
        addresses=network.destinations()
        ip=addresses[0]
        if self.task=='connect':
            node=self.nodes[0]
            self.progress.emit(tr('Checking Hypixel…','Проверяю Hypixel…'))
            self.before=network.probe(ip)
            self.wait_or_cancel()
            self.progress.emit(tr('Connecting · ','Подключение · ')+node.nickname)
            client.connect(node,addresses)
            try:
                self.wait_or_cancel()
                self.after=network.probe(ip)
                if self.after['pong'] is None:
                    self.wait_or_cancel(1)
                    self.after=network.probe(ip)
                self.wait_or_cancel()
                if self.after['pong'] is None or self.after['source']==self.before['source']:
                    raise Unavailable(tr('Hypixel route not confirmed. Try another relay.',
                                         'Маршрут до Hypixel не подтверждён. Выбери другой узел.'))
                client.check(node)
                self.wait_or_cancel()
            except BaseException:
                client.restore()
                raise
            old,new=self.before['pong'],self.after['pong']
            if old is None:
                return tr(f'Connected · Hypixel {new:.0f} ms',f'Подключено · Hypixel {new:.0f} мс')
            info=tr(f'Quick test · {old:.0f} → {new:.0f} ms', f'Быстрый замер · {old:.0f} → {new:.0f} мс')
            if new>=old:
                info+=tr(' · Direct was as fast or faster.', ' · Напрямую было не хуже.')
            return info
        base=self.series(ip,tr('Direct', 'Напрямую'))
        self.rows.append(base)
        client.check()
        if not base.ok:
            return tr('Too few direct replies. VPN was left off.', 'Не хватает прямых ответов. VPN не включался.')
        for node in self.nodes:
            self.wait_or_cancel(INTERVAL)
            self.progress.emit(tr('Connecting · ', 'Подключение · ')+node.city)
            try:
                with client.temporary(node,addresses):
                    row=self.series(ip,str(node),node)
                    client.check(node)
                    self.rows.append(row)
            except Unavailable:
                self.progress.emit(tr('Node unavailable · ', 'Узел недоступен · ')+node.city)
            client.check()
        self.wait_or_cancel(INTERVAL)
        tail=self.series(ip,tr('Control', 'Контроль'))
        client.check()
        self.rows.append(tail)
        return compare(self.rows)[1] if len(self.rows)>2 else tr('No VPN node confirmed a connection.', 'Ни один VPN-узел не подтвердил подключение.')

    def run(self):
        try:
            self.outcome.emit((True,self.perform()))
        except Cancelled:
            self.outcome.emit((False,tr('Test cancelled.', 'Проверка остановлена.')))
        except (Unavailable,RestoreError) as e:
            self.outcome.emit((False,str(e)))
        except OSError:
            self.outcome.emit((False,tr('Could not reach Hypixel. Check DNS and your connection.', 'Не удалось связаться с Hypixel. Проверь DNS и подключение.')))
        except Exception as e:
            self.outcome.emit((False,tr('Error ', 'Ошибка ')+type(e).__name__+tr('. Check VPN status.', '. Проверь состояние VPN.')))
