# Очередь учебных целей Replay

Основа — аудит этапа 1 от 30 ноября 2026 года с последующими рассмотренными дополнениями этапа 4. Это очередь оставшейся реализации, а не статусы освоения ученика.

Текущая матрица: 262 целей, 174 F / 88 P. Все 88 частичных целей включены ровно один раз: 13 по алгебре и 75 по геометрии.

## Как выполнять

- Этапы 1–3 завершены. Этап 4 продолжается автоматически по поручению пользователя от 1 декабря; не запрашивать запуск каждого пакета. Пройденные пакеты записаны в completedBatches исходных JSON и журнале плана.
- Пакеты объединяют механизм проверки. Внутри большого пакета проверять последовательные поднаборы целей с общей зависимостью и продолжать очередь.
- P1 — ближайшая полезная доработка; P2 — расширение после предпосылок; P3 — сложные доказательства/обобщения. Приоритет не является оценкой обязательности цели в программе.
- Перед пакетами проверить замечания к F. Подозрение на завышение не скрывать ростом числа заданий; сначала уточнить основание или добавить отсутствующее самостоятельное действие.
- Название Desmos в инструменте означает подходящего кандидата. Доступность нужного API и лицензии подтверждается на этапе 2; собственная детерминированная проверка обязательна.
- Критерий приёмки описывает необходимое дополнение с учётом уже имеющихся уроков. Перед присвоением F проверить всю формулировку цели, все требуемые действия и ограничения.
- Изменение программы и НИШ отдельно не перепроверялись. Обратная связь одноклассников исключена из плана по просьбе пользователя.

Базовые тесты, проверенный браузерный сценарий и технические ограничения: [STAGE1_BASELINE.md](STAGE1_BASELINE.md). Детальные записи: [алгебра](REMAINING_ALGEBRA.json), [геометрия](REMAINING_GEOMETRY.json).

## Рекомендуемое начало учебной реализации

**G30 завершён 1 декабря 2026:** полный ввод уравнения окружности и сдаваемое построение, 500 заданий / 5 семейств. Основание 8.1.3.17 усилено, 8.1.3.18 переведено P → F. Проверены точные уравнения, центр и квадрат радиуса; построения циркулем и линейкой этим не закрываются.

**A06 завершён 1 декабря 2026:** 1100 заданий / 11 семейств на понятие функции, переходы между четырьмя представлениями и полные D/E. После независимой проверки всех ключей 7.4.1.1–3 переведены P → F. Это не универсальный решатель D/E произвольной функции.

Продолжать оставшиеся строки реестра ниже с учётом зависимостей; пройденные F уже исключены. **A01–A02** и **A09** — независимые улучшения на существующем числовом/табличном вводе, если права внешнего API ожидаются. **G08, G16, G21, G25, G42** — кандидаты на небольшие пакеты распознавания и применения после проверки соответствующих предпосылок.

Перед **A12–A13, G27, G31, G35, G38** нужен общий точный ввод радикалов и связанных чисел; перед **A05** — явное представление ОДЗ; **A14–A15** требуют множеств пар и двумерных областей. Геометрические **G13/G23/G34** зависят от среды допустимых построений; доказательные пакеты — от ввода обоснованных шагов. Наличие рисунка не снимает эти зависимости.

## Результаты обзора полных целей и исходных оснований

Здесь сохранены замечания исходного аудита и результаты последующего рассмотрения; завершённые замечания имеют явную отметку reviewed_complete.

