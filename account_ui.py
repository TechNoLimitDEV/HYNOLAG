"""Offline registration, sign-in and local authenticator setup."""
import sqlite3

import pyotp
import qrcode

from globe import mark
import language
from language import tr
from profiles import ProfileError, NeedCode
from qt import *
from widgets import button, label, layout, line, row


def field(box, hint, hidden=False):
    edit = QLineEdit()
    edit.setFixedHeight(42)
    edit.setPlaceholderText(hint)
    edit.setAccessibleName(hint)
    edit.setMaxLength(256)
    if hidden:
        edit.setEchoMode(QLineEdit.Password)
    box.addWidget(edit)
    return edit


def paragraph(box, text, style='small'):
    msg = label(text, style)
    msg.setWordWrap(True)
    box.addWidget(msg)
    return msg


def qr_image(uri):
    qr = qrcode.QRCode(border=4)
    qr.add_data(uri)
    matrix = qr.get_matrix()
    size = len(matrix)
    scale = max(1, 200 // size)
    pix = QPixmap(size * scale, size * scale)
    pix.fill(Qt.white)
    painter = QPainter(pix)
    for y, bits in enumerate(matrix):
        for x, bit in enumerate(bits):
            if bit:
                painter.fillRect(x*scale, y*scale, scale, scale, QColor('#090d1d'))
    painter.end()
    return pix


class AccountDialog(QDialog):
    def __init__(self, parent, store, session=None):
        super().__init__(parent)
        self.setObjectName('window')
        self.setWindowTitle('HYNOLAG')
        self.setFixedWidth(432)
        self.store = store
        self.session = session
        self.logout = False
        self.container = layout(self, 24, 11)
        self.page = None
        self.secret = None
        if session:
            self.settings()
        else:
            try:
                first = not store.exists()
            except (OSError, sqlite3.Error):
                first = False
            self.signin(first)

    def reset(self, title):
        if self.page:
            self.container.removeWidget(self.page)
            self.page.hide()
            self.page.deleteLater()
        self.page = QWidget()
        self.container.addWidget(self.page)
        self.box = layout(self.page, 0, 10)
        head = row(self.box)
        icon = QLabel()
        icon.setPixmap(mark(28))
        head.addWidget(icon)
        head.addWidget(label('HYNOLAG','brand'))
        head.addStretch()
        if self.session is None:
            head.addWidget(button(tr('Русский','English'), self.change_language, 'flat', 30))
        else:
            head.addWidget(label(tr('This PC','Этот ПК'), 'tag'))
        self.box.addSpacing(3)
        self.box.addWidget(label(title, 'heading'))
        self.secret = None
        QTimer.singleShot(0, self.adjustSize)

    def change_language(self):
        self.parent().switch_language()
        self.signin(self.create)

    def submit_area(self, text):
        self.error = paragraph(self.box, '')
        self.error.setStyleSheet('color:#ffabb2')
        self.error.hide()
        self.submit = button(text, self.attempt, 'primary', 44)
        self.submit.setDefault(True)
        self.box.addWidget(self.submit)
        for btn in self.page.findChildren(QPushButton):
            btn.setAutoDefault(False)

    def signin(self, create):
        self.create = create
        self.reset(tr('Create profile', 'Создать профиль') if create else tr('Welcome back', 'Вход в профиль'))
        paragraph(self.box, tr('On this PC only. Use a separate password for HYNOLAG. Your email serves as a login.',
                               'Профиль хранится на этом ПК. Почта служит логином. Придумай отдельный пароль для HYNOLAG.'))
        self.email = field(self.box, tr('Email', 'Почта'))
        if create:
            self.nick = field(self.box, tr('Nickname', 'Ник'))
            self.nick.setMaxLength(24)
        self.password = field(self.box, tr('Password · at least 12 characters', 'Пароль от 12 символов')
                              if create else tr('Password', 'Пароль'), True)
        if not create:
            self.code = field(self.box, tr('2FA or recovery code, if enabled', 'Код 2FA или резервный, если 2FA включена'), True)
        self.submit_area(tr('Create and sign in', 'Создать и войти') if create else tr('Sign in', 'Войти'))
        toggle = button(tr('Already registered? Sign in', 'Уже есть профиль? Войти') if create
                        else tr('Create a profile', 'Создать профиль'), lambda: self.signin(not create), 'flat', 30)
        toggle.setAutoDefault(False)
        self.box.addWidget(toggle)
        self.email.setFocus()

    def settings(self):
        user = self.session
        self.reset(tr('Profile', 'Профиль'))
        paragraph(self.box, user.nick + '\n' + user.email, 'green')
        line(self.box)
        if user.enabled:
            paragraph(self.box, tr(f'2FA on   ·   {user.remaining} recovery codes left',
                                   f'2FA включена   ·   Осталось кодов восстановления — {user.remaining}'))
            self.box.addWidget(button(tr('Disable 2FA', 'Отключить 2FA'), self.configure))
        else:
            paragraph(self.box, tr('Protect sign-in with a code from a TOTP authenticator.',
                                   'Защити вход одноразовым кодом из приложения с поддержкой TOTP.'))
            self.box.addWidget(button(tr('Set up 2FA', 'Подключить 2FA'), self.configure, 'primary'))
        self.box.addWidget(button(tr('Sign out', 'Выйти из профиля'), self.sign_out))
        self.box.addWidget(button(tr('Back', 'Назад'), self.accept, 'flat', 30))

    def sign_out(self):
        self.logout = True
        self.accept()

    def configure(self):
        if self.session.enabled:
            self.reset(tr('Disable 2FA', 'Отключить 2FA'))
            paragraph(self.box, tr('Confirm with a fresh code or one of your recovery codes.',
                                   'Подтверди действие новым кодом 2FA или одним из резервных кодов.'))
        else:
            self.reset(tr('Set up 2FA', 'Подключить 2FA'))
            self.secret = pyotp.random_base32()
            uri = pyotp.TOTP(self.secret).provisioning_uri(name=self.session.email, issuer_name='HYNOLAG')
            paragraph(self.box, tr('Scan with your authenticator or enter this key manually. Keep it private.',
                                   'Отсканируй QR-код в приложении или введи ключ вручную. Храни его в секрете.'))
            image = QLabel()
            image.setPixmap(qr_image(uri))
            image.setAlignment(Qt.AlignCenter)
            self.box.addWidget(image)
            key = label(self.secret, 'green')
            key.setTextInteractionFlags(Qt.TextSelectableByMouse)
            key.setAlignment(Qt.AlignCenter)
            self.box.addWidget(key)
        self.password = field(self.box, tr('HYNOLAG password', 'Пароль HYNOLAG'), True)
        self.code = field(self.box, tr('Code', 'Код'), True)
        self.submit_area(tr('Confirm', 'Подтвердить'))
        self.box.addWidget(button(tr('Cancel', 'Отмена'), self.settings, 'flat', 28))
        self.password.setFocus()

    def attempt(self):
        store = self.store
        try:
            pwd = self.password.text()
            if self.session is None:
                email = self.email.text()
                if self.create:
                    self.session = store.register(email, self.nick.text(), pwd)
                else:
                    self.session = store.login(email, pwd, self.code.text())
                self.password.clear()
                self.accept()
            elif self.session.enabled:
                self.session = store.disable(self.session, pwd, self.code.text())
                self.settings()
            else:
                self.session, codes = store.enable(self.session, pwd, self.secret, self.code.text())
                self.reset(tr('2FA enabled', '2FA включена'))
                paragraph(self.box, tr('Save these single-use recovery codes separately. They are shown only once.',
                                       'Сохрани эти одноразовые резервные коды отдельно. Они показываются один раз.'))
                block = label('\n'.join(codes))
                block.setTextInteractionFlags(Qt.TextSelectableByMouse)
                block.setStyleSheet('font-family: Consolas, monospace; color:#64f4d0; font-size:17px; padding:8px')
                block.setAlignment(Qt.AlignCenter)
                self.box.addWidget(block)
                self.box.addWidget(button(tr('Saved', 'Сохранил'), self.accept, 'primary'))
        except ProfileError as exc:
            self.error.setText(str(exc))
            self.error.show()
            if isinstance(exc, NeedCode):
                self.code.setFocus()
        except (OSError, sqlite3.Error, ValueError, RuntimeError, MemoryError):
            self.error.setText(tr('Could not open the profile. Check free memory and access to local storage.',
                                  'Не удалось открыть профиль. Проверь свободную память и доступ к локальным файлам.'))
            self.error.show()
