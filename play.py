"""Use the player's existing Java installation. No Minecraft credentials or file edits."""
from pathlib import Path
import subprocess

from language import tr
from network import HOST
from qt import QDialog, QFileDialog, QLineEdit
from widgets import button, label, layout, line


def launch_prism(executable, instance):
    path = Path(executable)
    if not path.is_absolute() or path.name.lower() != 'prismlauncher.exe' or not path.is_file():
        raise ValueError(tr('Select your installed prismlauncher.exe.', 'Выбери установленный prismlauncher.exe.'))
    instance = instance.strip()
    if (not instance or len(instance)>150 or instance.startswith('-') or instance in ('.','..')
            or not instance.isprintable() or any(c in instance for c in '<>:"/\\|?*')):
        raise ValueError(tr('Enter the instance folder name.', 'Введи имя папки сборки.'))
    subprocess.Popen([str(path), '--launch', instance, '--server', HOST], cwd=path.parent, shell=False)


class PlayDialog(QDialog):
    def __init__(self,parent):
        super().__init__(parent)
        self.setObjectName('window')
        self.setWindowTitle('HYNOLAG · Hypixel')
        self.setFixedWidth(460)
        box=layout(self,24,12)
        box.addWidget(label('Minecraft Java  /  Hypixel','heading'))
        info=label(tr('For any client, copy the address and paste it into Multiplayer → Direct Connection. The game uses your current network.',
                      'Скопируй адрес и вставь его в «Сетевая игра» → «Прямое подключение». Подойдёт любой клиент Java. Игра использует текущее подключение.'),'small')
        info.setWordWrap(True)
        box.addWidget(info)
        box.addWidget(button(tr('Copy  ','Скопировать  ')+HOST,self.copy,'primary'))
        line(box)
        box.addWidget(label(tr('AUTO-JOIN WITH PRISM LAUNCHER','АВТОВХОД ЧЕРЕЗ PRISM LAUNCHER'),'section'))
        info=label(tr('Use your installed Prism Launcher and the folder name of your Minecraft instance. Launching does not switch VPN nodes.',
                      'Выбери свой Prism Launcher и введи имя папки сборки Minecraft. Запуск игры не меняет узел VPN.'),'small')
        info.setWordWrap(True)
        box.addWidget(info)
        self.path,parent_instance=parent.prism
        self.choose=button(Path(self.path).name or tr('Choose prismlauncher.exe','Выбрать prismlauncher.exe'),self.browse)
        box.addWidget(self.choose)
        self.instance=QLineEdit(parent_instance)
        self.instance.setPlaceholderText(tr('Instance ID','Имя папки сборки'))
        self.instance.setFixedHeight(42)
        box.addWidget(self.instance)
        self.message=label('','small')
        self.message.setWordWrap(True)
        box.addWidget(self.message)
        box.addWidget(button(tr('Launch and join', 'Запустить и войти'),self.play))
        box.addWidget(button(tr('Back','Назад'),self.reject,'flat',28))

    def copy(self):
        self.parent().copy_address()
        self.accept()

    def browse(self):
        path,_=QFileDialog.getOpenFileName(self,'Prism Launcher','','Prism Launcher (prismlauncher.exe)')
        if path:
            self.path=path
            self.choose.setText(Path(path).name)
            self.choose.setToolTip(path)

    def play(self):
        parent=self.parent()
        if not self.path or not self.instance.text().strip():
            self.message.setText(tr('Choose Prism and enter an instance ID.', 'Выбери Prism и укажи имя папки сборки.'))
            return
        if not parent.ask(tr('Start Minecraft and join Hypixel with the current connection? Shared VPN addresses can trigger security blocks. Disconnect VPN before signing in if unsure.',
                             'Запустить Minecraft и зайти на Hypixel через текущее подключение? Общий IP VPN может привести к защитной блокировке. Если сомневаешься, сначала отключи VPN.')+'\n\n'+self.path):
            return
        try:
            launch_prism(self.path,self.instance.text())
        except ValueError as exc:
            self.message.setText(str(exc))
        except OSError:
            self.message.setText(tr('Cannot start Prism Launcher.', 'Не удалось запустить Prism Launcher.'))
        else:
            parent.prism=(self.path,self.instance.text())
            parent.note.setText(tr('Join request sent to Prism Launcher.', 'Запрос на вход передан Prism Launcher.'))
            self.accept()
