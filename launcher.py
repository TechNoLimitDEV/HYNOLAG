"""HYNOLAG desktop launcher. Manual geographic search is local."""
import language
from language import tr
import sys
import threading
import sqlite3
from account_ui import AccountDialog
from profiles import Profiles, ProfileError
from network import HOST
from play import PlayDialog
import queue
import updates
from version import VERSION
from pathlib import Path
from qt import *
from widgets import button, label, layout, line, row
from geography import Index, COUNTRY, REFERENCE, ordered, by_ping, estimate
from globe import Globe, mark, MINT, font
from worker import Job
from routes import save, compare as compare_results
from tunnel import Client, DIRECTORY


STYLE="""
QMessageBox{background:#12172b}
QWidget{background:transparent;color:#f5f6ff;font-size:14px}
#window{background:#090d1d}
#header{background:#101427;border-bottom:1px solid #252b45}
#left{background:#12172b;border-right:1px solid #2a2f49}
#tag{background:#242343;color:#beb6ff;border-radius:6px;padding:4px 8px;font-size:11px;font-weight:bold}
#heading{font-size:26px;font-weight:bold}
#brand{font-weight:bold;font-size:20px;letter-spacing:2px}
#small{color:#a5afcc;font-size:13px}
#section{color:#919cbd;letter-spacing:1.4px;font-weight:bold;font-size:11px}
#green{color:#64f4d0;font-size:13px;font-weight:bold}
#metric{font-size:24px;font-weight:bold}
#tray{border:1px solid #2c3554;background:#141a32;border-radius:16px}
#rule{background:#303652}
QLineEdit{background:#0b1021;border:1px solid #444d71;padding:0 12px;border-radius:11px;selection-background-color:#7555f4}
QLineEdit:focus{border:1px solid #9a8bff}
QListWidget{outline:none;border:none;background:transparent}
QListWidget::item{border-radius:11px;margin:2px 0;padding:0 5px}
QListWidget::item:hover{background:#1b223b}
QListWidget::item:selected{background:#28274f;border:1px solid #6960c0}
QPushButton{border:none;background:#242b48;color:#e8ebff;font-weight:600;border-radius:10px;padding:0 15px}
QMessageBox QPushButton{min-height:32px}
QPushButton:hover{background:#353f61}
QPushButton:pressed{background:#192139}
QPushButton:disabled{color:#7a85a7;background:#1f263d}
QPushButton#primary{background:#775afa;color:white;font-size:15px;font-weight:bold}
QPushButton#primary:hover{background:#8c73ff}
QPushButton#primary:disabled{background:#383658;color:#9298b6}
QPushButton#flat{background:transparent;color:#c1c6e0;padding:0 4px;font-size:13px}
QPushButton#flat:hover{color:white;background:#202842}
QScrollBar:vertical{width:5px;background:transparent}
QScrollBar::handle:vertical{background:#394261;border-radius:2px;min-height:28px}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0}
"""
COUNTRIES={'RU':'Россия','GB':'Великобритания','JP':'Япония','CA':'Канада','US':'США','BR':'Бразилия',
           'AU':'Австралия','KE':'Кения','AQ':'Антарктида','SG':'Сингапур','FR':'Франция','DE':'Германия',
           'KZ':'Казахстан','UA':'Украина','IN':'Индия','FI':'Финляндия','PL':'Польша'}
EN_COUNTRIES=dict(zip(COUNTRIES,'Russia|United Kingdom|Japan|Canada|United States|Brazil|Australia|Kenya|Antarctica|Singapore|France|Germany|Kazakhstan|Ukraine|India|Finland|Poland'.split('|')))
EN_TYPES={'city':'city','country':'country / territory','region':'region','point':'coordinates'}
TYPES={'city':'город','country':'страна / территория','region':'регион','point':'координаты'}


def item(listing,code,title,sub,trail):
    view=QWidget()
    b=layout(view,0,12,True)
    b.setContentsMargins(8,3,10,3)
    badge=label(code,'tag');badge.setAlignment(Qt.AlignCenter);badge.setFixedSize(40,31)
    b.addWidget(badge)
    text=QWidget();v=layout(text,0,1)
    t=label(title); t.setStyleSheet('font-weight:600')
    limit=174 if trail else 228
    t.setText(t.fontMetrics().elidedText(title,Qt.ElideRight,limit))
    v.addWidget(t)
    info=label(sub,'small')
    info.setText(info.fontMetrics().elidedText(sub,Qt.ElideRight,limit))
    v.addWidget(info)
    b.addWidget(text,1)
    if trail:b.addWidget(label(trail,'green'))
    entry=QListWidgetItem()
    entry.setSizeHint(QSize(0,60))
    entry.setToolTip(title+' · '+sub+'  '+trail)
    listing.addItem(entry)
    listing.setItemWidget(entry,view)