- **algebra:** code: 7.2.1.5; status: F; finding: polynomial_degree действительно варьирует степень 1..6 после сокращения; polynomial_classification различает ненулевой многочлен, константу, нулевой многочлен и отрицательную степень/несократимый знаменатель. Прежнее замечание про постоянный ответ 2 в текущей реализации устранено.; sources: backend/complete_grade7.py::monomial_product; backend/complete_grade7.py::monomial_quotient; backend/complete_grade7.py::polynomial_degree; backend/complete_grade7.py::polynomial_classification; kind: confirmed_existing_behavior
- **algebra:** code: 7.4.1.4 / 7.4.1.5 / 8.4.1.2; status: F; finding: Есть graph_spec и сдача полного набора параметров, а не одной точки. Использование собственного редактора обосновано; замена отображения на Desmos сама по себе не создаёт новое покрытие.; sources: backend/complete_grade7.py::direct_proportion; backend/complete_grade7.py::axes_pair; backend/complete_grade7.py::function_domain; backend/complete_grade7.py::function_relation; backend/graph_curriculum.py::line_coefficients; backend/graph_curriculum.py::line_two_points; backend/graph_curriculum.py::parallel_through_point; backend/graph_curriculum.py::parabola_vertex; backend/graph_curriculum.py::parabola_through_point; backend/graph_curriculum.py::parabola_transformation; kind: confirmed_existing_behavior
- **algebra:** code: 7.3.3.6 / 8.3.3.2; status: F; finding: statistics_curriculum содержит polygon_absolute/polygon_from_sample и histogram с полным data_plot-ответом. Прежние абзацы аудита об отсутствии этих редакторов исторические; новые работы должны развивать чтение/интерпретацию.; sources: backend/statistics_curriculum.py::full_table; backend/statistics_curriculum.py::polygon_absolute; backend/statistics_curriculum.py::polygon_from_sample; backend/statistics_curriculum.py::histogram; kind: confirmed_existing_behavior
- **algebra:** code: 9.2.3.4; status: F; finding: progression_classify задаёт общую формулу для каждого натурального n; первые четыре члена не используются как единственное основание продолжения последовательности.; sources: backend/complete_grade9.py::sequence_formula; backend/complete_grade9.py::progression_classify; backend/complete_grade9.py::neighbor_properties; kind: confirmed_existing_behavior
- **algebra:** code: 8.4.2.3; status: F; finding: maximum_area не раскрывает оптимальную форму в условии и принимает сторону вместе с площадью. Выбор допустимого максимума в иных областях остаётся полезным расширением, но не подтверждённым дефектом текущей семьи.; sources: backend/complete_grade8.py::general_parabola; backend/complete_grade8.py::area_model; backend/complete_grade8.py::maximum_area; kind: confirmed_existing_behavior
- **algebra:** code: 7.4.1.1; goal: Понимать понятия функции и графика; status: F; sources: backend/function_curriculum.py; backend/function_answers.py; frontend/function-exercise.js; tests/test_function_curriculum.py; tests/test_function_flows.py; verdict: reviewed_complete; finding: Самостоятельно классифицируются соответствия по таблице и несоединённым точкам, указываются все неоднозначные входы, допускаются постоянные функции и повторяющиеся выходы.; previousFinding: function_relation проверяет однозначность набора пар, но не полноценное чтение отношения как графика/функции.; priority: P1; batch: A06; reviewDate: 2026-12-01; nextAction: DONE
- **algebra:** code: 7.4.1.2; goal: Соотносить способы задания функции; status: F; sources: backend/function_curriculum.py; backend/function_answers.py; frontend/function-exercise.js; tests/test_function_curriculum.py; tests/test_function_flows.py; verdict: reviewed_complete; finding: Есть переходы словесное правило→формула/таблица, формула→таблица, таблица→формула в явно ограниченном классе полиномов и график→формула; вводятся все значения и полные выражения.; previousFinding: Не покрыты самостоятельные переходы между словесным, табличным, графическим и формульным заданием.; priority: P1; batch: A06; reviewDate: 2026-12-01; nextAction: DONE
- **algebra:** code: 7.4.1.3; goal: Определять области допустимых и принимаемых значений; status: F; sources: backend/function_curriculum.py; backend/function_answers.py; frontend/function-exercise.js; tests/test_function_curriculum.py; tests/test_function_flows.py; verdict: reviewed_complete; finding: Полностью вводятся D и E конечных соответствий, прямых/горизонтальных и составных графиков, ограниченных парабол с выколотыми входами и дробной функции с полюсом. Учитываются вершина, отдельные точки и несколько прообразов выхода.; previousFinding: function_domain проверяет область одной дроби на отрезке; нет самостоятельного полного множества значений.; priority: P1; batch: A06; reviewDate: 2026-12-01; nextAction: DONE
- **algebra:** code: 7.4.1.8; goal: Обосновывать взаимное положение прямых через коэффициенты; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g7-lines-and-graphical-systems`: Сдаются разности обоих коэффициентов как основание классификации пересечения, параллельности и совпадения.; sources: backend/line_stage4.py; nextAction: DONE; batch: A07; previousFinding: Обоснование взаимного положения прямых не принимается ответом; часть практики в 8 классе.
- **algebra:** code: 8.1.2.6; goal: Сравнивать действительные числа; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g8-exact-radical-transformations`: Смешанное точное сравнение положительных, отрицательных и нулевых рациональных/радикальных представлений, включая равенство разных форм; код порядка проверяется без округления.; sources: backend/radical_curriculum.py; nextAction: DONE; batch: A12; previousFinding: compare_signed_roots даёт ограниченное сравнение через квадраты; смешанные точные представления ограничены.
- **algebra:** code: 7.2.1.17; goal: Находить ОДЗ; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g7-rational-domains-complete`: Самостоятельно вводится полный набор исходных запрещённых x до сокращения, включая внутренние знаменатели, нулевые делители и неположительные степени; поддерживаемый класс явно ограничен рациональными корнями.; sources: backend/algebra_stage4.py; nextAction: DONE; batch: A05; previousFinding: ОДЗ сообщается в условии rational_add/multiply/divide; ученик не выводит её самостоятельно.
- **algebra:** code: 7.2.1.19; goal: Складывать и вычитать алгебраические дроби; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g7-rational-domains-complete`: Полные сложение и вычитание дробей с различными линейными знаменателями проверяются вместе с исходной ОДЗ и сокращённостью.; sources: backend/algebra_stage4.py; nextAction: DONE; batch: A05; previousFinding: rational_add покрывает сложение a/x+b/(x+1), но не отдельное вычитание/составные общие знаменатели.
- **algebra:** code: 7.1.2.7; goal: Выполнять арифметические действия над числами в стандартном виде; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g7-scientific-complete`: Все четыре операции с различными порядками проверяются полным нормализованным результатом, включая перенос порядка и нулевую разность.; sources: backend/numeric_stage4.py; nextAction: DONE; batch: A02; previousFinding: Есть сумма одного порядка, но нет полного набора вычитания, умножения и деления с повторной нормализацией.
- **algebra:** code: 7.2.1.11; goal: Применять куб двучлена, сумму и разность кубов; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g7-algebraic-identities-complete`: Самостоятельно раскрываются кубы суммы/разности и полностью раскладываются суммы/разности кубов; знаки и все члены проверяются точно.; sources: backend/algebra_stage4.py; nextAction: DONE; batch: A04; previousFinding: В новых семьях есть разность кубов и куб разности, не весь набор куба суммы/разности и суммы/разности кубов в обоих направлениях.
- **algebra:** code: 7.4.1.10; goal: Строить y=ax² и знать её свойства; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g7-curve-power2`: Полное самостоятельное построение с проверкой всех коэффициентов; отдельные задания проверяют D,E,нули,строгие знаки,монотонность и характерные точки/симметрию. Для гиперболы также асимптоты и четверти; для общей параболы случаи 0/1/2 нулей, для корня начало и преобразования.; sources: backend/curve_curriculum.py; nextAction: DONE; batch: A08; previousFinding: Самостоятельное построение y=ax2 и полный набор свойств не проверяются в 7 классе.
- **algebra:** code: 7.4.2.4; goal: Графически решать системы линейных уравнений; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g7-lines-and-graphical-systems`: Сдаются обе построенные прямые, выбор числа решений и отмеченная общая точка. Проверяются все параметры и нормировка Ax+By=C, в том числе вертикальные x=p с невертикальной прямой и двумя вертикальными; случаи 0/1/бесконечно решений.; sources: backend/line_stage4.py; nextAction: DONE; batch: A07; previousFinding: systems_pair_intersection принимает пару; наличие самостоятельного графического построения не наблюдается.
- **algebra:** code: 8.1.2.3; goal: Выносить и вносить множитель под корень; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g8-exact-radical-transformations`: Самостоятельный вынос и внос множителя, включая отрицательные и дробные коэффициенты; проверяются модуль и обязательная внешняя/внутренняя форма, а не только равенство значений.; sources: backend/radical_curriculum.py; nextAction: DONE; batch: A12; previousFinding: extract_root проверяет выбор вынесенного множителя; обратное внесение и свободный ввод отсутствуют.
- **algebra:** code: 7.4.1.12; goal: Строить y=k/x и знать её свойства; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g7-curve-reciprocal`: Полное самостоятельное построение с проверкой всех коэффициентов; отдельные задания проверяют D,E,нули,строгие знаки,монотонность и характерные точки/симметрию. Для гиперболы также асимптоты и четверти; для общей параболы случаи 0/1/2 нулей, для корня начало и преобразования.; sources: backend/curve_curriculum.py; nextAction: DONE; batch: A08; previousFinding: Нет сдачи гиперболы и анализа двух ветвей.
- **algebra:** code: 8.1.2.4; goal: Рационализировать знаменатель; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g8-exact-radical-transformations`: Полная рационализация одночленного и двучленного знаменателя; исходный корень в знаменателе или отрицательная степень радикального основания не принимаются как выполненное действие.; sources: backend/radical_curriculum.py; nextAction: DONE; batch: A12; previousFinding: rationalize_full ограничен сопряжённым с разностью квадратов 1 и готовыми вариантами.
- **algebra:** code: 8.4.1.1; goal: Строить и исследовать график y=√x; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g8-curve-root`: Полное самостоятельное построение с проверкой всех коэффициентов; отдельные задания проверяют D,E,нули,строгие знаки,монотонность и характерные точки/симметрию. Для гиперболы также асимптоты и четверти; для общей параболы случаи 0/1/2 нулей, для корня начало и преобразования.; sources: backend/curve_curriculum.py; nextAction: DONE; batch: A08; previousFinding: root_domain/root_inverse дают числа; график корня не строится и не исследуется учеником.
- **algebra:** code: 7.1.1.1; goal: Записывать числа в научной нотации; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g7-scientific-complete`: Самостоятельно нормализуется ненормализованная запись положительных/отрицательных больших и малых чисел; значащая часть и порядок вводятся отдельно. Нуль имеет явную отдельную договорённость.; sources: backend/numeric_stage4.py; nextAction: DONE; batch: A02; previousFinding: scientific_sum возвращает уже нормализованный положительный коэффициент; нужен самостоятельный перевод числа, включая перенос порядка.
- **algebra:** code: 7.2.1.21; goal: Выполнять составные тождественные преобразования; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g7-rational-domains-complete`: Многошаговая разность с последующим делением и формулы перед сокращением проверяются полным сокращённым выражением с исходными исключениями.; sources: backend/algebra_stage4.py; nextAction: DONE; batch: A05; previousFinding: Каждая новая семья содержит одну операцию; составные цепочки и контроль требуемой сокращённой формы ограничены.
- **algebra:** code: 7.2.1.15; goal: Выполнять тождественные преобразования по формулам; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g7-algebraic-identities-complete`: Проверяется полная цепочка тождественных преобразований с конечным раскрытым или разложенным видом, а не отдельный числовой коэффициент.; sources: backend/algebra_stage4.py; nextAction: DONE; batch: A04; previousFinding: Нет достаточной смешанной практики последовательных формул и обычных действий.
- **algebra:** code: 7.2.1.14; goal: Разлагать выражения с помощью формул; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g7-algebraic-identities-complete`: Полностью раскладываются полный квадрат суммы/разности, разность квадратов составных выражений и сумма/разность кубов; знаки и все многочленные множители проверяются.; sources: backend/algebra_stage4.py; nextAction: DONE; batch: A04; previousFinding: Не все школьные формулы представлены самостоятельной полной факторизацией.
- **algebra:** code: 7.4.1.7; goal: Определять знаки k и b по изображённому графику; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g7-lines-and-graphical-systems`: По заданному графику независимо вводятся оба знака k,b, включая нулевые случаи; готовая формула не дана.; sources: backend/line_stage4.py; nextAction: DONE; batch: A07; previousFinding: Нужно прочитать оба знака k и b с готового графика без раскрытой формулы.
- **algebra:** code: 9.2.3.1; goal: Понимать числовые последовательности и способы задания; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g9-sequence-representations`: Различаются словесный/явный/рекурсивный способы, вычисляется полный ряд переходов общей неоднородной рекурсии; вводятся общая формула словесного и рекурсивного правил, начальное условие и правило приращения квадратичной последовательности.; sources: backend/numeric_stage4.py; nextAction: DONE; batch: A16; previousFinding: Есть явная формула квадратичной последовательности; самостоятельное применение рекурсии ограничено.
- **algebra:** code: 7.2.1.13; goal: Выполнять тождественные преобразования действиями и разложением; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g7-algebraic-identities-complete`: Составные многошаговые выражения преобразуются сочетанием формул, распределительного закона и приведения подобных до требуемой формы.; sources: backend/algebra_stage4.py; nextAction: DONE; batch: A04; previousFinding: Новые семьи проверяют отдельные операции; составное преобразование с выбором раскрытия/разложения ограничено.
- **algebra:** code: 7.2.1.1; goal: Вычислять числовые выражения по свойствам целых степеней; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g7-integer-powers-complete`: Смешанные выражения проверяются точной сокращённой дробью, одновременно отрабатываются правила произведения/частного, отрицательные/нулевые показатели и исходная область определения.; sources: backend/numeric_stage4.py; nextAction: DONE; batch: A01; previousFinding: Основные новые семьи посвящены циклам/масштабированию, а не смешанному числовому выражению с нулевыми и отрицательными показателями.
- **algebra:** code: 7.1.2.3; goal: Знать нулевую и отрицательную степени; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g7-integer-powers-complete`: Самостоятельно проверяются нулевая/отрицательная степень рационального основания, неопределённые нулевые случаи и точное значение без числовой подмены неопределённости.; sources: backend/numeric_stage4.py; nextAction: DONE; batch: A01; previousFinding: Нулевая степень отрабатывается через ОДЗ, но нет самостоятельного смешанного вычисления отрицательных степеней с явной проверкой допустимости. Старое основание про «любое число» не соответствует одной лишь цели знания определения.
- **algebra:** code: 7.2.1.8; goal: Умножать многочлен на одночлен; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g7-polynomial-operations-complete`: Умножается знакопеременный многочлен на одночлен от x,y, сдаётся весь раскрытый результат со всеми членами.; sources: backend/algebra_stage4.py; nextAction: DONE; batch: A04; previousFinding: Нет отдельного генератора полного произведения одночлена на многочлен с несколькими знаками и переменными.
- **algebra:** code: 7.4.1.9; goal: Задавать формулой параллельную или пересекающую прямую; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g7-lines-and-graphical-systems`: Строятся отдельные параллельная и пересекающая прямые через точку: вводятся оба коэффициента и полное правило.; sources: backend/line_stage4.py; nextAction: DONE; batch: A07; previousFinding: parallel_through_point есть; отдельного построения по условию пересечения нет.
- **algebra:** code: 7.2.1.18; goal: Применять основное свойство дроби; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g7-rational-domains-complete`: Вводятся использованный множитель, полный новый числитель/знаменатель и допустимая область применения основного свойства; дополнительный запрет не скрывается.; sources: backend/algebra_stage4.py; nextAction: DONE; batch: A05; previousFinding: Эквивалентность вычисляется, но допустимость преобразования и сохранение исключений не сдаётся.
- **algebra:** code: 7.2.1.4; goal: Перемножать одночлены и представлять одночлен произведением; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g7-polynomial-operations-complete`: Вводится полный недостающий одночлен по заданному множителю, проверяется обратное произведение; прямая практика умножения дополнена обратной.; sources: backend/algebra_stage4.py; nextAction: DONE; batch: A04; previousFinding: monomial_product покрывает прямое умножение; нет обратного разложения одночлена по заданному фактору/ограничениям.
- **algebra:** code: 7.4.2.1; goal: Решать задачи с очень большими или малыми величинами; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g7-scientific-complete`: Для расстояния, общей массы и плотности вводятся сама модель через переменную x, единица и полный нормализованный результат; это не один числовой порядок.; sources: backend/numeric_stage4.py; nextAction: DONE; batch: A02; previousFinding: Практика привязана к сумме и объёму; прикладные отношения и модели очень больших/малых величин ограничены.
- **algebra:** code: 9.3.1.6; goal: Применять бином Ньютона и его свойства; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g9-binomial-complete`: Проверяются полные раскрытые многочлены для нескольких степеней 2–6, заданный член/коэффициент и обе суммы коэффициентов; включены отрицательные и нулевые множители.; sources: backend/numeric_stage4.py; nextAction: DONE; batch: A16; previousFinding: binomial_full раскрывает только куб двучлена, общий показатель/выбор члена не отрабатывается.
- **algebra:** code: 7.1.2.4; goal: Вычислять целую степень и представлять число степенью; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g7-integer-powers-complete`: Вычисляются целые степени и находится полный набор целых показателей фиксированного положительного/отрицательного целого или обратного основания, включая отсутствие решения.; sources: backend/numeric_stage4.py; nextAction: DONE; batch: A01; previousFinding: Нет обратного задания представить заданное допустимое рациональное число целой степенью указанного основания.
- **algebra:** code: 7.1.2.8; goal: Находить значащую часть и порядок; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g7-scientific-complete`: Из исходной ненормализованной записи выделяются точные c и целый n; равносильная, но ненормализованная пара не засчитывается.; sources: backend/numeric_stage4.py; nextAction: DONE; batch: A02; previousFinding: Показатель и коэффициент входят в парные ответы, но отсутствует явное выделение обеих частей из ненормализованной записи.
- **algebra:** code: 7.2.1.16; goal: Распознавать алгебраическую дробь; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g7-rational-domains-complete`: Распознаётся непосредственно записанная дробь P/Q с многочленами и выводятся ограничения её знаменателя; отдельно различаются корневые и тригонометрические числители.; sources: backend/algebra_stage4.py; nextAction: DONE; batch: A05; previousFinding: Три новых семьи действий с дробями не проверяют распознавание самой алгебраической дроби.
- **algebra:** code: 7.2.1.20; goal: Умножать, делить и возводить дроби в степень; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g7-rational-domains-complete`: Полностью выполняются умножение, деление и положительная/нулевая/отрицательная целая степень дроби; проверяется исходная ОДЗ и сокращённость результата.; sources: backend/algebra_stage4.py; nextAction: DONE; batch: A05; previousFinding: Есть умножение и деление; возведение дроби в целую степень и самостоятельная ОДЗ отсутствуют.
- **algebra:** code: 7.1.2.10; goal: Переводить единицы и нормализовать результат; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g7-scientific-complete`: Самостоятельно выполняются прямые/обратные переводы длины, площади, объёма и массы, затем вводятся обе части стандартного вида.; sources: backend/numeric_stage4.py; nextAction: DONE; batch: A02; previousFinding: volume_units проверяет мм3→м3; ряд прочих линейных/квадратных/кубических единиц не отрабатывается самостоятельно.
- **algebra:** code: 8.1.2.1; goal: Применять свойства арифметического корня; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g8-exact-radical-transformations`: Теория и разбор правил произведения/частного с условиями; полностью вводятся точные результаты и отдельно проверяется допустимость обеих частей при отрицательных/нулевых аргументах.; sources: backend/radical_curriculum.py; nextAction: DONE; batch: A12; previousFinding: Операции с корнями представлены выбором готового преобразования, а не свободным точным вводом.
- **algebra:** code: 7.4.1.11; goal: Строить y=ax³ и знать её свойства; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g7-curve-power3`: Полное самостоятельное построение с проверкой всех коэффициентов; отдельные задания проверяют D,E,нули,строгие знаки,монотонность и характерные точки/симметрию. Для гиперболы также асимптоты и четверти; для общей параболы случаи 0/1/2 нулей, для корня начало и преобразования.; sources: backend/curve_curriculum.py; nextAction: DONE; batch: A08; previousFinding: Нет сдачи кубической кривой; числовой параметр не заменяет построение и свойства.
- **algebra:** code: 8.4.1.3; goal: Строить и исследовать общий график ax²+bx+c; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g8-curve-quadratic`: Полное самостоятельное построение с проверкой всех коэффициентов; отдельные задания проверяют D,E,нули,строгие знаки,монотонность и характерные точки/симметрию. Для гиперболы также асимптоты и четверти; для общей параболы случаи 0/1/2 нулей, для корня начало и преобразования.; sources: backend/curve_curriculum.py; nextAction: DONE; batch: A08; previousFinding: general_parabola сдаёт a,h,k, но полный анализ нулей, знаков, области значений и монотонности не спрашивается.
- **algebra:** code: 8.1.2.5; goal: Преобразовывать выражения с корнями; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g8-exact-radical-transformations`: Вводятся полные точные результаты составных радикальных выражений; извлекаются квадратные множители, выполняются деление и сбор подобных, несобранные подобные отклоняются.; sources: backend/radical_curriculum.py; nextAction: DONE; batch: A12; previousFinding: combine_full_radicals ограничен суммой двух положительных кратных sqrt(2) с выбором.
- **algebra:** code: 7.2.1.12; goal: Раскладывать общим множителем и группировкой; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g7-polynomial-operations-complete`: Полностью выносится общий числовой/одночленный множитель, в том числе отрицательный, и самостоятельно выполняется группировка четырёх слагаемых.; sources: backend/algebra_stage4.py; nextAction: DONE; batch: A04; previousFinding: Есть factor_group; требуется разнообразие общего множителя и группировок, включая неочевидный знак и обратную проверку.
- **algebra:** code: 8.2.2.3; goal: Решать квадратные уравнения; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g8-irrational-solution-sets`: К прежним рациональным добавлен полный точный ввод квадратных корней при Δ<0/Δ=0/Δ>0, включая неполные уравнения и иррациональные пары.; sources: backend/irrational_curriculum.py; nextAction: DONE; batch: A13; previousFinding: quadratic_full_roots принимает рациональные корни; иррациональные множества не поддерживаются.
- **algebra:** code: 7.3.3.5; goal: Проверять непротиворечивость частотной таблицы; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g7-statistical-reasoning`: Обнаруживаются ВСЕ нарушения знака, целочисленности, обеих сумм, границ долей, связи r=f/N и соответствия исходным данным; исправляется вся таблица.; sources: backend/statistics_stage4.py; nextAction: DONE; batch: A09; previousFinding: Новый полный редактор проверяет частоты, но нет самостоятельного обнаружения и исправления противоречивой таблицы.
- **algebra:** code: 7.3.3.1; goal: Различать совокупность, случайную выборку, вариационный ряд, варианту; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g7-statistical-reasoning`: Раздельно выделяются генеральная совокупность и выборка объектов, оценивается случайность отбора, вводятся все варианты и полный вариационный ряд с повторами.; sources: backend/statistics_stage4.py; nextAction: DONE; batch: A09; previousFinding: Прежнее основание P об отсутствии целого графика устарело; отдельно ограничено распознавание совокупности/варианты/ряда в смешанном контексте.
- **algebra:** code: 8.2.2.7; goal: Сводить уравнения к квадратным; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g8-irrational-solution-sets`: Сохраняется рациональная практика старых тем; новые биквадратные, модульные и дробные замены возвращают все точные иррациональные корни и сохраняют исходную ОДЗ.; sources: backend/irrational_curriculum.py; nextAction: DONE; batch: A13; previousFinding: Есть биквадратная, обратная и сдвинутая замены; смешанные замены и иррациональный возврат ограничены.
- **algebra:** code: 8.2.2.10; goal: Решать системы линейного и квадратного неравенств; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g8-irrational-solution-sets`: К старым случаям рационального совпадения границ добавлены полные пересечения линейного и квадратного неравенств с точными иррациональными концами.; sources: backend/irrational_curriculum.py; nextAction: DONE; batch: A13; previousFinding: Пересечение линейного и квадратного неравенств ограничено рациональными границами.
- **algebra:** code: 8.2.2.8; goal: Решать квадратные неравенства; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g8-irrational-solution-sets`: Прежние рациональные случаи дополнены полными квадратными неравенствами с иррациональными границами, всеми знаками, двойным корнем и отсутствием корней.; sources: backend/irrational_curriculum.py; nextAction: DONE; batch: A13; previousFinding: Полные рациональные интервалы поддержаны; точные иррациональные границы нет.
- **algebra:** code: 8.2.2.5; goal: Решать квадратные уравнения, содержащие модуль; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g8-irrational-solution-sets`: К прежним модульным задачам добавлены полные иррациональные ветви ∣(x−h)²−d∣=e и замена t=∣x−h∣≥0, с проверкой всех различных корней.; sources: backend/irrational_curriculum.py; nextAction: DONE; batch: A13; previousFinding: Модули покрывают 0–4 рациональных корня, но иррациональный возврат по ветвям не принимается.
- **algebra:** code: 8.3.3.4; goal: Читать и анализировать таблицу, полигон и гистограмму; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g8-statistical-reading`: Таблица, настоящий полигон и гистограмма с неравными ширинами являются условием. Считываются плотности/ширины, вычисляются частоты и доли, различаются все максимальные плотности и частоты, сравнение подкрепляется разностью; исправляются все неверные столбцы.; sources: backend/statistics_stage4.py; nextAction: DONE; batch: A09; previousFinding: Есть построение гистограммы и расчёт плотностей; чтение отдельного полигона/гистограммы как исходного изображения остаётся ограниченным.
- **algebra:** code: 8.2.2.11; goal: Решать системы и совокупности квадратных неравенств; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g8-irrational-solution-sets`: К прежним рациональным системам/совокупностям добавлены полные точные пересечения и объединения двух квадратных неравенств с разными иррациональными границами и строгими/нестрогими знаками.; sources: backend/irrational_curriculum.py; nextAction: DONE; batch: A13; previousFinding: Системы и совокупности поддерживают только рациональные границы.
- **algebra:** code: 7.3.3.7; goal: Анализировать частотную таблицу или полигон; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g7-statistical-reasoning`: Чтение исходной таблицы и настоящего полигона: полный объём, все моды, группы/доли, сравнение с численным основанием; исключается интерполяция как выдуманные наблюдения.; sources: backend/statistics_stage4.py; nextAction: DONE; batch: A09; previousFinding: Полигон уже строится, но чтение готового неизвестного изображения и содержательные выводы ограничены.
- **algebra:** code: 8.2.2.9; goal: Решать рациональные неравенства; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g8-irrational-solution-sets`: Добавлены рациональные неравенства с двумя разными полюсами и иррациональными нулями; отдельный класс сохраняет сокращённые иррациональные полюса. Нестрогость никогда не включает знаменатель-ноль.; sources: backend/irrational_curriculum.py; nextAction: DONE; batch: A13; previousFinding: rational_three_critical содержит один полюс; несколько разных полюсов не оцениваются.
- **algebra:** code: 7.4.3.1; goal: Составлять математическую модель по условию; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g7-authored-text-models`: Ученик вводит все модельные связи, смысл переменных, единицы и физические области. Равносильность проверяется точными коэффициентами с сохранением знака неравенства и всех уравнений; цена/движение, площадь/полёт/совместная работа, полные системы представлены разными контекстами.; sources: backend/text_models_stage4.py; nextAction: DONE; batch: A11; previousFinding: linear_cost/inequality_budget проверяют число, а не запись уравнения/неравенства.
- **algebra:** code: 8.4.3.1; goal: Составлять математическую модель по тексту; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g8-authored-text-models`: Ученик вводит все модельные связи, смысл переменных, единицы и физические области. Равносильность проверяется точными коэффициентами с сохранением знака неравенства и всех уравнений; цена/движение, площадь/полёт/совместная работа, полные системы представлены разными контекстами.; sources: backend/text_models_stage4.py; nextAction: DONE; batch: A11; previousFinding: Есть модель площади прямоугольника, другие контексты квадратной модели ограничены.
- **algebra:** code: 9.2.2.2; goal: Решать нелинейные системы с двумя переменными; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g9-complete-nonlinear-systems`: Вводится полное точное множество действительных пар: парабола/прямая, окружность/прямая, две квадратичные связи до4пар, дробная связь с исходной ОДЗ. Покрыты пустое множество, касание, зависимая кривая и несовместность; порядок пар свободный, потеря ветви не засчитывается.; sources: backend/nonlinear_systems_stage4.py; nextAction: DONE; batch: A14; previousFinding: Текущие модели принимают одну упорядоченную физическую пару; полный набор пар общей нелинейной системы нет.
- **algebra:** code: 9.4.3.1; goal: Составлять математическую модель по тексту; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g9-authored-text-models`: Ученик вводит все модельные связи, смысл переменных, единицы и физические области. Равносильность проверяется точными коэффициентами с сохранением знака неравенства и всех уравнений; цена/движение, площадь/полёт/совместная работа, полные системы представлены разными контекстами.; sources: backend/text_models_stage4.py; nextAction: DONE; batch: A11; previousFinding: text_equation записывает одну квадратичную модель прямоугольника; разнообразие полных систем моделей ограничено.
- **algebra:** code: 9.3.2.5; goal: Решать задачи на геометрическую вероятность; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g9-geometric-probability-measures`: Самостоятельно вводятся общая/благоприятная меры, вероятность и обоснование равномерности для одномерных объединений с перекрытием, кольца, сектора и дополнения подобного треугольника; размерность и квадрат линейного коэффициента проверяются отдельно.; sources: backend/geometric_probability_stage4.py; nextAction: DONE; batch: A21; previousFinding: empirical_geometric ограничен площадью прямоугольника в квадрате; одномерные и прочие модели отсутствуют в самостоятельной практике.
- **algebra:** code: 7.1.2.13; goal: Выполнять приближённые вычисления на калькуляторе; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g7-calculator-calculation-and-display`: В задании доступен реальный ограниченный вычислитель; ученик вводит полное выражение, переносит10-значное показание E по обеим частям, объясняет степень10 и отдельно округляет исходное значение до заданной точности. Проверяются скобки, знак, нормализация и иррациональные промежуточные значения.; sources: backend/calculator_stage4.py; nextAction: DONE; batch: A03; previousFinding: Проверяется округлённый результат, но не самостоятельный расчёт и интерпретация показаний калькулятора.
- **geometry:** code: 7.1.1.9; goal: Смежные и вертикальные углы; status: F; sources: backend/grade7.py::adjacent_angles; backend/grade7.py::vertical_equation; verdict: retained_pending_targeted_review; finding: По прочитанным генераторам теория и применительная практика присутствуют; систематическое доказательство полного навыка не повторялось этим обзором. Статус матрицы не изменён.
- **geometry:** code: 7.1.1.17; goal: Применение суммы углов и следствий; status: F; sources: backend/grade7.py::triangle_angle_missing; backend/grade7.py::triangle_angle_ratio; verdict: retained_pending_targeted_review; finding: По прочитанным генераторам теория и применительная практика присутствуют; систематическое доказательство полного навыка не повторялось этим обзором. Статус матрицы не изменён.
- **geometry:** code: 7.1.1.19; goal: Применение теоремы о внешнем угле; status: F; sources: backend/grade7.py::triangle_angle_external; backend/grade7.py::triangle_angle_ratio; verdict: retained_pending_targeted_review; finding: По прочитанным генераторам теория и применительная практика присутствуют; систематическое доказательство полного навыка не повторялось этим обзором. Статус матрицы не изменён.
- **geometry:** code: 7.1.2.13; goal: Свойства касательной; status: F; sources: backend/grade7.py::circle_tangent_lengths; backend/grade7.py::circle_angle; verdict: retained_pending_targeted_review; finding: По прочитанным генераторам теория и применительная практика присутствуют; систематическое доказательство полного навыка не повторялось этим обзором. Статус матрицы не изменён.
- **geometry:** code: 7.1.3.1; goal: Неравенство треугольника; status: F; sources: backend/grade7.py::triangle_inequality_largest; verdict: retained_pending_targeted_review; finding: По прочитанным генераторам теория и применительная практика присутствуют; систематическое доказательство полного навыка не повторялось этим обзором. Статус матрицы не изменён.
- **geometry:** code: 8.1.3.7; goal: Применение специальных значений для поиска элементов; status: F; sources: backend/complete_grade8.py::trig_all_functions; backend/complete_grade8.py::complementary_functions; backend/complete_grade8.py::special_triangle_sides; verdict: retained_pending_targeted_review; finding: По прочитанным генераторам теория и применительная практика присутствуют; систематическое доказательство полного навыка не повторялось этим обзором. Статус матрицы не изменён.
- **geometry:** code: 8.1.3.11; goal: Вывод и применение площадей параллелограмма и ромба; status: F; sources: backend/grade8.py::parallelogram_area; backend/grade8.py::rhombus_unknown; verdict: criterion_consistency_review; finding: Формулировка включает вывод формулы площади параллелограмма/ромба, но самостоятельный свободный вывод не сдаётся — как у P 8.1.3.12–13. Нужно единообразно решить достаточность разобранного вывода плюс числовой практики; автоматическое понижение не проводилось.
- **geometry:** code: 8.1.3.14; goal: Расстояние между точками; status: F; sources: backend/grade8.py::coordinate_distance; verdict: retained_pending_targeted_review; finding: По прочитанным генераторам теория и применительная практика присутствуют; систематическое доказательство полного навыка не повторялось этим обзором. Статус матрицы не изменён.
- **geometry:** code: 8.1.3.15; goal: Середина отрезка; status: F; sources: backend/grade8.py::midpoint_sum; verdict: evidence_needs_refresh; finding: midpoint_sum принимает сумму, но section_point в complete_grade8.py принимает обе координаты и включает m=n (i+1=j+2); F можно сохранить на совместном основании. Старое описание «обе компоненты вычисляются в midpoint_sum» неточно.
- **geometry:** code: 8.1.3.16; goal: Деление отрезка в заданном отношении; status: F; sources: backend/complete_grade8.py::section_point; backend/complete_grade8.py::general_line; backend/complete_grade8.py::vertical_line; verdict: retained_pending_targeted_review; finding: По прочитанным генераторам теория и применительная практика присутствуют; систематическое доказательство полного навыка не повторялось этим обзором. Статус матрицы не изменён.
- **geometry:** code: 8.1.3.17; goal: Уравнение окружности по центру и радиусу; status: F; sources: backend/circle_curriculum.py; backend/circle_equations.py; backend/graph_answers.py; frontend/graph-exercise.js; tests/test_circle_flows.py; verdict: reviewed_complete; finding: Теория и два разбора; ученик самостоятельно составляет полное уравнение по центру/радиусу, концам диаметра и центру/точке. Проверяются точные коэффициенты полного равенства, включая эквивалентные формы.; priority: P1; batch: G30; nextAction: DONE; previousFinding: Подтверждённое несоответствие формы ответа: circle_chord принимает длину хорды уже заданной окружности. Составление полного уравнения по произвольным центру/радиусу не сдаётся; прямое основание F для формулировки «уравнение окружности по центру и радиусу» слабое. Добавить полный ввод уравнения либо отдельно пересмотреть F.; reviewDate: 2026-12-01
- **geometry:** code: 8.1.3.19; goal: Общее уравнение прямой и прямая через две точки; status: F; sources: backend/complete_grade8.py::section_point; backend/complete_grade8.py::general_line; backend/complete_grade8.py::vertical_line; verdict: retained_pending_targeted_review; finding: По прочитанным генераторам теория и применительная практика присутствуют; систематическое доказательство полного навыка не повторялось этим обзором. Статус матрицы не изменён.
- **geometry:** code: 8.1.3.20; goal: Простейшие координатные задачи; status: F; sources: backend/grade8.py; verdict: retained_pending_targeted_review; finding: По прочитанным генераторам теория и применительная практика присутствуют; систематическое доказательство полного навыка не повторялось этим обзором. Статус матрицы не изменён.
- **geometry:** code: 8.1.3.23; goal: Связи тригонометрических функций дополнительных углов; status: F; sources: backend/complete_grade8.py::trig_all_functions; backend/complete_grade8.py::complementary_functions; backend/complete_grade8.py::special_triangle_sides; verdict: retained_pending_targeted_review; finding: По прочитанным генераторам теория и применительная практика присутствуют; систематическое доказательство полного навыка не повторялось этим обзором. Статус матрицы не изменён.
- **geometry:** code: 9.1.1.1; goal: Вывод и применение длины дуги; status: F; sources: backend/grade9.py::circle_arc; verdict: retained_pending_targeted_review; finding: По прочитанным генераторам теория и применительная практика присутствуют; систематическое доказательство полного навыка не повторялось этим обзором. Статус матрицы не изменён.
- **geometry:** code: 9.1.2.6; goal: Свойства медиан треугольника; status: F; sources: backend/complete_grade9.py::median_center; backend/complete_grade9.py::triangle_radii; backend/complete_grade9.py::tangential_area; verdict: retained_pending_targeted_review; finding: По прочитанным генераторам теория и применительная практика присутствуют; систематическое доказательство полного навыка не повторялось этим обзором. Статус матрицы не изменён.
- **geometry:** code: 9.1.3.1; goal: Координаты вектора; status: F; sources: backend/grade9.py::vector_difference; verdict: retained_pending_targeted_review; finding: По прочитанным генераторам теория и применительная практика присутствуют; систематическое доказательство полного навыка не повторялось этим обзором. Статус матрицы не изменён.
- **geometry:** code: 9.1.3.2; goal: Длина вектора; status: F; sources: backend/complete_grade9.py::vector_angle; backend/complete_grade9.py::vector_length; backend/complete_grade9.py::vector_distributive; backend/complete_grade9.py::vector_kinds; verdict: retained_pending_targeted_review; finding: По прочитанным генераторам теория и применительная практика присутствуют; систематическое доказательство полного навыка не повторялось этим обзором. Статус матрицы не изменён.
- **geometry:** code: 9.1.3.3; goal: Действия над векторами в координатах; status: F; sources: backend/grade9.py::vector_basis; verdict: retained_pending_targeted_review; finding: По прочитанным генераторам теория и применительная практика присутствуют; систематическое доказательство полного навыка не повторялось этим обзором. Статус матрицы не изменён.
- **geometry:** code: 9.1.3.6; goal: Теорема косинусов; status: F; sources: backend/grade9.py::cosine_law_square; backend/grade9.py::triangle_area_squared; verdict: retained_pending_targeted_review; finding: По прочитанным генераторам теория и применительная практика присутствуют; систематическое доказательство полного навыка не повторялось этим обзором. Статус матрицы не изменён.
- **geometry:** code: 9.1.3.7; goal: Теорема синусов; status: F; sources: backend/grade9.py::sine_law_ratio; verdict: retained_pending_targeted_review; finding: По прочитанным генераторам теория и применительная практика присутствуют; систематическое доказательство полного навыка не повторялось этим обзором. Статус матрицы не изменён.
- **geometry:** code: 9.1.4.2; goal: Правила сложения и умножения на число; status: F; sources: backend/grade9.py::vector_basis; verdict: retained_pending_targeted_review; finding: По прочитанным генераторам теория и применительная практика присутствуют; систематическое доказательство полного навыка не повторялось этим обзором. Статус матрицы не изменён.
- **geometry:** code: 9.1.4.3; goal: Условие коллинеарности; status: F; sources: backend/grade9.py::vector_collinear; verdict: retained_pending_targeted_review; finding: По прочитанным генераторам теория и применительная практика присутствуют; систематическое доказательство полного навыка не повторялось этим обзором. Статус матрицы не изменён.
- **geometry:** code: 9.1.4.4; goal: Разложение по двум неколлинеарным векторам; status: F; sources: backend/grade9.py::vector_basis; verdict: response_strength_review; finding: vector_basis принимает только сумму коэффициентов λ+μ. Два неверных коэффициента с правильной суммой различить невозможно. Добавление полной пары коэффициентов сделает наблюдаемым само разложение; текущий F требует методической перепроверки.
- **geometry:** code: 9.1.4.6; goal: Вычислять скалярное произведение; status: F; sources: backend/grade9.py::dot_evaluate; verdict: retained_pending_targeted_review; finding: По прочитанным генераторам теория и применительная практика присутствуют; систематическое доказательство полного навыка не повторялось этим обзором. Статус матрицы не изменён.
- **geometry:** code: 9.1.4.10; goal: Задачи с применением преобразований плоскости; status: F; sources: backend/grade9.py::reflect_axis; backend/grade9.py::rotate_translate; backend/grade9.py::recover_rotation; verdict: retained_pending_targeted_review; finding: По прочитанным генераторам теория и применительная практика присутствуют; систематическое доказательство полного навыка не повторялось этим обзором. Статус матрицы не изменён.
- **geometry:** code: 9.1.4.13; goal: Определение и свойства подобных фигур; status: F; sources: backend/grade9.py; verdict: retained_pending_targeted_review; finding: По прочитанным генераторам теория и применительная практика присутствуют; систематическое доказательство полного навыка не повторялось этим обзором. Статус матрицы не изменён.
- **geometry:** code: 9.1.4.16; goal: Свойство биссектрисы треугольника; status: F; sources: backend/complete_grade9.py::angle_bisector; backend/complete_grade9.py::homothety_coordinates; backend/complete_grade9.py::similarity_choice; verdict: retained_pending_targeted_review; finding: По прочитанным генераторам теория и применительная практика присутствуют; систематическое доказательство полного навыка не повторялось этим обзором. Статус матрицы не изменён.
- **geometry:** code: 9.1.4.17; goal: Площади подобных фигур и коэффициент подобия; status: F; sources: backend/grade9.py::similarity_area; backend/grade9.py::cut_similar; verdict: retained_pending_targeted_review; finding: По прочитанным генераторам теория и применительная практика присутствуют; систематическое доказательство полного навыка не повторялось этим обзором. Статус матрицы не изменён.
- **geometry:** code: 9.1.4.19; goal: Применять векторы к решению задач; status: F; sources: backend/grade9.py; verdict: retained_pending_targeted_review; finding: По прочитанным генераторам теория и применительная практика присутствуют; систематическое доказательство полного навыка не повторялось этим обзором. Статус матрицы не изменён.
- **geometry:** code: 8.1.3.18; goal: Ученик строит и сдаёт всю окружность по каноническому и развёрнутому уравнению. Сервер проверяет все параметры h,k,r² с положительным r², а не отдельную точку или скриншот; начальное построение не является ответом.; status: F; sources: backend/circle_curriculum.py; backend/circle_equations.py; backend/graph_answers.py; frontend/graph-exercise.js; tests/test_circle_flows.py; verdict: reviewed_complete; finding: Ученик строит и сдаёт всю окружность по каноническому и развёрнутому уравнению. Сервер проверяет все параметры h,k,r² с положительным r², а не отдельную точку или скриншот; начальное построение не является ответом.; priority: P1; batch: G30; reviewDate: 2026-12-01; nextAction: DONE
- **geometry:** code: 9.1.4.11; goal: Определение и свойства гомотетии; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g9-whole-figure-transformations`: Определение гомотетии, оба знака коэффициента, масштаб длин/площадей и частные случаи ∣t∣=1 объяснены и проверяются.; sources: backend/figure_stage4.py; nextAction: DONE; batch: G41; previousFinding: Собственный полный образ фигуры не сдаётся; homothety_coordinates ограничена отрицательным k и центром (0,0), а transform_triangle выбирает отражение готового треугольника.
- **geometry:** code: 9.1.4.18; goal: Симметрии правильных многоугольников; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g9-regular-polygon-symmetries`: Правильные n-угольники n=3…10: ученик перечисляет все конкретные оси через метки вершин/середин, полный набор нетождественных поворотов и центральную симметрию. Точное сравнение полных множеств не зависит от порядка, направления оси, масштаба или ориентации рисунка; нечётные и чётные случаи проверяются.; sources: backend/polygon_symmetry.py; nextAction: DONE; batch: G43; previousFinding: polygon_symmetry спрашивает число осей и сумму углов, но не расположение каждой оси/все сохраняющие отражения и повороты.
- **geometry:** code: 9.1.4.12; goal: Построение образов при гомотетии; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g9-whole-figure-transformations`: Сдаются все соответствующие вершины при гомотетии с произвольным в генераторной сетке рациональным коэффициентом, включая отрицательные и дробные.; sources: backend/figure_stage4.py; nextAction: DONE; batch: G41; previousFinding: Собственный полный образ фигуры не сдаётся; homothety_coordinates ограничена отрицательным k и центром (0,0), а transform_triangle выбирает отражение готового треугольника.
- **geometry:** code: 9.1.4.8; goal: Виды и композиции движений, их свойства; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g9-whole-figure-transformations`: Классифицируются движения и свойства сохранения длин/площади/ориентации; выполняются композиции в заданном порядке.; sources: backend/figure_stage4.py; nextAction: DONE; batch: G41; previousFinding: Собственный полный образ фигуры не сдаётся; homothety_coordinates ограничена отрицательным k и центром (0,0), а transform_triangle выбирает отражение готового треугольника.
- **geometry:** code: 7.1.2.3; goal: Распознавание углов секущей; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g7-geometry-concepts-transversals`: Пары определяются по подписанным лучам переставленного схематического рисунка без данного названия; все три признака и обратные свойства, ложные численные случаи и общий перпендикуляр проверяются.; sources: backend/geometry_concepts_stage4.py; nextAction: DONE; batch: G16; previousFinding: parallel_* называет тип углов заранее; нет самостоятельного распознавания полного набора пар и применения всех признаков/свойств.
- **geometry:** code: 7.1.2.12; goal: Положение прямой и окружности или двух окружностей; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g7-geometry-concepts-circles`: Распознаются подписанные центр, радиус, диаметр, хорда, дуга, круг/окружность, центральный/вписанный углы и их меры; точные d,r,R покрывают все положения прямой/окружностей, оба касания, концентричность и совпадение.; sources: backend/geometry_concepts_stage4.py; nextAction: DONE; batch: G11; previousFinding: Не проверяются все распознавания элементов окружности и центрального угла, а two_circles не включает совпадающие окружности.
- **geometry:** code: 8.1.3.2; goal: Определения sin, cos, tg, ctg через стороны; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g8-geometry-concepts-trig`: Самостоятельно выбираются все роли сторон и вводятся sin,cos,tg,ctg точными числами для разных имён, обоих острых углов, поворотов/отражений и пяти рациональных пифагоровых троек.; sources: backend/geometry_concepts_stage4.py; nextAction: DONE; batch: G25; previousFinding: Старая строка про отсутствие ctg устарела: trig_all_functions и complementary_functions уже включают ctg, но в выборе готового набора и рациональных типах.
- **geometry:** code: 7.1.2.11; goal: Определения касательной и секущей; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g7-geometry-concepts-circles`: Распознаются подписанные центр, радиус, диаметр, хорда, дуга, круг/окружность, центральный/вписанный углы и их меры; точные d,r,R покрывают все положения прямой/окружностей, оба касания, концентричность и совпадение.; sources: backend/geometry_concepts_stage4.py; nextAction: DONE; batch: G11; previousFinding: Не проверяются все распознавания элементов окружности и центрального угла, а two_circles не включает совпадающие окружности.
- **geometry:** code: 7.1.1.28; goal: Окружность, круг и их элементы; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g7-geometry-concepts-circles`: Распознаются подписанные центр, радиус, диаметр, хорда, дуга, круг/окружность, центральный/вписанный углы и их меры; точные d,r,R покрывают все положения прямой/окружностей, оба касания, концентричность и совпадение.; sources: backend/geometry_concepts_stage4.py; nextAction: DONE; batch: G11; previousFinding: Не проверяются все распознавания элементов окружности и центрального угла, а two_circles не включает совпадающие окружности.
- **geometry:** code: 7.1.1.29; goal: Центральный угол; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g7-geometry-concepts-circles`: Распознаются подписанные центр, радиус, диаметр, хорда, дуга, круг/окружность, центральный/вписанный углы и их меры; точные d,r,R покрывают все положения прямой/окружностей, оба касания, концентричность и совпадение.; sources: backend/geometry_concepts_stage4.py; nextAction: DONE; batch: G11; previousFinding: Не проверяются все распознавания элементов окружности и центрального угла, а two_circles не включает совпадающие окружности.
- **geometry:** code: 7.1.1.13; goal: Виды треугольников; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g7-geometry-concepts-triangles`: Обе классификации, все допустимые угловые/сторонние виды, перестановки, равенства и невозможные положительные/вырожденные/неположительные условия проверяются самостоятельно.; sources: backend/geometry_concepts_stage4.py; nextAction: DONE; batch: G08; previousFinding: triangle_type классифицирует только по заданным углам; side_angle_order всегда использует A<B<C, не охватывая перестановки, равенства и обратное сравнение.
- **geometry:** code: 7.1.2.5; goal: Применение признаков параллельности; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g7-geometry-concepts-transversals`: Пары определяются по подписанным лучам переставленного схематического рисунка без данного названия; все три признака и обратные свойства, ложные численные случаи и общий перпендикуляр проверяются.; sources: backend/geometry_concepts_stage4.py; nextAction: DONE; batch: G16; previousFinding: parallel_* называет тип углов заранее; нет самостоятельного распознавания полного набора пар и применения всех признаков/свойств.
- **geometry:** code: 7.1.2.7; goal: Применение свойств параллельных прямых; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g7-geometry-concepts-transversals`: Пары определяются по подписанным лучам переставленного схематического рисунка без данного названия; все три признака и обратные свойства, ложные численные случаи и общий перпендикуляр проверяются.; sources: backend/geometry_concepts_stage4.py; nextAction: DONE; batch: G16; previousFinding: parallel_* называет тип углов заранее; нет самостоятельного распознавания полного набора пар и применения всех признаков/свойств.
- **geometry:** code: 8.1.1.3; goal: Определение параллелограмма; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g8-geometry-concepts-quadrilaterals`: Точные предикаты всех четырёх вершин распознают параллелограммы, включённые классы и все виды трапеций при РОВНО одной параллельной паре; различаются достаточные условия, вводится любой собственный выпуклый контрпример.; sources: backend/geometry_concepts_stage4.py; nextAction: DONE; batch: G21; previousFinding: Нет систематического распознавания параллелограмма/всех видов трапеции; существующие вычисления используют заранее названную фигуру.
- **geometry:** code: 8.1.1.11; goal: Определение, виды и свойства трапеции; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g8-geometry-concepts-quadrilaterals`: Точные предикаты всех четырёх вершин распознают параллелограммы, включённые классы и все виды трапеций при РОВНО одной параллельной паре; различаются достаточные условия, вводится любой собственный выпуклый контрпример.; sources: backend/geometry_concepts_stage4.py; nextAction: DONE; batch: G21; previousFinding: Нет систематического распознавания параллелограмма/всех видов трапеции; существующие вычисления используют заранее названную фигуру.
- **geometry:** code: 7.1.1.15; goal: Сравнение высот треугольников разных видов; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g7-triangle-special-line-constructions`: Самостоятельно задаются все точки медианы, высоты, внутренней биссектрисы, средней линии и вся прямая серединного перпендикуляра. Точные радикальные предикаты проверяют середины, инцидентность, перпендикулярность, внутреннее деление угла; все три высоты, положения оснований и сравнения. Острые/прямые/тупые, равнобедренные и равносторонний случаи и совпадения включены.; sources: backend/triangle_constructions.py; nextAction: DONE; batch: G07; previousFinding: Нет самостоятельного изображения всех особых линий и их расположения для остроугольного, прямоугольного и тупоугольного треугольников.
- **geometry:** code: 7.1.1.14; goal: Элементы равностороннего, равнобедренного и прямоугольного треугольников; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g7-triangle-special-line-constructions`: Самостоятельно задаются все точки медианы, высоты, внутренней биссектрисы, средней линии и вся прямая серединного перпендикуляра. Точные радикальные предикаты проверяют середины, инцидентность, перпендикулярность, внутреннее деление угла; все три высоты, положения оснований и сравнения. Острые/прямые/тупые, равнобедренные и равносторонний случаи и совпадения включены.; sources: backend/triangle_constructions.py; nextAction: DONE; batch: G07; previousFinding: Нет самостоятельного изображения всех особых линий и их расположения для остроугольного, прямоугольного и тупоугольного треугольников.
- **geometry:** code: 7.1.1.12; goal: Медиана, биссектриса, высота, серединный перпендикуляр, средняя линия; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g7-triangle-special-line-constructions`: Самостоятельно задаются все точки медианы, высоты, внутренней биссектрисы, средней линии и вся прямая серединного перпендикуляра. Точные радикальные предикаты проверяют середины, инцидентность, перпендикулярность, внутреннее деление угла; все три высоты, положения оснований и сравнения. Острые/прямые/тупые, равнобедренные и равносторонний случаи и совпадения включены.; sources: backend/triangle_constructions.py; nextAction: DONE; batch: G07; previousFinding: Нет самостоятельного изображения всех особых линий и их расположения для остроугольного, прямоугольного и тупоугольного треугольников.
- **geometry:** code: 9.1.4.1; goal: Определения векторов, включая нулевой и единичный; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g9-geometric-vectors-and-angles`: По смещённым стрелкам самостоятельно определяются нулевые/единичные, равные/противоположные/коллинеарные/сонаправленные случаи; строятся оба конца равного и противоположного из заданной точки, включая нулевую и наклонную единичную конфигурации.; sources: backend/vector_geometry_stage4.py; nextAction: DONE; batch: G40; previousFinding: vector_kinds проверяет только нулевой/единичный/иной; равные и противоположные векторы практически не различаются.
- **geometry:** code: 9.1.4.5; goal: Определение угла между двумя векторами; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g9-geometric-vectors-and-angles`: Геометрическое определение реализовано переносом ОБОИХ полных векторов к общей точке и собственной отметкой меньшего угла; одного готового числа недостаточно, нулевой случай отделён.; sources: backend/vector_geometry_stage4.py; nextAction: DONE; batch: G37; previousFinding: vector_angle использует только осевые конфигурации 0/90/180 градусов.
- **geometry:** code: 9.1.3.5; goal: Угол между векторами; status: F; verdict: reviewed_complete; reviewDate: 2026-12-01; finding: `g9-geometric-vectors-and-angles`: Оба вектора самостоятельно переносятся к общему началу, вводятся компоненты концов, скалярное произведение и квадраты длин; отмечается меньшая область угла, вычисляется величина до0.01°. Разные четверти, наклонные,0/90/180°, острые/тупые и неопределённость у нулевого проверяются.; sources: backend/vector_geometry_stage4.py; nextAction: DONE; batch: G37; previousFinding: vector_angle использует только осевые конфигурации 0/90/180 градусов.

