"""Independent graph construction and exact properties of elementary curves."""
import json
from fractions import Fraction as Q
from math import inf, isqrt

from .curriculum_extensions import material
from .function_curriculum import intervals, n

LEGACY_LESSONS = {}
R = "(-inf;+inf)"
EMPTY = "∅"


def interval(left, right, lc=False, rc=False):
    return intervals([(left, right, lc, rc)])


def parameter(key, label, low, high, initial):
    return {"key": key, "label": label, "min": low, "max": high, "step": .5, "initial": initial}


def graph_spec(model):
    definitions = {
        "power2": [parameter("a", "Коэффициент a ≠ 0", -4, 4, 4)],
        "power3": [parameter("a", "Коэффициент a ≠ 0", -4, 4, 4)],
        "reciprocal": [parameter("k", "Коэффициент k ≠ 0", -4, 4, 4)],
        "root": [parameter("a", "Множитель a ≠ 0", -4, 4, 1), parameter("h", "Сдвиг h", -6, 6, 0), parameter("k", "Сдвиг k", -6, 6, -6)],
        "quadratic": [parameter("a", "Коэффициент a ≠ 0", -4, 4, 4), parameter("b", "Коэффициент b", -40, 40, 0), parameter("c", "Коэффициент c", -100, 100, -100)],
    }
    return {"kind": "curve", "model": model, "parameters": definitions[model], "view": {"xmin": -10, "xmax": 10, "ymin": -12, "ymax": 12}}


def graph_task(prompt, model, values, steps):
    return {"ru": prompt, "en": prompt, "answer": json.dumps({key: float(value) for key, value in values.items()}, sort_keys=True),
            "response": graph_spec(model), "hints": ["Найди параметры всей функции; одной отмеченной точки недостаточно.", "Проверь направление ветвей и несколько точек в таблице редактора."], "solution": list(steps)}


LABELS = {"d": "Область определения D", "e": "Множество значений E", "z": "Нули функции", "inc": "Промежутки возрастания", "dec": "Промежутки убывания", "pos": "Где f(x)>0", "neg": "Где f(x)<0", "v": "Значение в указанной точке", "h": "Абсцисса вершины / начала", "k": "Ордината вершины / начала", "vx": "Вертикальная асимптота x=", "hy": "Горизонтальная асимптота y=", "sym": "Симметрия", "branches": "Расположение ветвей"}


def properties(prompt, values, steps):
    fields = []
    for key in values:
        kind = "roots" if key == "z" else "choice" if key in ("sym", "branches") else "number" if key in ("v", "h", "k", "vx", "hy") else "interval_set"
        entry = {"key": key, "kind": kind, "label": LABELS[key]}
        if kind == "choice":
            options = [("even", "Относительно оси y"), ("odd", "Относительно начала координат"), ("neither", "Ни одна из указанных")] if key == "sym" else [("I_III", "I и III четверти"), ("II_IV", "II и IV четверти")]
            entry["options"] = [{"value": value, "label": label} for value, label in options]
        fields.append(entry)
    return {"ru": prompt + " Укажи все перечисленные свойства. В промежутках монотонности включай конечную границу, если функция там определена. ∅ означает отсутствие таких промежутков.", "en": prompt,
            "answer": json.dumps(values, ensure_ascii=False, sort_keys=True), "response": {"kind": "function", "fields": fields},
            "hints": ["Сначала найди область определения и особые точки: нули, вершину либо асимптоты.", "Для строгих знаков нули исключаются; граница области может включаться, если значение там ненулевое."], "solution": list(steps)}


