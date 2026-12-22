"""HYNOLAG — compare Java Edition status latency on direct and VPN paths."""
from language import tr
import language
from version import VERSION
import csv
import math
import statistics
import sys
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import network
from windscribe import Client, Unavailable, RestoreError, candidates, shortlist

COUNT = 12
INTERVAL = 5


@dataclass
class Series:
    label: str
    samples: list
    node: object = None

    @property
    def times(self):
        return sorted(item['pong'] for item in self.samples if item['pong'] is not None)

    @property
    def sources(self):
        return {item['source'] for item in self.samples if item['pong'] is not None}

    @property
    def ok(self):
        return len(self.times) >= COUNT - 1 and len(self.sources) == 1

    @property
    def median(self):
        return round(statistics.median(self.times), 1)

    @property
    def p90(self):
        values = self.times
        return values[math.ceil(0.90 * len(values)) - 1]

    def show(self):
        n = len(self.times)
        if n:
            print(f'{self.label:30} {n:>2}/{COUNT}   {self.median:>7.1f}   {self.p90:>7.1f}   {max(self.times):>7.1f}')
        else:
            print(tr(f'{self.label:30} no Minecraft replies', f'{self.label:30} нет ответов Minecraft'))


def compare(results):
    """Return a tentative candidate only if it beats both controls."""
    if len(results) < 3:
        return None, tr('Too few series to compare.', 'Не хватает серий для сравнения.')
    first, last = results[0], results[-1]
    if not first.ok or not last.ok or first.sources != last.sources:
        return None, tr('Control runs were unstable or the interface changed. Repeat the test.', 'Контрольные серии нестабильны или сменился интерфейс. Повтори тест.')
    if abs(first.median - last.median) > 10:
        return None, tr('Direct medians differ by over 10 ms. The comparison is unreliable.', 'Прямой маршрут изменился больше чем на 10 мс. Сравнение ненадёжно.')
    eligible = []
    for trial in results[1:-1]:
        if not trial.ok or trial.sources & first.sources:
            continue
        if all(trial.median <= base.median - 5 and trial.p90 <= base.p90 + 3
               and max(trial.times) <= max(base.times) + 15
               and len(trial.times) >= len(base.times) for base in (first, last)):
            eligible.append(trial)
    if not eligible:
        return None, tr('No clear improvement. Stay on the direct connection.', 'Убедительного выигрыша нет. Оставь прямое подключение.')
    pick = min(eligible, key=lambda x: (x.median, x.p90))
    gain = min(first.median, last.median) - pick.median
    return pick, tr(f'Retest {pick.label}. Median gain of at least {gain:.1f} ms.', f'Кандидат для повторной проверки — {pick.label}. Выигрыш по медиане от {gain:.1f} мс.')


def measure(ip, label, node=None):
    rows = []
    print(tr(f'\n{label} · about one minute', f'\n{label} · около минуты'))
    for num in range(COUNT):
        start = time.monotonic()
        result = network.probe(ip)
        rows.append(result)
        print(f"{result['pong']:.0f}" if result['pong'] is not None else '×', end=' ', flush=True)
        if num + 1 < COUNT:
            time.sleep(max(0, INTERVAL - (time.monotonic() - start)))
    print(tr('ms', 'мс'))
    return Series(label, rows, node)


def save(results, folder):
    name = 'HYNOLAG-' + datetime.now().strftime('%Y%m%d-%H%M%S-%f') + '.csv'
    path = folder / name
    with path.open('x', encoding='utf-8-sig', newline='') as f:
        out = csv.writer(f, delimiter=';')
        out.writerow(['route', 'sample', 'tcp_ms', 'minecraft_pong_ms', 'error'])
        for series in results:
            for i, row in enumerate(series.samples, 1):
                out.writerow([series.label, i, row['tcp'], row['pong'], row['error']])
    return path