## Дополнительные замечания обзоров

- **algebra:** 2026-11-30 (stage 1): Прочитаны все 135 актуальных поцелевых строк: 65 F и 70 P (37/16/17 P по 7/8/9 классу). Все 70 P включены ровно один раз; предмет входит в ключ цели.
- **algebra:** 2026-11-30 (stage 1): Это статический аудит исходников и выборочные реальные вызовы генераторов, а не новое методическое подтверждение всех 65 F. Матрицы и GOAL_EVIDENCE не изменены; автоматических повышений нет.
- **algebra:** 2026-11-30 (stage 1): Проверены исходники всех уникальных генераторов, перечисленных в sources, и по три допустимых набора (0,0),(4,5),(9,9); это не полный перебор банка. Полный регрессионный прогон выполняет основной агент.
- **algebra:** 2026-11-30 (stage 1): Формулировки gap уточняют старые групповые основания: например, отсутствие всего графика не обосновывает P для понятий совокупности или непротиворечивости таблицы. Требуется отдельная самостоятельная проверка соответствующего навыка.
- **algebra:** 2026-11-30 (stage 1): В исторических разделах audit/algebra.md есть утверждения об отсутствии полных многочленов, гистограмм и тригонометрии, которые уже не описывают текущие complete_grade*/statistics_curriculum. Для очереди использованы актуальные строки и код.
- **algebra:** 2026-11-30 (stage 1): backend/expressions.py принимает ограниченные рациональные выражения; backend/solution_sets.py использует Fraction для конечных корней/границ. Радикалы, периодические множества углов, двумерные области и множества пар требуют новых форматов. Desmos не заменяет эти валидаторы.
- **algebra:** 2026-11-30 (stage 1): План A17 оставляет P при отсутствии действительно самостоятельной доказательной части; не предлагается универсальная проверка свободного естественного языка через LLM.
- **algebra:** 2026-11-30 (stage 1): Полевое происхождение чисел нельзя установить детерминированно по таблице; A10 проверяет план и согласованность, а оставшиеся методические ограничения описывает явно.
- **algebra:** 2026-11-30 (stage 1): Права Graphing/Geometry/программного управления и проверки необходимо уточнить у Desmos для реального ключа. Название инструмента в плане не обещает доступ к платной функции.
- **algebra:** 2026-11-30 (stage 1): Основной агент отдельно подтвердил 170 базовых Python-тестов и полный math_probe; точные команды и ограничения записаны в audit/STAGE1_BASELINE.md. Эти результаты не являются новым подтверждением всех F.
- **geometry:** 2026-11-30 (stage 1): Проверены все 127 строк исходной матрицы: 30 F, 97 P; 7 класс 46 P, 8 класс 28 P, 9 класс 23 P. Матрицы не изменялись.
- **geometry:** 2026-11-30 (stage 1): Чтение текущих генераторов выявило дрейф текста: 7.1.1.22 cong​​ruence_sss больше не сообщает равенство заранее; 8.1.3.2 уже имеет ctg в trig_all_functions/complementary_functions. Поэтому копия старого evidence сохранена отдельно от уточнённого gap.
- **geometry:** 2026-11-30 (stage 1): В graph_answers.py MODEL_KEYS только line/parabola; geometry.js рисует учебные схемы, но не является самостоятельным инструментом циркульно-линейных построений. Desmos не заменяет серверный валидатор.
- **geometry:** 2026-11-30 (stage 1): Рекомендуемый первый геометрический пакет G30: построение окружности по уравнению, связанный с усилением 8.1.3.17; далее G37/G42/G11, затем инфраструктура G13 для самостоятельных построений. Подключение Desmos требует отдельной проверки лицензии и реального ключа.
- **geometry:** 2026-11-30 (stage 1): Пакеты — группировка по механизму, а не обещание сделать весь большой блок доказательств за одно обращение. G03/G20/G26 при реализации дробить на небольшие поднаборы по теоремам.
- **geometry:** 2026-11-30 (stage 1): Статусы F не повышать автоматически, P не считать дефектом вычисления. Свободный вывод и построение доказываются учебным действием, не числом вариантов.
- **geometry:** 2026-11-30 (stage 1): Аудит проверяет соответствие текущему локальному реестру. Официальная программа в этом независимом проходе не перечитывалась; юридическая актуальность 262 целей этим не подтверждена.
- **geometry:** 2026-11-30 (stage 1): Код в ходе этого задания не изменялся; новые тесты и браузерный прогон здесь не запускались. Базовые проверки выполняет основной агент.

## Пакеты

| Пакет | Приоритет | Целей | Коды | Инструменты |
|---|---|---:|---|---|
| A18 | P1 | 3 | 9.1.1.2, 9.2.4.1, 9.2.4.2 | Desmos Graphing / свой редактор |
| G02 | P1 | 1 | 7.1.1.3 | доказательство |
| G08 | P1 | 1 | 7.1.1.20 | без виджета |
| G27 | P1 | 2 | 8.1.3.8, 8.1.3.24 | символьный ввод |
| G31 | P1 | 1 | 9.1.1.2 | символьный ввод |
| G35 | P1 | 2 | 9.1.2.4, 9.1.2.5 | символьный ввод |
| G38 | P1 | 2 | 9.1.3.8, 9.1.3.9 | символьный ввод |
| G42 | P1 | 2 | 9.1.4.14, 9.1.4.15 | без виджета |
| A10 | P2 | 1 | 7.3.3.3 | таблица |
| A15 | P2 | 2 | 9.2.2.3, 9.2.2.4 | Desmos Graphing / свой редактор |
| A19 | P2 | 2 | 9.2.4.5, 9.2.4.6 | символьный ввод / Desmos Graphing |
| A20 | P2 | 4 | 9.2.4.3, 9.2.4.4, 9.2.4.7, 9.2.4.8 | символьный ввод |
| G01 | P2 | 2 | 7.1.1.1, 7.1.1.2 | Desmos Geometry / свой редактор |
| G04 | P2 | 2 | 7.1.1.5, 7.1.1.7 | Desmos Geometry / свой редактор |
| G05 | P2 | 2 | 7.1.1.6, 7.1.1.8 | Desmos Geometry / свой редактор |
| G06 | P2 | 1 | 7.1.1.11 | Desmos Geometry / свой редактор |
| G10 | P2 | 4 | 7.1.1.23, 7.1.1.24, 7.1.1.26, 7.1.1.27 | без виджета |
| G13 | P2 | 3 | 7.1.2.16, 7.1.2.17, 7.1.2.18 | Desmos Geometry / свой редактор |
| G14 | P2 | 4 | 7.1.1.32, 7.1.2.8, 7.1.2.9, 7.1.2.10 | Desmos Geometry / свой редактор |
| G15 | P2 | 2 | 7.1.2.1, 7.1.2.2 | свой редактор |
| G18 | P2 | 2 | 7.1.2.14, 7.1.2.15 | Desmos Geometry / свой редактор |
| G19 | P2 | 1 | 8.1.1.1 | свой редактор |
| G23 | P2 | 3 | 8.1.1.9, 8.1.1.10, 8.1.3.5 | Desmos Geometry / свой редактор |
| G28 | P2 | 2 | 8.1.3.9, 8.1.3.10 | свой редактор |
| G34 | P2 | 1 | 9.1.2.3 | Desmos Geometry / свой редактор |
| G39 | P2 | 1 | 9.1.3.10 | без виджета |
| G41 | P2 | 1 | 9.1.4.9 | Desmos Geometry / свой редактор |
| A17 | P3 | 1 | 9.2.3.3 | доказательство |
| G03 | P3 | 4 | 7.1.1.4, 7.1.1.10, 7.1.1.16, 7.1.1.18 | доказательство |
| G09 | P3 | 3 | 7.1.1.21, 7.1.1.22, 7.1.1.25 | доказательство |
| G12 | P3 | 2 | 7.1.1.30, 7.1.1.31 | доказательство |
| G17 | P3 | 2 | 7.1.2.4, 7.1.2.6 | доказательство |
| G20 | P3 | 4 | 8.1.1.2, 8.1.1.4, 8.1.1.5, 8.1.1.6 | доказательство |
| G22 | P3 | 4 | 8.1.1.7, 8.1.1.8, 8.1.1.12, 8.1.1.13 | доказательство |
| G24 | P3 | 1 | 8.1.3.1 | доказательство |
| G26 | P3 | 5 | 8.1.3.3, 8.1.3.4, 8.1.3.6, 8.1.3.21, 8.1.3.22 | доказательство |
| G29 | P3 | 2 | 8.1.3.12, 8.1.3.13 | доказательство |
| G32 | P3 | 3 | 9.1.1.3, 9.1.1.4, 9.1.2.1 | доказательство |
| G33 | P3 | 1 | 9.1.2.2 | доказательство |
| G36 | P3 | 2 | 9.1.3.4, 9.1.4.7 | доказательство |

## Полный реестр

### Пакет A18

#### algebra 9.1.1.2 — Отмечать углы и числовые значения на единичной окружности

- Исходно: **P**, приоритет **P1**.
- Основание матрицы: `g9-course-trig-circle`: Сдаются обе точные координаты единичной окружности; самостоятельная установка точки на чертеже не оценивается.
- Проверенный код: `backend/complete_grade9.py::radians_back`; `backend/complete_grade9.py::unit_coordinates`; `backend/complete_grade9.py::cotangent_value`; `backend/grade9.py::radians_from_degrees`; `backend/grade9.py::degree_winding`; `backend/grade9.py::circle_rays`
- Пробел: unit_coordinates принимает готовые рациональные координаты, нет установки точки/угла на окружности.
- Действие ученика: Устанавливает угол и точку с учётом ориентации и полных оборотов, сдаёт точные координаты.
- Проверка: Проверять угол с учётом оборотов и ориентации, обе координаты, все четыре функции и их области; полюса не заменять нулём.
- Инструмент: Desmos Graphing / свой редактор
- Зависимости: Единичная окружность, явная единица угла, точные координаты; A12 для радикалов.
- Приёмка: Для 9.1.1.2: есть теория и разбор именно действия «Устанавливает угол и точку с учётом ориентации и полных оборотов, сдаёт точные координаты.»; самостоятельная практика разных случаев проверяет его целиком; независимые правильные/неверные/граничные ответы и пользовательский сценарий пройдены. Если доказательная или свободная часть не реализована, сохранить P с точным остатком.

#### algebra 9.2.4.1 — Знать определения sin, cos, tan, cot

- Исходно: **P**, приоритет **P1**.
- Основание матрицы: `g9-course-trig-circle`: Определены все четыре функции с областями, котангенс самостоятельно вычисляется; распознавание определений ограничено.
- Проверенный код: `backend/complete_grade9.py::radians_back`; `backend/complete_grade9.py::unit_coordinates`; `backend/complete_grade9.py::cotangent_value`; `backend/grade9.py::radians_from_degrees`; `backend/grade9.py::degree_winding`; `backend/grade9.py::circle_rays`
- Пробел: Есть определения и отдельный cotangent_value, не систематическое распознавание всех четырёх функций и их допустимости.
- Действие ученика: По точке/координатам задаёт sin,cos,tan,cot и отмечает неопределённые случаи.
- Проверка: Проверять угол с учётом оборотов и ориентации, обе координаты, все четыре функции и их области; полюса не заменять нулём.
- Инструмент: Desmos Graphing / свой редактор
- Зависимости: Единичная окружность, явная единица угла, точные координаты; A12 для радикалов.
- Приёмка: Для 9.2.4.1: есть теория и разбор именно действия «По точке/координатам задаёт sin,cos,tan,cot и отмечает неопределённые случаи.»; самостоятельная практика разных случаев проверяет его целиком; независимые правильные/неверные/граничные ответы и пользовательский сценарий пройдены. Если доказательная или свободная часть не реализована, сохранить P с точным остатком.

