# HYNOLAG · Third-party notices

HYNOLAG is independent software. It is not affiliated with Hypixel, Mojang, Microsoft, the University of Tsukuba or VPN Gate. Public SSTP endpoints are supplied by [VPN Gate volunteers](https://www.vpngate.net/en/). Operators can log traffic. No third-party VPN is bundled.

The embedded geographical index is derived from GeoNames via geonamescache 3.0.0 (population setting 500). City names and aliases were normalized, indexed, and combined with an independent atlas. GeoNames data is licensed under CC BY 4.0, https://www.geonames.org/ and https://creativecommons.org/licenses/by/4.0/. Data may be incomplete or out of date. Map mask and regional reference points are derived from public-domain Natural Earth data, as simplified in the QGIS world_map.gpkg. Additional city locations are from the public-domain IANA tzdata zone.tab. Displayed boundaries and geographical names are for navigation only.

The Windows community build dynamically loads Qt for Python (PySide6 Essentials and Shiboken 6.8.3) and Qt libraries under the LGPL v3 where applicable. See licenses/LGPL-3 and licenses/GPL-3. Users may replace the shared libraries with compatible versions and reverse engineer for debugging such changes. Sources and build instructions are available from https://download.qt.io/official_releases/QtForPython/pyside6/ and https://download.qt.io/archive/qt/6.8/6.8.3/ and https://code.qt.io/cgit/pyside/pyside-setup.git/tag/?h=v6.8.3 . Additional Qt third-party notices: https://doc.qt.io/qt-6.8/licenses-used-in-qt.html . Python is distributed under the PSF License, https://docs.python.org/3/license.html. PyInstaller is used with its bootloader exception, https://pyinstaller.org/en/stable/license.html.

Before commercial distribution, audit the exact redistributed modules and their source distribution obligations, or build under a suitable commercial Qt license. The preview code has no third-party VPN resale agreement.

Automatic release authentication uses a separate copy of the GitHub CLI under the MIT license. The program and third-party notices are available at https://github.com/cli/cli. Signature verification uses the Sigstore trust roots included with each release. Windows Authenticode signing is separate.

---

# HYNOLAG · Сведения о компонентах

HYNOLAG — независимый проект. Он не связан с Hypixel, Mojang, Microsoft, Университетом Цукубы и VPN Gate. Публичные узлы SSTP предоставляют [добровольцы VPN Gate](https://www.vpngate.net/en/). Операторы могут вести журналы трафика. Сторонний VPN-клиент в комплект не входит.

Справочник использует [GeoNames](https://www.geonames.org/) по [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) через geonamescache 3.0.0 с порогом населения 500. Имена и варианты написания нормализованы, индексированы и дополнены данными атласа. Возможны пропуски и устаревшие сведения. Маска суши и региональные точки получены из общедоступных данных Natural Earth в QGIS world_map.gpkg. Дополнительные точки взяты из IANA tzdata zone.tab. Границы и названия служат для навигации.

Сборка Windows динамически загружает Qt for Python (PySide6 Essentials и Shiboken 6.8.3) и библиотеки Qt на условиях LGPL v3 там, где она применима. См. [LGPL-3](licenses/LGPL-3) и [GPL-3](licenses/GPL-3). Допускается замена разделяемых библиотек на совместимые версии и обратная разработка для отладки таких изменений. Ссылки на исходный код Qt, условия Python, исключение загрузчика PyInstaller и дополнительные лицензии перечислены выше.

Перед коммерческим распространением проверьте состав сборки и обязательства по предоставлению исходного кода или используйте подходящую коммерческую лицензию Qt. Соглашение о перепродаже стороннего VPN отсутствует.

Проверка обновлений использует отдельную копию [GitHub CLI](https://github.com/cli/cli) по лицензии MIT и корни доверия Sigstore, включённые в выпуск. Подпись Windows Authenticode оформляется отдельно.

## Local profiles and optional services / Локальные профили и дополнительные сервисы

- Profile encryption uses [cryptography](https://cryptography.io/) under the BSD option, with CFFI and pycparser. Windows protection uses the [pywin32](https://github.com/mhammond/pywin32) bindings to DPAPI. Authenticator setup uses [PyOTP](https://github.com/pyauth/pyotp) and [qrcode](https://github.com/lincolnloop/python-qrcode). Distribution notices are provided in `licenses/`.
- [FreeIPAPI](https://freeipapi.com/docs/api-reference/get-ip-info) receives an HTTPS request only after opt-in. The optional [Prism Launcher CLI](https://prismlauncher.org/wiki/getting-started/command-line-interface/) uses the player's own installation. Neither application nor any Minecraft binaries are bundled.
- Для локальных профилей используются cryptography, CFFI, pycparser, pywin32, PyOTP и qrcode. Тексты лицензий поставляются в папке `licenses/`. Запрос к FreeIPAPI отправляется только с согласия пользователя. Для автовхода нужен установленный пользователем Prism Launcher. Игра и сторонние лаунчеры в комплект не входят.