def listing():
    obj=QListWidget()
    obj.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
    obj.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    return obj


class Launcher(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('HYNOLAG   ·   High No Lag')
        self.setWindowIcon(QIcon(mark(128)))
        self.setObjectName('window')
        self.setStyleSheet(STYLE)
        self.index=Index()
        self.prism=('','')
        self.store=Profiles()
        self.session=None
        self.pinned=None
        self.distance_sort=False
        self.baseline=None
        self.measured={}
        self.best=None
        self.job=None
        self.connected=None
        self.tunnel=Client()
        self.closing=False
        self.results=[]
        self.live=False
        self.nodes=list(REFERENCE)
        self.setMinimumSize(980,670)
        screen=QApplication.primaryScreen().availableGeometry()
        self.resize(min(1190,screen.width()-24),min(768,screen.height()-48))
        self.outer=layout(self,0,0)
        self.build_ui()
        self.messages=queue.SimpleQueue()
        self.downloader=None
        if getattr(sys,'frozen',False) and '--smoke' not in sys.argv:
            self.periodic=QTimer(self)
            self.periodic.timeout.connect(self.check_updates)
            self.periodic.start(6*3600*1000)
            self.reader=QTimer(self)
            self.reader.timeout.connect(self.read_status)
            self.reader.start(700)
            QTimer.singleShot(1000,self.check_updates)

    def profile(self):
        if self.job or self.connected:
            return
        while True:
            dialog=AccountDialog(self,self.store,self.session)
            dialog.exec()
            user=dialog.session
            logout=dialog.logout
            dialog.deleteLater()
            if logout:
                self.session=None
                self.prism=('','')
                self.pinned=None
                self.nodes=list(REFERENCE)
                self.live=False
                self.results=[]
                self.choices=[]
                self.servers.clear()
                self.clear_metrics()
                self.profile_button.setText(tr('Profile','Профиль'))
                self.profile_button.setToolTip('')
                self.title.clear()
                self.query.clear()
                self.timer.stop()
                self.search_changed()
                self.place_page()
                continue
            if user is None:
                self.close()
                return
            first=self.session is None
            self.session=user
            self.set_profile_text()
            if first and user.place:
                self.fill_place(user.place)
                self.advance()
            return

    def set_profile_text(self):
        if self.session:
            nick=self.session.nick
            self.profile_button.setText(self.profile_button.fontMetrics().elidedText(nick,Qt.ElideRight,100))
            self.profile_button.setToolTip(tr('Profile and 2FA', 'Профиль и 2FA')+' · '+nick)

    def locate(self):
        if self.ask(tr('Find your approximate region by public IP? FreeIPAPI will see your IP address. A VPN may show its exit city. No profile details are sent.',
                       'Определить примерный регион по внешнему IP? Сервис FreeIPAPI увидит твой IP. При включённом VPN может определиться город узла. Данные профиля не отправляются.')):
            self.launch('locate')

    def fill_place(self,place):
        self.pinned=place
        self.query.setText(place.title)
        self.timer.stop()
        self.search_changed()
        self.query.selectAll()
        self.query.setFocus()

    def copy_address(self):
        QApplication.clipboard().setText(HOST)
        self.note.setText(tr('Address copied. In Minecraft Java open Multiplayer → Direct Connection and paste it.',
                             'Адрес скопирован. В Minecraft Java открой «Сетевая игра» → «Прямое подключение» и вставь адрес.'))

    def switch_language(self):
        if self.job or self.connected:return
        pinned=self.pinned
        query=self.query.text()
        self.timer.stop()
        place=self.places.currentRow()
        node=self.servers.currentRow()
        page=self.stack.currentIndex()
        rows=self.results
        history=self.baseline,self.measured,self.best
        saved=language.choose(tr('ru','en'))
        old=self.panel
        self.outer.removeWidget(old)
        old.hide()
        old.deleteLater()
        self.build_ui()
        self.pinned=pinned
        self.query.setText(pinned.title if pinned else query)
        self.timer.stop()
        self.search_changed()
        if 0<=place<len(self.found):
            self.places.setCurrentRow(place)
        if page and self.found:
            self.advance(save_place=False)
            self.baseline,self.measured,self.best=history
            self.relist()
            if 0<=node<len(self.choices):self.servers.setCurrentRow(node)
            self.results=rows
            self.csv.setEnabled(bool(rows))
            if rows and rows[0].times:
                self.metrics[3].setText(f'{rows[0].median:.0f} '+tr('ms','мс'))
        if not saved:self.note.setText(tr('Language changed for this session only.', 'Язык изменён только для этого сеанса.'))

    def build_ui(self):
        self.panel=QWidget()
        self.outer.addWidget(self.panel)
        root=layout(self.panel,0,0)
        head=QWidget();head.setObjectName('header');head.setFixedHeight(72)
        bar=layout(head,0,13,True);bar.setContentsMargins(27,0,28,0)
        logo=QLabel();logo.setPixmap(mark(38));bar.addWidget(logo)
        bar.addWidget(label('HYNOLAG','brand'));beta=label('v'+VERSION,'tag');beta.setFixedHeight(24);bar.addWidget(beta)
        bar.addStretch()
        self.update_note=label('','small')
        bar.addWidget(self.update_note)
        bar.addSpacing(10)
        self.address=button(HOST+'   ⧉',self.copy_address,'flat',34)
        self.address.setToolTip(tr('Copy Minecraft Java address','Скопировать адрес для Minecraft Java'))
        bar.addWidget(self.address)
        self.profile_button=button(tr('Profile','Профиль'),self.profile,'',34)
        self.set_profile_text()
        bar.addWidget(self.profile_button)
        self.language_button=button(tr('Русский','English'),self.switch_language,'',34)
        bar.addWidget(self.language_button)
        bar.addWidget(button(tr('Help', 'Справка'),self.help,'',34))
        root.addWidget(head)
        body=QWidget();root.addWidget(body,1)
        main=layout(body,0,0,True)
        left=QWidget();left.setFixedWidth(382);left.setObjectName('left')
        main.addWidget(left)
        sidebar=layout(left,23,11)
        self.stack=QStackedWidget()
        sidebar.addWidget(self.stack,1)
        self.build_places()
        self.build_nodes()
        line(sidebar)
        self.note=label('','small');self.note.setWordWrap(True)
        self.note.setMinimumHeight(36)
        sidebar.addWidget(self.note)
        self.stop=button(tr('Stop', 'Остановить'),self.cancel);self.stop.hide();sidebar.addWidget(self.stop)
        right=QWidget();main.addWidget(right,1)
        v=layout(right,0,0)
        top=row(v);top.setContentsMargins(24,18,24,0)
        top.addWidget(label(tr('ROUTE', 'МАРШРУТ'),'section'));top.addStretch()
        self.status=label(tr('●  Preview', '●  Предпросмотр'),'green')
        top.addWidget(self.status)
        self.play_button=button(tr('Play on Hypixel', 'Играть на Hypixel'),self.open_game,'',34)
        top.addWidget(self.play_button)
        self.globe=Globe()
        v.addWidget(self.globe,1)
        bottom=QWidget();v.addWidget(bottom)
        bottomcol=layout(bottom,0,10);bottomcol.setContentsMargins(24,0,24,18)
        tray=QWidget();tray.setObjectName('tray')
        bottomcol.addWidget(tray)
        metrics=layout(tray,18,12,True)
        self.metrics=[]
        for caption in (tr('Node', 'Узел'),tr('Distance', 'Расстояние'),tr('Est. via VPN', 'Расчёт с VPN'),tr('Network Pong','Pong сети')):
            col=QWidget()
            b=layout(col,0,5)
            b.addWidget(label(caption,'small'))
            value=label('—','metric');value.setMinimumWidth(0)
            value.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Preferred)
            self.metrics.append(value);b.addWidget(value)
            metrics.addWidget(col,1)
        self.caption=label('','small')
        self.caption.setMinimumHeight(36)
        self.caption.setWordWrap(True)
        bottomcol.addWidget(self.caption)
        self.search_changed()
        self.place_page()

    def open_game(self):
        dialog=PlayDialog(self)
        dialog.exec()
        dialog.deleteLater()

    def check_updates(self):
        if self.downloader and self.downloader.is_alive():return
        if self.job or self.connected:
            QTimer.singleShot(15*60*1000,self.check_updates)
            return
        self.downloader=threading.Thread(target=updates.background,args=(self.messages.put,),daemon=False)
        self.downloader.start()

    def read_status(self):
        while not self.messages.empty():
            message=self.messages.get()
            self.update_note.setToolTip(message)
            self.update_note.setText(self.update_note.fontMetrics().elidedText(message,Qt.ElideRight,max(60,self.width()-900)))

    def build_places(self):
        page=QWidget();self.stack.addWidget(page);b=layout(page,0,13)
        b.addWidget(label(tr('STEP 1   /   2', 'ШАГ 1   /   2'),'section'))
        b.addWidget(label(tr('Where do you play?', 'Откуда ты играешь?'),'heading'))
        desc=label(tr('Enter a city, region or coordinates.\nSearch works offline without location access.', 'Укажи город, регион или координаты.\nПоиск работает без доступа к геолокации.'),'small')
        b.addWidget(desc)
        self.query=QLineEdit();self.query.setPlaceholderText(tr('City, region or 55.76, 37.62', 'Город, регион или 55.76, 37.62'))
        self.query.setFixedHeight(46);self.query.setClearButtonEnabled(True)
        b.addWidget(self.query)
        self.where=button(tr('Where am I?', 'Где я?'),self.locate,'',38)
        self.where.setToolTip(tr('Approximate region by IP · FreeIPAPI', 'Примерный регион по IP · FreeIPAPI'))
        b.addWidget(self.where)
        self.query.textEdited.connect(self.unpin)
        self.timer=QTimer(page);self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.search_changed)
        self.query.textChanged.connect(lambda _:self.timer.start(140))
        self.query.returnPressed.connect(self.advance)
        self.scope=label('','section');b.addWidget(self.scope)
        self.places=listing();b.addWidget(self.places,1)
        self.places.currentRowChanged.connect(self.preview)
        self.places.itemDoubleClicked.connect(lambda *_:self.advance())
        self.next=button(tr('Servers', 'Серверы'),self.advance,'primary',49)
        b.addWidget(self.next)

    def build_nodes(self):
        page=QWidget();self.stack.addWidget(page);b=layout(page,0,10)
        nav=row(b)
        self.back=button(tr('←  Region', '←  Регион'),self.place_page,'flat',30);nav.addWidget(self.back);nav.addStretch()
        nav.addWidget(label(tr('SERVERS   /   HYPIXEL', 'СЕРВЕРЫ   /   HYPIXEL'),'section'))
        self.title=label('','heading');b.addWidget(self.title)
        self.routeinfo=label('','small');self.routeinfo.setWordWrap(True);b.addWidget(self.routeinfo)
        r=row(b)
        self.sort_button=button('',self.sort_routes,'flat',28)
        r.addWidget(self.sort_button);r.addStretch()
        self.sync=button(tr('Refresh nodes', 'Обновить узлы'),lambda:self.launch('list'),'flat',28);r.addWidget(self.sync)
        self.servers=listing();b.addWidget(self.servers,1)
        self.servers.currentRowChanged.connect(self.focus_node)
        self.warning=label(tr('Public VPN · Relays can log traffic. Shared IPs may cause account locks. Connect before joining.',
                              'Публичный VPN · Возможны запись трафика и блокировка за общий IP. Включай до входа в игру.'),'small')
        self.warning.setWordWrap(True)
        b.addWidget(self.warning)
        self.connect=button('Connect',self.toggle,'primary',46);b.addWidget(self.connect)
        r=row(b)
        self.direct=button(tr('Test network', 'Замер сети'),lambda:self.launch('current'));r.addWidget(self.direct,1)
        self.run=button(tr('Compare','Сравнить'),self.compare);r.addWidget(self.run,1)
        r=row(b)
        self.provider=button('VPN Gate ↗',lambda:QDesktopServices.openUrl(QUrl(DIRECTORY)),'flat',28);r.addWidget(self.provider);r.addStretch()
        self.csv=button(tr('Save CSV', 'Сохранить CSV'),self.export,'flat',28);r.addWidget(self.csv)
        self.csv.setEnabled(False)

    def clear_metrics(self):
        self.baseline=None
        self.measured={}
        self.best=None
        self.metrics[3].setText('—')
        self.metrics[3].setToolTip('')

    def advance(self,save_place=True):
        if self.timer.isActive():
            self.timer.stop(); self.search_changed()
        if not self.found:return
        self.clear_metrics()
        self.stack.setCurrentIndex(1)
        self.play_button.show()
        self.title.setText(self.title.fontMetrics().elidedText(self.origin.title,Qt.ElideRight,315))
        self.metrics[3].setText('—')
        self.results=[];self.csv.setEnabled(False)
        self.relist()
        self.note.setText(tr('Choose a relay and press Connect.', 'Выбери узел и нажми Connect.'))
        if save_place and self.session and self.session.place!=self.origin:
            try:
                self.store.remember(self.session,self.origin)
            except (ProfileError,sqlite3.Error,OSError,RuntimeError,ValueError):
                self.note.setText(tr('Region selected for this session only.', 'Регион выбран только на время сеанса.'))

        if save_place and self.session:
            self.launch('list')

    def place_page(self):
        self.clear_metrics()
        self.stack.setCurrentIndex(0)
        self.play_button.hide()
        self.note.setText(tr("Can't find your city? Enter coordinates or choose a nearby city.", 'Если города нет в списке, введи координаты или выбери ближайший город.'))
        self.query.setFocus()
        self.metrics[3].setText('—')
        self.preview(self.places.currentRow())

    def unpin(self,*args):
        self.pinned=None

    def search_changed(self):
        if self.pinned and self.query.text()!=self.pinned.title:
            self.pinned=None
        self.found=[self.pinned] if self.pinned else self.index.search(self.query.text())
        self.scope.setText((tr('RESULTS', 'РЕЗУЛЬТАТЫ') if self.found else tr('NO MATCHES', 'НИЧЕГО НЕ НАЙДЕНО')) if self.query.text() else tr('WORLD CITIES', 'ГОРОДА МИРА'))
        self.places.blockSignals(True)
        self.places.clear()
        for p in self.found:
            sub=tr(EN_COUNTRIES,COUNTRIES).get(p.cc,p.cc)+'  ·  '+tr(EN_TYPES,TYPES)[p.kind]
            if p.admin:sub+=' '+p.admin
            item(self.places,p.cc,p.title,sub,'')
        self.places.blockSignals(False)
        self.next.setEnabled(bool(self.found))
        if self.found:self.places.setCurrentRow(0)
        else:
            self.globe.location=None; self.globe.update()
            self.caption.clear()
            for metric in self.metrics:metric.setText('—')

    def preview(self,i):
        if not 0<=i<len(self.found):return
        self.origin=self.found[i]
        self.render_node(by_ping(self.origin,self.nodes)[0])
        self.status.setText(tr('●  Preview', '●  Предпросмотр'))

    def sort_routes(self):
        selected=self.choices[self.servers.currentRow()]
        self.distance_sort=not self.distance_sort
        self.relist(selected)

    def relist(self,selected=None):
        self.choices=(ordered(self.origin,self.nodes) if self.distance_sort else
                      by_ping(self.origin,self.nodes,self.baseline))
        self.sort_button.setText(tr('Distance ↓↑','Расстояние ↓↑') if self.distance_sort else
                                 tr('Est. ping ↓↑','Расчётный пинг ↓↑'))
        self.sort_button.setToolTip(tr('Switch between distance and estimated ping',
                                      'Переключить сортировку по расстоянию и пингу'))
        self.servers.blockSignals(True)
        self.servers.clear()
        source='VPN Gate · SSTP' if self.live else tr('Preview only', 'Справочный список')
        self.routeinfo.setText(f'{source}   ·   {len(self.choices)} '+tr('nodes', 'узл.'))
        for n in self.choices:
            path=estimate(self.origin,n,self.baseline)
            name=n.nickname.split('.')[0]
            sub=name+' · '+str(round(n.mbps))+' Mbps' if name else tr('Country preview','Ориентир по стране')
            trail='≈ '+str(round(path.ms))+tr(' ms',' мс')
            if n in self.measured:
                sub=name+' · Pong '+str(round(self.measured[n]))+tr(' ms',' мс')
            if n==self.best:
                sub='★ '+sub
            item(self.servers,COUNTRY[n.city],n.city,sub,trail)
            if name:
                self.servers.item(self.servers.count()-1).setToolTip(str(n)+' · '+trail)
        self.servers.blockSignals(False)
        self.servers.setCurrentRow(self.choices.index(selected) if selected in self.choices else 0)
        self.run.setEnabled(self.live)
        self.connect.setEnabled(self.live)
        self.connect.setText('Connect')

    def focus_node(self,i):
        if 0<=i<len(self.choices):
            node=self.choices[i]
            self.render_node(node)
            if node==self.best:
                message=tr('★  Retest candidate','★  Проверить повторно')
            elif i==0:
                message=tr('Nearest node','Ближайший узел') if self.distance_sort else tr('Lowest estimate','Самая низкая оценка')
            else:
                message=tr('Selected node','Выбранный узел')
            self.status.setText('●  '+message)

    def render_node(self,n):
        self.globe.focus(self.origin,n.city)
        path=estimate(self.origin,n,self.baseline)
        d=path.first_km
        via=round(path.second_km)
        if n in self.measured:
            ping=round(self.measured[n])
            prefix=tr(f'Pong via this node: {ping} ms. ',f'Pong через узел — {ping} мс. ')
        else:
            prefix=''
        self.caption.setText(prefix+tr(
            f'Estimate to Hypixel via {n.city} · {d:.0f} + {via} km. Chicago is a reference point. Actual routing may differ.',
            f'Оценка до Hypixel через {n.city} · {d:.0f} + {via} км. Чикаго взят для расчёта. Реальный маршрут может отличаться.'))
        for obj,value in zip(self.metrics,[n.city,tr(f'{d:,.0f} km', f'{d:,.0f} км').replace(',',' '),
                                            '≈ '+str(round(path.ms))+tr(' ms',' мс')]):
            obj.setText(value)
            obj.setToolTip(value)
            obj.setStyleSheet('font-size:18px' if len(value)>10 else '')

    def ask(self,text):
        box=QMessageBox(QMessageBox.Question,'HYNOLAG',text,QMessageBox.Yes|QMessageBox.No,self)
        box.setTextFormat(Qt.PlainText)
        box.button(QMessageBox.Yes).setText(tr('Yes','Да'))
        box.button(QMessageBox.No).setText(tr('No','Нет'))
        box.setDefaultButton(QMessageBox.No)
        box.exec()
        return box.clickedButton()==box.button(QMessageBox.Yes)

    def compare(self):
        if not self.live:
            self.launch('list');return
        selected=self.choices[self.servers.currentRow()]
        chosen=[selected]
        for n in by_ping(self.origin,self.nodes,self.baseline):
            if len(chosen)<3 and n.city not in [c.city for c in chosen]:chosen.append(n)
        if self.ask(tr('Test your direct route, then ', 'Проверить сеть напрямую, затем через ')+', '.join(str(n) for n in chosen)+tr(' and then the direct route again?\n\nClose Minecraft. Shared IPs may trigger an account lock. Volunteer relays can log connections to Hypixel. Leave the VPN alone during the test. Allow several minutes.', ' и снова напрямую?\n\nЗакрой Minecraft. Общий IP может вызвать блокировку аккаунта. Волонтёрские узлы могут вести журналы подключений к Hypixel. Не переключай VPN во время теста. Проверка займёт несколько минут.')):
            self.launch('compare',chosen)

    def toggle(self):
        if self.connected:
            self.launch('disconnect',[self.connected]);return
        n=self.choices[self.servers.currentRow()]
        if self.live and n.nickname:
            self.launch('connect',[n])

    def launch(self,task,nodes=()):
        if self.job:return
        if self.downloader and self.downloader.is_alive() and task in ('compare','current'):
            self.note.setText(tr('Wait for the update check to finish so downloads do not affect your results.', 'Дождись завершения проверки обновлений, чтобы загрузка не повлияла на замер.'))
            return
        if task=='connect':
            self.connect.setText(tr('Connecting…','Подключаю…'))
            self.stop.show()
        elif task=='disconnect':
            self.connect.setText(tr('Disconnecting…','Отключаю…'))
        self.job=Job(task,nodes,self)
        self.stack.setEnabled(False)
        self.language_button.setEnabled(False)
        self.profile_button.setEnabled(False)
        self.address.setEnabled(False)
        self.play_button.setEnabled(False)
        self.note.setText(tr('Checking the connection…', 'Проверяю подключение…'))
        if task=='list':
            self.note.setText(tr('Loading VPN Gate relays…','Загружаю узлы VPN Gate…'))
        if task=='locate':
            self.note.setText(tr('Looking up your approximate region…','Определяю примерный регион…'))
        if task in ('compare','current'):
            self.metrics[3].setText('…')
            self.stop.show()
        self.job.progress.connect(self.note.setText)
        self.job.outcome.connect(self.finish)
        self.job.start()

    def cancel(self):
        if self.job:
            self.job.stop.set()
            self.stop.hide()
            self.note.setText(tr('Finishing the test…', 'Завершаю проверку…'))

    def finish(self,payload):
        ok,result=payload
        job=self.job
        job.wait()
        self.job=None;job.deleteLater()
        self.stack.setEnabled(True);self.stop.hide()
        if ok and job.task=='locate':
            self.fill_place(result)
            result=tr('Approximate IP location. Check the selection or type another city.',
                      'Примерный регион по IP. Проверь выбор или введи другой город.')
        if job.task in ('current','compare'):
            self.results=job.rows
            self.csv.setEnabled(bool(self.results))
            first=self.results[0] if self.results else None
            selected=self.choices[self.servers.currentRow()]
            if job.task=='compare' or not self.connected:
                self.clear_metrics()
                if first and first.ok:
                    self.baseline=first.median
                if ok and job.task=='compare' and len(self.results)>2:
                    winner,_=compare_results(self.results)
                    self.best=winner.node if winner else None
                    self.measured={s.node:s.median for s in self.results[1:-1]
                                   if s.ok and not s.sources & first.sources}
                self.relist(self.best or selected)
            self.metrics[3].setToolTip(first.label if first else '')
            self.metrics[3].setText(tr(f'{first.median:.0f} ms', f'{first.median:.0f} мс') if first and first.times else '—')
            if self.results:
                details='\n'.join(tr(f'{r.label}   ·   {r.median:.0f} ms   /   p90 {r.p90:.0f} ms   /   {len(r.times)} replies', f'{r.label}   ·   {r.median:.0f} мс   /   p90 {r.p90:.0f} мс   /   {len(r.times)} ответов') if r.times else r.label+tr('   ·   no replies', '   ·   нет ответов') for r in self.results)
                QMessageBox.information(self,tr('HYNOLAG   /   Results', 'HYNOLAG   /   Результаты'),details+'\n\n'+str(result)+tr('\n\nPong measures server list latency. In-game latency may differ.', '\n\nPong относится к списку серверов. В матче задержка может отличаться.'))
        if job.task=='list':
            previous=self.choices[self.servers.currentRow()] if self.live else None
            self.live=ok
            self.nodes=result if ok else list(REFERENCE)
            saved=self.session.relay if self.session and self.session.place==self.origin else None
            self.relist(previous or saved)
            if ok:
                result=tr('Choose a relay and press Connect before joining Hypixel.',
                          'Выбери узел и нажми Connect до входа на Hypixel.')
        if job.task in ('connect','disconnect') or (not ok and self.tunnel.node is not None):
            self.connected=self.tunnel.node
            self.connect.setText('Disconnect' if self.connected else 'Connect')
            self.metrics[3].setText('—')
            self.metrics[3].setToolTip('')
            if self.connected and ok and job.task=='connect':
                self.metrics[3].setText(str(round(job.after['pong']))+tr(' ms',' мс'))
                self.metrics[3].setToolTip(tr('One Hypixel status reply via VPN', 'Один ответ Hypixel через VPN'))
                if self.session:
                    try:
                        self.store.remember(self.session,self.origin,self.connected)
                    except (ProfileError,sqlite3.Error,OSError,RuntimeError,ValueError):
                        result+=tr(' · Selection not saved.', ' · Выбор не сохранён.')
            for control in (self.run,self.sync,self.servers,self.back,self.sort_button):
                control.setEnabled(not self.connected)
            if not self.connected:
                self.status.setText(tr('●  VPN off','●  VPN выключен'))
            elif ok:
                self.status.setText('●  SSTP · '+self.connected.nickname.split('.')[0])
            else:
                self.status.setText(tr('Check Windows VPN', 'Проверь VPN Windows'))
        self.profile_button.setEnabled(not self.connected)
        self.address.setEnabled(True)
        self.play_button.setEnabled(True)
        self.language_button.setEnabled(not self.connected)
        self.note.setText(str(result))
        if self.closing:
            if not ok and self.tunnel.node:
                self.closing=False
            else:
                QTimer.singleShot(0,self.close)

    def export(self):
        folder=QFileDialog.getExistingDirectory(self,tr('Select CSV folder', 'Папка для CSV'))
        if folder:
            try:self.note.setText(tr('Saved ', 'Сохранено: ')+save(self.results,Path(folder)).name)
            except OSError:self.note.setText(tr('Could not save CSV. Choose another folder.', 'Не удалось записать CSV. Выбери другую папку.'))

    def help(self):
        QMessageBox.information(self,tr('HYNOLAG   /   Help', 'HYNOLAG   /   Справка'),
            tr('Choose a city or enter coordinates. Drag the globe to rotate it. Double-click to centre the route.\n\nEstimates use both legs via a VPN city to a reference point in Chicago. Network Pong is the first measured series. Compare routes to see actual node medians. A star means the node passed both control tests. Click the server address to copy it.\n\nConnect uses Windows SSTP for current Hypixel IPv4 addresses. Closing the launcher disconnects it. Shared IPs can trigger account security locks.\n\nMap by Natural Earth • Cities by GeoNames (CC BY 4.0) and IANA tzdata • Qt for Python. See NOTICES.md.', 'Укажи город или координаты. Глобус можно вращать. Двойной щелчок возвращает маршрут в центр.\n\nОценка учитывает путь через город VPN до ориентира в Чикаго. Pong сети показывает медиану первой серии. Сравнение покажет замеры узлов. Звезда отмечает узел, прошедший оба контроля. Нажми адрес сервера, чтобы скопировать его.\n\nConnect включает SSTP Windows для текущих IPv4-адресов Hypixel. При закрытии лаунчера VPN отключается. Вход в игру через общий IP может привести к защитной блокировке.\n\nКарта: Natural Earth • города: GeoNames (CC BY 4.0), IANA tzdata • Qt for Python. Условия в NOTICES.md.'))

    def closeEvent(self,event):
        if self.job:
            self.closing=True
            self.cancel()
            event.ignore()
        elif self.tunnel.node:
            event.ignore()
            if self.status.text()==tr('Check Windows VPN','Проверь VPN Windows') and self.ask(
                tr('Close without confirmed cleanup? Remove this connection in Windows VPN settings: ',
                   'Закрыть без подтверждения отключения? Удали это подключение в параметрах VPN Windows — ')+self.tunnel.name):
                event.accept()
                return
            self.closing=True
            self.launch('disconnect',[self.tunnel.node])
        else:
            event.accept()