#### algebra 9.2.4.2 — Связывать координаты точки на окружности с функциями угла

- Исходно: **P**, приоритет **P1**.
- Основание матрицы: `g9-course-trig-circle`: Координаты и отношения вычисляются, четыре функции в одной самостоятельной задаче ещё не сдаётся.
- Проверенный код: `backend/complete_grade9.py::radians_back`; `backend/complete_grade9.py::unit_coordinates`; `backend/complete_grade9.py::cotangent_value`; `backend/grade9.py::radians_from_degrees`; `backend/grade9.py::degree_winding`; `backend/grade9.py::circle_rays`
- Пробел: Две координаты и отдельный котангенс не проверяют всю связь четырёх функций в одной конфигурации.
- Действие ученика: Сдаёт четыре функции по одной точке и объясняет отношения координат.
- Проверка: Проверять угол с учётом оборотов и ориентации, обе координаты, все четыре функции и их области; полюса не заменять нулём.
- Инструмент: Desmos Graphing / свой редактор
- Зависимости: Единичная окружность, явная единица угла, точные координаты; A12 для радикалов.
- Приёмка: Для 9.2.4.2: есть теория и разбор именно действия «Сдаёт четыре функции по одной точке и объясняет отношения координат.»; самостоятельная практика разных случаев проверяет его целиком; независимые правильные/неверные/граничные ответы и пользовательский сценарий пройдены. Если доказательная или свободная часть не реализована, сохранить P с точным остатком.

### Пакет G02

#### geometry 7.1.1.3 — Аксиома и теорема, условие и заключение

- Исходно: **P**, приоритет **P1**.
- Основание матрицы: `g7-course-axioms`: Добавлены определения и различения, произвольное совмещение фигур не проверяется.
- Проверенный код: `backend/complete_grade7.py::incidence_axiom`; `backend/complete_grade7.py::point_order`; `backend/complete_grade7.py::angle_layoff`; `backend/complete_grade7.py::triangle_copy`; `backend/complete_grade7.py::parallel_axiom`; `backend/curriculum_extensions.py::theorem_parts`; `backend/curriculum_extensions.py::direct_proof`; `backend/curriculum_extensions.py::contradiction`
- Пробел: Теория различает аксиому/теорему, но отдельной смешанной практики условия, заключения и обратного утверждения нет; заметка о совмещении фигур не соответствует этому пробелу.
- Действие ученика: Для новых утверждений самостоятельно указывает посылки, заключение, тип утверждения и обратную формулировку.
- Проверка: Проверить наборы логических атомов и направление импликации, включая ложные обращения; без LLM.
- Инструмент: доказательство
- Зависимости: ограниченный язык логических утверждений
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Для новых утверждений самостоятельно указывает посылки, заключение, тип утверждения и обратную формулировку. Проверка: Проверить наборы логических атомов и направление импликации, включая ложные обращения; без LLM. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

### Пакет G08

#### geometry 7.1.1.20 — Соотношение между сторонами и углами

- Исходно: **P**, приоритет **P1**.
- Основание матрицы: `g7-course-triangle-types`: Классификация по углам, положение высоты и сравнение сторон практикуются; все конфигурации и доказательства не проверяются. `g7-geometry-concepts-triangles`: Прямые и обратные сравнения всех пар сторон/углов с перестановками и равенствами вводятся самостоятельно; общее доказательство теоремы пока не проверяется.
- Проверенный код: `backend/complete_grade7.py::triangle_type`; `backend/complete_grade7.py::side_angle_order`; `backend/complete_grade7.py::height_location`; `backend/geometry_concepts_stage4.py`
- Пробел: `g7-course-triangle-types`: Классификация по углам, положение высоты и сравнение сторон практикуются; все конфигурации и доказательства не проверяются. `g7-geometry-concepts-triangles`: Прямые и обратные сравнения всех пар сторон/углов с перестановками и равенствами вводятся самостоятельно; общее доказательство теоремы пока не проверяется.
- Действие ученика: Классифицирует по сторонам и углам, сопоставляет расположенные иначе стороны/углы, равные элементы и невозможные условия.
- Проверка: Сопоставить все перестановки, случаи равенства, суммы углов и строгие неравенства треугольника; обоснование соотношения оценивать отдельно.
- Инструмент: без виджета
- Зависимости: динамический чертёж полезен для исследования, проверяемые наборы ответов
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Классифицирует по сторонам и углам, сопоставляет расположенные иначе стороны/углы, равные элементы и невозможные условия. Проверка: Сопоставить все перестановки, случаи равенства, суммы углов и строгие неравенства треугольника; обоснование соотношения оценивать отдельно. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

### Пакет G27

#### geometry 8.1.3.24 — Восстановление других тригонометрических функций по известной

- Исходно: **P**, приоритет **P1**.
- Основание матрицы: `g8-course-right-triangle`: Восстанавливаются все функции по синусу в десяти рациональных типах; иррациональные исходные отношения требуют расширения.
- Проверенный код: `backend/complete_grade8.py::trig_all_functions`; `backend/complete_grade8.py::complementary_functions`; `backend/complete_grade8.py::special_triangle_sides`
- Пробел: Нет полного решения прямоугольного треугольника, включая восстановление угла; восстановление функций ограничено рациональными пифагоровыми отношениями.
- Действие ученика: Вводит все неизвестные стороны/углы или полный набор функций, включая точные иррациональные случаи.
- Проверка: Проверить существование треугольника, точные радикалы/дроби, суммы углов, стороны относительно заданного угла; для приближённых углов явно задать округление и допуск.
- Инструмент: символьный ввод
- Зависимости: точные радикалы/составные ответы; обратные тригонометрические функции с оговорённым округлением
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Вводит все неизвестные стороны/углы или полный набор функций, включая точные иррациональные случаи. Проверка: Проверить существование треугольника, точные радикалы/дроби, суммы углов, стороны относительно заданного угла; для приближённых углов явно задать округление и допуск. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

#### geometry 8.1.3.8 — Решение прямоугольного треугольника по двум элементам

- Исходно: **P**, приоритет **P1**.
- Основание матрицы: Примеры и задачи находят катеты или высоту, но нет полноценной задачи на стороны и углы, включая восстановление угла.
- Проверенный код: `backend/grade8.py`
- Пробел: Нет полного решения прямоугольного треугольника, включая восстановление угла; восстановление функций ограничено рациональными пифагоровыми отношениями.
- Действие ученика: Вводит все неизвестные стороны/углы или полный набор функций, включая точные иррациональные случаи.
- Проверка: Проверить существование треугольника, точные радикалы/дроби, суммы углов, стороны относительно заданного угла; для приближённых углов явно задать округление и допуск.
- Инструмент: символьный ввод
- Зависимости: точные радикалы/составные ответы; обратные тригонометрические функции с оговорённым округлением
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Вводит все неизвестные стороны/углы или полный набор функций, включая точные иррациональные случаи. Проверка: Проверить существование треугольника, точные радикалы/дроби, суммы углов, стороны относительно заданного угла; для приближённых углов явно задать округление и допуск. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

### Пакет G31

#### geometry 9.1.1.2 — Вывод и применение площадей сектора и сегмента

- Исходно: **P**, приоритет **P1**.
- Основание матрицы: Сектор корректно объяснён и отработан `sector_difference/sector_from_chord`; сегмент и его различение с сектором отсутствуют.
- Проверенный код: `backend/grade9.py::sector_difference`; `backend/grade9.py::sector_from_chord`
- Пробел: sector_difference/sector_from_chord вычисляют сектор, но нет площади сегмента и явного различения сектора/сегмента.
- Действие ученика: Отмечает нужную область, выбирает малый/большой сегмент и вычисляет площадь через сектор и треугольник.
- Проверка: Проверить ориентированный центральный угол и единицы; площадь малого/большого сегмента, случаи 180 градусов, неотрицательность и суммы с площадью круга.
- Инструмент: символьный ввод
- Зависимости: ответы с pi и радикалами либо оговорённый допуск; диаграмма области
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Отмечает нужную область, выбирает малый/большой сегмент и вычисляет площадь через сектор и треугольник. Проверка: Проверить ориентированный центральный угол и единицы; площадь малого/большого сегмента, случаи 180 градусов, неотрицательность и суммы с площадью круга. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

### Пакет G35

#### geometry 9.1.2.4 — Радиусы вписанной и описанной окружностей правильного многоугольника

- Исходно: **P**, приоритет **P1**.
- Основание матрицы: `g9-course-regular-polygons`: Общие формулы и примеры, самостоятельные R² квадрата; радиусы всех n-угольников пока не проверяются.
- Проверенный код: `backend/complete_grade7.py::n`; `backend/complete_grade8.py::n`; `backend/complete_grade9.py::regular_angles`; `backend/complete_grade9.py::square_radii`; `backend/complete_grade9.py::polygon_symmetry`
- Пробел: Практика радиусов ограничена квадратом; общие тригонометрические формулы радиусов, стороны, периметра и площади остаются теорией.
- Действие ученика: Самостоятельно вычисляет разные элементы правильных n-угольников по разным исходным данным и выбирает согласованные формулы.
- Проверка: Точные случаи n=3,4,6,8 и общие выражения sin(pi/n),cos(pi/n); проверка n>=3, положительности, преобразования R/r и согласованности S=Pr/2.
- Инструмент: символьный ввод
- Зависимости: точные радикалы/ограниченный язык trig-констант; вычислительная альтернатива с заданным округлением
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Самостоятельно вычисляет разные элементы правильных n-угольников по разным исходным данным и выбирает согласованные формулы. Проверка: Точные случаи n=3,4,6,8 и общие выражения sin(pi/n),cos(pi/n); проверка n>=3, положительности, преобразования R/r и согласованности S=Pr/2. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

#### geometry 9.1.2.5 — Формулы сторон, периметра, площади и радиусов правильного многоугольника

- Исходно: **P**, приоритет **P1**.
- Основание матрицы: `g9-course-regular-polygons`: Отрабатываются периметр, углы, площадь и радиус квадрата; общие тригонометрические формулы даны в теории.
- Проверенный код: `backend/complete_grade9.py::regular_angles`; `backend/complete_grade9.py::square_radii`; `backend/complete_grade9.py::polygon_symmetry`
- Пробел: Практика радиусов ограничена квадратом; общие тригонометрические формулы радиусов, стороны, периметра и площади остаются теорией.
- Действие ученика: Самостоятельно вычисляет разные элементы правильных n-угольников по разным исходным данным и выбирает согласованные формулы.
- Проверка: Точные случаи n=3,4,6,8 и общие выражения sin(pi/n),cos(pi/n); проверка n>=3, положительности, преобразования R/r и согласованности S=Pr/2.
- Инструмент: символьный ввод
- Зависимости: точные радикалы/ограниченный язык trig-констант; вычислительная альтернатива с заданным округлением
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Самостоятельно вычисляет разные элементы правильных n-угольников по разным исходным данным и выбирает согласованные формулы. Проверка: Точные случаи n=3,4,6,8 и общие выражения sin(pi/n),cos(pi/n); проверка n>=3, положительности, преобразования R/r и согласованности S=Pr/2. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

### Пакет G38

#### geometry 9.1.3.8 — Площадь вписанного треугольника и описанного многоугольника

- Исходно: **P**, приоритет **P1**.
- Основание матрицы: `g9-course-centers`: Обе формулы площади выведены и применяются; практика вписанного треугольника пока ограничена прямоугольными.
- Проверенный код: `backend/complete_grade9.py::median_center`; `backend/complete_grade9.py::triangle_radii`; `backend/complete_grade9.py::tangential_area`
- Пробел: triangle_radii использует только подобные треугольники 3:4:5; произвольный вписанный треугольник не отрабатывается.
- Действие ученика: Вычисляет площадь и r,R для остроугольных/тупоугольных треугольников и описанных многоугольников из разных наборов данных.
- Проверка: Проверить невырожденность, S по независимой формуле, R=abc/(4S),r=S/p, единицы; покрыть непрямоугольные конфигурации и нерациональные ответы.
- Инструмент: символьный ввод
- Зависимости: точные радикалы/дроби; G27; G35
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Вычисляет площадь и r,R для остроугольных/тупоугольных треугольников и описанных многоугольников из разных наборов данных. Проверка: Проверить невырожденность, S по независимой формуле, R=abc/(4S),r=S/p, единицы; покрыть непрямоугольные конфигурации и нерациональные ответы. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

#### geometry 9.1.3.9 — Радиус через площадь вписанного или описанного треугольника

- Исходно: **P**, приоритет **P1**.
- Основание матрицы: `g9-course-centers`: R через площадь и r через полупериметр вычисляются для прямоугольных треугольников; произвольные треугольники ещё нужны.
- Проверенный код: `backend/complete_grade9.py::median_center`; `backend/complete_grade9.py::triangle_radii`; `backend/complete_grade9.py::tangential_area`
- Пробел: triangle_radii использует только подобные треугольники 3:4:5; произвольный вписанный треугольник не отрабатывается.
- Действие ученика: Вычисляет площадь и r,R для остроугольных/тупоугольных треугольников и описанных многоугольников из разных наборов данных.
- Проверка: Проверить невырожденность, S по независимой формуле, R=abc/(4S),r=S/p, единицы; покрыть непрямоугольные конфигурации и нерациональные ответы.
- Инструмент: символьный ввод
- Зависимости: точные радикалы/дроби; G27; G35
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Вычисляет площадь и r,R для остроугольных/тупоугольных треугольников и описанных многоугольников из разных наборов данных. Проверка: Проверить невырожденность, S по независимой формуле, R=abc/(4S),r=S/p, единицы; покрыть непрямоугольные конфигурации и нерациональные ответы. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

### Пакет G42

#### geometry 9.1.4.14 — Признаки подобия треугольников

- Исходно: **P**, приоритет **P1**.
- Основание матрицы: `g9-course-similarity`: Все три признака сформулированы, в практике выбирается SSS; смешанные SAS/AA пока ограничены.
- Проверенный код: `backend/complete_grade9.py::angle_bisector`; `backend/complete_grade9.py::homothety_coordinates`; `backend/complete_grade9.py::similarity_choice`
- Пробел: similarity_choice содержит только SSS, специальный признак прямоугольных треугольников лишь объяснён.
- Действие ученика: На незнакомых конфигурациях выбирает и применяет AA,SAS,SSS и специальные признаки прямоугольных треугольников, отличает недостаточные данные.
- Проверка: Проверить все соответствия вершин/отношения, угол между сторонами для SAS, прямые углы и ложные критерии, применять в самостоятельной задаче.
- Инструмент: без виджета
- Зависимости: смешанные конфигурации и семейства, точная проверка отношений
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: На незнакомых конфигурациях выбирает и применяет AA,SAS,SSS и специальные признаки прямоугольных треугольников, отличает недостаточные данные. Проверка: Проверить все соответствия вершин/отношения, угол между сторонами для SAS, прямые углы и ложные критерии, применять в самостоятельной задаче. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

#### geometry 9.1.4.15 — Подобие прямоугольных треугольников

- Исходно: **P**, приоритет **P1**.
- Основание матрицы: Рассмотрен подобный фрагмент прямоугольного треугольника; специальных признаков и самостоятельных задач на их выбор нет. Метрическое применение есть в 8 классе. Дополнение 19 ноября: `g9-course-similarity`: Специальный признак по острому углу объяснён без отдельного генератора.
- Проверенный код: `backend/complete_grade9.py::angle_bisector`; `backend/complete_grade9.py::homothety_coordinates`; `backend/complete_grade9.py::similarity_choice`
- Пробел: similarity_choice содержит только SSS, специальный признак прямоугольных треугольников лишь объяснён.
- Действие ученика: На незнакомых конфигурациях выбирает и применяет AA,SAS,SSS и специальные признаки прямоугольных треугольников, отличает недостаточные данные.
- Проверка: Проверить все соответствия вершин/отношения, угол между сторонами для SAS, прямые углы и ложные критерии, применять в самостоятельной задаче.
- Инструмент: без виджета
- Зависимости: смешанные конфигурации и семейства, точная проверка отношений
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: На незнакомых конфигурациях выбирает и применяет AA,SAS,SSS и специальные признаки прямоугольных треугольников, отличает недостаточные данные. Проверка: Проверить все соответствия вершин/отношения, угол между сторонами для SAS, прямые углы и ложные критерии, применять в самостоятельной задаче. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

### Пакет A10

#### algebra 7.3.3.3 — Собирать данные и оформлять в таблицу

- Исходно: **P**, приоритет **P2**.
- Основание матрицы: `g7-course-statistics`: Сбор, случайный план и полная таблица обучаются и проверяются; реальное самостоятельное полевое измерение не наблюдается. `g7-own-observations`: Есть неперсональная тема/метод, ввод собственных значений и всех строк частотной таблицы; сервер точно проверяет согласованность со СВОИМ набором. Реальное эмпирическое происхождение данных автоматически не подтверждается.
- Проверенный код: `backend/complete_grade7.py::sample_design`; `backend/complete_grade7.py::frequency_pair`; `backend/complete_grade7.py::frequency_polygon`; `backend/statistics_curriculum.py::full_table`; `backend/statistics_curriculum.py::polygon_absolute`; `backend/statistics_curriculum.py::polygon_from_sample`; `backend/statistics_stage4.py`
- Пробел: `g7-course-statistics`: Сбор, случайный план и полная таблица обучаются и проверяются; реальное самостоятельное полевое измерение не наблюдается. `g7-own-observations`: Есть неперсональная тема/метод, ввод собственных значений и всех строк частотной таблицы; сервер точно проверяет согласованность со СВОИМ набором. Реальное эмпирическое происхождение данных автоматически не подтверждается.
- Действие ученика: Выбирает неперсональную измеряемую величину, описывает план, вводит свои наблюдения и составляет таблицу.
- Проверка: Автоматически проверять согласованность объёма, допустимых значений и всей таблицы; происхождение реальных наблюдений не может быть доказано только числовым валидатором.
- Инструмент: таблица
- Зависимости: Ввод собственного неперсонального набора наблюдений с описанием способа получения.
- Приёмка: Для 7.3.3.3: есть теория и разбор именно действия «Выбирает неперсональную измеряемую величину, описывает план, вводит свои наблюдения и составляет таблицу.»; самостоятельная практика разных случаев проверяет его целиком; независимые правильные/неверные/граничные ответы и пользовательский сценарий пройдены. Если доказательная или свободная часть не реализована, сохранить P с точным остатком.

### Пакет A15

#### algebra 9.2.2.3 — Решать неравенство на координатной плоскости

- Исходно: **P**, приоритет **P2**.
- Основание матрицы: `g9-course-regions`: Проверяется описание всей области, но самостоятельное заштриховывание границы пока отсутствует.
- Проверенный код: `backend/complete_grade9.py::parabola_region`; `backend/complete_grade9.py::disk_halfplane`; `backend/complete_grade9.py::system_degree`; `backend/grade9.py::point_gap`; `backend/grade9.py::count_under_line`; `backend/grade9.py::count_exclusion`
- Пробел: Текущий ответ — выбор описания области, самостоятельная граница и штриховка не сдаются.
- Действие ученика: Строит границу и задаёт верную сторону, строгость и всё множество точек.
- Проверка: Проверять всю границу, штриховку, связку И/ИЛИ и эквивалентность в ограниченном классе; произвольный набор нескольких тестовых точек недостаточен.
- Инструмент: Desmos Graphing / свой редактор
- Зависимости: Формат двумерной области из поддерживаемых неравенств с явной строгостью.
- Приёмка: Для 9.2.2.3: есть теория и разбор именно действия «Строит границу и задаёт верную сторону, строгость и всё множество точек.»; самостоятельная практика разных случаев проверяет его целиком; независимые правильные/неверные/граничные ответы и пользовательский сценарий пройдены. Если доказательная или свободная часть не реализована, сохранить P с точным остатком.

#### algebra 9.2.2.4 — Решать системы нелинейных неравенств двух переменных

- Исходно: **P**, приоритет **P2**.
- Основание матрицы: `g9-course-regions`: Разобраны и выбираются полные области параболической полосы и пересечения круга с полуплоскостью; собственное построение области ещё не сдаётся.
- Проверенный код: `backend/complete_grade9.py::parabola_region`; `backend/complete_grade9.py::disk_halfplane`; `backend/complete_grade9.py::system_degree`; `backend/grade9.py::point_gap`; `backend/grade9.py::count_under_line`; `backend/grade9.py::count_exclusion`
- Пробел: parabola_region/disk_halfplane дают готовые описания; собственная область пересечения не сдаётся.
- Действие ученика: Строит все границы системы и сдаёт их пересечение с правильной строгостью.
- Проверка: Проверять всю границу, штриховку, связку И/ИЛИ и эквивалентность в ограниченном классе; произвольный набор нескольких тестовых точек недостаточен.
- Инструмент: Desmos Graphing / свой редактор
- Зависимости: Формат двумерной области из поддерживаемых неравенств с явной строгостью.
- Приёмка: Для 9.2.2.4: есть теория и разбор именно действия «Строит все границы системы и сдаёт их пересечение с правильной строгостью.»; самостоятельная практика разных случаев проверяет его целиком; независимые правильные/неверные/граничные ответы и пользовательский сценарий пройдены. Если доказательная или свободная часть не реализована, сохранить P с точным остатком.

### Пакет A19

#### algebra 9.2.4.5 — Выводить области определения и значения тригонометрических функций

- Исходно: **P**, приоритет **P2**.
- Основание матрицы: `g9-course-trig-properties`: Области и значения всех четырёх функций выводятся и проверяются целиком через выбор; свободная запись периодического множества углов ещё не принимается.
- Проверенный код: `backend/complete_grade9.py::trig_domain_range`; `backend/complete_grade9.py::trig_period_parity`; `backend/complete_grade9.py::trig_sign_monotonic`
- Пробел: trig_domain_range проверяет готовое описание, свободная запись периодических исключений не принимается.
- Действие ученика: Записывает полные область определения и множество значений с точными pi-периодическими исключениями.
- Проверка: Нормализовать периодические исключения, знак и интервалы монотонности; разрывы tan/cot разбивают интервалы. График служит исследованию, проверка — кодом.
- Инструмент: символьный ввод / Desmos Graphing
- Зависимости: Периодические множества и точные кратные pi, затем свойства на произвольном интервале.
- Приёмка: Для 9.2.4.5: есть теория и разбор именно действия «Записывает полные область определения и множество значений с точными pi-периодическими исключениями.»; самостоятельная практика разных случаев проверяет его целиком; независимые правильные/неверные/граничные ответы и пользовательский сценарий пройдены. Если доказательная или свободная часть не реализована, сохранить P с точным остатком.

#### algebra 9.2.4.6 — Объяснять чётность, период, монотонность и знаки функций