def report(results):
    print(tr('\nRoute                          Replies  Median       p90      Peak  (ms)', '\nМаршрут                        Ответы   Медиана       p90      Макс.  (мс)'))
    for part in results:
        part.show()
    if any(s.sources & results[0].sources for s in results[1:-1]):
        print(tr('Series using the same local socket address were excluded. Check split tunnelling.', 'Серии с тем же локальным адресом сокета исключены. Проверь раздельное туннелирование.'))
    winner, text = compare(results)
    if len(results) != 1:
        print('\n' + text)
    print(tr('This measures server list latency. Hit registration in a match may differ.', 'Это ответ списка серверов. Задержка ударов в матче может отличаться.'))
    try:
        folder = Path(sys.executable if getattr(sys, 'frozen', False) else __file__).resolve().parent
        print(tr('Results saved to', 'Результат сохранён:'), save(results, folder))
    except OSError:
        print(tr('Could not write CSV to the application folder. Results are still on screen.', 'Не удалось записать CSV в папку программы. Результаты остаются на экране.'))
    return winner


def confirm(text):
    return input(text + tr(' [1 for yes, Enter for no]  ', ' [1 — да, Enter — нет]  ')).strip() == '1'


def automatic(client):
    client.check()
    listed = candidates(client.call('locations'))
    if not listed:
        raise Unavailable(tr('No compatible free nodes found. Try the manual test.', 'Совместимых бесплатных узлов в списке нет. Попробуй ручной тест.'))
    for i, node in enumerate(listed, 1):
        print(f'  {i}. {node}')
    selected = shortlist(listed)
    answer = input(tr('Enter up to three numbers separated by spaces or press Enter for automatic selection > ', 'До трёх номеров через пробел или Enter для автовыбора: ')).strip()
    if answer:
        numbers = answer.split()
        if not 1 <= len(numbers) <= 3 or not all(n.isdigit() and 1 <= int(n) <= len(listed) for n in numbers):
            raise Unavailable(tr('Check the node numbers.', 'Проверь номера узлов.'))
        selected = list(dict.fromkeys(listed[int(n)-1] for n in numbers))
    print(tr('Test route · direct → ', 'Маршрут теста: напрямую → ') + ' → '.join(map(str,selected)) + tr(' → direct.', ' → напрямую.'))
    print(tr('Without split tunnelling, Windscribe changes the connection for the entire PC.', 'Подключения изменятся для всего ПК, если в Windscribe не настроено раздельное туннелирование.'))
    print(tr('Close Minecraft. Leave your connection unchanged during the test.', 'Закрой Minecraft. На время проверки не меняй подключение самостоятельно.'))
    if not confirm(tr('Allow temporary connections and disconnections in Windscribe?', 'Разрешить временные подключения и отключения Windscribe?')):
        return
    client.check()
    ip = network.resolve()
    results = [measure(ip, tr('Direct before', 'Напрямую до'))]
    client.check()
    if not results[0].ok:
        print(tr('Too few stable direct replies. VPN was left off.', 'Слишком мало стабильных ответов напрямую. VPN не включался.'))
        report(results)
        return
    for node in selected:
        time.sleep(INTERVAL)
        try:
            print(tr('\nChecking connection to', '\nПроверяю подключение:'), node)
            with client.temporary(node):
                trial = measure(ip, str(node), node)
                client.check(node)
                results.append(trial)
        except Unavailable as exc:
            print(tr('Skipping node.', 'Пропускаю узел.'), exc)
        client.check()
    time.sleep(INTERVAL)
    results.append(measure(ip, tr('Direct after', 'Напрямую после')))
    client.check()
    winner = report(results)
    if winner is None:
        return
    print(tr('\nVPN is now off. Shared IPs can trigger a Hypixel account lock.', '\nVPN сейчас отключён. Общий IP может вызвать блокировку аккаунта Hypixel.'))
    print(tr('You can connect to the selected node to retest it. It stays active until disconnected in Windscribe.', 'Для повторной проверки можно включить выбранный узел. Он останется активен до отключения в Windscribe.'))
    if confirm(tr('Connect to ', 'Подключить ') + winner.label + tr(' and leave the VPN on?', ' и оставить VPN включённым?')):
        client.check()
        try:
            client.connect(winner.node)
        except BaseException:
            client.restore()
            raise
        print(tr('VPN connected. Use Disconnect in Windscribe to return to the direct connection.', 'VPN подключён. Для возврата нажми отключение в приложении Windscribe.'))


