"""HYNOLAG — compare Java Edition status latency on direct and VPN paths."""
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
            print(f'{self.label:30} нет ответов Minecraft')


def compare(results):
    """Return a tentative candidate only if it beats both controls."""
    if len(results) < 3:
        return None, 'Не хватает серий для сравнения.'
    first, last = results[0], results[-1]
    if not first.ok or not last.ok or first.sources != last.sources:
        return None, 'Контрольные серии нестабильны или сменился интерфейс. Повтори тест.'
    if abs(first.median - last.median) > 10:
        return None, 'Прямой маршрут изменился больше чем на 10 мс. Сравнение ненадёжно.'
    eligible = []
    for trial in results[1:-1]:
        if not trial.ok or trial.sources & first.sources:
            continue
        if all(trial.median <= base.median - 5 and trial.p90 <= base.p90 + 3
               and max(trial.times) <= max(base.times) + 15
               and len(trial.times) >= len(base.times) for base in (first, last)):
            eligible.append(trial)
    if not eligible:
        return None, 'Убедительного выигрыша нет. Оставь прямое подключение.'
    pick = min(eligible, key=lambda x: (x.median, x.p90))
    gain = min(first.median, last.median) - pick.median
    return pick, f'Кандидат для повторной проверки — {pick.label}. Выигрыш по медиане от {gain:.1f} мс.'


def measure(ip, label, node=None):
    rows = []
    print(f'\n{label} · около минуты')
    for num in range(COUNT):
        start = time.monotonic()
        result = network.probe(ip)
        rows.append(result)
        print(f"{result['pong']:.0f}" if result['pong'] is not None else '×', end=' ', flush=True)
        if num + 1 < COUNT:
            time.sleep(max(0, INTERVAL - (time.monotonic() - start)))
    print('мс')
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
    print('\nМаршрут                        Ответы   Медиана       p90      Макс.  (мс)')
    for part in results:
        part.show()
    if any(s.sources & results[0].sources for s in results[1:-1]):
        print('Серии с тем же локальным адресом сокета исключены. Проверь раздельное туннелирование.')
    winner, text = compare(results)
    if len(results) != 1:
        print('\n' + text)
    print('Это ответ списка серверов. Задержка ударов в матче может отличаться.')
    try:
        folder = Path(sys.executable if getattr(sys, 'frozen', False) else __file__).resolve().parent
        print('Результат сохранён:', save(results, folder))
    except OSError:
        print('Не удалось записать CSV в папку программы. Результаты остаются на экране.')
    return winner


def confirm(text):
    return input(text + ' [1 — да, Enter — нет]  ').strip() == '1'


def automatic(client):
    client.check()
    listed = candidates(client.call('locations'))
    if not listed:
        raise Unavailable('Совместимых бесплатных узлов в списке нет. Попробуй ручной тест.')
    for i, node in enumerate(listed, 1):
        print(f'  {i}. {node}')
    selected = shortlist(listed)
    answer = input('До трёх номеров через пробел или Enter для автовыбора: ').strip()
    if answer:
        numbers = answer.split()
        if not 1 <= len(numbers) <= 3 or not all(n.isdigit() and 1 <= int(n) <= len(listed) for n in numbers):
            raise Unavailable('Проверь номера узлов.')
        selected = list(dict.fromkeys(listed[int(n)-1] for n in numbers))
    print('Маршрут теста: напрямую → ' + ' → '.join(map(str,selected)) + ' → напрямую.')
    print('Подключения изменятся для всего ПК, если в Windscribe не настроено раздельное туннелирование.')
    print('Закрой Minecraft. На время проверки не меняй подключение самостоятельно.')
    if not confirm('Разрешить временные подключения и отключения Windscribe?'):
        return
    client.check()
    ip = network.resolve()
    results = [measure(ip, 'Напрямую до')]
    client.check()
    if not results[0].ok:
        print('Слишком мало стабильных ответов напрямую. VPN не включался.')
        report(results)
        return
    for node in selected:
        time.sleep(INTERVAL)
        try:
            print('\nПроверяю подключение:', node)
            with client.temporary(node):
                trial = measure(ip, str(node), node)
                client.check(node)
                results.append(trial)
        except Unavailable as exc:
            print('Пропускаю узел.', exc)
        client.check()
    time.sleep(INTERVAL)
    results.append(measure(ip, 'Напрямую после'))
    client.check()
    winner = report(results)
    if winner is None:
        return
    print('\nVPN сейчас отключён. Общий IP может вызвать блокировку аккаунта Hypixel.')
    print('Для повторной проверки можно включить выбранный узел. Он останется активен до отключения в Windscribe.')
    if confirm('Подключить ' + winner.label + ' и оставить VPN включённым?'):
        client.check()
        try:
            client.connect(winner.node)
        except BaseException:
            client.restore()
            raise
        print('VPN подключён. Для возврата нажми отключение в приложении Windscribe.')


def manual():
    print('Переключай подключения самостоятельно. HYNOLAG только измеряет задержку.')
    input('Закрой Minecraft, отключи VPN и нажми Enter. ')
    ip = network.resolve()
    results = [measure(ip, 'Напрямую до')]
    if results[0].ok:
        input('Включи один узел США или Канады. Дождись подключения и нажми Enter. ')
        results.append(measure(ip, 'Выбранный узел'))
        input('Отключи VPN. Дождись восстановления интернета и нажми Enter. ')
        results.append(measure(ip, 'Напрямую после'))
    report(results)


def main():
    print('HYNOLAG 1.0   /   mc.hypixel.net   /   Minecraft Java')
    print('Проверка без входа в аккаунт. Программа не запрашивает пароль.')
    print('Не входи на Hypixel во время теста. Общие IP могут вызвать защитную блокировку.')
    print('Процесс для раздельного туннелирования:', sys.executable)
    print('1. Автотест бесплатных узлов Windscribe в США и Канаде')
    print('2. Ручное сравнение с любым уже доступным подключением')
    print('3. Только замер без изменения настроек')
    choice = input('Выбери 1, 2 или 3: ').strip()
    try:
        if choice == '1':
            try:
                automatic(Client())
            except Unavailable as exc:
                print(exc)
                if confirm('Запустить ручное сравнение?'):
                    manual()
        elif choice == '2':
            manual()
        elif choice == '3':
            report([measure(network.resolve(), 'Текущее подключение')])
    except RestoreError as exc:
        print(exc)
    except OSError:
        print('Нет доступа к mc.hypixel.net по IPv4 или произошла ошибка сети. Проверь DNS и подключение.')


if __name__ == '__main__':
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print('\nОстановлено. Проверь состояние подключения в Windscribe.')