- Исходно: **P**, приоритет **P2**.
- Основание матрицы: `g9-course-trig-properties`: Смешанная практика всех четырёх функций проверяет период, чётность, знак и монотонность по четвертям; произвольные интервалы ограничены.
- Проверенный код: `backend/complete_grade9.py::trig_domain_range`; `backend/complete_grade9.py::trig_period_parity`; `backend/complete_grade9.py::trig_sign_monotonic`
- Пробел: trig_sign_monotonic ограничен открытой четвертью и положительным множителем.
- Действие ученика: Определяет знак/монотонность на произвольных допустимых интервалах, учитывает сдвиг, знак коэффициента и полюса.
- Проверка: Нормализовать периодические исключения, знак и интервалы монотонности; разрывы tan/cot разбивают интервалы. График служит исследованию, проверка — кодом.
- Инструмент: символьный ввод / Desmos Graphing
- Зависимости: Периодические множества и точные кратные pi, затем свойства на произвольном интервале.
- Приёмка: Для 9.2.4.6: есть теория и разбор именно действия «Определяет знак/монотонность на произвольных допустимых интервалах, учитывает сдвиг, знак коэффициента и полюса.»; самостоятельная практика разных случаев проверяет его целиком; независимые правильные/неверные/граничные ответы и пользовательский сценарий пройдены. Если доказательная или свободная часть не реализована, сохранить P с точным остатком.

### Пакет A20

#### algebra 9.2.4.3 — Выводить и применять формулы суммы, разности, удвоения и половинного угла

- Исходно: **P**, приоритет **P2**.
- Основание матрицы: `g9-course-trig-reduction`: Добавлен вывод и самостоятельный расчёт квадратов половинного угла; знаки самих функций половинного угла остаются отдельным пробелом.
- Проверенный код: `backend/complete_grade9.py::reduction_sine`; `backend/complete_grade9.py::reduction_cosine`; `backend/complete_grade9.py::half_angle`; `backend/complete_grade9.py::sum_to_product`; `backend/complete_grade9.py::difference_to_product`; `backend/complete_grade9.py::product_to_sum`; `backend/grade9.py::cos_double`; `backend/grade9.py::sum_angles`; `backend/grade9.py::combined_angles`; `backend/grade9.py::trig_sin_squared`; `backend/grade9.py::trig_signed_sine`; `backend/grade9.py::trig_symmetry_fraction`
- Пробел: half_angle принимает только квадраты sin/cos половинного угла, знак самих функций не проверяется.
- Действие ученика: Выводит и применяет формулы, выбирает знак точного радикала по области половинного угла.
- Проверка: Знак определяется четвертью половинного угла; тождества проверяются символическими правилами в поддерживаемой грамматике и с сохранением области, не случайными подстановками.
- Инструмент: символьный ввод
- Зависимости: После A12 и A18: знаки половинного угла и конечный точный язык тригонометрических преобразований.
- Приёмка: Для 9.2.4.3: есть теория и разбор именно действия «Выводит и применяет формулы, выбирает знак точного радикала по области половинного угла.»; самостоятельная практика разных случаев проверяет его целиком; независимые правильные/неверные/граничные ответы и пользовательский сценарий пройдены. Если доказательная или свободная часть не реализована, сохранить P с точным остатком.

#### algebra 9.2.4.4 — Выводить и применять формулы приведения

- Исходно: **P**, приоритет **P2**.
- Основание матрицы: `g9-course-trig-reduction`: Есть вывод и практика приведения для нечётных половин/четвертей оборота; все четыре функции пока не проверяются.
- Проверенный код: `backend/complete_grade9.py::reduction_sine`; `backend/complete_grade9.py::reduction_cosine`; `backend/complete_grade9.py::half_angle`; `backend/complete_grade9.py::sum_to_product`; `backend/complete_grade9.py::difference_to_product`; `backend/complete_grade9.py::product_to_sum`; `backend/grade9.py::cos_double`; `backend/grade9.py::sum_angles`; `backend/grade9.py::combined_angles`; `backend/grade9.py::trig_sin_squared`; `backend/grade9.py::trig_signed_sine`; `backend/grade9.py::trig_symmetry_fraction`
- Пробел: reduction_sine/cosine покрывают две конфигурации, tan/cot и все четверти не отработаны.
- Действие ученика: Преобразует все четыре функции при кратных pi/2 и обоих знаках аргумента.
- Проверка: Знак определяется четвертью половинного угла; тождества проверяются символическими правилами в поддерживаемой грамматике и с сохранением области, не случайными подстановками.
- Инструмент: символьный ввод
- Зависимости: После A12 и A18: знаки половинного угла и конечный точный язык тригонометрических преобразований.
- Приёмка: Для 9.2.4.4: есть теория и разбор именно действия «Преобразует все четыре функции при кратных pi/2 и обоих знаках аргумента.»; самостоятельная практика разных случаев проверяет его целиком; независимые правильные/неверные/граничные ответы и пользовательский сценарий пройдены. Если доказательная или свободная часть не реализована, сохранить P с точным остатком.

#### algebra 9.2.4.7 — Преобразовывать сумму в произведение и обратно

- Исходно: **P**, приоритет **P2**.
- Основание матрицы: `g9-course-sum-product`: Выводятся обе стороны преобразования и оценивается полный выбор тождества трёх типов; свободная запись произвольного тригонометрического выражения ещё не принимается.
- Проверенный код: `backend/complete_grade9.py::reduction_sine`; `backend/complete_grade9.py::reduction_cosine`; `backend/complete_grade9.py::half_angle`; `backend/complete_grade9.py::sum_to_product`; `backend/complete_grade9.py::difference_to_product`; `backend/complete_grade9.py::product_to_sum`; `backend/grade9.py::cos_double`; `backend/grade9.py::sum_angles`; `backend/grade9.py::combined_angles`; `backend/grade9.py::trig_sin_squared`; `backend/grade9.py::trig_signed_sine`; `backend/grade9.py::trig_symmetry_fraction`
- Пробел: Есть три выбора готовых тождеств; нет свободного ввода остальных сумм/произведений.
- Действие ученика: Вводит полный результат преобразования суммы в произведение и обратно в поддерживаемом языке.
- Проверка: Знак определяется четвертью половинного угла; тождества проверяются символическими правилами в поддерживаемой грамматике и с сохранением области, не случайными подстановками.
- Инструмент: символьный ввод
- Зависимости: После A12 и A18: знаки половинного угла и конечный точный язык тригонометрических преобразований.
- Приёмка: Для 9.2.4.7: есть теория и разбор именно действия «Вводит полный результат преобразования суммы в произведение и обратно в поддерживаемом языке.»; самостоятельная практика разных случаев проверяет его целиком; независимые правильные/неверные/граничные ответы и пользовательский сценарий пройдены. Если доказательная или свободная часть не реализована, сохранить P с точным остатком.

#### algebra 9.2.4.8 — Выполнять тождественные преобразования

- Исходно: **P**, приоритет **P2**.
- Основание матрицы: `g9-course-sum-product`: Проверяются полные тождества через выбор, но общий символический тригонометрический ответ пока не проверяется.
- Проверенный код: `backend/complete_grade9.py::reduction_sine`; `backend/complete_grade9.py::reduction_cosine`; `backend/complete_grade9.py::half_angle`; `backend/complete_grade9.py::sum_to_product`; `backend/complete_grade9.py::difference_to_product`; `backend/complete_grade9.py::product_to_sum`; `backend/grade9.py::cos_double`; `backend/grade9.py::sum_angles`; `backend/grade9.py::combined_angles`; `backend/grade9.py::trig_sin_squared`; `backend/grade9.py::trig_signed_sine`; `backend/grade9.py::trig_symmetry_fraction`
- Пробел: Общий символический тригонометрический ответ не проверяется.
- Действие ученика: Выполняет многошаговое преобразование, сохраняет область и сдаёт эквивалентную требуемую форму.
- Проверка: Знак определяется четвертью половинного угла; тождества проверяются символическими правилами в поддерживаемой грамматике и с сохранением области, не случайными подстановками.
- Инструмент: символьный ввод
- Зависимости: После A12 и A18: знаки половинного угла и конечный точный язык тригонометрических преобразований.
- Приёмка: Для 9.2.4.8: есть теория и разбор именно действия «Выполняет многошаговое преобразование, сохраняет область и сдаёт эквивалентную требуемую форму.»; самостоятельная практика разных случаев проверяет его целиком; независимые правильные/неверные/граничные ответы и пользовательский сценарий пройдены. Если доказательная или свободная часть не реализована, сохранить P с точным остатком.

### Пакет G01

#### geometry 7.1.1.1 — Точка и прямая

- Исходно: **P**, приоритет **P2**.
- Основание матрицы: `g7-course-axioms`: Аксиомы и фигуры раскрыты в теории и разборах, есть применение порядка, измерения, единственности и копии; реальное откладывание и все аксиоматические ситуации не наблюдаются.
- Проверенный код: `backend/complete_grade7.py::incidence_axiom`; `backend/complete_grade7.py::point_order`; `backend/complete_grade7.py::angle_layoff`; `backend/complete_grade7.py::triangle_copy`; `backend/complete_grade7.py::parallel_axiom`
- Пробел: Не наблюдаются построение прямой по двум различным точкам и самостоятельное установление принадлежности/непринадлежности.
- Действие ученика: Отмечает точки и прямую, задаёт отношения принадлежности в нескольких конфигурациях.
- Проверка: Проверить ненулевую длину направляющего вектора, коллинеарность, однозначность прямой и контрпримеры пересечения; неподдерживаемые вырожденности отклонять.
- Инструмент: Desmos Geometry / свой редактор
- Зависимости: редактор точек/прямых, серверная схема объектов
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Отмечает точки и прямую, задаёт отношения принадлежности в нескольких конфигурациях. Проверка: Проверить ненулевую длину направляющего вектора, коллинеарность, однозначность прямой и контрпримеры пересечения; неподдерживаемые вырожденности отклонять. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

#### geometry 7.1.1.2 — Аксиомы принадлежности

- Исходно: **P**, приоритет **P2**.
- Основание матрицы: `g7-course-axioms`: Аксиомы и фигуры раскрыты в теории и разборах, есть применение порядка, измерения, единственности и копии; реальное откладывание и все аксиоматические ситуации не наблюдаются.
- Проверенный код: `backend/complete_grade7.py::incidence_axiom`; `backend/complete_grade7.py::point_order`; `backend/complete_grade7.py::angle_layoff`; `backend/complete_grade7.py::triangle_copy`; `backend/complete_grade7.py::parallel_axiom`
- Пробел: Не наблюдаются построение прямой по двум различным точкам и самостоятельное установление принадлежности/непринадлежности.
- Действие ученика: Отмечает точки и прямую, задаёт отношения принадлежности в нескольких конфигурациях.
- Проверка: Проверить ненулевую длину направляющего вектора, коллинеарность, однозначность прямой и контрпримеры пересечения; неподдерживаемые вырожденности отклонять.
- Инструмент: Desmos Geometry / свой редактор
- Зависимости: редактор точек/прямых, серверная схема объектов
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Отмечает точки и прямую, задаёт отношения принадлежности в нескольких конфигурациях. Проверка: Проверить ненулевую длину направляющего вектора, коллинеарность, однозначность прямой и контрпримеры пересечения; неподдерживаемые вырожденности отклонять. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

### Пакет G04

#### geometry 7.1.1.5 — Отрезок, луч, угол, треугольник, полуплоскость

- Исходно: **P**, приоритет **P2**.
- Основание матрицы: `g7-course-axioms`: Добавлены определения и различения, произвольное совмещение фигур не проверяется.
- Проверенный код: `backend/complete_grade7.py::incidence_axiom`; `backend/complete_grade7.py::point_order`; `backend/complete_grade7.py::angle_layoff`; `backend/complete_grade7.py::triangle_copy`; `backend/complete_grade7.py::parallel_axiom`
- Пробел: Нет самостоятельного задания всех элементов базовой фигуры и совмещения равных фигур; свойства равенства читаются в теории.
- Действие ученика: Строит луч/отрезок/угол/треугольник, размечает элементы; совмещает две фигуры движением.
- Проверка: Проверить конечность координат, вид объекта, порядок концов/лучей и существование изометрии с соответствием всех вершин; отклонять отражение при требовании только переноса/поворота.
- Инструмент: Desmos Geometry / свой редактор
- Зависимости: G01; операции движения
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Строит луч/отрезок/угол/треугольник, размечает элементы; совмещает две фигуры движением. Проверка: Проверить конечность координат, вид объекта, порядок концов/лучей и существование изометрии с соответствием всех вершин; отклонять отражение при требовании только переноса/поворота. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

#### geometry 7.1.1.7 — Равные фигуры и их свойства

- Исходно: **P**, приоритет **P2**.
- Основание матрицы: `g7-course-axioms`: Добавлены определения и различения, произвольное совмещение фигур не проверяется.
- Проверенный код: `backend/complete_grade7.py::incidence_axiom`; `backend/complete_grade7.py::point_order`; `backend/complete_grade7.py::angle_layoff`; `backend/complete_grade7.py::triangle_copy`; `backend/complete_grade7.py::parallel_axiom`
- Пробел: Нет самостоятельного задания всех элементов базовой фигуры и совмещения равных фигур; свойства равенства читаются в теории.
- Действие ученика: Строит луч/отрезок/угол/треугольник, размечает элементы; совмещает две фигуры движением.
- Проверка: Проверить конечность координат, вид объекта, порядок концов/лучей и существование изометрии с соответствием всех вершин; отклонять отражение при требовании только переноса/поворота.
- Инструмент: Desmos Geometry / свой редактор
- Зависимости: G01; операции движения
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Строит луч/отрезок/угол/треугольник, размечает элементы; совмещает две фигуры движением. Проверка: Проверить конечность координат, вид объекта, порядок концов/лучей и существование изометрии с соответствием всех вершин; отклонять отражение при требовании только переноса/поворота. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

### Пакет G05

#### geometry 7.1.1.6 — Аксиомы измерения отрезков и углов

- Исходно: **P**, приоритет **P2**.
- Основание матрицы: `g7-course-axioms`: Аксиомы и фигуры раскрыты в теории и разборах, есть применение порядка, измерения, единственности и копии; реальное откладывание и все аксиоматические ситуации не наблюдаются.
- Проверенный код: `backend/complete_grade7.py::incidence_axiom`; `backend/complete_grade7.py::point_order`; `backend/complete_grade7.py::angle_layoff`; `backend/complete_grade7.py::triangle_copy`; `backend/complete_grade7.py::parallel_axiom`
- Пробел: angle_layoff вычисляет разность готовых мер, а фактическое измерение/откладывание отрезка или угла не сдаётся.
- Действие ученика: Откладывает заданные длины и углы от исходного луча в указанной полуплоскости, вводит результат измерения.
- Проверка: Проверить длину, направление луча, знак ориентированной площади для полуплоскости и точность; варианты 0/180 градусов оговорить отдельно.
- Инструмент: Desmos Geometry / свой редактор
- Зависимости: G01; точный перенос длины/угла или обоснованный допуск
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Откладывает заданные длины и углы от исходного луча в указанной полуплоскости, вводит результат измерения. Проверка: Проверить длину, направление луча, знак ориентированной площади для полуплоскости и точность; варианты 0/180 градусов оговорить отдельно. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

#### geometry 7.1.1.8 — Аксиомы откладывания отрезков и углов

- Исходно: **P**, приоритет **P2**.
- Основание матрицы: `g7-course-axioms`: Аксиомы и фигуры раскрыты в теории и разборах, есть применение порядка, измерения, единственности и копии; реальное откладывание и все аксиоматические ситуации не наблюдаются.
- Проверенный код: `backend/complete_grade7.py::incidence_axiom`; `backend/complete_grade7.py::point_order`; `backend/complete_grade7.py::angle_layoff`; `backend/complete_grade7.py::triangle_copy`; `backend/complete_grade7.py::parallel_axiom`
- Пробел: angle_layoff вычисляет разность готовых мер, а фактическое измерение/откладывание отрезка или угла не сдаётся.
- Действие ученика: Откладывает заданные длины и углы от исходного луча в указанной полуплоскости, вводит результат измерения.
- Проверка: Проверить длину, направление луча, знак ориентированной площади для полуплоскости и точность; варианты 0/180 градусов оговорить отдельно.
- Инструмент: Desmos Geometry / свой редактор
- Зависимости: G01; точный перенос длины/угла или обоснованный допуск
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Откладывает заданные длины и углы от исходного луча в указанной полуплоскости, вводит результат измерения. Проверка: Проверить длину, направление луча, знак ориентированной площади для полуплоскости и точность; варианты 0/180 градусов оговорить отдельно. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

### Пакет G06

#### geometry 7.1.1.11 — Аксиома существования равного треугольника

- Исходно: **P**, приоритет **P2**.
- Основание матрицы: `g7-course-axioms`: Аксиомы и фигуры раскрыты в теории и разборах, есть применение порядка, измерения, единственности и копии; реальное откладывание и все аксиоматические ситуации не наблюдаются.
- Проверенный код: `backend/complete_grade7.py::incidence_axiom`; `backend/complete_grade7.py::point_order`; `backend/complete_grade7.py::angle_layoff`; `backend/complete_grade7.py::triangle_copy`; `backend/complete_grade7.py::parallel_axiom`
- Пробел: triangle_copy спрашивает число копий, но не требует самостоятельно построить равный треугольник с фиксированным соответствием.
- Действие ученика: Строит копию треугольника на заданном основании в заданной полуплоскости.
- Проверка: Проверить три длины, соответствие вершин, ориентацию/полуплоскость, неколлинеарность; независимые случаи SSS/SAS/ASA.
- Инструмент: Desmos Geometry / свой редактор
- Зависимости: G05; G13
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Строит копию треугольника на заданном основании в заданной полуплоскости. Проверка: Проверить три длины, соответствие вершин, ориентацию/полуплоскость, неколлинеарность; независимые случаи SSS/SAS/ASA. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

### Пакет G10

#### geometry 7.1.1.23 — Свойства и признак равнобедренного треугольника

- Исходно: **P**, приоритет **P2**.
- Основание матрицы: `g7-course-triangle-types`: Свойства и обратные признаки раскрыты, практикуется порядок сторон; полное семейство равносторонних свойств дополнено в следующем уроке.
- Проверенный код: `backend/complete_grade7.py::triangle_type`; `backend/complete_grade7.py::side_angle_order`; `backend/complete_grade7.py::height_location`
- Пробел: Практика узкая: порядок сторон, половина гипотенузы, медиана и единственный признак гипотенуза+катет; полный набор свойств, обратных утверждений и обоснований не проверяется.
- Действие ученика: Решает смешанные задачи на равнобедренный, равносторонний и прямоугольный треугольники; различает свойство и обратный признак.
- Проверка: Новые семейства независимо проверяют требуемый признак/свойство, невозможные и недостаточные данные; доказательные компоненты через G03, без автоматического F только за число.
- Инструмент: без виджета
- Зависимости: числовые/структурированные ответы; G03 для доказательных компонентов
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Решает смешанные задачи на равнобедренный, равносторонний и прямоугольный треугольники; различает свойство и обратный признак. Проверка: Новые семейства независимо проверяют требуемый признак/свойство, невозможные и недостаточные данные; доказательные компоненты через G03, без автоматического F только за число. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

#### geometry 7.1.1.24 — Свойства равностороннего треугольника

- Исходно: **P**, приоритет **P2**.
- Основание матрицы: `g7-course-triangle-types`: Свойства и обратные признаки раскрыты, практикуется порядок сторон; полное семейство равносторонних свойств дополнено в следующем уроке. `g7-course-right-triangles`: Свойства и обоснования изучаются, самостоятельная практика длины и выбора признака есть; свободный вывод всех специальных признаков не оценивается.
- Проверенный код: `backend/complete_grade7.py::right_thirty`; `backend/complete_grade7.py::right_median`; `backend/complete_grade7.py::right_congruence`; `backend/complete_grade7.py::triangle_type`; `backend/complete_grade7.py::side_angle_order`; `backend/complete_grade7.py::height_location`
- Пробел: Практика узкая: порядок сторон, половина гипотенузы, медиана и единственный признак гипотенуза+катет; полный набор свойств, обратных утверждений и обоснований не проверяется.
- Действие ученика: Решает смешанные задачи на равнобедренный, равносторонний и прямоугольный треугольники; различает свойство и обратный признак.
- Проверка: Новые семейства независимо проверяют требуемый признак/свойство, невозможные и недостаточные данные; доказательные компоненты через G03, без автоматического F только за число.
- Инструмент: без виджета
- Зависимости: числовые/структурированные ответы; G03 для доказательных компонентов
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Решает смешанные задачи на равнобедренный, равносторонний и прямоугольный треугольники; различает свойство и обратный признак. Проверка: Новые семейства независимо проверяют требуемый признак/свойство, невозможные и недостаточные данные; доказательные компоненты через G03, без автоматического F только за число. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

#### geometry 7.1.1.26 — Применение признаков равенства прямоугольных треугольников

- Исходно: **P**, приоритет **P2**.
- Основание матрицы: `g7-course-right-triangles`: Свойства и обоснования изучаются, самостоятельная практика длины и выбора признака есть; свободный вывод всех специальных признаков не оценивается.
- Проверенный код: `backend/complete_grade7.py::right_thirty`; `backend/complete_grade7.py::right_median`; `backend/complete_grade7.py::right_congruence`
- Пробел: Практика узкая: порядок сторон, половина гипотенузы, медиана и единственный признак гипотенуза+катет; полный набор свойств, обратных утверждений и обоснований не проверяется.
- Действие ученика: Решает смешанные задачи на равнобедренный, равносторонний и прямоугольный треугольники; различает свойство и обратный признак.
- Проверка: Новые семейства независимо проверяют требуемый признак/свойство, невозможные и недостаточные данные; доказательные компоненты через G03, без автоматического F только за число.
- Инструмент: без виджета
- Зависимости: числовые/структурированные ответы; G03 для доказательных компонентов
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Решает смешанные задачи на равнобедренный, равносторонний и прямоугольный треугольники; различает свойство и обратный признак. Проверка: Новые семейства независимо проверяют требуемый признак/свойство, невозможные и недостаточные данные; доказательные компоненты через G03, без автоматического F только за число. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

#### geometry 7.1.1.27 — Свойства прямоугольного треугольника

- Исходно: **P**, приоритет **P2**.
- Основание матрицы: `g7-course-right-triangles`: Свойства и обоснования изучаются, самостоятельная практика длины и выбора признака есть; свободный вывод всех специальных признаков не оценивается.
- Проверенный код: `backend/complete_grade7.py::right_thirty`; `backend/complete_grade7.py::right_median`; `backend/complete_grade7.py::right_congruence`
- Пробел: Практика узкая: порядок сторон, половина гипотенузы, медиана и единственный признак гипотенуза+катет; полный набор свойств, обратных утверждений и обоснований не проверяется.
- Действие ученика: Решает смешанные задачи на равнобедренный, равносторонний и прямоугольный треугольники; различает свойство и обратный признак.
- Проверка: Новые семейства независимо проверяют требуемый признак/свойство, невозможные и недостаточные данные; доказательные компоненты через G03, без автоматического F только за число.
- Инструмент: без виджета
- Зависимости: числовые/структурированные ответы; G03 для доказательных компонентов
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Решает смешанные задачи на равнобедренный, равносторонний и прямоугольный треугольники; различает свойство и обратный признак. Проверка: Новые семейства независимо проверяют требуемый признак/свойство, невозможные и недостаточные данные; доказательные компоненты через G03, без автоматического F только за число. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

