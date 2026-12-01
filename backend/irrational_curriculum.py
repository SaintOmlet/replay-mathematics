"""Original full solution sets with exact irrational roots and endpoints.

These exercises extend the existing rational-only equation/inequality lessons;
they are not a general computer algebra solver for arbitrary input equations.
"""
from fractions import Fraction as Q
from functools import cmp_to_key

from . import exact_radicals as exact
from . import algebraic_sets as sets
from .curriculum_extensions import material


TOPIC_ID = "g8-irrational-solution-sets"
SF = (2, 3, 5, 6, 7, 10, 11, 13, 14, 15)
OPS = ("<", "<=", ">", ">=")
NEG, POS = sets.NEGATIVE_INFINITY, sets.POSITIVE_INFINITY
REAL = ((NEG, POS, False, False),)
LEGACY_LESSONS = {}


def n(value):
    return str(Q(value))


def solve_quadratic(a,b,c):
    """Exact finite roots; None denotes an identically zero equation."""
    a,b,c=Q(a),Q(b),Q(c)
    if not a:
        return None if not b and not c else () if not b else (exact.rational(-c/b),)
    discriminant=b*b-4*a*c
    if discriminant<0:
        return ()
    root=exact.sqrt(discriminant)
    return tuple(sorted({(-b-root)/(2*a),(-b+root)/(2*a)},key=cmp_to_key(exact.compare)))


def satisfied(sign,operation):
    return {"<":sign<0,"<=":sign<=0,">":sign>0,">=":sign>=0}[operation]


def quadratic_inequality(a,b,c,operation):
    a,b,c=Q(a),Q(b),Q(c)
    if not a and not b:
        return REAL if satisfied((c>0)-(c<0),operation) else ()
    roots=solve_quadratic(a,b,c)
    leading=(a>0)-(a<0) if a else (b>0)-(b<0)
    signs=([leading,-leading,leading] if a and len(roots)==2 else
           [leading]*(len(roots)+1) if a else [-leading,leading])
    boundaries=(NEG,)+roots+(POS,)
    result=[(left,right,False,False) for left,right,sign in zip(boundaries,boundaries[1:],signs) if satisfied(sign,operation)]
    if satisfied(0,operation):result.extend((root,root,True,True) for root in roots)
    return sets.normalize(result)


def rational_inequality(a,b,c,poles,operation):
    poles=tuple({sets.finite(pole) for pole in poles})
    roots=solve_quadratic(a,b,c)
    critical=tuple(sorted(set(roots or ())|set(poles),key=cmp_to_key(exact.compare)))
    result=[]
    boundaries=(NEG,)+critical+(POS,)
    for left,right in zip(boundaries,boundaries[1:]):
        sample=(exact.rational(0) if left==NEG and right==POS else
                right-1 if left==NEG else left+1 if right==POS else (left+right)/2)
        numerator=Q(a)*sample**2+Q(b)*sample+Q(c)
        denominator=exact.rational(1)
        for pole in poles:denominator*=sample-pole
        sign=exact.sign(numerator)*exact.sign(denominator)
        if satisfied(sign,operation):result.append((left,right,False,False))
    if satisfied(0,operation):
        result.extend((root,root,True,True) for root in roots or () if root not in poles)
    return sets.normalize(result)


def polynomial(a,b,c):
    return f"({n(a)})*x^2+({n(b)})*x+({n(c)})"


def complete(a,h,d):
    return Q(a),-2*Q(a)*Q(h),Q(a)*(Q(h)*Q(h)-Q(d))


def roots_task(prompt,roots,hints,steps):
    result=sets.format_roots(roots)
    return {"ru":prompt,"en":prompt,"answer":result,"response":{"kind":"algebraic_roots"},
            "hints":list(hints),"solution":list(steps)+["Все различные действительные корни: "+result+"."]}


def intervals_task(prompt,parts,hints,steps):
    result=sets.format_intervals(parts)
    return {"ru":prompt,"en":prompt,"answer":result,"response":{"kind":"algebraic_intervals"},
            "hints":list(hints),"solution":list(steps)+["Полное множество решений: "+result+"."]}


