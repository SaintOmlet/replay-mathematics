(function () {
  'use strict';
  const kinds = new Set(['pair', 'fraction', 'roots', 'algebraic_roots', 'interval', 'interval_set', 'algebraic_intervals', 'sequence', 'algebraic_pairs']);
  const emptyNames = new Set(['∅', '{}', 'empty', 'нет', 'нет решений', 'пусто']);
  const realNames = new Set(['r', 'ℝ', 'все действительные', 'все числа']);
  const normalize = value => String(value).trim().replace(/[−–]/g, '-');
  const pretty = value => value.replace(/sqrt/gi, '√').replace(/-inf/gi, '−∞').replace(/\+?inf/gi, '+∞').replace(/ U /g, ' ∪ ');
  let sequence = 0;

  function supports(response) { return kinds.has(response?.kind); }

  function mountToolbar(input, options = {}) {
    if (!input || !['number', 'expression', 'radical', 'circle_equation', 'relation'].includes(options.kind)) return () => {};
    const toolbar = document.createElement('div'); toolbar.className = 'answer-composer__toolbar';
    toolbar.setAttribute('role', 'group'); toolbar.setAttribute('aria-label', options.lang === 'en' ? 'Math symbols' : 'Математические знаки');
    const numeric = options.kind === 'number';
    const variables = numeric || options.kind === 'radical' ? [] : ['circle_equation', 'relation'].includes(options.kind) ? ['x', 'y'] :
      Array.isArray(options.variables) ? [...new Set(options.variables.filter(value => typeof value === 'string' && /^[a-z]$/.test(value)))].slice(0, 6) : ['x'];
    let disposed = false; const handlers = [];
    function enabled() {
      if (disposed || input.disabled || input.readOnly) return false;
      for (let node = input.parentNode; node; node = node.parentNode) if (node.disabled) return false;
      return true;
    }
    function insert(type, text) {
      if (!enabled()) return;
      const value = input.value, start = input.selectionStart ?? value.length, end = input.selectionEnd ?? start, selected = value.slice(start, end);
      let insertion = text, caret;
      if (type === 'sqrt') {insertion = 'sqrt(' + selected + ')'; caret = start + 5 + selected.length;}
      else if (type === 'fraction') {
        if (numeric) insertion = '/';
        else {insertion = '(' + selected + ')/()'; caret = selected ? start + insertion.length - 1 : start + 1;}
      }
      else if (type === 'parentheses') {insertion = '(' + selected + ')'; caret = start + 1 + selected.length;}
      else if (type === 'square' && selected) insertion = '(' + selected + ')^2';
      else if (type === 'square') insertion = '^2';
      if (input.maxLength > 0 && value.length - (end - start) + insertion.length > input.maxLength) return;
      input.value = value.slice(0, start) + insertion + value.slice(end);
      input.focus?.(); input.setSelectionRange?.(caret ?? start + insertion.length, caret ?? start + insertion.length);
      input.dispatchEvent(new Event('input', {bubbles: true})); input.dispatchEvent(new Event('change', {bubbles: true}));
    }
    const entries = numeric ? [['−', '-', '-'], ...(options.fraction === false ? [] : [['a/b', 'fraction']])] :
      [...variables.map(value => [value, value, value]), ['+', '+', '+'], ['−', '-', '-'], ['×', 'multiply', '*'], ['a/b', 'fraction'], ['( )', 'parentheses'], ['²', 'square']];
    if (options.kind === 'radical') entries.push(['√', 'sqrt']);
    if (['circle_equation', 'relation'].includes(options.kind)) entries.push(['=', 'equals', '=']);
    for (const [label, type, text] of entries) {
      const control = document.createElement('button'); control.type = 'button'; control.textContent = label; control.className = 'answer-composer__button';
      control.setAttribute('data-toolbar-symbol', type);
      if (numeric && type === 'fraction') control.setAttribute('aria-label', options.lang === 'en' ? 'Fraction slash' : 'Дробная черта');
      if (options.key != null) control.setAttribute('data-composer-action', type + '-' + options.key);
      const handler = () => insert(type, text); control.addEventListener('click', handler); handlers.push([control, handler]); toolbar.append(control);
    }
    if (options.container) options.container.append(toolbar);
    else if (input.parentNode) input.parentNode.insertBefore(toolbar, input.nextSibling);
    return () => {if (!disposed) {disposed = true; handlers.forEach(([control, handler]) => control.removeEventListener('click', handler)); toolbar.parentNode?.removeChild(toolbar);}};
  }

  function mount(container, response, answer, options = {}) {
    if (!container || !answer || !supports(response)) return () => {};
    const en = options.lang === 'en', tr = (ru, eng) => en ? eng : ru;
    const kind = response.kind, roots = kind === 'roots' || kind === 'algebraic_roots', pairs = kind === 'algebraic_pairs', ordered = kind === 'sequence';
    const orderOptions = ordered && Array.isArray(response.options) ? response.options.filter(item => item && typeof item.value === 'string' && typeof item.label === 'string').slice(0, 32) : [];
    const interval = ['interval', 'interval_set', 'algebraic_intervals'].includes(kind);
    const union = interval && kind !== 'interval', algebraic = kind.startsWith('algebraic_');
    const id = 'answer-composer-' + (++sequence);
    const fieldset = document.createElement('fieldset'); fieldset.className = 'answer-composer';
    const legend = document.createElement('legend'); legend.textContent = tr('Твой ответ', 'Your answer'); fieldset.append(legend);
    const help = document.createElement('p'); help.id = id + '-help'; help.className = 'answer-composer__help';
    help.textContent = ordered ? tr('Нажимай шаги в нужном порядке. Порядок можно изменить стрелками.', 'Click steps in order. Use the arrows to reorder them.') : pairs ?
      tr('Введи x и y каждой пары. Для зависимой системы выбери ∞ и самостоятельно составь уравнение всей кривой.', 'Enter x and y of every pair. For a dependent system choose ∞ and write the equation of the entire curve.') : kind === 'pair' ? tr('Заполни обе координаты.', 'Enter both coordinates.') : kind === 'fraction' ?
      tr('Введи сокращённую дробь. Для целого числа знаменатель можно оставить пустым.', 'Enter a reduced fraction. Leave the denominator blank for an integer.') : roots ?
      tr('Каждый различный корень — в отдельном поле. Если корней нет, нажми ∅.', 'Enter each distinct root in its own field. Use ∅ for no roots.') :
      tr('Введи границы. Кнопки [ ] включают границу, ( ) исключают. ∞ выбирается кнопкой.', 'Enter endpoints. [ ] include an endpoint; ( ) exclude it. Choose ∞ with a button.');
    const shortHelp=ordered?tr('Расставь шаги по порядку.','Arrange the steps in order.'):pairs?
      tr('Заполни координаты каждой пары.','Enter the coordinates of each pair.'):kind==='pair'?tr('Заполни обе координаты.','Enter both coordinates.'):kind==='fraction'?
      tr('Заполни числитель и знаменатель.','Enter the numerator and denominator.'):roots?
      tr('Введи каждый корень в отдельное поле.','Enter each root in its own field.'):
      tr('Задай границы и выбери скобки кнопками.','Enter the endpoints and choose brackets with the buttons.');
    fieldset.append(kind!=='pair'&&window.ReplayInputHelp?.prepare?
      window.ReplayInputHelp.prepare(help,shortHelp,tr('Правила ввода','Input rules')):help);
    const body = document.createElement('div'); body.className = 'answer-composer__body'; fieldset.append(body);
    const preview = document.createElement('output'); preview.className = 'answer-composer__preview'; preview.setAttribute('aria-live', 'polite'); fieldset.append(preview);
    const warning = document.createElement('p'); warning.className = 'answer-composer__help'; warning.hidden = true; fieldset.append(warning);
    const actions = document.createElement('div'); actions.className = 'answer-composer__actions'; fieldset.append(actions);
    container.replaceChildren(fieldset);
    let disposed = false, listeners = [], toolbars = [], state, untouched = true, invalidDraft = false;

    function active() {
      if (disposed || answer.disabled) return false;
      for (let node = fieldset; node; node = node.parentNode) if (node.disabled) return false;
      return true;
    }
    function listen(node, type, callback) { node.addEventListener(type, callback); listeners.push([node, type, callback]); }
    function detach() { listeners.forEach(([node, type, fn]) => node.removeEventListener(type, fn)); listeners = []; toolbars.forEach(cleanup => cleanup()); toolbars = []; }
    function button(parent, text, action, name, title) {
      const control = document.createElement('button'); control.type = 'button'; control.textContent = text;
      control.className = 'answer-composer__button'; control.setAttribute('data-composer-action', name);
      if (title) { control.title = title; control.setAttribute('aria-label', title); }
      listen(control, 'click', () => { if (active()) { invalidDraft = false; untouched = false; action(); } });
      parent.append(control); return control;
    }
    function field(parent, label, value, key, update, radical = false) {
      const wrap = document.createElement('label'); wrap.className = 'answer-composer__field';
      const name = document.createElement('span'); name.textContent = label;
      const input = document.createElement('input'); input.type = 'text'; input.className = 'field'; input.value = value;
      input.inputMode = radical ? 'text' : 'decimal'; input.autocomplete = 'off'; input.maxLength = radical ? 160 : 128;
      input.setAttribute('aria-label', label); input.setAttribute('aria-describedby', help.id + ' answer-error');
      input.setAttribute('data-composer-field', key); input.setAttribute('data-graph-parameter', key);
      const onInput = () => { if (active()) { invalidDraft = false; warning.hidden = true; untouched = false; update(input.value); publish(); } };
      listen(input, 'input', onInput); listen(input, 'change', onInput);
      wrap.append(name, input); parent.append(wrap);
      if (radical) toolbars.push(mountToolbar(input, {kind: 'radical', container: wrap, key, lang: options.lang}));
      else if (key !== 'relation' && !(kind === 'fraction' && key === '1'))
        toolbars.push(mountToolbar(input, {kind: 'number', fraction: kind !== 'fraction', container: wrap, key, lang: options.lang}));
      return input;
    }
    const blankPart = type => ({type: type || 'interval', left: '', right: '', closedLeft: false, closedRight: false, value: ''});
    function initial() { return {mode: 'normal', values: kind === 'pair' || kind === 'fraction' ? ['', ''] : [''], parts: [blankPart()], pairs: [['', '']], order: [], relation: ''}; }
    function restore(raw) {
      state = initial(); invalidDraft = false; untouched = !raw;
      if (!raw) return;
      if (typeof raw !== 'string' || raw.length > 512) { invalidDraft = true; return; }
      const text = normalize(raw), folded = text.toLowerCase();
      if ((roots || union || pairs) && emptyNames.has(folded)) { state.mode = 'empty'; return; }
      if (union && realNames.has(folded)) { state.mode = 'all'; return; }
      if (ordered) {
        const values = text.split(',').map(value => value.trim());
        if (values.every(value => orderOptions.some(item => item.value === value)) && new Set(values).size === values.length) state.order = values;
        else invalidDraft = true;
      } else if (pairs) {
        if (text.startsWith('∞:')) {state.mode = 'dependent'; state.relation = text.slice(2).trim(); return;}
        const rows = text.split('|').map(row => {
          let value = row.trim();
          if (value.startsWith('(') && value.endsWith(')')) {
            let depth = 0, outer = true;
            for (let index = 0; index < value.length - 1; index++) {depth += (value[index] === '(') - (value[index] === ')'); if (depth === 0) {outer = false; break;}}
            if (outer) value = value.slice(1, -1);
          }
          return value.split(';');
        });
        if (rows.length <= 8 && rows.every(row => row.length === 2)) state.pairs = rows; else invalidDraft = true;
      } else if (kind === 'pair') {
        const parts = text.replace(/^\((.*)\)$/, '$1').split(';');
        if (parts.length === 2) state.values = parts; else invalidDraft = true;
      } else if (kind === 'fraction') {
        const parts = /^([+-]?\d*)(?:\s*\/\s*(\d*))?$/.exec(text);
        if (parts) state.values = [parts[1], parts[2] || '']; else invalidDraft = true;
      } else if (roots) {
        const parts = text.replace(/^\{(.*)\}$/, '$1').split(';');
        if (parts.length <= 16) state.values = parts; else invalidDraft = true;
      } else if (interval) {
        const components = union ? text.split(/\s*(?:∪|\bunion\b|\bU\b)\s*/i) : [text];
        const parts = [];
        for (const component of components) {
          const item = component.trim();
          if (union && emptyNames.has(item.toLowerCase())) continue;
          if (union && realNames.has(item.toLowerCase())) { parts.push({...blankPart(), left: '-inf', right: '+inf'}); continue; }
          if (union && item.startsWith('{') && item.endsWith('}')) {
            item.slice(1, -1).split(';').forEach(value => parts.push({...blankPart('point'), value})); continue;
          }
          const match = /^([\[(])([^;]*);([^;]*)([\])])$/.exec(item);
          if (!match) { invalidDraft = true; break; }
          const endpoint = token => normalize(token).replace(/∞/g, 'inf').replace(/^inf$/i, '+inf');
          parts.push({...blankPart(), left: endpoint(match[2]), right: endpoint(match[3]), closedLeft: match[1] === '[', closedRight: match[4] === ']'});
        }
        if (parts.length > 16) invalidDraft = true;
        if (!invalidDraft) state.parts = parts.length ? parts : [blankPart()];
      }
    }
    function rawValue() {
      if (state.mode === 'empty') return '∅';
      if (state.mode === 'all') return 'R';
      if (state.mode === 'dependent') return '∞:' + normalize(state.relation);
      if (ordered) return state.order.join(',');
      if (pairs) return state.pairs.map(row => row.map(normalize).join(';')).join(' | ');
      if (kind === 'pair') return state.values.map(normalize).join(';');
      if (kind === 'fraction') return normalize(state.values[0]) + (state.values[1].trim() ? '/' + normalize(state.values[1]) : '');
      if (roots) return state.values.map(normalize).join(';');
      return state.parts.map(part => part.type === 'point' ? '{' + normalize(part.value) + '}' :
        (part.closedLeft ? '[' : '(') + normalize(part.left) + ';' + normalize(part.right) + (part.closedRight ? ']' : ')')).join(' U ');
    }
    function publish(emit = true) {
      if (emit && !active()) return;
      const raw = untouched ? '' : rawValue();
      if (!invalidDraft) answer.value = raw;
      const visible = invalidDraft ? '' : raw;
      preview.textContent = visible ? (ordered ? state.order.map(value => orderOptions.find(item => item.value === value)?.label || value).join(' → ') : pairs && state.mode === 'normal' ?
        '{' + state.pairs.map(row => '(' + row.map(value => pretty(normalize(value))).join('; ') + ')').join(', ') + '}' : kind === 'pair' ? '(' + pretty(visible) + ')' : roots && state.mode === 'normal' ? '{' + pretty(visible) + '}' : pretty(visible)) : tr('Ответ пока не заполнен', 'Answer is blank');
      if (emit) { answer.dispatchEvent(new Event('input', {bubbles: true})); answer.dispatchEvent(new Event('change', {bubbles: true})); }
    }
    function render() {
      detach(); body.replaceChildren(); actions.replaceChildren();
      warning.hidden = !invalidDraft;
      warning.textContent = invalidDraft ? tr('Сохранённый ответ не удалось открыть в форме. Сбрось его и введи заново.', 'The saved answer could not be opened. Reset it and enter it again.') : '';
      if (state.mode === 'dependent') {
        const input = field(body, tr('Уравнение всей кривой', 'Equation of the entire curve'), state.relation, 'relation', next => {state.relation = next;});
        input.maxLength = 510; input.inputMode = 'text';
        toolbars.push(mountToolbar(input, {kind: 'relation', container: input.parentNode, lang: options.lang}));
      }
      if (state.mode === 'normal') {
        if (ordered) {
          const available = document.createElement('div'); available.className = 'answer-composer__sequence-options';
          for (const option of orderOptions) {
            const control = button(available, option.label, () => {if (!state.order.includes(option.value)) {state.order.push(option.value); render(); publish();}}, 'step-' + option.value);
            control.disabled = state.order.includes(option.value);
          }
          body.append(available);
          const list = document.createElement('ol'); list.className = 'answer-composer__sequence';
          state.order.forEach((value, index) => {
            const row = document.createElement('li'), label = document.createElement('span');
            label.textContent = orderOptions.find(option => option.value === value)?.label || value; row.append(label);
            for (const [symbol, direction] of [['↑', -1], ['↓', 1]]) {
              const control = button(row, symbol, () => {const next = index + direction; if (next >= 0 && next < state.order.length) {[state.order[index], state.order[next]] = [state.order[next], state.order[index]]; render(); publish();}},
                (direction < 0 ? 'up-' : 'down-') + index, tr(direction < 0 ? 'Поднять шаг' : 'Опустить шаг', direction < 0 ? 'Move step up' : 'Move step down'));
              control.disabled = index + direction < 0 || index + direction >= state.order.length;
            }
            button(row, '×', () => {state.order.splice(index, 1); render(); publish();}, 'remove-' + index, tr('Убрать шаг', 'Remove step'));
            list.append(row);
          });
          body.append(list);
        } else if (pairs) {
          state.pairs.forEach((rowValues, index) => {
            const row = document.createElement('div'); row.className = 'answer-composer__row';
            rowValues.forEach((value, coordinate) => field(row, (coordinate ? 'y' : 'x') + ' ' + (index + 1), value, index + '-' + (coordinate ? 'y' : 'x'), next => {rowValues[coordinate] = next;}, true));
            if (state.pairs.length > 1) button(row, '×', () => {state.pairs.splice(index, 1); render(); publish();}, 'remove-' + index, tr('Убрать пару ', 'Remove pair ') + (index + 1));
            body.append(row);
          });
        } else if (kind === 'pair' || kind === 'fraction') {
          state.values.forEach((value, index) => {
            const part = response.parts?.[index];
            const label = kind === 'fraction' ? [tr('Числитель', 'Numerator'), tr('Знаменатель', 'Denominator')][index] :
              (typeof part === 'string' ? part : part?.label || part?.text) || ['x', 'y'][index];
            field(body, label, value, String(index), next => {state.values[index] = next;});
          });
        } else if (roots) {
          state.values.forEach((value, index) => {
            const row = document.createElement('div'); row.className = 'answer-composer__row';
            field(row, tr('Корень ', 'Root ') + (index + 1), value, String(index), next => {state.values[index] = next;}, algebraic);
            if (state.values.length > 1) button(row, '×', () => {state.values.splice(index, 1); render(); publish();}, 'remove-' + index, tr('Убрать корень ', 'Remove root ') + (index + 1));
            body.append(row);
          });
        } else {
          state.parts.forEach((part, index) => {
            if (index) { const symbol = document.createElement('span'); symbol.className = 'answer-composer__union'; symbol.textContent = '∪'; body.append(symbol); }
            const row = document.createElement('div'); row.className = 'answer-composer__row';
            if (part.type === 'point') field(row, tr('Отдельная точка ', 'Single point ') + (index + 1), part.value, index + '-point', next => {part.value = next;}, algebraic);
            else {
              for (const side of ['left', 'right']) {
                const left = side === 'left', closedKey = left ? 'closedLeft' : 'closedRight';
                const group = document.createElement('div'); group.className = 'answer-composer__endpoint';
                const infinite = /inf|∞/i.test(part[side]);
                const brackets = document.createElement('div'); brackets.className = 'answer-composer__choices';
                for (const closed of [false, true]) {
                  const symbol = left ? (closed ? '[' : '(') : (closed ? ']' : ')');
                  const b = button(brackets, symbol, () => {part[closedKey] = closed; render(); publish();}, index + '-' + side + '-' + (closed ? 'closed' : 'open'),
                    tr(left ? 'Левая граница: ' : 'Правая граница: ', left ? 'Left endpoint: ' : 'Right endpoint: ') + tr(closed ? 'включена' : 'исключена', closed ? 'included' : 'excluded'));
                  b.setAttribute('aria-pressed', String(part[closedKey] === closed)); b.disabled = infinite && closed;
                }
                group.append(brackets);
                if (infinite) { const label = document.createElement('span'); label.className = 'answer-composer__infinity'; label.textContent = left ? '−∞' : '+∞'; group.append(label); }
                else field(group, tr(left ? 'Левая граница' : 'Правая граница', left ? 'Left endpoint' : 'Right endpoint') + ' ' + (index + 1), part[side], index + '-' + side, next => {part[side] = next;}, algebraic);
                button(group, infinite ? tr('Число', 'Number') : left ? '−∞' : '+∞', () => {part[side] = infinite ? '' : left ? '-inf' : '+inf'; if (!infinite) part[closedKey] = false; render(); publish();}, index + '-' + side + '-infinity',
                  tr(infinite ? 'Ввести конечную границу' : 'Выбрать бесконечную границу', infinite ? 'Enter finite endpoint' : 'Choose infinite endpoint'));
                row.append(group);
              }
            }
            if (union && state.parts.length > 1) button(row, '×', () => {state.parts.splice(index, 1); render(); publish();}, 'remove-' + index, tr('Убрать часть ', 'Remove component ') + (index + 1));
            body.append(row);
          });
        }
      }
      if (roots || union || pairs) {
        if (state.mode === 'normal') {
          const count = pairs ? state.pairs.length : roots ? state.values.length : state.parts.length, maximum = pairs ? 8 : 16;
          const add = button(actions, pairs ? tr('+ Пара', '+ Pair') : roots ? tr('+ Корень', '+ Root') : tr('∪ Промежуток', '∪ Interval'), () => {if (count < maximum) {
            if (pairs) state.pairs.push(['', '']); else if (roots) state.values.push(''); else state.parts.push(blankPart()); render(); publish();
          }}, 'add'); add.disabled = count >= maximum;
          if (union) { const addPoint = button(actions, tr('∪ Точка', '∪ Point'), () => {if (count < 16) {
            const only = state.parts[0];
            if (count === 1 && only.type === 'interval' && !only.left.trim() && !only.right.trim()) state.parts = [blankPart('point')];
            else state.parts.push(blankPart('point'));
            render(); publish();
          }}, 'add-point'); addPoint.disabled = count >= 16; }
        } else button(actions, tr('Ввести числа', 'Enter values'), () => {state.mode = 'normal'; render(); publish();}, 'normal');
        button(actions, '∅', () => {state.mode = 'empty'; render(); publish();}, 'empty', tr('Нет решений', 'No solutions'));
        if (union) button(actions, 'ℝ', () => {state.mode = 'all'; render(); publish();}, 'all', tr('Все действительные числа', 'All real numbers'));
        if (pairs) button(actions, '∞', () => {state.mode = 'dependent'; render(); publish();}, 'dependent', tr('Бесконечное множество: задать уравнение кривой', 'Infinite solution set: enter the curve equation'));
      }
      button(actions, tr('Сбросить', 'Reset'), () => reset(), 'reset');
      publish(false);
    }
    function reset() { if (!active()) return; restore(''); render(); publish(); }
    restore(answer.value); render();
    const dispose = () => { if (!disposed) { disposed = true; detach(); } };
    dispose.reset = reset;
    dispose.refresh = () => {if (active()) {restore(answer.value); render();}};
    return dispose;
  }
  window.ReplayAnswerComposer = {supports, mount, mountToolbar};
})();