### Пакет G13

#### geometry 7.1.2.16 — Построение равного угла, биссектрисы и середины отрезка

- Исходно: **P**, приоритет **P2**.
- Основание матрицы: `g7-compass-methods`: теория допустимых инструментов, обоснования и `angle_copy_construction/angle_bisector_construction/midpoint_construction`. Проверяется порядок алгоритма; фактический чертёж и правильность действий циркулем не наблюдаются.
- Проверенный код: `backend/curriculum_extensions.py::midpoint_construction`; `backend/curriculum_extensions.py::angle_bisector_construction`; `backend/curriculum_extensions.py::angle_copy_construction`
- Пробел: Сортируются готовые шаги, но самостоятельный чертёж и допустимые действия циркулем/линейкой не регистрируются.
- Действие ученика: Самостоятельно выполняет копирование угла, биссектрису, середину, серединный/обычный перпендикуляр и SSS/SAS/ASA-построения.
- Проверка: Проверить граф зависимостей точек/линий/окружностей, допустимые операции, конечные геометрические ограничения, устойчивость к изменению исходных данных и все допустимые ветви; координатное угадывание недостаточно.
- Инструмент: Desmos Geometry / свой редактор
- Зависимости: полная модель конструкций и серверный валидатор; лицензия/возможности Geometry при выборе Desmos
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Самостоятельно выполняет копирование угла, биссектрису, середину, серединный/обычный перпендикуляр и SSS/SAS/ASA-построения. Проверка: Проверить граф зависимостей точек/линий/окружностей, допустимые операции, конечные геометрические ограничения, устойчивость к изменению исходных данных и все допустимые ветви; координатное угадывание недостаточно. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

#### geometry 7.1.2.17 — Построение серединного перпендикуляра и перпендикуляра к прямой

- Исходно: **P**, приоритет **P2**.
- Основание матрицы: `midpoint_construction` в `g7-compass-methods` строит алгоритм серединного перпендикуляра и обосновывает радиусы. Перпендикуляр из произвольной точки и реальное построение не оцениваются.
- Проверенный код: `backend/curriculum_extensions.py::midpoint_construction`; `backend/curriculum_extensions.py::angle_bisector_construction`; `backend/curriculum_extensions.py::angle_copy_construction`
- Пробел: Сортируются готовые шаги, но самостоятельный чертёж и допустимые действия циркулем/линейкой не регистрируются.
- Действие ученика: Самостоятельно выполняет копирование угла, биссектрису, середину, серединный/обычный перпендикуляр и SSS/SAS/ASA-построения.
- Проверка: Проверить граф зависимостей точек/линий/окружностей, допустимые операции, конечные геометрические ограничения, устойчивость к изменению исходных данных и все допустимые ветви; координатное угадывание недостаточно.
- Инструмент: Desmos Geometry / свой редактор
- Зависимости: полная модель конструкций и серверный валидатор; лицензия/возможности Geometry при выборе Desmos
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Самостоятельно выполняет копирование угла, биссектрису, середину, серединный/обычный перпендикуляр и SSS/SAS/ASA-построения. Проверка: Проверить граф зависимостей точек/линий/окружностей, допустимые операции, конечные геометрические ограничения, устойчивость к изменению исходных данных и все допустимые ветви; координатное угадывание недостаточно. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

#### geometry 7.1.2.18 — Построение треугольника по элементам

- Исходно: **P**, приоритет **P2**.
- Основание матрицы: `g7-triangle-constructions`: примеры, условия существования и `construct_sss/construct_sas/construct_asa`. Сортируются шаги при заданном начале и полуплоскости, но новый чертёж учеником не создаётся.
- Проверенный код: `backend/curriculum_extensions.py::construct_sss`; `backend/curriculum_extensions.py::construct_sas`; `backend/curriculum_extensions.py::construct_asa`
- Пробел: Сортируются готовые шаги, но самостоятельный чертёж и допустимые действия циркулем/линейкой не регистрируются.
- Действие ученика: Самостоятельно выполняет копирование угла, биссектрису, середину, серединный/обычный перпендикуляр и SSS/SAS/ASA-построения.
- Проверка: Проверить граф зависимостей точек/линий/окружностей, допустимые операции, конечные геометрические ограничения, устойчивость к изменению исходных данных и все допустимые ветви; координатное угадывание недостаточно.
- Инструмент: Desmos Geometry / свой редактор
- Зависимости: полная модель конструкций и серверный валидатор; лицензия/возможности Geometry при выборе Desmos
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Самостоятельно выполняет копирование угла, биссектрису, середину, серединный/обычный перпендикуляр и SSS/SAS/ASA-построения. Проверка: Проверить граф зависимостей точек/линий/окружностей, допустимые операции, конечные геометрические ограничения, устойчивость к изменению исходных данных и все допустимые ветви; координатное угадывание недостаточно. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

### Пакет G14

#### geometry 7.1.1.32 — Перпендикуляр

- Исходно: **P**, приоритет **P2**.
- Основание матрицы: `g7-course-perpendiculars`: Даны определения, обоснования, сравнение проекций и применение свойств; свободное доказательство и построение перпендикуляра не оцениваются.
- Проверенный код: `backend/complete_grade7.py::projection_compare`; `backend/complete_grade7.py::perpendicular_angles`; `backend/complete_grade7.py::common_perpendicular`
- Пробел: Есть вычисления проекций и готовые обоснования, но не самостоятельное построение/доказательство перпендикуляра и свойств.
- Действие ученика: Строит перпендикуляр и проекцию из точки на/вне прямой, сравнивает наклонные и обосновывает единственность.
- Проверка: Проверить инцидентность, скалярное произведение, порядок точек, неравенства наклонных; доказательство единственности отдельно через G03.
- Инструмент: Desmos Geometry / свой редактор
- Зависимости: G13; G03 для доказательства
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Строит перпендикуляр и проекцию из точки на/вне прямой, сравнивает наклонные и обосновывает единственность. Проверка: Проверить инцидентность, скалярное произведение, порядок точек, неравенства наклонных; доказательство единственности отдельно через G03. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

#### geometry 7.1.2.10 — Свойства перпендикулярных прямых

- Исходно: **P**, приоритет **P2**.
- Основание матрицы: `g7-course-perpendiculars`: Даны определения, обоснования, сравнение проекций и применение свойств; свободное доказательство и построение перпендикуляра не оцениваются.
- Проверенный код: `backend/complete_grade7.py::projection_compare`; `backend/complete_grade7.py::perpendicular_angles`; `backend/complete_grade7.py::common_perpendicular`
- Пробел: Есть вычисления проекций и готовые обоснования, но не самостоятельное построение/доказательство перпендикуляра и свойств.
- Действие ученика: Строит перпендикуляр и проекцию из точки на/вне прямой, сравнивает наклонные и обосновывает единственность.
- Проверка: Проверить инцидентность, скалярное произведение, порядок точек, неравенства наклонных; доказательство единственности отдельно через G03.
- Инструмент: Desmos Geometry / свой редактор
- Зависимости: G13; G03 для доказательства
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Строит перпендикуляр и проекцию из точки на/вне прямой, сравнивает наклонные и обосновывает единственность. Проверка: Проверить инцидентность, скалярное произведение, порядок точек, неравенства наклонных; доказательство единственности отдельно через G03. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

#### geometry 7.1.2.8 — Перпендикуляр, наклонная и проекция

- Исходно: **P**, приоритет **P2**.
- Основание матрицы: `g7-course-perpendiculars`: Даны определения, обоснования, сравнение проекций и применение свойств; свободное доказательство и построение перпендикуляра не оцениваются.
- Проверенный код: `backend/complete_grade7.py::projection_compare`; `backend/complete_grade7.py::perpendicular_angles`; `backend/complete_grade7.py::common_perpendicular`
- Пробел: Есть вычисления проекций и готовые обоснования, но не самостоятельное построение/доказательство перпендикуляра и свойств.
- Действие ученика: Строит перпендикуляр и проекцию из точки на/вне прямой, сравнивает наклонные и обосновывает единственность.
- Проверка: Проверить инцидентность, скалярное произведение, порядок точек, неравенства наклонных; доказательство единственности отдельно через G03.
- Инструмент: Desmos Geometry / свой редактор
- Зависимости: G13; G03 для доказательства
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Строит перпендикуляр и проекцию из точки на/вне прямой, сравнивает наклонные и обосновывает единственность. Проверка: Проверить инцидентность, скалярное произведение, порядок точек, неравенства наклонных; доказательство единственности отдельно через G03. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

#### geometry 7.1.2.9 — Единственность перпендикуляра, доказательство и применение

- Исходно: **P**, приоритет **P2**.
- Основание матрицы: `g7-course-perpendiculars`: Даны определения, обоснования, сравнение проекций и применение свойств; свободное доказательство и построение перпендикуляра не оцениваются.
- Проверенный код: `backend/complete_grade7.py::projection_compare`; `backend/complete_grade7.py::perpendicular_angles`; `backend/complete_grade7.py::common_perpendicular`
- Пробел: Есть вычисления проекций и готовые обоснования, но не самостоятельное построение/доказательство перпендикуляра и свойств.
- Действие ученика: Строит перпендикуляр и проекцию из точки на/вне прямой, сравнивает наклонные и обосновывает единственность.
- Проверка: Проверить инцидентность, скалярное произведение, порядок точек, неравенства наклонных; доказательство единственности отдельно через G03.
- Инструмент: Desmos Geometry / свой редактор
- Зависимости: G13; G03 для доказательства
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Строит перпендикуляр и проекцию из точки на/вне прямой, сравнивает наклонные и обосновывает единственность. Проверка: Проверить инцидентность, скалярное произведение, порядок точек, неравенства наклонных; доказательство единственности отдельно через G03. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

### Пакет G15

#### geometry 7.1.2.1 — Аксиомы порядка для точек

- Исходно: **P**, приоритет **P2**.
- Основание матрицы: `g7-course-axioms`: Аксиомы и фигуры раскрыты в теории и разборах, есть применение порядка, измерения, единственности и копии; реальное откладывание и все аксиоматические ситуации не наблюдаются.
- Проверенный код: `backend/complete_grade7.py::incidence_axiom`; `backend/complete_grade7.py::point_order`; `backend/complete_grade7.py::angle_layoff`; `backend/complete_grade7.py::triangle_copy`; `backend/complete_grade7.py::parallel_axiom`
- Пробел: point_order охватывает один порядок на луче; parallel_axiom принимает только невырожденную запись y=kx+b.
- Действие ученика: Задаёт допустимые порядки точек и строит параллель через внешнюю точку, включая вертикальную исходную прямую.
- Проверка: Проверить все перестановки коллинеарных точек и направлений; параллельность через определитель, инцидентность, исключить совпадение при внешней точке.
- Инструмент: свой редактор
- Зависимости: G01; общая форма прямой
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Задаёт допустимые порядки точек и строит параллель через внешнюю точку, включая вертикальную исходную прямую. Проверка: Проверить все перестановки коллинеарных точек и направлений; параллельность через определитель, инцидентность, исключить совпадение при внешней точке. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

#### geometry 7.1.2.2 — Аксиома параллельности

- Исходно: **P**, приоритет **P2**.
- Основание матрицы: `g7-course-axioms`: Аксиомы и фигуры раскрыты в теории и разборах, есть применение порядка, измерения, единственности и копии; реальное откладывание и все аксиоматические ситуации не наблюдаются.
- Проверенный код: `backend/complete_grade7.py::incidence_axiom`; `backend/complete_grade7.py::point_order`; `backend/complete_grade7.py::angle_layoff`; `backend/complete_grade7.py::triangle_copy`; `backend/complete_grade7.py::parallel_axiom`
- Пробел: point_order охватывает один порядок на луче; parallel_axiom принимает только невырожденную запись y=kx+b.
- Действие ученика: Задаёт допустимые порядки точек и строит параллель через внешнюю точку, включая вертикальную исходную прямую.
- Проверка: Проверить все перестановки коллинеарных точек и направлений; параллельность через определитель, инцидентность, исключить совпадение при внешней точке.
- Инструмент: свой редактор
- Зависимости: G01; общая форма прямой
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Задаёт допустимые порядки точек и строит параллель через внешнюю точку, включая вертикальную исходную прямую. Проверка: Проверить все перестановки коллинеарных точек и направлений; параллельность через определитель, инцидентность, исключить совпадение при внешней точке. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

### Пакет G18

#### geometry 7.1.2.14 — Вписанная и описанная окружности треугольника

- Исходно: **P**, приоритет **P2**.
- Основание матрицы: `g7-course-triangle-circles`: Определения, обоснования центров и самостоятельные задачи на положение, углы и радиусы добавлены; произвольное построение окружностей не проверяется.
- Проверенный код: `backend/complete_grade7.py::circumcenter_location`; `backend/complete_grade7.py::incenter_angles`; `backend/complete_grade7.py::circumradius_pair`
- Пробел: Нет сдаваемого построения вписанной/описанной окружности и центров для произвольных треугольников.
- Действие ученика: Строит центры и окружности, отмечает положение внутри/снаружи/на стороне для разных видов треугольника.
- Проверка: Проверить равенство расстояний центра до всех вершин либо прямых сторон, касание именно отрезков для вписанной, положительность радиуса и невырожденность.
- Инструмент: Desmos Geometry / свой редактор
- Зависимости: G13; G07; G14
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Строит центры и окружности, отмечает положение внутри/снаружи/на стороне для разных видов треугольника. Проверка: Проверить равенство расстояний центра до всех вершин либо прямых сторон, касание именно отрезков для вписанной, положительность радиуса и невырожденность. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

#### geometry 7.1.2.15 — Расположение центров вписанной и описанной окружностей

- Исходно: **P**, приоритет **P2**.
- Основание матрицы: `g7-course-triangle-circles`: Определения, обоснования центров и самостоятельные задачи на положение, углы и радиусы добавлены; произвольное построение окружностей не проверяется.
- Проверенный код: `backend/complete_grade7.py::circumcenter_location`; `backend/complete_grade7.py::incenter_angles`; `backend/complete_grade7.py::circumradius_pair`
- Пробел: Нет сдаваемого построения вписанной/описанной окружности и центров для произвольных треугольников.
- Действие ученика: Строит центры и окружности, отмечает положение внутри/снаружи/на стороне для разных видов треугольника.
- Проверка: Проверить равенство расстояний центра до всех вершин либо прямых сторон, касание именно отрезков для вписанной, положительность радиуса и невырожденность.
- Инструмент: Desmos Geometry / свой редактор
- Зависимости: G13; G07; G14
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Строит центры и окружности, отмечает положение внутри/снаружи/на стороне для разных видов треугольника. Проверка: Проверить равенство расстояний центра до всех вершин либо прямых сторон, касание именно отрезков для вписанной, положительность радиуса и невырожденность. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

### Пакет G19

#### geometry 8.1.1.1 — Многоугольник, выпуклость и элементы

- Исходно: **P**, приоритет **P2**.
- Основание матрицы: `g8-course-quadrilaterals`: Определения, элементы, выпуклость и угловые задачи; полный самостоятельный чертёж не проверяется.
- Проверенный код: `backend/complete_grade8.py::parallelogram_criterion`; `backend/complete_grade8.py::quadrilateral_hierarchy`; `backend/complete_grade8.py::polygon_external`
- Пробел: Нет самостоятельного задания многоугольника, его элементов и практики невыпуклых/самопересекающихся случаев.
- Действие ученика: Рисует многоугольник, указывает диагонали, вершины и вид выпуклости.
- Проверка: Проверить простой замкнутый контур, пересечения рёбер, ориентацию поворотов, допустимые диагонали и отсутствие повторных соседних вершин.
- Инструмент: свой редактор
- Зависимости: модель многоугольника; G01
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Рисует многоугольник, указывает диагонали, вершины и вид выпуклости. Проверка: Проверить простой замкнутый контур, пересечения рёбер, ориентацию поворотов, допустимые диагонали и отсутствие повторных соседних вершин. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

### Пакет G23

#### geometry 8.1.1.10 — Построить пропорциональные отрезки

- Исходно: **P**, приоритет **P2**.
- Основание матрицы: `g8-course-proportional-constructions`: Построение произвольного отношения и четвёртого пропорционального выведено и проверяется цепочкой/результатом; собственный чертёж ещё не оценивается.
- Проверенный код: `backend/complete_grade8.py::arbitrary_ratio_construction`; `backend/complete_grade8.py::fourth_proportional`; `backend/complete_grade8.py::trig_angle_construction`
- Пробел: Цепочка алгоритма и числовая длина не заменяют самостоятельного деления отрезка/построения пропорционального отрезка и острого угла.
- Действие ученика: Циркулем и линейкой делит отрезок на n частей, строит заданное отношение/четвёртый пропорциональный и угол по sin/cos/tg/ctg.
- Проверка: Проверить допустимый граф построения, равные промежуточные длины, параллельные вспомогательные, итоговые отношения и существование острого угла; не принимать измеренную картинку вместо построения.
- Инструмент: Desmos Geometry / свой редактор
- Зависимости: G13; точные отношения и ограничения тригонометрических данных
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Циркулем и линейкой делит отрезок на n частей, строит заданное отношение/четвёртый пропорциональный и угол по sin/cos/tg/ctg. Проверка: Проверить допустимый граф построения, равные промежуточные длины, параллельные вспомогательные, итоговые отношения и существование острого угла; не принимать измеренную картинку вместо построения. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

#### geometry 8.1.1.9 — Разделить отрезок на n частей циркулем и линейкой

- Исходно: **P**, приоритет **P2**.
- Основание матрицы: `g8-course-proportional-constructions`: Общий алгоритм включает деление на равные части; практическое действие циркулем пока не регистрируется.
- Проверенный код: `backend/complete_grade8.py::arbitrary_ratio_construction`; `backend/complete_grade8.py::fourth_proportional`; `backend/complete_grade8.py::trig_angle_construction`; `backend/curriculum_extensions.py::thales_equal`; `backend/curriculum_extensions.py::thales_ratio`; `backend/curriculum_extensions.py::thales_construct`
- Пробел: Цепочка алгоритма и числовая длина не заменяют самостоятельного деления отрезка/построения пропорционального отрезка и острого угла.
- Действие ученика: Циркулем и линейкой делит отрезок на n частей, строит заданное отношение/четвёртый пропорциональный и угол по sin/cos/tg/ctg.
- Проверка: Проверить допустимый граф построения, равные промежуточные длины, параллельные вспомогательные, итоговые отношения и существование острого угла; не принимать измеренную картинку вместо построения.
- Инструмент: Desmos Geometry / свой редактор
- Зависимости: G13; точные отношения и ограничения тригонометрических данных
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Циркулем и линейкой делит отрезок на n частей, строит заданное отношение/четвёртый пропорциональный и угол по sin/cos/tg/ctg. Проверка: Проверить допустимый граф построения, равные промежуточные длины, параллельные вспомогательные, итоговые отношения и существование острого угла; не принимать измеренную картинку вместо построения. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

#### geometry 8.1.3.5 — Построение угла по тригонометрическому отношению

- Исходно: **P**, приоритет **P2**.
- Основание матрицы: `g8-course-proportional-constructions`: Построение острого угла по тангенсу обосновано и проверяется порядок; самостоятельный чертёж остаётся открытым.
- Проверенный код: `backend/complete_grade8.py::arbitrary_ratio_construction`; `backend/complete_grade8.py::fourth_proportional`; `backend/complete_grade8.py::trig_angle_construction`
- Пробел: Цепочка алгоритма и числовая длина не заменяют самостоятельного деления отрезка/построения пропорционального отрезка и острого угла.
- Действие ученика: Циркулем и линейкой делит отрезок на n частей, строит заданное отношение/четвёртый пропорциональный и угол по sin/cos/tg/ctg.
- Проверка: Проверить допустимый граф построения, равные промежуточные длины, параллельные вспомогательные, итоговые отношения и существование острого угла; не принимать измеренную картинку вместо построения.
- Инструмент: Desmos Geometry / свой редактор
- Зависимости: G13; точные отношения и ограничения тригонометрических данных
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Циркулем и линейкой делит отрезок на n частей, строит заданное отношение/четвёртый пропорциональный и угол по sin/cos/tg/ctg. Проверка: Проверить допустимый граф построения, равные промежуточные длины, параллельные вспомогательные, итоговые отношения и существование острого угла; не принимать измеренную картинку вместо построения. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

### Пакет G28

#### geometry 8.1.3.10 — Равновеликие и равносоставленные фигуры

- Исходно: **P**, приоритет **P2**.
- Основание матрицы: `g8-course-areas`: Равновеликость и равносоставленность различаются, есть выбор корректного преобразования и вычисления; самостоятельное разрезание отсутствует.
- Проверенный код: `backend/complete_grade8.py::trapezoid_area`; `backend/complete_grade8.py::equal_area_height`; `backend/complete_grade8.py::area_rearrangement`
- Пробел: Нет полного применения аксиом площади и самостоятельного разрезания/сборки равносоставленных фигур.
- Действие ученика: Разрезает многоугольник на части, собирает фигуру, объясняет сохранение площади; различает равновеликость и данное разбиение.
- Проверка: Проверить покрытие исходного/итогового контура без зазоров и наложений, площади и изометрии частей; одно совпадение чисел площади недостаточно.
- Инструмент: свой редактор
- Зависимости: G19; геометрия разбиений и допустимые движения
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Разрезает многоугольник на части, собирает фигуру, объясняет сохранение площади; различает равновеликость и данное разбиение. Проверка: Проверить покрытие исходного/итогового контура без зазоров и наложений, площади и изометрии частей; одно совпадение чисел площади недостаточно. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

#### geometry 8.1.3.9 — Определение площади многоугольника и свойства

- Исходно: **P**, приоритет **P2**.
- Основание матрицы: `g8-course-areas`: Аддитивность и единицы объяснены и применяются; все аксиоматические свойства отдельно не проверяются.
- Проверенный код: `backend/complete_grade8.py::trapezoid_area`; `backend/complete_grade8.py::equal_area_height`; `backend/complete_grade8.py::area_rearrangement`
- Пробел: Нет полного применения аксиом площади и самостоятельного разрезания/сборки равносоставленных фигур.
- Действие ученика: Разрезает многоугольник на части, собирает фигуру, объясняет сохранение площади; различает равновеликость и данное разбиение.
- Проверка: Проверить покрытие исходного/итогового контура без зазоров и наложений, площади и изометрии частей; одно совпадение чисел площади недостаточно.
- Инструмент: свой редактор
- Зависимости: G19; геометрия разбиений и допустимые движения
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Разрезает многоугольник на части, собирает фигуру, объясняет сохранение площади; различает равновеликость и данное разбиение. Проверка: Проверить покрытие исходного/итогового контура без зазоров и наложений, площади и изометрии частей; одно совпадение чисел площади недостаточно. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

### Пакет G34

#### geometry 9.1.2.3 — Построение правильных многоугольников