def coefficient(i):
    return Q(i // 2 + 1, 2) * (-1 if i % 2 else 1)


def power_graph(i, j, degree):
    a, t = coefficient(i), j + 1
    return graph_task(f"Построй весь график y=ax^{degree}, проходящий через P({t};{n(a*t**degree)}). Найди ненулевое a и задай его в редакторе.", f"power{degree}", {"a": a},
                      (f"Подставляем P: {n(a*t**degree)}=a·{t}^{degree}.", f"a={n(a*t**degree)}/{t**degree}={n(a)}.", f"Строим y={n(a)}x^{degree}; знак a определяет направление графика, таблица проверяет несколько точек."))


def power_properties(i, j, degree):
    a, t = coefficient(i), j - 4
    left, right = interval(-inf, 0), interval(0, inf)
    positive = interval(-inf, 0) + " U " + interval(0, inf) if degree == 2 else right
    negative = EMPTY if degree == 2 else left
    if a < 0:
        positive, negative = negative, positive
    inc = interval(0, inf, True) if degree == 2 and a > 0 else interval(-inf, 0, False, True) if degree == 2 else R if a > 0 else EMPTY
    dec = interval(-inf, 0, False, True) if degree == 2 and a > 0 else interval(0, inf, True) if degree == 2 else EMPTY if a > 0 else R
    values = {"d": R, "e": (interval(0, inf, True) if a > 0 else interval(-inf, 0, False, True)) if degree == 2 else R,
              "z": "0", "sym": "even" if degree == 2 else "odd", "inc": inc, "dec": dec, "pos": positive, "neg": negative, "v": n(a*t**degree)}
    return properties(f"Исследуй y=({n(a)})x^{degree} на всей области и вычисли f({t}).", values,
                      ("Полином определён при любом действительном x; единственный нуль — 0.", "Чётная степень симметрична оси y; нечётная — началу координат. Отрицательный множитель отражает график относительно оси x.", f"D={R}, E={values['e']}; возрастание {inc}, убывание {dec}. Строгие знаки: + на {positive}, − на {negative}; f({t})={values['v']}."))


def power2_graph(i,j): return power_graph(i,j,2)
def power3_graph(i,j): return power_graph(i,j,3)
def power2_properties(i,j): return power_properties(i,j,2)
def power3_properties(i,j): return power_properties(i,j,3)


def reciprocal_graph(i,j):
    k,t = coefficient(i),j+1
    return graph_task(f"Построй гиперболу y=k/x через P({t};{n(k/t)}). Найди k≠0; не соединяй ветви через x=0.", "reciprocal", {"k":k},
                      (f"Для точки графика k=x·y={t}·({n(k/t)}).", f"Получаем k={n(k)}; x=0 исключён.", "Рисуем две отдельные ветви. Оси x=0 и y=0 — асимптоты, пересечений с ними нет."))


def reciprocal_properties(i,j):
    k,t = coefficient(i),j+1
    components = interval(-inf,0)+" U "+interval(0,inf)
    pos,neg = (interval(0,inf),interval(-inf,0)) if k>0 else (interval(-inf,0),interval(0,inf))
    values={"d":components,"e":components,"z":EMPTY,"sym":"odd","inc":EMPTY if k>0 else components,"dec":components if k>0 else EMPTY,"pos":pos,"neg":neg,"vx":"0","hy":"0","branches":"I_III" if k>0 else "II_IV","v":n(k/t)}
    return properties(f"Исследуй y=({n(k)})/x и вычисли f({t}). Монотонность укажи отдельно на каждой связной части области: объединение двух интервалов означает две ветви, а не монотонность через разрыв.",values,
                      ("Деление на ноль запрещено, значение 0 также недостижимо: D=E=R\\{0}; нулей нет.","График нечётный. Асимптоты x=0 и y=0; при k>0 ветви I,III, при k<0 — II,IV.",f"На каждой ветви функция {'убывает' if k>0 else 'возрастает'}; знаки определяются знаком k и x. f({t})={n(k/t)}."))


def root_values(i,j):
    return Q(1 if j%2==0 else -1),Q(i-5,2),Q(j-4,2)


def root_graph(i,j):
    a,h,k=root_values(i,j)
    return graph_task(f"Построй y=({n(a)})√(x−({n(h)}))+({n(k)}). Задай a,h,k; отмечай начало графика и сохраняй ограничение подкоренного выражения.","root",{"a":a,"h":h,"k":k},
                      (f"Подкоренное выражение неотрицательно при x≥{n(h)}.",f"Начало ({n(h)};{n(k)}), множитель a={n(a)}; отражение относительно горизонтали y=k происходит при a<0.",f"Опорные входы h,h+1,h+4 дают выходы {n(k)},{n(k+a)},{n(k+2*a)}. Левее h точек нет."))


def root_properties(i,j):
    a,h,k=root_values(i,j)
    domain=interval(h,inf,True)
    has_zero=-k/a>=0
    zero=h+(-k/a)**2 if has_zero else None
    if a>0:
        pos=domain if k>0 else interval(h,inf) if k==0 else interval(zero,inf)
        neg=interval(h,zero,True) if k<0 else EMPTY
    else:
        neg=domain if k<0 else interval(h,inf) if k==0 else interval(zero,inf)
        pos=interval(h,zero,True) if k>0 else EMPTY
    values={"d":domain,"e":interval(k,inf,True) if a>0 else interval(-inf,k,False,True),"z":n(zero) if has_zero else EMPTY,"h":n(h),"k":n(k),"inc":domain if a>0 else EMPTY,"dec":domain if a<0 else EMPTY,"pos":pos,"neg":neg,"sym":"neither"}
    return properties(f"Исследуй y=({n(a)})√(x−({n(h)}))+({n(k)}) на всей области.",values,
                      (f"x−h≥0, поэтому D={domain}; начало ({n(h)};{n(k)}).",f"Квадратный корень возрастает: знак a задаёт монотонность, E={values['e']}.",f"Для нуля √(x−h)=−k/a={n(-k/a)}; правая часть должна быть неотрицательной. Нули: {values['z']}; строгие знаки: + на {pos}, − на {neg}."))


def quadratic_values(i,j):
    magnitude, offset=[(1,0),(1,-1),(1,-4),(1,1),(2,0),(2,-2),(2,2),(3,-3),(3,3),(1,-9)][j]
    sign=-1 if i%2 else 1
    a,h,k=Q(sign*magnitude),Q(i-5),Q(sign*offset)
    return a,h,k,-2*a*h,a*h*h+k


def quadratic_graph(i,j):
    a,h,k,b,c=quadratic_values(i,j)
    return graph_task(f"Построй весь график y=({n(a)})x²+({n(b)})x+({n(c)}). Введи коэффициенты a,b,c и проверь вершину.","quadratic",{"a":a,"b":b,"c":c},
                      (f"a={n(a)}, b={n(b)}, c={n(c)}; коэффициент a ненулевой.",f"Ось x=−b/(2a)={n(h)}, вершина ({n(h)};{n(k)}).",f"После выделения квадрата y=({n(a)})(x−({n(h)}))²+({n(k)}); направление ветвей определяется знаком a."))


def quadratic_properties(i,j):
    a,h,k,b,c=quadratic_values(i,j)
    ratio=-k/a
    if ratio<0:
        roots=[]; pos,neg=(R,EMPTY) if a>0 else (EMPTY,R)
    else:
        d=Q(isqrt(ratio.numerator),isqrt(ratio.denominator))
        assert d*d == ratio
        roots=sorted(set([h-d,h+d]))
        outside=interval(-inf,roots[0])+" U "+interval(roots[-1],inf)
        inside=interval(roots[0],roots[-1]) if d else EMPTY
        pos,neg=(outside,inside) if a>0 else (inside,outside)
    values={"d":R,"e":interval(k,inf,True) if a>0 else interval(-inf,k,False,True),"z":";".join(n(x) for x in roots) or EMPTY,"h":n(h),"k":n(k),"inc":interval(h,inf,True) if a>0 else interval(-inf,h,False,True),"dec":interval(-inf,h,False,True) if a>0 else interval(h,inf,True),"pos":pos,"neg":neg}
    return properties(f"Исследуй y=({n(a)})x²+({n(b)})x+({n(c)}) на всей области. Укажи вершину и ось симметрии x=h.",values,
                      (f"Выделяем квадрат: y=({n(a)})(x−({n(h)}))²+({n(k)}); вершина ({n(h)};{n(k)}).",f"D=R, E={values['e']}. По разные стороны оси x={n(h)} направление монотонности меняется.",f"Решаем (x−h)²={n(ratio)}: нули {values['z']}. При отрицательной правой части нулей нет; при нуле один; при положительной два. Знаки: + на {pos}, − на {neg}."))


THEORY=("Свойства относятся ко всей области, а не только к видимой части экрана. Интервалы записывай через ; и U, бесконечности через -inf,+inf; нули перечисляй через ;, отсутствие — ∅.",
        "y=ax², a≠0: D=R, вершина (0;0), ось симметрии x=0, функция чётная. При a>0 E=[0;+inf), убывает до 0 и возрастает после; при a<0 направления и знаки отражаются. Единственный нуль 0.",
        "y=ax³, a≠0: D=E=R, функция нечётная, единственный нуль 0. При a>0 строго возрастает на R; при a<0 строго убывает. Знак выхода зависит от знаков a и x.",
        "y=k/x, k≠0: D=E=R\\{0}, функция нечётная, нулей нет. Оси x=0,y=0 — асимптоты. При k>0 ветви I,III и каждая убывает; при k<0 ветви II,IV и каждая возрастает. Нельзя объявлять убывание через разрыв x=0.",
        "y=a√(x−h)+k, a≠0: D=[h;+inf), начало (h;k). При a>0 функция возрастает и E=[k;+inf); при a<0 убывает и E=(-inf;k]. Для нулей сначала требуй −k/a≥0, затем x=h+(−k/a)². Для y=√x получаются начало (0;0), D=E=[0;+inf).",
        "ax²+bx+c=a(x−h)²+k, h=−b/(2a), k=f(h). Ось x=h, вершина (h;k), D=R. При a>0 E=[k;+inf), убывание слева и возрастание справа; при a<0 всё отражено. Уравнение (x−h)²=−k/a даёт 0,1 или 2 нуля; строгие знаки проверяй на промежутках между ними.",
        "Строя график, задай все коэффициенты, затем проверь несколько опорных точек и особые точки. Масштаб окна не ограничивает область определения. Значения редактора отправляются числами без округления; таблица лишь помогает проверить рисунок.")

EXAMPLES={
    "power2": (("Построй параболу y=ax² через (2;−6) и исследуй её.",
                "Из −6=a·2² получаем a=−3/2. Строим точки (0;0),(1;−3/2),(−1;−3/2),(2;−6),(−2;−6).",
                "Вершина (0;0), ось x=0, D=R, E=(-inf;0]. Функция чётная, единственный нуль 0.",
                "Возрастает на (-inf;0], убывает на [0;+inf); отрицательна при всех x≠0 и нигде не положительна."),
               ("Построй и исследуй y=2x².","Опорные точки (0;0),(±1;2),(±2;8); ветви направлены вверх, ось симметрии x=0.",
                "D=R, E=[0;+inf), единственный нуль 0. Положительна на (-inf;0) U (0;+inf), отрицательных значений нет.",
                "Убывает на (-inf;0], возрастает на [0;+inf); в сравнении с x² все ненулевые ординаты удвоены.")),
    "power3": (("Построй y=ax³ через (−2;4) и исследуй её.",
                "4=a·(−2)³, поэтому a=−1/2. Точки (−2;4),(−1;1/2),(0;0),(1;−1/2),(2;−4) задают опоры графика.",
                "D=E=R, единственный нуль 0; функция нечётная, график симметричен началу координат.",
                "На всей R функция убывает; при x<0 выход положителен, при x>0 отрицателен."),
               ("Построй и исследуй y=2x³.","Используем (−1;−2),(0;0),(1;2); также (−2;−16),(2;16).",
                "D=E=R, нуль 0. Функция нечётная, соответствующие противоположные входы дают противоположные выходы.",
                "На всей R возрастает. Отрицательна на (-inf;0), положительна на (0;+inf); отрицательный множитель перевернул бы направления и знаки.")),
    "reciprocal": (("Построй y=k/x через (2;−1) и исследуй её.",
                    "k=x·y=−2. Точки (1;−2),(2;−1),(−1;2),(−2;1) лежат на разных ветвях.",
                    "D=E=(-inf;0) U (0;+inf), нулей нет. График нечётный, ветви во II и IV четвертях; асимптоты x=0 и y=0.",
                    "Каждая ветвь возрастает: отдельно на (-inf;0) и на (0;+inf). Положительна при x<0, отрицательна при x>0; ветви не соединяем."),
                   ("Построй и исследуй y=3/x.","Опоры (1;3),(3;1),(−1;−3),(−3;−1); x=0 не входит в область.",
                    "D=E=(-inf;0) U (0;+inf), нулей нет. График нечётный, ветви I и III; асимптоты x=0 и y=0.",
                    "Каждая ветвь убывает отдельно. Отрицательна при x<0, положительна при x>0. Через разрыв убывание не утверждаем: например f(−1)=−3<3=f(1).")),
    "root": (("Построй и исследуй y=√x.","Начало (0;0), опорные точки (1;1),(4;2),(9;3). Слева от x=0 действительных значений нет.",
              "D=E=[0;+inf), функция возрастает, единственный нуль 0.","Положительна при x>0, отрицательных значений нет. Ни ось y, ни начало координат не являются центром указанной симметрии."),
             ("Построй y=−√(x−2)+1.","Начало (2;1), подкоренное выражение требует x≥2.","При входах 2,3,6 выходы 1,0,−1; график убывает.","D=[2;+inf), E=(-inf;1], нуль 3, положительна на [2;3), отрицательна на (3;+inf).")),
    "quadratic": (("Исследуй y=x²−2x−3.","Выделяем квадрат: (x−1)²−4. Вершина (1;−4), ось x=1; D=R, E=[−4;+inf).",
                   "Нули −1 и 3, функция отрицательна между ними и положительна вне их.","Убывает на (-inf;1], возрастает на [1;+inf); график строится через вершину и симметричные точки."),
                  ("Сравни нули y=−2(x+1)² и y=2(x+1)²+2.","В первой функции квадрат равен нулю только при x=−1: это единственный нуль и точка максимума (−1;0).",
                   "Во второй функции квадрат неотрицателен, а выход всегда ≥2. Нулей нет; минимум достигается в (−1;2).",
                   "Обе оси x=−1. Первой функции E=(-inf;0], второй E=[2;+inf); кратный нуль не меняет знак функции."))}


TOPICS=[]
FAMILIES={}
LEVELS_BY_TOPIC={}
GOAL_EVIDENCE=[]
for order,(slug,title,grade,code,graph,props) in enumerate([
    ("power2","Парабола y=ax²: построение и свойства",7,"7.4.1.10",power2_graph,power2_properties),
    ("power3","Кубическая функция: построение и свойства",7,"7.4.1.11",power3_graph,power3_properties),
    ("reciprocal","Гипербола: две ветви и свойства",7,"7.4.1.12",reciprocal_graph,reciprocal_properties),
    ("root","Квадратный корень: построение и преобразования",8,"8.4.1.1",root_graph,root_properties),
    ("quadratic","Квадратичная функция: весь график и свойства",8,"8.4.1.3",quadratic_graph,quadratic_properties)],350):
    topic="g"+str(grade)+"-curve-"+slug
    body=material("Самостоятельное построение полного графика и точный ввод всех основных свойств функции.",THEORY,
                  EXAMPLES[slug],
                  (("Указываю только видимую часть графика.","Экран — конечное окно; D и E описывают все допустимые значения."),("Включаю нули в строгий знак.","Для f(x)>0 и f(x)<0 нули всегда исключаются."),("Соединяю гиперболу через ноль.","При x=0 функция не определена; ветви разделены.")),
                  (("Достигает ли y=√x значения 0?","Да: x=0 включён."),("Есть ли нули у y=x²+1?","Нет; E=[1;+inf)."),("На всей R убывает 1/x?","Нет: только на каждой из двух частей области отдельно.")))
    TOPICS.append({"id":topic,"grade":grade,"section":"Графики и свойства функций","title":title,"description":body["intro"],"formula":"$y=f(x)$","lesson":body,"order":order,"sat":"","satReady":False,"prerequisites":[]})
    FAMILIES[topic]=(graph,props)
    LEVELS_BY_TOPIC[topic]=("medium","hard")
    GOAL_EVIDENCE.append({"subject":"algebra","code":code,"topic":topic,"status":"F","evidence":"Полное самостоятельное построение с проверкой всех коэффициентов; отдельные задания проверяют D,E,нули,строгие знаки,монотонность и характерные точки/симметрию. Для гиперболы также асимптоты и четверти; для общей параболы случаи 0/1/2 нулей, для корня начало и преобразования."})