def quadratic_all_roots(i,j):
    a,h=Q(i%3+1),Q(i-5,2)
    case=(i+j)%4
    if case==1:h=Q(10*i+j-50,10)
    d=Q(-SF[j] if case==0 else 0 if case==1 else SF[j])
    coefficients=complete(a,h,d)
    roots=solve_quadratic(*coefficients)
    return roots_task(f"Реши квадратное уравнение {polynomial(*coefficients)}=0. "
                      "Введи все различные действительные корни точно; если их нет, ∅. Возможны также неполные квадратные уравнения.",
                      roots,("Вычисли дискриминант или выдели полный квадрат. Отрицательный дискриминант означает отсутствие действительных корней.",
                      "При нулевом дискриминанте двойной корень указывается один раз; положительный даёт обе ветви ±."),
                      (f"Выделение полного квадрата даёт ({n(a)})·((x-({n(h)}))²-({n(d)}))=0.",
                       f"Следовательно, (x-({n(h)}))²={n(d)}. Для положительной правой части берём оба знака корня, для нулевой один, для отрицательной корней нет."))


def absolute_quadratic_roots(i,j):
    h,d=Q(i-5,2),Q(SF[i])
    e=Q(-SF[j] if j%5==4 else SF[j])
    values=[]
    if e>=0:
        for t in (d+e,d-e):
            if t>=0:values.extend((h-exact.sqrt(t),h+exact.sqrt(t)))
    return roots_task(f"Реши уравнение |(x-({n(h)}))^2-({n(d)})|={n(e)}. Введи все различные действительные корни.",
                      values,("Сначала проверь знак правой части модуля. При отрицательном числе решений нет.",
                      "Если правая часть неотрицательна, разбери обе ветви; квадрат (x−h)² должен остаться неотрицательным."),
                      (f"Обозначим t=(x-({n(h)}))²≥0. Уравнение |t-({n(d)})|={n(e)}.",
                       "При допустимой правой части получаем t=d+e и t=d−e. Отрицательные t отбрасываются; каждый положительный даёт x=h±sqrt(t), нулевой даёт один x=h."))


def biquadratic_filtered(i,j):
    h=Q(10*i+j-50,10)
    u=Q(SF[i]);v=Q(-SF[j] if j%3==0 else 0 if j%3==1 else SF[j])
    values=[]
    for t in {u,v}:
        if t>=0:values.extend((h-exact.sqrt(t),h+exact.sqrt(t)))
    return roots_task(f"Реши уравнение (x-({n(h)}))^4-({n(u+v)})*(x-({n(h)}))^2+({n(u*v)})=0. "
                      "Используй замену, вернись к x и введи все действительные корни без повторов.",
                      values,("Замени (x−h)² на t≥0 и реши квадратное уравнение по t.",
                      "Отрицательные значения t не дают действительных x. При t=0 два знака дают одну и ту же точку."),
                      (f"Замена даёт t²-({n(u+v)})t+({n(u*v)})=(t-({n(u)}))(t-({n(v)}))=0.",
                       f"Проверяем t={n(u)} и t={n(v)} на неотрицательность; для каждого допустимого t восстанавливаем все x={n(h)}±sqrt(t)."))


def reciprocal_substitution(i,j):
    s=Q(10*i+j+25,10)
    roots=solve_quadratic(1,-s,1)
    return roots_task(f"Реши дробное уравнение x+1/x={n(s)}. Укажи все действительные корни с учётом исходной области определения.",
                      roots,("До умножения на x зафиксируй x≠0.",
                      "После умножения реши квадратное уравнение; проверь каждый найденный корень в исходной области."),
                      (f"ОДЗ: x≠0. Умножение даёт x²-({n(s)})x+1=0.",
                       "Дискриминант положителен, поскольку s>2. Произведение корней равно 1, поэтому ни один корень не равен исключённому нулю."))