- Исходно: **P**, приоритет **P2**.
- Основание матрицы: `g9-course-constructions-transformations`: Есть алгоритмы треугольника, квадрата, пятиугольника, шестиугольника и восьмиугольника; проверяется порядок квадрата/пятиугольника, собственный чертёж ещё не оценивается.
- Проверенный код: `backend/complete_grade9.py::square_construction`; `backend/complete_grade9.py::pentagon_construction`; `backend/complete_grade9.py::transform_triangle`; `backend/complete_grade9.py::polygon_rotate`
- Пробел: square_construction/pentagon_construction сортируют готовые операции, собственный чертёж правильного многоугольника не сдаётся.
- Действие ученика: Строит допустимыми инструментами правильные треугольник, квадрат, пятиугольник, шестиугольник, восьмиугольник.
- Проверка: Проверить граф разрешённых конструкций, все стороны/углы/вершины и замыкание; не обещать циркульно-линейную построимость произвольного n.
- Инструмент: Desmos Geometry / свой редактор
- Зависимости: G13; точные алгебраические точки либо контролируемая геометрическая точность
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Строит допустимыми инструментами правильные треугольник, квадрат, пятиугольник, шестиугольник, восьмиугольник. Проверка: Проверить граф разрешённых конструкций, все стороны/углы/вершины и замыкание; не обещать циркульно-линейную построимость произвольного n. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

### Пакет G39

#### geometry 9.1.3.10 — Решение треугольников и прикладных задач по двум теоремам

- Исходно: **P**, приоритет **P2**.
- Основание матрицы: Косинусы, сторона и площадь, `sine_law_ratio` вычисляет sin B. Нет полного реконструирования треугольника и прикладного семейства с выбором метода.
- Проверенный код: `backend/grade9.py::sine_law_ratio`
- Пробел: Нет полного восстановления треугольника и прикладной задачи с самостоятельным выбором теоремы и всех допустимых решений.
- Действие ученика: По SSS/SAS/ASA/SSA вводит все неизвестные элементы, в прикладной задаче строит модель и выбирает метод.
- Проверка: Проверить неравенства треугольника, сумму углов, 0/1/2 решения SSA и соответствие сторон/углов; допуски и округление задать в условии.
- Инструмент: без виджета
- Зависимости: G27; многоответная схема решения треугольника
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: По SSS/SAS/ASA/SSA вводит все неизвестные элементы, в прикладной задаче строит модель и выбирает метод. Проверка: Проверить неравенства треугольника, сумму углов, 0/1/2 решения SSA и соответствие сторон/углов; допуски и округление задать в условии. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

### Пакет G41

#### geometry 9.1.4.9 — Построение образов фигур при движениях

- Исходно: **P**, приоритет **P2**.
- Основание матрицы: `g9-course-constructions-transformations`: Выбирается полный набор образов трёх вершин, но собственный чертёж не проверяется. `g9-whole-figure-transformations`: Самостоятельно задаются все вершины образа при переносах, отражениях, поворотах кратных 90° и композициях. Произвольные углы поворота пока не принимаются точным вводом.
- Проверенный код: `backend/complete_grade9.py::square_construction`; `backend/complete_grade9.py::pentagon_construction`; `backend/complete_grade9.py::transform_triangle`; `backend/complete_grade9.py::polygon_rotate`; `backend/figure_stage4.py`
- Пробел: `g9-course-constructions-transformations`: Выбирается полный набор образов трёх вершин, но собственный чертёж не проверяется. `g9-whole-figure-transformations`: Самостоятельно задаются все вершины образа при переносах, отражениях, поворотах кратных 90° и композициях. Произвольные углы поворота пока не принимаются точным вводом.
- Действие ученика: Строит все вершины образа при переносе, повороте, отражении, гомотетии с произвольным центром и композиции; исследует ориентацию.
- Проверка: Проверить каждую вершину и соответствующие рёбра общей матрицей/формулой, расстояния/масштаб, центры, k=1,-1 и определение случая k=0; ложное совмещение по одной точке отклонять.
- Инструмент: Desmos Geometry / свой редактор
- Зависимости: G19; схема многоугольного ответа и точные преобразования
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Строит все вершины образа при переносе, повороте, отражении, гомотетии с произвольным центром и композиции; исследует ориентацию. Проверка: Проверить каждую вершину и соответствующие рёбра общей матрицей/формулой, расстояния/масштаб, центры, k=1,-1 и определение случая k=0; ложное совмещение по одной точке отклонять. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

### Пакет A17

#### algebra 9.2.3.3 — Знать и применять индукцию

- Исходно: **P**, приоритет **P3**.
- Основание матрицы: `g9-authored-polynomial-induction`: Ученик самостоятельно вводит базу, предположение, добавляемый член, раскрытый переход, P(n+1) и тождественную разность; точный сертификат проверяется для сумм степеней и рекурсий. Доказательства делимости/неравенств и свободный выбор утверждения пока не проверяются.
- Проверенный код: `backend/curriculum_extensions.py::induction_sum`; `backend/curriculum_extensions.py::induction_odd`; `backend/curriculum_extensions.py::induction_divisibility`; `backend/proof_and_models.py`
- Пробел: `g9-authored-polynomial-induction`: Ученик самостоятельно вводит базу, предположение, добавляемый член, раскрытый переход, P(n+1) и тождественную разность; точный сертификат проверяется для сумм степеней и рекурсий. Доказательства делимости/неравенств и свободный выбор утверждения пока не проверяются.
- Действие ученика: Формулирует утверждение, базу, предположение и обоснованный переход в явно ограниченном языке доказательств.
- Проверка: База, явно сформулированное утверждение и индукционный переход связаны логически; конечная проверка нескольких n не является доказательством. Свободное естественно-языковое доказательство не объявлять закрытым.
- Инструмент: доказательство
- Зависимости: Ограниченный язык обоснованных шагов, посылок и применяемых правил; после A04.
- Приёмка: Для 9.2.3.3: есть теория и разбор именно действия «Формулирует утверждение, базу, предположение и обоснованный переход в явно ограниченном языке доказательств.»; самостоятельная практика разных случаев проверяет его целиком; независимые правильные/неверные/граничные ответы и пользовательский сценарий пройдены. Если доказательная или свободная часть не реализована, сохранить P с точным остатком.

### Пакет G03

#### geometry 7.1.1.10 — Доказательство и применение свойств углов

- Исходно: **P**, приоритет **P3**.
- Основание матрицы: Вывод вертикальных углов из смежных и обе вычислительные семьи есть. Самостоятельного доказательства и обоснования свойства смежных нет.
- Проверенный код: `backend/grade7.py`
- Пробел: Применение и готовое объяснение есть; ученик не строит собственную аргументацию соответствующей теоремы.
- Действие ученика: Записывает посылки, вспомогательные равенства/конструкции и вывод, выбирая применимые правила без готовой последовательности.
- Проверка: Верификатор проверяет каждое правило по доступным посылкам, область применимости и отсутствие кругового вывода; принимает разные корректные пути.
- Инструмент: доказательство
- Зависимости: G02; проверяемый язык доказательства. Ограниченный язык сам по себе не доказывает полное владение свободным доказательством.
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Записывает посылки, вспомогательные равенства/конструкции и вывод, выбирая применимые правила без готовой последовательности. Проверка: Верификатор проверяет каждое правило по доступным посылкам, область применимости и отсутствие кругового вывода; принимает разные корректные пути. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

#### geometry 7.1.1.16 — Доказательство суммы внутренних углов и следствий

- Исходно: **P**, приоритет **P3**.
- Основание матрицы: Хороший набросок вывода через параллельную в `g7-triangle-angles`; от ученика требуется только числовой результат.
- Проверенный код: `backend/grade7.py::triangle_angle_missing`; `backend/grade7.py::triangle_angle_external`; `backend/grade7.py::triangle_angle_ratio`
- Пробел: Применение и готовое объяснение есть; ученик не строит собственную аргументацию соответствующей теоремы.
- Действие ученика: Записывает посылки, вспомогательные равенства/конструкции и вывод, выбирая применимые правила без готовой последовательности.
- Проверка: Верификатор проверяет каждое правило по доступным посылкам, область применимости и отсутствие кругового вывода; принимает разные корректные пути.
- Инструмент: доказательство
- Зависимости: G02; проверяемый язык доказательства. Ограниченный язык сам по себе не доказывает полное владение свободным доказательством.
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Записывает посылки, вспомогательные равенства/конструкции и вывод, выбирая применимые правила без готовой последовательности. Проверка: Верификатор проверяет каждое правило по доступным посылкам, область применимости и отсутствие кругового вывода; принимает разные корректные пути. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

#### geometry 7.1.1.18 — Определение внешнего угла и доказательство теоремы

- Исходно: **P**, приоритет **P3**.
- Основание матрицы: Определение, аргумент с суммой 180° и пример есть; `triangle_angle_external` проверяет применение, не доказательство.
- Проверенный код: `backend/grade7.py::triangle_angle_external`
- Пробел: Применение и готовое объяснение есть; ученик не строит собственную аргументацию соответствующей теоремы.
- Действие ученика: Записывает посылки, вспомогательные равенства/конструкции и вывод, выбирая применимые правила без готовой последовательности.
- Проверка: Верификатор проверяет каждое правило по доступным посылкам, область применимости и отсутствие кругового вывода; принимает разные корректные пути.
- Инструмент: доказательство
- Зависимости: G02; проверяемый язык доказательства. Ограниченный язык сам по себе не доказывает полное владение свободным доказательством.
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Записывает посылки, вспомогательные равенства/конструкции и вывод, выбирая применимые правила без готовой последовательности. Проверка: Верификатор проверяет каждое правило по доступным посылкам, область применимости и отсутствие кругового вывода; принимает разные корректные пути. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

#### geometry 7.1.1.4 — Прямое доказательство и от противного

- Исходно: **P**, приоритет **P3**.
- Основание матрицы: В `g7-proof-methods` есть два разбора, `direct_proof/contradiction` упорядочивают аргументацию. Ученик получает готовые шаги; свободное построение доказательства не проверяется.
- Проверенный код: `backend/curriculum_extensions.py::theorem_parts`; `backend/curriculum_extensions.py::direct_proof`; `backend/curriculum_extensions.py::contradiction`
- Пробел: Применение и готовое объяснение есть; ученик не строит собственную аргументацию соответствующей теоремы.
- Действие ученика: Записывает посылки, вспомогательные равенства/конструкции и вывод, выбирая применимые правила без готовой последовательности.
- Проверка: Верификатор проверяет каждое правило по доступным посылкам, область применимости и отсутствие кругового вывода; принимает разные корректные пути.
- Инструмент: доказательство
- Зависимости: G02; проверяемый язык доказательства. Ограниченный язык сам по себе не доказывает полное владение свободным доказательством.
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Записывает посылки, вспомогательные равенства/конструкции и вывод, выбирая применимые правила без готовой последовательности. Проверка: Верификатор проверяет каждое правило по доступным посылкам, область применимости и отсутствие кругового вывода; принимает разные корректные пути. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

### Пакет G09

#### geometry 7.1.1.21 — Знание и доказательство признаков равенства треугольников

- Исходно: **P**, приоритет **P3**.
- Основание матрицы: Три признака названы, ASA объяснён пересечением лучей. `congruence_sas` учит применять, а построение доказательств признаков не предусмотрено.
- Проверенный код: `backend/grade7.py::congruence_sas`
- Пробел: Для признаков равенства нет самостоятельного доказательства; ASA вычисляется из углов без необходимости равенства. SSS уже исправлен в коде и не сообщает равенство заранее.
- Действие ученика: Сопоставляет вершины, выбирает достаточные данные и обосновывает равенство в новых конфигурациях, указывает недостающие условия.
- Проверка: Проверить SAS/ASA/SSS и специальные признаки, ложный SSA, неколлинеарность, соответствие и логический вывод.
- Инструмент: доказательство
- Зависимости: G02/G03; набор фактов о фигурах
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Сопоставляет вершины, выбирает достаточные данные и обосновывает равенство в новых конфигурациях, указывает недостающие условия. Проверка: Проверить SAS/ASA/SSS и специальные признаки, ложный SSA, неколлинеарность, соответствие и логический вывод. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

#### geometry 7.1.1.22 — Признаки равенства в вычислениях и доказательствах

- Исходно: **P**, приоритет **P3**.
- Основание матрицы: SAS реально нужен в `congruence_sas`; `congruence_asa` решается по углам K и L без равенства, `congruence_sss` сообщает равенство заранее. Доказательство не проверяется.
- Проверенный код: `backend/grade7.py::congruence_sas`; `backend/grade7.py::congruence_asa`; `backend/grade7.py::congruence_sss`
- Пробел: Для признаков равенства нет самостоятельного доказательства; ASA вычисляется из углов без необходимости равенства. SSS уже исправлен в коде и не сообщает равенство заранее.
- Действие ученика: Сопоставляет вершины, выбирает достаточные данные и обосновывает равенство в новых конфигурациях, указывает недостающие условия.
- Проверка: Проверить SAS/ASA/SSS и специальные признаки, ложный SSA, неколлинеарность, соответствие и логический вывод.
- Инструмент: доказательство
- Зависимости: G02/G03; набор фактов о фигурах
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Сопоставляет вершины, выбирает достаточные данные и обосновывает равенство в новых конфигурациях, указывает недостающие условия. Проверка: Проверить SAS/ASA/SSS и специальные признаки, ложный SSA, неколлинеарность, соответствие и логический вывод. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

#### geometry 7.1.1.25 — Доказательство признаков равенства прямоугольных треугольников

- Исходно: **P**, приоритет **P3**.
- Основание матрицы: `g7-course-right-triangles`: Свойства и обоснования изучаются, самостоятельная практика длины и выбора признака есть; свободный вывод всех специальных признаков не оценивается.
- Проверенный код: `backend/complete_grade7.py::right_thirty`; `backend/complete_grade7.py::right_median`; `backend/complete_grade7.py::right_congruence`
- Пробел: Для признаков равенства нет самостоятельного доказательства; ASA вычисляется из углов без необходимости равенства. SSS уже исправлен в коде и не сообщает равенство заранее.
- Действие ученика: Сопоставляет вершины, выбирает достаточные данные и обосновывает равенство в новых конфигурациях, указывает недостающие условия.
- Проверка: Проверить SAS/ASA/SSS и специальные признаки, ложный SSA, неколлинеарность, соответствие и логический вывод.
- Инструмент: доказательство
- Зависимости: G02/G03; набор фактов о фигурах
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Сопоставляет вершины, выбирает достаточные данные и обосновывает равенство в новых конфигурациях, указывает недостающие условия. Проверка: Проверить SAS/ASA/SSS и специальные признаки, ложный SSA, неколлинеарность, соответствие и логический вывод. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

### Пакет G12

#### geometry 7.1.1.30 — Перпендикулярность диаметра и хорды

- Исходно: **P**, приоритет **P3**.
- Основание матрицы: `g7-course-circle-loci`: Есть определения, доказательные разборы и целевые применения хорд и ГМТ; самостоятельное двухстороннее доказательство не оценивается.
- Проверенный код: `backend/complete_grade7.py::line_circle`; `backend/complete_grade7.py::two_circles`; `backend/complete_grade7.py::chord_midpoints`; `backend/complete_grade7.py::locus`
- Пробел: В chord_midpoints и locus есть числовое/выборочное применение; двустороннее доказательство свойства и полноты ГМТ отсутствует.
- Действие ученика: Задаёт ГМТ и доказывает обе импликации; для хорды выводит равенство частей и перпендикулярность с нужными предпосылками.
- Проверка: Проверить необходимость и достаточность, исключить диаметр/центр в вырожденных формулировках, различать окружность и диск.
- Инструмент: доказательство
- Зависимости: G03; геометрические отношения
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Задаёт ГМТ и доказывает обе импликации; для хорды выводит равенство частей и перпендикулярность с нужными предпосылками. Проверка: Проверить необходимость и достаточность, исключить диаметр/центр в вырожденных формулировках, различать окружность и диск. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

#### geometry 7.1.1.31 — Геометрическое место точек

- Исходно: **P**, приоритет **P3**.
- Основание матрицы: `g7-course-circle-loci`: Есть определения, доказательные разборы и целевые применения хорд и ГМТ; самостоятельное двухстороннее доказательство не оценивается.
- Проверенный код: `backend/complete_grade7.py::line_circle`; `backend/complete_grade7.py::two_circles`; `backend/complete_grade7.py::chord_midpoints`; `backend/complete_grade7.py::locus`
- Пробел: В chord_midpoints и locus есть числовое/выборочное применение; двустороннее доказательство свойства и полноты ГМТ отсутствует.
- Действие ученика: Задаёт ГМТ и доказывает обе импликации; для хорды выводит равенство частей и перпендикулярность с нужными предпосылками.
- Проверка: Проверить необходимость и достаточность, исключить диаметр/центр в вырожденных формулировках, различать окружность и диск.
- Инструмент: доказательство
- Зависимости: G03; геометрические отношения
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Задаёт ГМТ и доказывает обе импликации; для хорды выводит равенство частей и перпендикулярность с нужными предпосылками. Проверка: Проверить необходимость и достаточность, исключить диаметр/центр в вырожденных формулировках, различать окружность и диск. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

### Пакет G17

#### geometry 7.1.2.4 — Доказательство признаков параллельности

- Исходно: **P**, приоритет **P3**.
- Основание матрицы: Признаки сформулированы и `parallel_parameter` применяет условие; доказательства признаков и задания на их построение отсутствуют.
- Проверенный код: `backend/grade7.py::parallel_parameter`
- Пробел: Готовые свойства и числовая практика не проверяют самостоятельного доказательства признаков и свойств параллельности.
- Действие ученика: Строит вывод по заданным угловым отношениям либо параллельности, явно различая направление утверждения.
- Проверка: G03 проверяет аксиому единственности, нужные угловые равенства и направление импликации; исключить круговую ссылку на доказываемый признак.
- Инструмент: доказательство
- Зависимости: G03; G16
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Строит вывод по заданным угловым отношениям либо параллельности, явно различая направление утверждения. Проверка: G03 проверяет аксиому единственности, нужные угловые равенства и направление импликации; исключить круговую ссылку на доказываемый признак. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

#### geometry 7.1.2.6 — Доказательство свойств параллельных прямых

- Исходно: **P**, приоритет **P3**.
- Основание матрицы: Свойства и практика есть, свойство принимается как готовое.
- Проверенный код: `backend/grade7.py`
- Пробел: Готовые свойства и числовая практика не проверяют самостоятельного доказательства признаков и свойств параллельности.
- Действие ученика: Строит вывод по заданным угловым отношениям либо параллельности, явно различая направление утверждения.
- Проверка: G03 проверяет аксиому единственности, нужные угловые равенства и направление импликации; исключить круговую ссылку на доказываемый признак.
- Инструмент: доказательство
- Зависимости: G03; G16
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Строит вывод по заданным угловым отношениям либо параллельности, явно различая направление утверждения. Проверка: G03 проверяет аксиому единственности, нужные угловые равенства и направление импликации; исключить круговую ссылку на доказываемый признак. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

### Пакет G20

#### geometry 8.1.1.2 — Вывод сумм внутренних и внешних углов

- Исходно: **P**, приоритет **P3**.
- Основание матрицы: `g8-course-quadrilaterals`: Приведены выводы и вычисление обеих сумм; свободное доказательство не проверяется.
- Проверенный код: `backend/complete_grade8.py::parallelogram_criterion`; `backend/complete_grade8.py::quadrilateral_hierarchy`; `backend/complete_grade8.py::polygon_external`
- Пробел: Формулы/признаки вычисляются или выбираются, но их общий вывод и самостоятельное доказательство не сдаётся.
- Действие ученика: Доказывает суммы углов и свойства/признаки четырёхугольников с достаточными посылками, проверяет ложные обращения.
- Проверка: Логический валидатор G03 плюс точные условия параллельности, перпендикулярности, равенства диагоналей; числовой частный пример не доказывает общий факт.
- Инструмент: доказательство
- Зависимости: G03; G19; достаточные факты о четырёхугольниках
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Доказывает суммы углов и свойства/признаки четырёхугольников с достаточными посылками, проверяет ложные обращения. Проверка: Логический валидатор G03 плюс точные условия параллельности, перпендикулярности, равенства диагоналей; числовой частный пример не доказывает общий факт. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

#### geometry 8.1.1.4 — Вывод и применение свойств параллелограмма

- Исходно: **P**, приоритет **P3**.
- Основание матрицы: Углы, стороны и диагонали перечислены. `parallelogram_angles` требует свойство углов, но недостаточно для вывода и других свойств.
- Проверенный код: `backend/grade8.py::parallelogram_angles`
- Пробел: Формулы/признаки вычисляются или выбираются, но их общий вывод и самостоятельное доказательство не сдаётся.
- Действие ученика: Доказывает суммы углов и свойства/признаки четырёхугольников с достаточными посылками, проверяет ложные обращения.
- Проверка: Логический валидатор G03 плюс точные условия параллельности, перпендикулярности, равенства диагоналей; числовой частный пример не доказывает общий факт.
- Инструмент: доказательство
- Зависимости: G03; G19; достаточные факты о четырёхугольниках
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Доказывает суммы углов и свойства/признаки четырёхугольников с достаточными посылками, проверяет ложные обращения. Проверка: Логический валидатор G03 плюс точные условия параллельности, перпендикулярности, равенства диагоналей; числовой частный пример не доказывает общий факт. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

#### geometry 8.1.1.5 — Вывод и применение признаков параллелограмма

- Исходно: **P**, приоритет **P3**.
- Основание матрицы: `g8-course-quadrilaterals`: Даны все основные признаки с выводами и выбор достаточного условия; самостоятельное свободное доказательство ещё не оценивается.
- Проверенный код: `backend/complete_grade8.py::parallelogram_criterion`; `backend/complete_grade8.py::quadrilateral_hierarchy`; `backend/complete_grade8.py::polygon_external`
- Пробел: Формулы/признаки вычисляются или выбираются, но их общий вывод и самостоятельное доказательство не сдаётся.
- Действие ученика: Доказывает суммы углов и свойства/признаки четырёхугольников с достаточными посылками, проверяет ложные обращения.
- Проверка: Логический валидатор G03 плюс точные условия параллельности, перпендикулярности, равенства диагоналей; числовой частный пример не доказывает общий факт.
- Инструмент: доказательство
- Зависимости: G03; G19; достаточные факты о четырёхугольниках
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Доказывает суммы углов и свойства/признаки четырёхугольников с достаточными посылками, проверяет ложные обращения. Проверка: Логический валидатор G03 плюс точные условия параллельности, перпендикулярности, равенства диагоналей; числовой частный пример не доказывает общий факт. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

#### geometry 8.1.1.6 — Прямоугольник, ромб, квадрат и их признаки

- Исходно: **P**, приоритет **P3**.
- Основание матрицы: `g8-course-quadrilaterals`: Различаются прямоугольник, ромб и квадрат по полному набору условий; доказательство признаков остаётся частичным.
- Проверенный код: `backend/complete_grade8.py::parallelogram_criterion`; `backend/complete_grade8.py::quadrilateral_hierarchy`; `backend/complete_grade8.py::polygon_external`
- Пробел: Формулы/признаки вычисляются или выбираются, но их общий вывод и самостоятельное доказательство не сдаётся.
- Действие ученика: Доказывает суммы углов и свойства/признаки четырёхугольников с достаточными посылками, проверяет ложные обращения.
- Проверка: Логический валидатор G03 плюс точные условия параллельности, перпендикулярности, равенства диагоналей; числовой частный пример не доказывает общий факт.
- Инструмент: доказательство
- Зависимости: G03; G19; достаточные факты о четырёхугольниках
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Доказывает суммы углов и свойства/признаки четырёхугольников с достаточными посылками, проверяет ложные обращения. Проверка: Логический валидатор G03 плюс точные условия параллельности, перпендикулярности, равенства диагоналей; числовой частный пример не доказывает общий факт. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