def application():
    app=QApplication.instance() or QApplication(sys.argv)
    app.setFont(QFont('Segoe UI' if sys.platform=='win32' else 'Open Sans'))
    return app


if __name__=='__main__':
    app=application()
    win=Launcher()
    if '--smoke' in sys.argv:
        win.show()
        app.processEvents()
        win.advance()
        app.processEvents()
        if win.grab().isNull() or win.index.db is None or not win.index.search('Novosibirsk'):
            sys.exit(2)
        # Exercise packaged crypto, DPAPI, SQLite and offline QR without touching player data.
        import tempfile
        import secrets
        import pyotp
        from account_ui import qr_image
        with tempfile.TemporaryDirectory() as tmp:
            store=Profiles(Path(tmp)/'smoke.db')
            pwd=secrets.token_urlsafe(24)
            user=store.register('smoke@example.invalid','Smoke',pwd)
            secret=pyotp.random_base32()
            otp=pyotp.TOTP(secret)
            if qr_image(otp.provisioning_uri(name=user.email,issuer_name='HYNOLAG')).isNull():
                sys.exit(3)
            user,codes=store.enable(user,pwd,secret,otp.now())
            if store.login(user.email,pwd,codes[0]).remaining!=5:
                sys.exit(4)
        win.close()
        sys.exit(0)
    win.show()
    QTimer.singleShot(0,win.profile)
    sys.exit(app.exec())
