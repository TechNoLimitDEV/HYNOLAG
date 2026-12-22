# HYNOLAG · Third-party notices

HYNOLAG is independent software. It is not sponsored by Hypixel, Mojang, Microsoft or Windscribe. No Windscribe software, credentials, subscription or resale rights are included. A separate account and compatible desktop client are required for optional tunnel management. See https://windscribe.com/terms.

The embedded geographical index is derived from GeoNames via geonamescache 3.0.0 (population setting 500). City names and aliases were normalized, indexed, and combined with an independent atlas. GeoNames data is licensed under CC BY 4.0, https://www.geonames.org/ and https://creativecommons.org/licenses/by/4.0/. Data may be incomplete or out of date. Map mask and regional reference points are derived from public-domain Natural Earth data, as simplified in the QGIS world_map.gpkg. Additional city locations are from the public-domain IANA tzdata zone.tab. Displayed boundaries and geographical names are for navigation only.

The Windows community build dynamically loads Qt for Python (PySide6 Essentials and Shiboken 6.8.3) and Qt libraries under the LGPL v3 where applicable. See licenses/LGPL-3 and licenses/GPL-3. Users may replace the shared libraries with compatible versions and reverse engineer for debugging such changes. Sources and build instructions are available from https://download.qt.io/official_releases/QtForPython/pyside6/ and https://download.qt.io/archive/qt/6.8/6.8.3/ and https://code.qt.io/cgit/pyside/pyside-setup.git/tag/?h=v6.8.3 . Additional Qt third-party notices: https://doc.qt.io/qt-6.8/licenses-used-in-qt.html . Python is distributed under the PSF License, https://docs.python.org/3/license.html. PyInstaller is used with its bootloader exception, https://pyinstaller.org/en/stable/license.html.

Before commercial distribution, audit the exact redistributed modules and their source distribution obligations, or build under a suitable commercial Qt license. The preview code has no third-party VPN resale agreement.

Automatic release authentication uses a separate copy of the GitHub CLI under the MIT license. The program and third-party notices are available at https://github.com/cli/cli. Signature verification uses the Sigstore trust roots included with each release. Windows Authenticode signing is separate.

---

# HYNOLAG · Сведения о компонентах

HYNOLAG — независимый проект. Hypixel, Mojang, Microsoft и Windscribe его не спонсируют. Программа не включает клиент Windscribe, учётную запись, подписку или право перепродажи. Для управления туннелем нужен отдельный совместимый клиент и личный аккаунт. См. [условия Windscribe](https://windscribe.com/terms).

Справочник использует [GeoNames](https://www.geonames.org/) по [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) через geonamescache 3.0.0 с порогом населения 500. Имена и варианты написания нормализованы, индексированы и дополнены данными атласа. Возможны пропуски и устаревшие сведения. Маска суши и региональные точки получены из общедоступных данных Natural Earth в QGIS world_map.gpkg. Дополнительные точки взяты из IANA tzdata zone.tab. Границы и названия служат для навигации.

Сборка Windows динамически загружает Qt for Python (PySide6 Essentials и Shiboken 6.8.3) и библиотеки Qt на условиях LGPL v3 там, где она применима. См. [LGPL-3](licenses/LGPL-3) и [GPL-3](licenses/GPL-3). Допускается замена разделяемых библиотек на совместимые версии и обратная разработка для отладки таких изменений. Ссылки на исходный код Qt, условия Python, исключение загрузчика PyInstaller и дополнительные лицензии перечислены выше.

Перед коммерческим распространением проверьте состав сборки и обязательства по предоставлению исходного кода или используйте подходящую коммерческую лицензию Qt. Соглашение о перепродаже стороннего VPN отсутствует.

Проверка обновлений использует отдельную копию [GitHub CLI](https://github.com/cli/cli) по лицензии MIT и корни доверия Sigstore, включённые в выпуск. Подпись Windows Authenticode оформляется отдельно.