### Пакет G22

#### geometry 8.1.1.12 — Доказательство и применение средней линии треугольника

- Исходно: **P**, приоритет **P3**.
- Основание матрицы: `triangle_midline_perimeter` применяет формулу. В `g8-midlines-trapezoid` вывод сводится к ссылке на подобие, формально изучаемое позже, а не к полному доказательству.
- Проверенный код: `backend/grade8.py::trapezoid_average`; `backend/grade8.py::triangle_midline_perimeter`; `backend/grade8.py::trapezoid_height`
- Пробел: Есть вычислительные семейства и алгоритм, но нет общего вывода на разных конфигурациях; средняя линия треугольника обоснована ссылкой на подобие более позднего класса.
- Действие ученика: Строит самостоятельное доказательство Фалеса, пропорциональных отрезков и средних линий с предпосылками доступного класса.
- Проверка: Проверить соответствие отрезков, направление отношений, параллельность и вывод длины; запретить необоснованную ссылку на ещё не изученную теорему.
- Инструмент: доказательство
- Зависимости: G03; G16; проверка последовательности предпосылок
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Строит самостоятельное доказательство Фалеса, пропорциональных отрезков и средних линий с предпосылками доступного класса. Проверка: Проверить соответствие отрезков, направление отношений, параллельность и вывод длины; запретить необоснованную ссылку на ещё не изученную теорему. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

#### geometry 8.1.1.13 — Доказательство и применение средней линии трапеции

- Исходно: **P**, приоритет **P3**.
- Основание матрицы: Разложение диагональю упомянуто и `trapezoid_average` применяет формулу; собственной проверки параллельности и доказательства нет.
- Проверенный код: `backend/grade8.py::trapezoid_average`
- Пробел: Есть вычислительные семейства и алгоритм, но нет общего вывода на разных конфигурациях; средняя линия треугольника обоснована ссылкой на подобие более позднего класса.
- Действие ученика: Строит самостоятельное доказательство Фалеса, пропорциональных отрезков и средних линий с предпосылками доступного класса.
- Проверка: Проверить соответствие отрезков, направление отношений, параллельность и вывод длины; запретить необоснованную ссылку на ещё не изученную теорему.
- Инструмент: доказательство
- Зависимости: G03; G16; проверка последовательности предпосылок
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Строит самостоятельное доказательство Фалеса, пропорциональных отрезков и средних линий с предпосылками доступного класса. Проверка: Проверить соответствие отрезков, направление отношений, параллельность и вывод длины; запретить необоснованную ссылку на ещё не изученную теорему. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

#### geometry 8.1.1.7 — Теорема Фалеса

- Исходно: **P**, приоритет **P3**.
- Основание матрицы: `g8-thales`: формулировка, пример и применение равенства соответствующих отрезков в `thales_equal`; `thales_construct` использует её в алгоритме. Самостоятельное доказательство и другие конфигурации не отрабатываются.
- Проверенный код: `backend/curriculum_extensions.py::thales_equal`; `backend/curriculum_extensions.py::thales_ratio`; `backend/curriculum_extensions.py::thales_construct`
- Пробел: Есть вычислительные семейства и алгоритм, но нет общего вывода на разных конфигурациях; средняя линия треугольника обоснована ссылкой на подобие более позднего класса.
- Действие ученика: Строит самостоятельное доказательство Фалеса, пропорциональных отрезков и средних линий с предпосылками доступного класса.
- Проверка: Проверить соответствие отрезков, направление отношений, параллельность и вывод длины; запретить необоснованную ссылку на ещё не изученную теорему.
- Инструмент: доказательство
- Зависимости: G03; G16; проверка последовательности предпосылок
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Строит самостоятельное доказательство Фалеса, пропорциональных отрезков и средних линий с предпосылками доступного класса. Проверка: Проверить соответствие отрезков, направление отношений, параллельность и вывод длины; запретить необоснованную ссылку на ещё не изученную теорему. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

#### geometry 8.1.1.8 — Теорема о пропорциональных отрезках

- Исходно: **P**, приоритет **P3**.
- Основание матрицы: `g8-thales`: соответствие сторон, пропорция и `thales_ratio` с нахождением EC по AD, DB, AE. Общий вывод теоремы и разнообразные конфигурации ещё не проверяются.
- Проверенный код: `backend/curriculum_extensions.py::thales_equal`; `backend/curriculum_extensions.py::thales_ratio`; `backend/curriculum_extensions.py::thales_construct`
- Пробел: Есть вычислительные семейства и алгоритм, но нет общего вывода на разных конфигурациях; средняя линия треугольника обоснована ссылкой на подобие более позднего класса.
- Действие ученика: Строит самостоятельное доказательство Фалеса, пропорциональных отрезков и средних линий с предпосылками доступного класса.
- Проверка: Проверить соответствие отрезков, направление отношений, параллельность и вывод длины; запретить необоснованную ссылку на ещё не изученную теорему.
- Инструмент: доказательство
- Зависимости: G03; G16; проверка последовательности предпосылок
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Строит самостоятельное доказательство Фалеса, пропорциональных отрезков и средних линий с предпосылками доступного класса. Проверка: Проверить соответствие отрезков, направление отношений, параллельность и вывод длины; запретить необоснованную ссылку на ещё не изученную теорему. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

### Пакет G24

#### geometry 8.1.3.1 — Свойства медиан, биссектрис, высот и серединных перпендикуляров

- Исходно: **P**, приоритет **P3**.
- Основание матрицы: `g8-course-triangle-centres`: Все четыре типа линий и центров объяснены, медианы/биссектрисы/описанный центр вычисляются; полный набор самостоятельных доказательств ещё не проверяется.
- Проверенный код: `backend/complete_grade8.py::centroid_coordinates`; `backend/complete_grade8.py::bisector_ratio`; `backend/complete_grade8.py::circumcentre_right`
- Пробел: Вычисления центров есть, но весь набор свойств медиан/биссектрис/высот/серединных перпендикуляров самостоятельно не обосновывается.
- Действие ученика: Строит специальные линии и доказывает их пересечение/характерное свойство для произвольной конфигурации.
- Проверка: Геометрические предикаты G07/G18 и верификатор G03; не принимать координатный частный случай за общий вывод.
- Инструмент: доказательство
- Зависимости: G03; G07; G18
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Строит специальные линии и доказывает их пересечение/характерное свойство для произвольной конфигурации. Проверка: Геометрические предикаты G07/G18 и верификатор G03; не принимать координатный частный случай за общий вывод. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

### Пакет G26

#### geometry 8.1.3.21 — Вывод и применение sin²+cos²=1

- Исходно: **P**, приоритет **P3**.
- Основание матрицы: `g8-course-right-triangle`: Основное тождество выведено и применяется для восстановления косинуса; самостоятельный свободный вывод ещё не оценивается.
- Проверенный код: `backend/complete_grade8.py::trig_all_functions`; `backend/complete_grade8.py::complementary_functions`; `backend/complete_grade8.py::special_triangle_sides`
- Пробел: Числовое применение и готовые выводы есть; самостоятельные доказательства Пифагора, метрических/тригонометрических связей и специальных значений не принимаются.
- Действие ученика: Самостоятельно выводит формулу из геометрических предпосылок и объясняет допустимость деления/извлечения корня.
- Проверка: Проверить каждое равенство и обоснование, положительность/ненулевые знаменатели, не опираться на доказываемое тождество; ограничение языка не выдавать за любое свободное доказательство.
- Инструмент: доказательство
- Зависимости: G03; точная радикальная арифметика для специальных значений
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Самостоятельно выводит формулу из геометрических предпосылок и объясняет допустимость деления/извлечения корня. Проверка: Проверить каждое равенство и обоснование, положительность/ненулевые знаменатели, не опираться на доказываемое тождество; ограничение языка не выдавать за любое свободное доказательство. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

#### geometry 8.1.3.22 — Вывод и применение основных тригонометрических тождеств

- Исходно: **P**, приоритет **P3**.
- Основание матрицы: `g8-course-right-triangle`: Все основные связи выведены и применяются; доказательная часть остаётся структурированной теорией.
- Проверенный код: `backend/complete_grade8.py::trig_all_functions`; `backend/complete_grade8.py::complementary_functions`; `backend/complete_grade8.py::special_triangle_sides`
- Пробел: Числовое применение и готовые выводы есть; самостоятельные доказательства Пифагора, метрических/тригонометрических связей и специальных значений не принимаются.
- Действие ученика: Самостоятельно выводит формулу из геометрических предпосылок и объясняет допустимость деления/извлечения корня.
- Проверка: Проверить каждое равенство и обоснование, положительность/ненулевые знаменатели, не опираться на доказываемое тождество; ограничение языка не выдавать за любое свободное доказательство.
- Инструмент: доказательство
- Зависимости: G03; точная радикальная арифметика для специальных значений
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Самостоятельно выводит формулу из геометрических предпосылок и объясняет допустимость деления/извлечения корня. Проверка: Проверить каждое равенство и обоснование, положительность/ненулевые знаменатели, не опираться на доказываемое тождество; ограничение языка не выдавать за любое свободное доказательство. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

#### geometry 8.1.3.3 — Доказательство и применение теоремы Пифагора

- Исходно: **P**, приоритет **P3**.
- Основание матрицы: В `triangles`, `g8-right-trig` и `g8-coordinate-geometry` широкий расчёт, но самого доказательства и его самостоятельного построения нет.
- Проверенный код: `backend/grade8.py::midpoint_sum`; `backend/grade8.py::coordinate_distance`; `backend/grade8.py::circle_chord`; `backend/grade8.py::right_sine`; `backend/grade8.py::right_trig_recover`; `backend/grade8.py::mast_height`
- Пробел: Числовое применение и готовые выводы есть; самостоятельные доказательства Пифагора, метрических/тригонометрических связей и специальных значений не принимаются.
- Действие ученика: Самостоятельно выводит формулу из геометрических предпосылок и объясняет допустимость деления/извлечения корня.
- Проверка: Проверить каждое равенство и обоснование, положительность/ненулевые знаменатели, не опираться на доказываемое тождество; ограничение языка не выдавать за любое свободное доказательство.
- Инструмент: доказательство
- Зависимости: G03; точная радикальная арифметика для специальных значений
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Самостоятельно выводит формулу из геометрических предпосылок и объясняет допустимость деления/извлечения корня. Проверка: Проверить каждое равенство и обоснование, положительность/ненулевые знаменатели, не опираться на доказываемое тождество; ограничение языка не выдавать за любое свободное доказательство. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

#### geometry 8.1.3.4 — Доказательство и применение свойств высоты к гипотенузе

- Исходно: **P**, приоритет **P3**.
- Основание матрицы: `g8-right-metric` выводит h²=pq и даёт три вычислительные семьи. Ученику не требуется доказать равенство/подобие или вывести свойство.
- Проверенный код: `backend/grade8.py::altitude_from_projections`; `backend/grade8.py::leg_from_projection`; `backend/grade8.py::altitude_projection_gap`
- Пробел: Числовое применение и готовые выводы есть; самостоятельные доказательства Пифагора, метрических/тригонометрических связей и специальных значений не принимаются.
- Действие ученика: Самостоятельно выводит формулу из геометрических предпосылок и объясняет допустимость деления/извлечения корня.
- Проверка: Проверить каждое равенство и обоснование, положительность/ненулевые знаменатели, не опираться на доказываемое тождество; ограничение языка не выдавать за любое свободное доказательство.
- Инструмент: доказательство
- Зависимости: G03; точная радикальная арифметика для специальных значений
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Самостоятельно выводит формулу из геометрических предпосылок и объясняет допустимость деления/извлечения корня. Проверка: Проверить каждое равенство и обоснование, положительность/ненулевые знаменатели, не опираться на доказываемое тождество; ограничение языка не выдавать за любое свободное доказательство. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

#### geometry 8.1.3.6 — Вывод тригонометрических значений 30°, 45°, 60°

- Исходно: **P**, приоритет **P3**.
- Основание матрицы: `g8-course-right-triangle`: Специальные значения выведены из двух треугольников, практикуются; свободное доказательство вывода не оценивается.
- Проверенный код: `backend/complete_grade8.py::trig_all_functions`; `backend/complete_grade8.py::complementary_functions`; `backend/complete_grade8.py::special_triangle_sides`
- Пробел: Числовое применение и готовые выводы есть; самостоятельные доказательства Пифагора, метрических/тригонометрических связей и специальных значений не принимаются.
- Действие ученика: Самостоятельно выводит формулу из геометрических предпосылок и объясняет допустимость деления/извлечения корня.
- Проверка: Проверить каждое равенство и обоснование, положительность/ненулевые знаменатели, не опираться на доказываемое тождество; ограничение языка не выдавать за любое свободное доказательство.
- Инструмент: доказательство
- Зависимости: G03; точная радикальная арифметика для специальных значений
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Самостоятельно выводит формулу из геометрических предпосылок и объясняет допустимость деления/извлечения корня. Проверка: Проверить каждое равенство и обоснование, положительность/ненулевые знаменатели, не опираться на доказываемое тождество; ограничение языка не выдавать за любое свободное доказательство. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

### Пакет G29

#### geometry 8.1.3.12 — Вывод и применение площадей треугольника

- Исходно: **P**, приоритет **P3**.
- Основание матрицы: `g8-course-areas`: Формула треугольника выведена и применяется; самостоятельный свободный вывод остаётся открытым.
- Проверенный код: `backend/complete_grade8.py::trapezoid_area`; `backend/complete_grade8.py::equal_area_height`; `backend/complete_grade8.py::area_rearrangement`
- Пробел: Формулы площадей треугольника/трапеции даны и применяются, но ученик самостоятельно их не выводит.
- Действие ученика: Разбивает/достраивает фигуру и формулирует общий вывод площади с обозначенными основанием и высотой.
- Проверка: Проверить разбиение, перпендикулярную высоту и символический вывод; не подменять наклонной стороной, учитывать внешнюю высоту.
- Инструмент: доказательство
- Зависимости: G03; G28
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Разбивает/достраивает фигуру и формулирует общий вывод площади с обозначенными основанием и высотой. Проверка: Проверить разбиение, перпендикулярную высоту и символический вывод; не подменять наклонной стороной, учитывать внешнюю высоту. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

#### geometry 8.1.3.13 — Вывод и применение площади трапеции

- Исходно: **P**, приоритет **P3**.
- Основание матрицы: `g8-course-areas`: Площадь трапеции выведена и вычисляется; самостоятельный свободный вывод пока не оценивается.
- Проверенный код: `backend/complete_grade8.py::trapezoid_area`; `backend/complete_grade8.py::equal_area_height`; `backend/complete_grade8.py::area_rearrangement`
- Пробел: Формулы площадей треугольника/трапеции даны и применяются, но ученик самостоятельно их не выводит.
- Действие ученика: Разбивает/достраивает фигуру и формулирует общий вывод площади с обозначенными основанием и высотой.
- Проверка: Проверить разбиение, перпендикулярную высоту и символический вывод; не подменять наклонной стороной, учитывать внешнюю высоту.
- Инструмент: доказательство
- Зависимости: G03; G28
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Разбивает/достраивает фигуру и формулирует общий вывод площади с обозначенными основанием и высотой. Проверка: Проверить разбиение, перпендикулярную высоту и символический вывод; не подменять наклонной стороной, учитывать внешнюю высоту. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

### Пакет G32

#### geometry 9.1.1.3 — Вписанный угол и его свойства

- Исходно: **P**, приоритет **P3**.
- Основание матрицы: `g9-course-cyclic-quadrilaterals`: Добавлены обратное свойство и касательная-хорда, но общее доказательство вписанного угла ещё не оценивается.
- Проверенный код: `backend/complete_grade9.py::cyclic_angles`; `backend/complete_grade9.py::tangential_sides`; `backend/complete_grade9.py::tangent_chord`; `backend/curriculum_extensions.py::inscribed_angle`; `backend/curriculum_extensions.py::chord_product`; `backend/curriculum_extensions.py::secant_product`
- Пробел: Числовые применения есть; нет самостоятельного общего доказательства и выбора нужной теоремы по незнакомому чертежу.
- Действие ученика: На новом чертеже указывает дуги/полные секущие, выводит нужное отношение и доказывает свойства вписанного/описанного четырёхугольника.
- Проверка: Проверить порядок точек, внутреннюю/внешнюю точку, дуги угла и касание всех сторон, необходимость и достаточность формулировок; G03 для аргументации.
- Инструмент: доказательство
- Зависимости: G03; модель окружности/дуг; G11
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: На новом чертеже указывает дуги/полные секущие, выводит нужное отношение и доказывает свойства вписанного/описанного четырёхугольника. Проверка: Проверить порядок точек, внутреннюю/внешнюю точку, дуги угла и касание всех сторон, необходимость и достаточность формулировок; G03 для аргументации. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

#### geometry 9.1.1.4 — Пропорциональность хорд/секущих

- Исходно: **P**, приоритет **P3**.
- Основание матрицы: `g9-inscribed-chords`: объяснение произведений и примеры; `chord_product/secant_product` различают внутреннюю часть и полную секущую. Умение доказать теоремы или выбрать её из незнакомого чертежа ещё не оценивается.
- Проверенный код: `backend/curriculum_extensions.py::inscribed_angle`; `backend/curriculum_extensions.py::chord_product`; `backend/curriculum_extensions.py::secant_product`
- Пробел: Числовые применения есть; нет самостоятельного общего доказательства и выбора нужной теоремы по незнакомому чертежу.
- Действие ученика: На новом чертеже указывает дуги/полные секущие, выводит нужное отношение и доказывает свойства вписанного/описанного четырёхугольника.
- Проверка: Проверить порядок точек, внутреннюю/внешнюю точку, дуги угла и касание всех сторон, необходимость и достаточность формулировок; G03 для аргументации.
- Инструмент: доказательство
- Зависимости: G03; модель окружности/дуг; G11
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: На новом чертеже указывает дуги/полные секущие, выводит нужное отношение и доказывает свойства вписанного/описанного четырёхугольника. Проверка: Проверить порядок точек, внутреннюю/внешнюю точку, дуги угла и касание всех сторон, необходимость и достаточность формулировок; G03 для аргументации. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

#### geometry 9.1.2.1 — Вписанные и описанные четырёхугольники

- Исходно: **P**, приоритет **P3**.
- Основание матрицы: `g9-course-cyclic-quadrilaterals`: Оба определения, выводы и числовые применения есть; самостоятельное доказательство общих признаков не проверяется.
- Проверенный код: `backend/complete_grade9.py::cyclic_angles`; `backend/complete_grade9.py::tangential_sides`; `backend/complete_grade9.py::tangent_chord`
- Пробел: Числовые применения есть; нет самостоятельного общего доказательства и выбора нужной теоремы по незнакомому чертежу.
- Действие ученика: На новом чертеже указывает дуги/полные секущие, выводит нужное отношение и доказывает свойства вписанного/описанного четырёхугольника.
- Проверка: Проверить порядок точек, внутреннюю/внешнюю точку, дуги угла и касание всех сторон, необходимость и достаточность формулировок; G03 для аргументации.
- Инструмент: доказательство
- Зависимости: G03; модель окружности/дуг; G11
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: На новом чертеже указывает дуги/полные секущие, выводит нужное отношение и доказывает свойства вписанного/описанного четырёхугольника. Проверка: Проверить порядок точек, внутреннюю/внешнюю точку, дуги угла и касание всех сторон, необходимость и достаточность формулировок; G03 для аргументации. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

### Пакет G33

#### geometry 9.1.2.2 — Свойства правильных многоугольников

- Исходно: **P**, приоритет **P3**.
- Основание матрицы: `g9-course-regular-polygons`: Свойства и симметрии применяются; самостоятельное доказательство всей системы свойств ограничено.
- Проверенный код: `backend/complete_grade9.py::regular_angles`; `backend/complete_grade9.py::square_radii`; `backend/complete_grade9.py::polygon_symmetry`
- Пробел: Есть вычисления углов и теория правильных многоугольников; самостоятельное доказательство общей системы свойств отсутствует.
- Действие ученика: Выводит общие углы, расположение центра и свойства радиусов правильного n-угольника через разбиение на равнобедренные треугольники.
- Проверка: Проверить n>=3, соответствие вершин/центра, суммы углов и вывод без предположения искомого свойства.
- Инструмент: доказательство
- Зависимости: G03; G19
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Выводит общие углы, расположение центра и свойства радиусов правильного n-угольника через разбиение на равнобедренные треугольники. Проверка: Проверить n>=3, соответствие вершин/центра, суммы углов и вывод без предположения искомого свойства. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

### Пакет G36

#### geometry 9.1.3.4 — Скалярное произведение и его свойства

- Исходно: **P**, приоритет **P3**.
- Основание матрицы: `g9-course-vectors`: Свойства скалярного произведения раскрываются полным выражением, общее доказательство ещё не сдаётся.
- Проверенный код: `backend/complete_grade9.py::vector_angle`; `backend/complete_grade9.py::vector_length`; `backend/complete_grade9.py::vector_distributive`; `backend/complete_grade9.py::vector_kinds`
- Пробел: vector_distributive раскрывает частное выражение, но нет общего обоснования свойств скалярного произведения и доказательной геометрической задачи векторным методом.
- Действие ученика: Переводит геометрические посылки в векторные равенства, самостоятельно строит вывод нужного свойства.
- Проверка: Проверить координатные/векторные тождества и допустимость каждого шага, ненулевые векторы, отсутствие выводов из неподходящей числовой подстановки.
- Инструмент: доказательство
- Зависимости: G03; проверка многокомпонентных векторных выражений
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Переводит геометрические посылки в векторные равенства, самостоятельно строит вывод нужного свойства. Проверка: Проверить координатные/векторные тождества и допустимость каждого шага, ненулевые векторы, отсутствие выводов из неподходящей числовой подстановки. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.

#### geometry 9.1.4.7 — Решать задачи векторным методом

- Исходно: **P**, приоритет **P3**.
- Основание матрицы: Векторный подход применяется к проекции и повороту точки, но нет задачи на доказательство геометрического отношения векторным методом.
- Проверенный код: `backend/grade9.py`
- Пробел: vector_distributive раскрывает частное выражение, но нет общего обоснования свойств скалярного произведения и доказательной геометрической задачи векторным методом.
- Действие ученика: Переводит геометрические посылки в векторные равенства, самостоятельно строит вывод нужного свойства.
- Проверка: Проверить координатные/векторные тождества и допустимость каждого шага, ненулевые векторы, отсутствие выводов из неподходящей числовой подстановки.
- Инструмент: доказательство
- Зависимости: G03; проверка многокомпонентных векторных выражений
- Приёмка: Есть теория, разобранный пример и самостоятельное действие: Переводит геометрические посылки в векторные равенства, самостоятельно строит вывод нужного свойства. Проверка: Проверить координатные/векторные тождества и допустимость каждого шага, ненулевые векторы, отсутствие выводов из неподходящей числовой подстановки. Статус F допускается только после отдельной сверки всей формулировки цели; ограниченное улучшение сохраняет P.