def rational_domain_filter(i,j):
    h,d,e=Q(i-5,2),Q(SF[j]),Q(SF[(i+j+1)%10])
    values=[] if d==e else [h-exact.sqrt(e),h+exact.sqrt(e)]
    source=f"(((x-({n(h)}))^2-({n(d)}))*((x-({n(h)}))^2-({n(e)})))/((x-({n(h)}))^2-({n(d)}))"
    return roots_task(f"Реши уравнение {source}=0. Сокращение не отменяет исходную ОДЗ; введи только допустимые корни.",
                      values,("Дробь равна нулю, когда её числитель равен нулю, а знаменатель не равен нулю.",
                      "Перед сокращением исключи оба корня квадратичного знаменателя. Даже сократившийся корень не возвращается в ОДЗ."),
                      (f"Исходный знаменатель запрещает x={n(h)}±sqrt({n(d)}).",
                       f"В разрешённой области уравнение сводится к (x-({n(h)}))²={n(e)}. Оба кандидата сверяются с исходными исключениями; при d=e все кандидаты запрещены."))


def quadratic_irrational_inequality(i,j):
    a=Q(-1 if i%2 else 1);h=Q(i-5,2);d=Q(SF[j]);operation=OPS[(i+j)%4]
    coefficients=complete(a,h,d)
    return intervals_task(f"Реши неравенство {polynomial(*coefficients)} {operation} 0. Введи всё множество решений с точными границами.",
                          quadratic_inequality(*coefficients,operation),
                          ("Найди оба точных корня; проверь знак старшего коэффициента.",
                           "Знак трёхчлена меняется при простых корнях. Равенство включается только при ≤ или ≥."),
                          (f"Трёхчлен равен ({n(a)})·((x-({n(h)}))²-{n(d)}), корни {n(h)}±sqrt({n(d)}).",
                           "Между двумя корнями знак противоположен старшему коэффициенту, снаружи совпадает с ним; затем учитываем строгость сравнения."))


def quadratic_exceptional_inequality(i,j):
    a=Q(-1 if i%2 else 1);h=Q(10*i+j-50,10);q=Q(0 if j%2==0 else SF[j]);operation=OPS[(i+j)%4]
    coefficients=complete(a,h,-q)
    return intervals_task(f"Найди всё решение неравенства ({n(a)})*((x-({n(h)}))^2+({n(q)})) {operation} 0. "
                          "Учти двойной корень либо отсутствие нулей; ответ может быть R, ∅ или отдельной точкой.",
                          quadratic_inequality(*coefficients,operation),
                          ("Квадрат неотрицателен. Если добавка q>0, сумма строго положительна; если q=0, она обращается в ноль только в вершине.",
                           "Отрицательный внешний множитель меняет знаки. Различай строгое и нестрогое сравнение."),
                          (f"Квадрат плюс добавка {n(q)} {'строго положителен' if q>0 else 'равен нулю только при x='+n(h)}.",
                           f"После умножения на {n(a)} сопоставляем знак каждой части с условием {operation}0; одиночный ноль не теряем и не считаем сменой знака."))


def rational_inequality_poles(i,j):
    h,d=Q(i-5,2),Q(SF[j]);a=Q(-1 if i%2 else 1)
    p,q=h-1,h+1;operation=OPS[(i+j)%4]
    coefficients=complete(a,h,d)
    source=f"({polynomial(*coefficients)})/((x-({n(p)}))*(x-({n(q)})))"
    return intervals_task(f"Реши рациональное неравенство {source} {operation} 0. У знаменателя два разных полюса; введи полное решение.",
                          rational_inequality(*coefficients,[p,q],operation),
                          ("На числовой прямой отметь оба нуля числителя и оба нуля знаменателя в точном порядке.",
                           "Проверь знак дроби на каждой части. Все полюса исключаются и при нестрогом сравнении."),
                          (f"Нули числителя {n(h)}±sqrt({n(d)}); знаменатель запрещает {n(p)} и {n(q)}.",
                           "На каждом промежутке знак дроби равен произведению знаков числителя и знаменателя. При ≤ или ≥ добавляем допустимые нули числителя, но никогда не полюса."))