def manual():
    print(tr('Manage connections yourself. HYNOLAG will only measure latency.', 'Переключай подключения самостоятельно. HYNOLAG только измеряет задержку.'))
    input(tr('Close Minecraft, disconnect your VPN and press Enter. ', 'Закрой Minecraft, отключи VPN и нажми Enter. '))
    ip = network.resolve()
    results = [measure(ip, tr('Direct before', 'Напрямую до'))]
    if results[0].ok:
        input(tr('Connect to one US or Canadian node. Wait until connected, then press Enter. ', 'Включи один узел США или Канады. Дождись подключения и нажми Enter. '))
        results.append(measure(ip, tr('Selected node', 'Выбранный узел')))
        input(tr('Disconnect the VPN. Wait for internet access and press Enter. ', 'Отключи VPN. Дождись восстановления интернета и нажми Enter. '))
        results.append(measure(ip, tr('Direct after', 'Напрямую после')))
    report(results)


def main():
    print('HYNOLAG '+VERSION+'   /   mc.hypixel.net   /   Minecraft Java')
    answer = input(tr('Language', 'Язык')+' [1 English / 2 Русский]  Enter = '+tr('English','Русский')+' > ').strip()
    if answer in ('1','2') and not language.choose('ru' if answer=='2' else 'en'):
        print(tr('Language changed for this session only.', 'Язык изменён только для этого сеанса.'))
    if getattr(sys,'frozen',False):
        import updates
        updates.background(print)
    print(tr('No game sign-in required. HYNOLAG never asks for a password.', 'Проверка без входа в аккаунт. Программа не запрашивает пароль.'))
    print(tr('Stay off Hypixel during tests. Shared IPs may trigger a security lock.', 'Не входи на Hypixel во время теста. Общие IP могут вызвать защитную блокировку.'))
    print(tr('Process for split tunnelling', 'Процесс для раздельного туннелирования:'), sys.executable)
    print(tr('1. Automatically test free Windscribe nodes in the US and Canada', '1. Автотест бесплатных узлов Windscribe в США и Канаде'))
    print(tr('2. Manually compare any available connection', '2. Ручное сравнение с любым уже доступным подключением'))
    print(tr('3. Measure only, keeping network settings unchanged', '3. Только замер без изменения настроек'))
    choice = input(tr('Choose 1, 2 or 3 > ', 'Выбери 1, 2 или 3: ')).strip()
    try:
        if choice == '1':
            try:
                automatic(Client())
            except Unavailable as exc:
                print(exc)
                if confirm(tr('Start a manual comparison?', 'Запустить ручное сравнение?')):
                    manual()
        elif choice == '2':
            manual()
        elif choice == '3':
            report([measure(network.resolve(), tr('Current connection', 'Текущее подключение'))])
    except RestoreError as exc:
        print(exc)
    except OSError:
        print(tr('Could not reach mc.hypixel.net over IPv4 or a network error occurred. Check DNS and connectivity.', 'Нет доступа к mc.hypixel.net по IPv4 или произошла ошибка сети. Проверь DNS и подключение.'))


if __name__ == '__main__':
    if '--smoke' in sys.argv:
        assert tr('en','ru') == language.current
        sys.exit(0)
    try:
        main()
        if getattr(sys,'frozen',False):
            input(tr('Press Enter to exit.','Нажми Enter для выхода.'))
    except (KeyboardInterrupt, EOFError):
        print(tr('\nStopped. Check the connection status in Windscribe.', '\nОстановлено. Проверь состояние подключения в Windscribe.'))
