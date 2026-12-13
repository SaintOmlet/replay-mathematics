"""Validate the reviewed continuation queue against the current goal matrix.

This validates completeness and file references, not pedagogical correctness.
Run with --write to render the Markdown; without it, check the saved rendering.
"""

import argparse
import ast
from collections import Counter, defaultdict
from functools import lru_cache
import json
from pathlib import Path

from .curriculum_coverage import collect


ROOT = Path(__file__).resolve().parent.parent
AUDIT = ROOT / 'audit'
REPORT = AUDIT / 'REMAINING_GOALS.md'
FIELDS = ('subject', 'code', 'goal', 'status', 'evidence', 'sources', 'gap',
          'action', 'validation', 'tool', 'dependency', 'priority', 'batch', 'acceptance')


@lru_cache(maxsize=64)
def source_symbols(path):
    tree = ast.parse(path.read_text(encoding='utf-8'))
    return {node.name for node in ast.walk(tree)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}


def validate_source(source, key):
    assert isinstance(source, str), (key, source)
    relative, _, symbol = source.partition('::')
    path = (ROOT / relative).resolve()
    assert path.is_relative_to(ROOT) and path.is_file(), (key, source)
    if symbol:
        assert path.suffix == '.py' and symbol.isidentifier(), (key, source)
        assert symbol in source_symbols(path), (key, 'missing symbol', source)


def plain(value):
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        return '; '.join(plain(item) for item in value)
    if isinstance(value, dict):
        return '; '.join(f'{key}: {plain(item)}' for key, item in value.items())
    return str(value)


def load_queue():
    matrix = collect(False)
    current = {(row['subject'], row['code']): row for row in matrix}
    partial = {key for key, row in current.items() if row['status'] == 'P'}
    records, findings, notes = [], [], []
    for subject, filename in (('algebra', 'REMAINING_ALGEBRA.json'),
                              ('geometry', 'REMAINING_GEOMETRY.json')):
        data = json.loads((AUDIT / filename).read_text(encoding='utf-8'))
        assert data['reviewedGoals'] == sum(r['subject'] == subject for r in matrix), filename
        for row in data['partialGoals']:
            assert all(field in row and row[field] for field in FIELDS), (filename, row.get('code'))
            key = (row['subject'], row['code'])
            assert row['subject'] == subject and key in partial, key
            assert row['status'] == 'P', key
            for field in ('goal', 'evidence'):
                assert row[field] == current[key][field], (key, 'stale ' + field)
            assert row['priority'] in ('P1', 'P2', 'P3'), key
            assert isinstance(row['sources'], list), key
            for source in row['sources']:
                validate_source(source, key)
            records.append(row)
        for finding in data.get('fullGoalFindings', []):
            for source in finding.get('sources', []):
                validate_source(source, (subject, finding.get('code')))
        findings.extend((subject, finding) for finding in data.get('fullGoalFindings', []))
        notes.extend((subject, note) for note in data.get('notes', []))
    keys = [(row['subject'], row['code']) for row in records]
    assert len(keys) == len(set(keys)), 'Duplicate goal records'
    assert set(keys) == partial, ('Missing/extra goals', partial.symmetric_difference(keys))
    return matrix, records, findings, notes