def rational_cancelled_poles(i,j):
    h,d,e=Q(i-5,2),Q(SF[j]),Q(SF[(i+j+1)%10]);operation=OPS[(i+j)%4]
    source=f"(((x-({n(h)}))^2-({n(d)}))*((x-({n(h)}))^2-({n(e)})))/((x-({n(h)}))^2-({n(d)}))"
    base=quadratic_inequality(*complete(1,h,e),operation)
    parts=sets.subtract_points(base,[h-exact.sqrt(d),h+exact.sqrt(d)])
    return intervals_task(f"Реши неравенство {source} {operation} 0. Сохрани все исключения исходного знаменателя после сокращения.",
                          parts,("До сокращения исключи обе точки, где исходный знаменатель обращается в нуль.",
                          "Реши оставшееся квадратное неравенство, затем вычти запрещённые точки из всего решения."),
                          (f"ОДЗ запрещает x={n(h)}±sqrt({n(d)}).",
                           f"Только в этой области выражение равно (x-({n(h)}))²-{n(e)}. Поэтому берём решение соответствующего трёхчлена и удаляем оба исходных полюса, даже если они являются его нулями."))


def linear_quadratic_intersection(i,j):
    h,d=Q(i-5,2),Q(SF[i]);cutoff=h+Q(j-5,2)
    quadratic_op,linear_op=OPS[(i+j)%4],OPS[(i+2*j)%4]
    first=quadratic_inequality(*complete(1,h,d),quadratic_op)
    second=quadratic_inequality(0,1,-cutoff,linear_op)
    return intervals_task(f"Реши систему: одновременно (x-({n(h)}))^2-({n(d)}) {quadratic_op} 0 и x {linear_op} {n(cutoff)}. "
                          "Нужно полное пересечение, а не объединение.",
                          sets.intersect(first,second),
                          ("Отдельно реши квадратное и линейное неравенства с их собственными скобками.",
                           "В системе требуется пересечение. Сравни рациональную границу с точными корнями, не округляя."),
                          (f"Корни квадратного выражения равны {n(h)}±sqrt({n(d)}), линейная граница {n(cutoff)}.",
                           "Пересечение сохраняет только точки, удовлетворяющие обоим условиям; граница включается, только если проходит все действующие сравнения."))


def two_quadratics(i,j,union):
    h,k,d,e=Q(i-5,2),Q(j-4,2),Q(SF[i]),Q(SF[j])
    first_op,second_op=OPS[(i+j)%4],OPS[(2*i+j+1)%4]
    first=quadratic_inequality(*complete(1,h,d),first_op)
    second=quadratic_inequality(*complete(-1,k,e),second_op)
    parts=sets.union(first,second) if union else sets.intersect(first,second)
    conjunction="или (совокупность)" if union else "и одновременно (система)"
    return intervals_task(f"Найди все x: (x-({n(h)}))^2-({n(d)}) {first_op} 0 {conjunction} "
                          f"-((x-({n(k)}))^2-({n(e)})) {second_op} 0. Введи полное множество.",
                          parts,("Для каждого выражения найди оба корня и учти знак перед квадратом.",
                          "«И» требует пересечения, «или» — объединения; сравни все границы точно и сохрани нужную открытость."),
                          (f"Первое выражение имеет корни {n(h)}±sqrt({n(d)}); второе — {n(k)}±sqrt({n(e)}), его старший коэффициент отрицателен.",
                           "Решаем каждое сравнение отдельно, затем выполняем указанную операцию над множествами. Разрывы и отдельные граничные точки нельзя терять."))


def quadratic_intersection(i,j):
    return two_quadratics(i,j,False)


def quadratic_union(i,j):
    return two_quadratics(i,j,True)


def modulus_substitution(i,j):
    h,c,d=Q(i-5,2),Q(i%4+1),Q(SF[j])
    t_values=solve_quadratic(1,-2*c,c*c-d)
    values=[]
    for t in t_values:
        if exact.sign(t)>=0:values.extend((h-t,h+t))
    return roots_task(f"Реши уравнение |x-({n(h)})|^2-({n(2*c)})*|x-({n(h)})|+({n(c*c-d)})=0. "
                      "Введи все действительные корни после проверки допустимости замены.",
                      values,("Замени |x−h| на t≥0. Квадратное уравнение по t может иметь отрицательный корень, который надо отбросить.",
                      "Каждый положительный t даёт x=h−t и x=h+t; при нулевом t один корень h."),
                      (f"По t получаем t²-({n(2*c)})t+({n(c*c-d)})=0, то есть t={n(c)}±sqrt({n(d)}).",
                       "Проверяем каждый знак по точному значению t; возвращаем обе ветви модуля только для неотрицательных значений, повторяющиеся x удаляем."))


