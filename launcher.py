"""HYNOLAG desktop launcher. All geographic lookups are local."""
import language
from language import tr
import sys
import os
import subprocess
import threading
import queue
import updates
from version import VERSION
from pathlib import Path
from qt import *
from geography import Index, CANADA, ASSETS, COORDS, REFERENCE, ordered, km
from globe import Globe, mark, MINT, font
from worker import Job
from routes import save
from windscribe import Client, Unavailable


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
    entry.setToolTip(title+' · '+sub)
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
        self.job=None
        self.connected=None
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

    def switch_language(self):
        if self.job or self.connected:return
        query=self.query.text()
        self.timer.stop()
        place=self.places.currentRow()
        node=self.servers.currentRow()
        page=self.stack.currentIndex()
        rows=self.results
        saved=language.choose(tr('ru','en'))
        old=self.panel
        self.outer.removeWidget(old)
        old.hide()
        old.deleteLater()
        self.build_ui()
        self.query.setText(query)
        self.timer.stop()
        self.search_changed()
        if 0<=place<len(self.found):
            self.places.setCurrentRow(place)
        if page and self.found:
            self.advance()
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
        bar.addWidget(label('mc.hypixel.net','small'))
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
        self.globe=Globe()
        v.addWidget(self.globe,1)
        bottom=QWidget();v.addWidget(bottom)
        bottomcol=layout(bottom,0,10);bottomcol.setContentsMargins(24,0,24,18)
        tray=QWidget();tray.setObjectName('tray')
        bottomcol.addWidget(tray)
        metrics=layout(tray,18,12,True)
        self.metrics=[]
        for caption in (tr('Node', 'Узел'),tr('Distance', 'Расстояние'),tr('Min. RTT to node', 'Мин. RTT до узла'),'Pong Hypixel'):
            col=QWidget()
            b=layout(col,0,5)
            b.addWidget(label(caption,'small'))
            value=label('—','metric');value.setMinimumWidth(0)
            value.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Preferred)
            self.metrics.append(value);b.addWidget(value)
            metrics.addWidget(col,1)
        self.caption=label(tr('Estimated round trip over an ideal fibre path to the node. Run a test for measured latency.', 'Расчёт по длине дуги в оптоволокне. Реальную задержку покажет замер.'),'small')
        self.caption.setWordWrap(True)
        bottomcol.addWidget(self.caption)
        self.search_changed()
        self.place_page()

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
            self.update_note.setText(self.update_note.fontMetrics().elidedText(message,Qt.ElideRight,max(140,self.width()-760)))

    def build_places(self):
        page=QWidget();self.stack.addWidget(page);b=layout(page,0,13)
        b.addWidget(label(tr('STEP 1   /   2', 'ШАГ 1   /   2'),'section'))
        b.addWidget(label(tr('Where do you play?', 'Откуда ты играешь?'),'heading'))
        desc=label(tr('Enter a city, region or coordinates.\nSearch works offline without location access.', 'Укажи город, регион или координаты.\nПоиск работает без доступа к геолокации.'),'small')
        b.addWidget(desc)
        self.query=QLineEdit();self.query.setPlaceholderText(tr('City, region or 55.76, 37.62', 'Город, регион или 55.76, 37.62'))
        self.query.setFixedHeight(46);self.query.setClearButtonEnabled(True)
        b.addWidget(self.query)
        self.timer=QTimer(page);self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.search_changed)
        self.query.textChanged.connect(lambda _:self.timer.start(140))
        self.query.returnPressed.connect(self.advance)
        self.scope=label('','section');b.addWidget(self.scope)
        self.places=listing();b.addWidget(self.places,1)
        self.places.currentRowChanged.connect(self.preview)
        self.places.itemDoubleClicked.connect(lambda *_:self.advance())
        self.next=button(tr('Select region    →', 'Выбрать регион    →'),self.advance,'primary',49)
        b.addWidget(self.next)

    def build_nodes(self):
        page=QWidget();self.stack.addWidget(page);b=layout(page,0,10)
        nav=row(b)
        self.back=button(tr('←  Region', '←  Регион'),self.place_page,'flat',30);nav.addWidget(self.back);nav.addStretch()
        nav.addWidget(label(tr('STEP 2   /   2', 'ШАГ 2   /   2'),'section'))
        self.title=label('','heading');b.addWidget(self.title)
        self.routeinfo=label('','small');self.routeinfo.setWordWrap(True);b.addWidget(self.routeinfo)
        r=row(b)
        r.addWidget(label(tr('NODES BY DISTANCE', 'УЗЛЫ ПО РАССТОЯНИЮ'),'section'));r.addStretch()
        self.sync=button(tr('Refresh nodes', 'Обновить узлы'),lambda:self.launch('list'),'flat',28);r.addWidget(self.sync)
        self.servers=listing();b.addWidget(self.servers,1)
        self.servers.currentRowChanged.connect(self.focus_node)
        self.run=button(tr('Compare routes', 'Сравнить маршруты'),self.compare,'primary',46);b.addWidget(self.run)
        r=row(b)
        self.direct=button(tr('Test network', 'Замер сети'),lambda:self.launch('current'));r.addWidget(self.direct,1)
        self.connect=button(tr('Connect', 'Подключить'),self.toggle);r.addWidget(self.connect,1)
        r=row(b)
        self.provider=button('Windscribe ↗',self.open_provider,'flat',28);r.addWidget(self.provider);r.addStretch()
        self.csv=button(tr('Save CSV', 'Сохранить CSV'),self.export,'flat',28);r.addWidget(self.csv)
        self.csv.setEnabled(False)

    def advance(self):
        if self.timer.isActive():
            self.timer.stop(); self.search_changed()
        if not self.found:return
        self.stack.setCurrentIndex(1)
        self.title.setText(self.title.fontMetrics().elidedText(self.origin.title,Qt.ElideRight,315))
        self.metrics[3].setText('—')
        self.results=[];self.csv.setEnabled(False)
        self.relist()
        self.note.setText(tr('Select Refresh nodes to check availability in your Windscribe client.', 'Нажми «Обновить узлы», чтобы сверить список с твоим Windscribe.') if not self.live else tr('Choose a node to compare with the direct route.', 'Выбери узел для сравнения с прямым маршрутом.'))

    def place_page(self):
        self.stack.setCurrentIndex(0)
        self.note.setText(tr("Can't find your city? Enter coordinates or choose a nearby city.", 'Если города нет в списке, введи координаты или выбери ближайший город.'))
        self.query.setFocus()
        self.metrics[3].setText('—')
        self.preview(self.places.currentRow())

    def search_changed(self):
        self.found=self.index.search(self.query.text())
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
            for metric in self.metrics:metric.setText('—')

    def preview(self,i):
        if not 0<=i<len(self.found):return
        self.origin=self.found[i]
        self.render_node(ordered(self.origin,self.nodes)[0])
        self.status.setText(tr('●  Preview', '●  Предпросмотр'))

    def relist(self):
        self.choices=ordered(self.origin,self.nodes)
        self.servers.blockSignals(True)
        self.servers.clear()
        self.routeinfo.setText((tr('Windscribe list', 'Список Windscribe') if self.live else tr('Reference list', 'Справочный список'))+
                               '   ·   '+str(len(self.choices))+tr(' US and Canadian nodes', ' узлов в США и Канаде'))
        for n in self.choices:
            distance=km(self.origin.point,COORDS[n.city])
            item(self.servers,'CA' if n.city in CANADA else 'US',n.city,n.nickname,tr(f'{distance:,.0f} km', f'{distance:,.0f} км').replace(',',' '))
        self.servers.blockSignals(False)
        self.servers.setCurrentRow(0)
        self.run.setText(tr('Compare routes', 'Сравнить маршруты') if self.live else tr('Find available nodes', 'Найти доступные узлы'))
        self.connect.setEnabled(self.live)

    def focus_node(self,i):
        if 0<=i<len(self.choices):
            self.render_node(self.choices[i])
            self.status.setText(tr('●  Selected node', '●  Выбранный узел') if i else tr('●  Nearest node', '●  Ближайший узел'))

    def render_node(self,n):
        self.globe.focus(self.origin,n.city)
        d=km(self.origin.point,COORDS[n.city])
        for obj,value in zip(self.metrics,[n.city,tr(f'{d:,.0f} km', f'{d:,.0f} км').replace(',',' '),tr(f'{d / 100:.1f} ms', f'{d / 100:.1f} мс')]):
            obj.setText(value)
            obj.setToolTip(value)
            obj.setStyleSheet('font-size:18px' if len(value)>10 else '')

    def ask(self,text):
        box=QMessageBox(QMessageBox.Question,'HYNOLAG',text,QMessageBox.Yes|QMessageBox.No,self)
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
        for n in self.choices:
            if len(chosen)<3 and n.city not in [c.city for c in chosen]:chosen.append(n)
        if self.ask(tr('Test your direct route, then ', 'Проверить сеть напрямую, затем через ')+', '.join(str(n) for n in chosen)+tr(' and then the direct route again?\n\nClose Minecraft. Shared IPs may trigger an account lock. Without split tunnelling, the VPN changes connectivity for the entire PC. Leave the VPN alone during the test. Allow several minutes.', ' и снова напрямую?\n\nЗакрой Minecraft. Общий IP может вызвать блокировку аккаунта. Без раздельного туннелирования VPN меняет подключение всего ПК. Не переключай VPN во время теста. Проверка займёт несколько минут.')):
            self.launch('compare',chosen)

    def toggle(self):
        if self.connected:
            self.launch('disconnect',[self.connected]);return
        n=self.choices[self.servers.currentRow()]
        if self.ask(tr('Connect to Windscribe via ', 'Включить Windscribe через ')+str(n)+tr('?\n\nA shared IP can trigger an account lock on Hypixel. Without split tunnelling, the VPN affects the entire PC. After closing HYNOLAG, disconnect manually in Windscribe.', '?\n\nОбщий IP может вызвать блокировку на Hypixel. Без раздельного туннелирования VPN затронет весь ПК. После закрытия окна VPN останется включённым до отключения в Windscribe.')):
            self.launch('connect',[n])

    def launch(self,task,nodes=()):
        if self.job:return
        if self.downloader and self.downloader.is_alive() and task in ('compare','current'):
            self.note.setText(tr('Wait for the update check to finish so downloads do not affect your results.', 'Дождись завершения проверки обновлений, чтобы загрузка не повлияла на замер.'))
            return
        if task!='current':
            try:Client()
            except Unavailable:
                self.note.setText(tr('Install the separate Windscribe app, sign in and select Refresh nodes.', 'Для этого нужен отдельный клиент Windscribe. После входа нажми «Обновить узлы».'))
                self.open_provider()
                return
        self.job=Job(task,nodes,self)
        self.stack.setEnabled(False)
        self.language_button.setEnabled(False)
        self.note.setText(tr('Checking the connection…', 'Проверяю подключение…'))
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
        if job.task in ('current','compare'):
            self.results=job.rows
            self.csv.setEnabled(bool(self.results))
            first=self.results[0] if self.results else None
            self.metrics[3].setText(tr(f'{first.median:.0f} ms', f'{first.median:.0f} мс') if first and first.times else '—')
            if self.results:
                details='\n'.join(tr(f'{r.label}   ·   {r.median:.0f} ms   /   p90 {r.p90:.0f} ms   /   {len(r.times)} replies', f'{r.label}   ·   {r.median:.0f} мс   /   p90 {r.p90:.0f} мс   /   {len(r.times)} ответов') if r.times else r.label+tr('   ·   no replies', '   ·   нет ответов') for r in self.results)
                QMessageBox.information(self,tr('HYNOLAG   /   Results', 'HYNOLAG   /   Результаты'),details+'\n\n'+str(result)+tr('\n\nPong measures server list latency. In-game latency may differ.', '\n\nPong относится к списку серверов. В матче задержка может отличаться.'))
        if ok and job.task=='list':
            self.nodes=result;self.live=True;self.relist()
            result=tr('List refreshed. Choose a node and close Minecraft before comparing.', 'Список обновлён. Для сравнения выбери узел и закрой Minecraft.')
        if ok and job.task in ('connect','disconnect'):
            self.connected=job.nodes[0] if job.task=='connect' else None
            self.connect.setText(tr('Disconnect', 'Отключить') if self.connected else tr('Connect', 'Подключить'))
            for control in (self.run,self.sync,self.servers,self.back):
                control.setEnabled(not self.connected)
            self.status.setText('●  '+str(self.connected) if self.connected else tr('●  Selected node', '●  Выбранный узел'))
        self.language_button.setEnabled(not self.connected)
        self.note.setText(str(result))

    def export(self):
        folder=QFileDialog.getExistingDirectory(self,tr('Select CSV folder', 'Папка для CSV'))
        if folder:
            try:self.note.setText(tr('Saved ', 'Сохранено: ')+save(self.results,Path(folder)).name)
            except OSError:self.note.setText(tr('Could not save CSV. Choose another folder.', 'Не удалось записать CSV. Выбери другую папку.'))

    def open_provider(self):
        winget=Path(os.environ.get('LOCALAPPDATA',''))/'Microsoft/WindowsApps/winget.exe'
        installed=(Path(os.environ.get('ProgramW6432') or os.environ.get('ProgramFiles',r'C:\Program Files'))/'Windscribe/windscribe-cli.exe').exists()
        if sys.platform=='win32' and winget.is_absolute() and winget.is_file() and not installed:
            if not self.ask(tr('Install the separate Windscribe VPN client with Windows Package Manager?\n\nThe client adds a network adapter. Windows may request administrator access. Review the terms and sign in yourself.', 'Установить отдельный VPN-клиент Windscribe через диспетчер пакетов Windows?\n\nКлиент добавляет сетевой адаптер. Windows может запросить права администратора. Условия и вход в аккаунт подтверждаешь самостоятельно.')):
                return
            try:
                subprocess.Popen([str(winget),'install','--id','Windscribe.Windscribe','--exact','--source','winget','--interactive'],
                                 creationflags=subprocess.CREATE_NEW_CONSOLE)
                self.note.setText(tr('Finish installing Windscribe, sign in and select Refresh nodes.', 'Заверши установку и вход в Windscribe. Затем нажми «Обновить узлы».'))
                return
            except OSError:
                pass
        QDesktopServices.openUrl(QUrl('https://windscribe.com/download'))

    def help(self):
        QMessageBox.information(self,tr('HYNOLAG   /   Help', 'HYNOLAG   /   Справка'),
            tr('Choose a city or enter coordinates. Drag the globe to rotate it. Double-click to centre the route.\n\nMinimum RTT uses the great-circle distance to the node city and a speed of 200,000 km/s. It excludes the onward path to Hypixel. Pong is the median of the first measurement series.\n\nVPN testing requires Windscribe. Shared IPs can trigger account security locks.\n\nMap by Natural Earth • Cities by GeoNames (CC BY 4.0) and IANA tzdata • Qt for Python. See NOTICES.md.', 'Укажи город или координаты. Глобус можно вращать. Двойной щелчок возвращает маршрут в центр.\n\nМинимальное время пути туда и обратно рассчитано до города узла по длине дуги при 200 000 км/с. Оно не включает остальную часть маршрута до Hypixel. Pong показывает медиану первого замера текущей сети.\n\nДля теста через VPN нужен отдельный клиент Windscribe. Вход в игру через общий IP может привести к защитной блокировке.\n\nКарта: Natural Earth • города: GeoNames (CC BY 4.0), IANA tzdata • Qt for Python. Условия в NOTICES.md.'))

    def closeEvent(self,event):
        if self.job:
            self.cancel();event.ignore()
        else:event.accept()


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
        win.close()
        sys.exit(0)
    win.show()
    sys.exit(app.exec())