def render(matrix, records, findings, notes):
    counts = Counter(row['status'] for row in matrix)
    groups = defaultdict(list)
    for row in records:
        groups[row['batch']].append(row)
    ordered = sorted(groups, key=lambda batch: (min(r['priority'] for r in groups[batch]), batch))
    lines = [
        '# Очередь учебных целей Replay', '',
        'Основа — аудит этапа 1 от 30 ноября 2026 года с последующими рассмотренными дополнениями этапа 4. '
        'Это очередь оставшейся реализации, а не статусы освоения ученика.', '',
        f"Текущая матрица: {len(matrix)} целей, {counts['F']} F / {counts['P']} P. " + (
            f"Все {len(records)} частичных целей включены ровно один раз: "
            f"{sum(r['subject'] == 'algebra' for r in records)} по алгебре и "
            f"{sum(r['subject'] == 'geometry' for r in records)} по геометрии."
            if records else 'Частичных целей в согласованной матрице не осталось.'), '',
        '## Как выполнять', '',
        '- Этапы 1–3 завершены. Этап 4 продолжается автоматически по поручению пользователя от 1 декабря; не запрашивать запуск каждого пакета. Пройденные пакеты записаны в completedBatches исходных JSON и журнале плана.',
        '- Пакеты объединяют механизм проверки. Внутри большого пакета проверять последовательные поднаборы целей с общей зависимостью и продолжать очередь.',
        '- P1 — ближайшая полезная доработка; P2 — расширение после предпосылок; P3 — сложные доказательства/обобщения. '
        'Приоритет не является оценкой обязательности цели в программе.',
        '- Перед пакетами проверить замечания к F. Подозрение на завышение не скрывать ростом числа заданий; '
        'сначала уточнить основание или добавить отсутствующее самостоятельное действие.',
        '- Название Desmos в инструменте означает подходящего кандидата. Доступность нужного API и лицензии '
        'подтверждается на этапе 2; собственная детерминированная проверка обязательна.',
        '- Критерий приёмки описывает необходимое дополнение с учётом уже имеющихся уроков. '
        'Перед присвоением F проверить всю формулировку цели, все требуемые действия и ограничения.',
        '- Изменение программы и НИШ отдельно не перепроверялись. Обратная связь одноклассников исключена из плана по просьбе пользователя.', '',
        'Базовые тесты, проверенный браузерный сценарий и технические ограничения: [STAGE1_BASELINE.md](STAGE1_BASELINE.md). '
        'Детальные записи: [алгебра](REMAINING_ALGEBRA.json), [геометрия](REMAINING_GEOMETRY.json).', '',
        '## Рекомендуемое начало учебной реализации', '',
        '**G30 завершён 1 декабря 2026:** полный ввод уравнения окружности и сдаваемое построение, '
        '500 заданий / 5 семейств. Основание 8.1.3.17 усилено, 8.1.3.18 переведено P → F. '
        'Проверены точные уравнения, центр и квадрат радиуса; построения циркулем и линейкой этим не закрываются.', '',
        '**A06 завершён 1 декабря 2026:** 1100 заданий / 11 семейств на понятие функции, '
        'переходы между четырьмя представлениями и полные D/E. После независимой проверки всех ключей '
        '7.4.1.1–3 переведены P → F. Это не универсальный решатель D/E произвольной функции.', '',
        'Продолжать оставшиеся строки реестра ниже с учётом зависимостей; пройденные F уже исключены. '
        '**A01–A02** и **A09** — независимые улучшения на существующем числовом/табличном вводе, '
        'если права внешнего API ожидаются. **G08, G16, G21, G25, G42** — кандидаты на небольшие '
        'пакеты распознавания и применения после проверки соответствующих предпосылок.', '',
        'Перед **A12–A13, G27, G31, G35, G38** нужен общий точный ввод радикалов и связанных '
        'чисел; перед **A05** — явное представление ОДЗ; **A14–A15** требуют множеств пар '
        'и двумерных областей. Геометрические **G13/G23/G34** зависят от среды допустимых '
        'построений; доказательные пакеты — от ввода обоснованных шагов. Наличие рисунка '
        'не снимает эти зависимости.', '',
        '## Результаты обзора полных целей и исходных оснований', '',
        'Здесь сохранены замечания исходного аудита и результаты последующего рассмотрения; '
        'завершённые замечания имеют явную отметку reviewed_complete.', '',
    ]
    if not records:
        lines = [
            '- Все учебные пакеты согласованной очереди приняты. Ограничения языков и проверки сохранены в основаниях; F не означает освоение цели учеником или универсальную проверку любых задач.'
            if line.startswith('- Этапы 1–3 завершены.') else line
            for line in lines
        ]
        start = lines.index('## Рекомендуемое начало учебной реализации')
        end = lines.index('## Результаты обзора полных целей и исходных оснований')
        lines[start:end] = [
            '## Учебная очередь принята', '',
            'Незавершённых пакетов нет. История приёмки находится в completedBatches исходных JSON и CONTINUATION_PLAN.md; итоговые проверки продукта — в IMPLEMENTATION_STATUS.md. Последующие этапы не запускаются автоматически.', '',
        ]
    for subject, finding in findings:
        lines.append(f'- **{subject}:** {plain(finding)}')
    lines.extend(['', '## Дополнительные замечания обзоров', ''])
    for subject, note in notes:
        lines.append(f'- **{subject}:** {plain(note)}')
    lines.extend(['', '## Пакеты', '', '| Пакет | Приоритет | Целей | Коды | Инструменты |',
                  '|---|---|---:|---|---|'])
    for batch in ordered:
        items = groups[batch]
        tools = '; '.join(sorted({plain(r['tool']) for r in items})).replace('|', '\\|')
        lines.append(f"| {batch} | {min(r['priority'] for r in items)} | {len(items)} | "
                     + ', '.join(r['code'] for r in items) + f' | {tools} |')
    lines.extend(['', '## Полный реестр', ''])
    for batch in ordered:
        lines.extend([f'### Пакет {batch}', ''])
        for row in sorted(groups[batch], key=lambda r: r['code']):
            lines.extend([
                f"#### {row['subject']} {row['code']} — {row['goal']}", '',
                f"- Исходно: **{row['status']}**, приоритет **{row['priority']}**.",
                '- Основание матрицы: ' + row['evidence'],
                '- Проверенный код: ' + '; '.join('`' + source + '`' for source in row['sources']),
                '- Пробел: ' + plain(row['gap']),
                '- Действие ученика: ' + plain(row['action']),
                '- Проверка: ' + plain(row['validation']),
                '- Инструмент: ' + plain(row['tool']),
                '- Зависимости: ' + plain(row['dependency']),
                '- Приёмка: ' + plain(row['acceptance']), '',
            ])
    return '\n'.join(lines).rstrip() + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    matrix, records, findings, notes = load_queue()
    text = render(matrix, records, findings, notes)
    if args.write:
        REPORT.write_text(text, encoding='utf-8')
    else:
        assert REPORT.read_text(encoding='utf-8') == text, 'Run --write to refresh the report'
    print(json.dumps({'goals': len(matrix), 'partial': len(records),
                      'batches': len({r['batch'] for r in records}),
                      'findings': len(findings), 'queue_valid': True}))


if __name__ == '__main__':
    main()