BODY=material(
    "Решение — всё множество допустимых корней или все промежутки, а не один удобный корень. Новая точная запись с sqrt дополняет прежние рациональные задания курса.",
    ("Для ax²+bx+c=0 при a≠0 дискриминант Δ=b²−4ac. При Δ<0 действительных корней нет; при Δ=0 один различный корень −b/(2a); при Δ>0 два: (−b±sqrt(Δ))/(2a). Иррациональные корни не округляются. Неполные уравнения решаются теми же правилами или выделением квадрата/общего множителя.",
     "Замена t=(x−h)² обязательно сохраняет t≥0. Положительный t даёт два x=h±sqrt(t), нулевой один x=h, отрицательный ни одного действительного x. У биквадратного уравнения возможно до четырёх различных корней.",
     "Для |u|=c при c<0 решений нет, при c≥0 нужны обе ветви u=c и u=−c. При замене t=|x−h| также требуется t≥0; нельзя возвращать отрицательный t или терять одну из двух ветвей модуля.",
     "У дробного уравнения или неравенства сначала фиксируют все нули исходного знаменателя. Сокращение сохраняет эти исключения. Умножать уравнение на знаменатель можно только в его ненулевой области. Для неравенства неизвестный знак знаменателя требует метода интервалов, а не безусловного сохранения знака.",
     "Квадратный трёхчлен с двумя простыми корнями имеет знак старшего коэффициента снаружи корней и противоположный знак между ними. Двойной корень не меняет знак. При отсутствии корней знак постоянен. Нестрогие сравнения добавляют допустимые нули; полюса дроби всегда исключаются.",
     "В системе пересекают решения всех условий, в совокупности объединяют. Соприкасающиеся открытые промежутки оставляют дырку; если точка включена хотя бы одной частью объединения, она сохраняется. Пересечение может состоять из одной точки или быть пустым.",
     "Точная запись: −sqrt(2);sqrt(2) для корней; (-inf;−sqrt(2)] U [sqrt(2);+inf) для промежутков; {sqrt(2)} для отдельной точки; ∅ для пустоты, R для всей прямой. Бесконечность не является числом и не включается в промежуток. Равносильные корни сравниваются точно и указываются один раз.",
     "Принимаются рациональные суммы квадратных корней и их точные частные в ограниченном многоквадратичном классе. Эти задания вместе с прежними рациональными темами отрабатывают школьные способы; произвольное символьное уравнение или вложенный нерациональный радикал не объявляются автоматически решёнными."),
    (("Реши 2x²−4x−2=0.","Δ=(−4)²−4·2·(−2)=32.","x=(4±sqrt(32))/4=(4±4sqrt(2))/4.","Все корни: 1−sqrt(2);1+sqrt(2). Подстановка обоих корней даёт ноль."),
     ("Реши |x²−2|=2.","Правая часть неотрицательна, поэтому x²−2=2 или x²−2=−2.","Получаем x²=4 или x²=0.","Все разные корни: −2;0;2. Нулевой корень не дублируется."),
     ("Реши x⁴−x²−6=0.","t=x²≥0 даёт t²−t−6=(t−3)(t+2)=0.","t=−2 отбрасываем; t=3 даёт x=±sqrt(3).","Все корни: −sqrt(3);sqrt(3). Отрицательная замена не даёт мнимые корни в действительном ответе."),
     ("Реши ((x²−2)(x²−3))/(x²−2)=0.","ОДЗ: x≠±sqrt(2), даже если множитель сокращается.","В разрешённой области остаётся x²−3=0.","Все корни: −sqrt(3);sqrt(3); кандидаты ±sqrt(2) запрещены исходным знаменателем."),
     ("Реши x²−2≤0 и одновременно x>0.","Первое условие даёт [−sqrt(2);sqrt(2)].","Пересекаем с (0;+inf), сохраняя строгость границы 0.","Ответ (0;sqrt(2)]. Для совокупности этих же условий потребовалось бы объединение, а не пересечение."),
     ("Реши (x²−2)/((x−1)(x+1))≥0.","Критические точки в порядке: −sqrt(2),−1,1,sqrt(2). Полюса −1 и 1 запрещены.","Знаки на пяти промежутках: +,−,+,−,+; нули числителя добавляются при ≥.","Ответ (-inf;−sqrt(2)] U (−1;1) U [sqrt(2);+inf).")),
    (("Оставляю только плюс перед корнем.","Положительная правая часть квадрата даёт обе ветви ±."),
     ("Сохраняю отрицательное значение t=x² или t=|x|.","Обе замены требуют t≥0."),
     ("Возвращаю сокращённый корень знаменателя.","ОДЗ берут до сокращения и сохраняют до окончательного ответа."),
     ("Меняю знак в двойном корне как в простом.","В двойном корне знак не меняется; отдельно проверь его включение."),
     ("В системе объединяю ответы.","Одновременно выполненные условия требуют пересечения.")),
    (("Сколько различных действительных корней у (x−1)²=0?","Один: x=1."),
     ("Что даёт t=−2 при замене t=x²?","Ни одного действительного x."),
     ("Включается ли полюс дроби при знаке ≥?","Нет, исходный знаменатель не может быть нулём."),
     ("Сливаются ли (−inf;sqrt(2)) и (sqrt(2);+inf) в R?","Нет, точка sqrt(2) не включена ни в одну часть.")))

