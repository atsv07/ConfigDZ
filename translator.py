import re
import yaml


class ConfigTranslator:
    def __init__(self):
        self.constants = {}

    def translate(self, text):
        # 1. Удаляем комментарии
        text = re.sub(r'#\[.*?\]\#', '', text, flags=re.DOTALL)

        # 2. Токенизация верхнего уровня
        tokens = self._tokenize_top_level(text)

        # 3. Разбор
        result = {}
        i = 0
        while i < len(tokens):
            tok = tokens[i]

            # Объявление константы
            if tok.startswith("(def"):
                self._define_constant(tok)
                i += 1
                continue

            # Ключ = значение
            if i + 1 >= len(tokens):
                break
            key = tok
            value = self._parse_value(tokens[i + 1])
            result[key] = value
            i += 2

        return yaml.dump(result, allow_unicode=True,
                         default_flow_style=False, sort_keys=False)

    # ---------- Токенизация ----------
    def _tokenize_top_level(self, text):
        tokens = []
        i = 0
        n = len(text)

        while i < n:
            ch = text[i]
            if ch.isspace():
                i += 1
                continue

            # (def ...) — захватываем целиком, скобки балансируем
            if text.startswith("(def", i):
                j = self._match_balanced(text, i, '(', ')')
                tokens.append(text[i:j + 1])
                i = j + 1
                continue

            # array(...)
            if text.startswith("array", i):
                j = text.find("(", i)
                if j != -1:
                    k = self._match_balanced(text, j, '(', ')')
                    tokens.append(text[i:k + 1])
                    i = k + 1
                    continue

            # ^{ ... }
            if text.startswith("^{", i):
                j = self._match_balanced(text, i + 1, '{', '}')
                tokens.append(text[i:j + 1])
                i = j + 1
                continue

            # 'строка'
            if ch == "'":
                j = text.find("'", i + 1)
                if j == -1:
                    j = n - 1
                tokens.append(text[i:j + 1])
                i = j + 1
                continue

            # имя [A-Za-z][A-Za-z0-9]*
            m = re.match(r'[A-Za-z][A-Za-z0-9]*', text[i:])
            if m:
                tokens.append(m.group(0))
                i += len(m.group(0))
                continue

            # число
            m = re.match(r'[+-]?(?:[1-9][0-9]*|0)', text[i:])
            if m:
                tokens.append(m.group(0))
                i += len(m.group(0))
                continue

            i += 1

        return tokens

    @staticmethod
    def _match_balanced(text, start, open_ch, close_ch):
        depth = 0
        in_str = False
        for i in range(start, len(text)):
            c = text[i]
            if c == "'":
                in_str = not in_str
                continue
            if in_str:
                continue
            if c == open_ch:
                depth += 1
            elif c == close_ch:
                depth -= 1
                if depth == 0:
                    return i
        return len(text) - 1

    # ---------- Разбор значения ----------
    def _parse_value(self, tok):
        tok = tok.strip()

        # array
        if tok.startswith("array"):
            m = re.search(r'\((.*)\)', tok, re.DOTALL)
            if not m:
                return []
            items = self._split_top_level(m.group(1))
            return [self._parse_value(x) for x in items if x.strip()]

        # ^{ ... }
        if tok.startswith("^{"):
            return self._eval_postfix(tok)

        # строка
        if tok.startswith("'"):
            return tok[1:-1]

        # имя / константа
        if re.match(r'^[A-Za-z][A-Za-z0-9]*$', tok):
            if tok in self.constants:
                return self.constants[tok]
            return tok

        # число
        try:
            return int(tok)
        except ValueError:
            return tok

    def _split_top_level(self, content):
        parts, buf = [], []
        depth = 0
        in_str = False
        for ch in content:
            if ch == "'":
                in_str = not in_str
            if not in_str:
                if ch in '([':
                    depth += 1
                elif ch in ')]':
                    depth -= 1
                elif ch == ',' and depth == 0:
                    parts.append(''.join(buf))
                    buf = []
                    continue
            buf.append(ch)
        if buf:
            parts.append(''.join(buf))
        return parts

    # ---------- Константы ----------
    def _define_constant(self, tok):
        # tok = "(def имя значение)"
        inner = tok.strip()
        if not (inner.startswith("(") and inner.endswith(")")):
            return
        inner = inner[1:-1].strip()  # "def имя значение"

        if not inner.startswith("def"):
            return
        inner = inner[3:].strip()  # "имя значение"

        m = re.match(r'([A-Za-z][A-Za-z0-9]*)\s+(.*)$', inner, re.DOTALL)
        if not m:
            return
        name = m.group(1)
        value_str = m.group(2).strip()

        self.constants[name] = self._parse_value(value_str)

    # ---------- Постфиксный вычислитель ----------
    def _eval_postfix(self, tok):
        m = re.search(r'\^\{(.*)\}', tok, re.DOTALL)
        if not m:
            return None
        expr = m.group(1).strip().split()
        stack = []

        for part in expr:
            if part == '+':
                b = self._to_number(stack.pop())
                a = self._to_number(stack.pop())
                stack.append(a + b)
            elif part == '-':
                b = self._to_number(stack.pop())
                a = self._to_number(stack.pop())
                stack.append(a - b)
            elif part == 'min':
                b = self._to_number(stack.pop())
                a = self._to_number(stack.pop())
                stack.append(min(a, b))
            else:
                stack.append(self._parse_value(part))

        return stack[0] if stack else None

    def _to_number(self, v):
        if isinstance(v, int):
            return v
        if isinstance(v, str):
            if v in self.constants:
                cv = self.constants[v]
                if isinstance(cv, int):
                    return cv
            try:
                return int(v)
            except ValueError:
                pass
        raise TypeError(f"Нечисло в выражении: {v!r}")