TOPICS=[{"id":TOPIC_ID,"grade":8,"section":"Уравнения и неравенства","title":"Полные решения с иррациональными границами",
         "description":BODY["intro"],"formula":r"$x=\frac{-b\pm\sqrt{b^2-4ac}}{2a}$","lesson":BODY,
         "order":360,"sat":"","satReady":False,
         "prerequisites":["g8-exact-radical-transformations","g8-quadratic-solution-sets"]}]
FAMILIES={TOPIC_ID:(quadratic_all_roots,absolute_quadratic_roots,biquadratic_filtered,reciprocal_substitution,rational_domain_filter,
                    quadratic_irrational_inequality,quadratic_exceptional_inequality,rational_inequality_poles,rational_cancelled_poles,
                    linear_quadratic_intersection,quadratic_intersection,quadratic_union,modulus_substitution)}
LEVELS_BY_TOPIC={TOPIC_ID:("medium","hard","hard","medium","hard","medium","medium","hard","hard","hard","hard","hard","hard")}
GOAL_EVIDENCE=[
    {"subject":"algebra","code":code,"topic":TOPIC_ID,"status":"F","evidence":evidence}
    for code,evidence in (
        ("8.2.2.3","К прежним рациональным добавлен полный точный ввод квадратных корней при Δ<0/Δ=0/Δ>0, включая неполные уравнения и иррациональные пары."),
        ("8.2.2.5","К прежним модульным задачам добавлены полные иррациональные ветви |(x−h)²−d|=e и замена t=|x−h|≥0, с проверкой всех различных корней."),
        ("8.2.2.7","Сохраняется рациональная практика старых тем; новые биквадратные, модульные и дробные замены возвращают все точные иррациональные корни и сохраняют исходную ОДЗ."),
        ("8.2.2.8","Прежние рациональные случаи дополнены полными квадратными неравенствами с иррациональными границами, всеми знаками, двойным корнем и отсутствием корней."),
        ("8.2.2.9","Добавлены рациональные неравенства с двумя разными полюсами и иррациональными нулями; отдельный класс сохраняет сокращённые иррациональные полюса. Нестрогость никогда не включает знаменатель-ноль."),
        ("8.2.2.10","К старым случаям рационального совпадения границ добавлены полные пересечения линейного и квадратного неравенств с точными иррациональными концами."),
        ("8.2.2.11","К прежним рациональным системам/совокупностям добавлены полные точные пересечения и объединения двух квадратных неравенств с разными иррациональными границами и строгими/нестрогими знаками."),
    )]
