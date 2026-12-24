import random

SPECIAL_CELLS = {
    15: ("Живая Вода", "Родник Ирия возвращает силы и дарует оберег. Сюда приходят оступившиеся в Смородину."),
    26: ("Терем Лады", "Тихая пристань гармонии. Здесь путник собирается с духом перед вратами Небес."),
    27: ("Река Смородина", "Бурный поток перехода! Без защиты путник уносится к Живой Воде (клетка 15)."),
    28: ("Небо Яви", "Первые врата восхождения. Чтобы шагнуть в Свет Прави, нужен точный жребий (3)."),
    29: ("Небо Нави", "Вторые врата тайны. Чтобы выйти в Свет Прави, нужен точный жребий (2)."),
    30: ("Небо Прави", "Высший порог Света! Единица на жребии выводит фишку в чертоги Прави."),
}

WISDOM_NOTES = [
    "☀ Велес (Шива) хранит покой Сознания, а Макошь (Шакти) прядёт живой узор пути — в их танце рождается Лад.",
    "✦ Две фишки рядом сплетают Оберег Рода: ни одна буря не сдвинет тех, кто держится друг за друга.",
    "☯ Река Смородина не карает, а омывает: возврат к Живой Воде (15) даёт шанс пройти путь мудрее.",
    "❖ В Тереме Лады (26) спешка стихает — только в тишине сердца открываются Три Неба.",
    "★ Каждая палочка жребия — как луч: четыре тёмные стороны даруют пять шагов и новый бросок!",
]

class SenetGame:
    def __init__(self, vs_ai=True):
        self.vs_ai = vs_ai
        self.reset()

    def reset(self):
        # 1..10: нечётные — Велес (1), чётные — Макошь (2); 0 — пусто
        self.board = [0] * 31
        for i in range(1, 11):
            self.board[i] = 1 if i % 2 == 1 else 2
        self.out = {1: 0, 2: 0}
        self.turn = 1  # 1 = Велес (Шива), 2 = Макошь (Шакти)
        self.sticks = [1, 0, 1, 0]
        self.roll_val = None
        self.extra_turn = False
        self.winner = 0
        self.last_note = random.choice(WISDOM_NOTES)

    def side_name(self, p):
        return "Велес (Шива)" if p == 1 else "Макошь (Шакти)"

    def throw_sticks(self):
        if self.winner or self.roll_val is not None:
            return self.roll_val
        self.sticks = [random.choice([0, 1]) for _ in range(4)]
        light = sum(self.sticks)
        self.roll_val = 5 if light == 0 else light
        self.extra_turn = self.roll_val in (1, 4, 5)
        return self.roll_val

    def is_protected(self, pos, player):
        if pos in (15, 26, 28, 29, 30):
            return True
        left = (pos > 1 and self.board[pos - 1] == player)
        right = (pos < 30 and self.board[pos + 1] == player)
        return left or right

    def has_wall_between(self, start, end, opponent):
        for p in range(start + 1, min(end, 30) + 1):
            if p <= 28 and self.board[p] == opponent and self.board[p + 1] == opponent and self.board[p + 2] == opponent:
                return True
        return False

    def valid_moves(self, player=None, steps=None):
        p = player or self.turn
        st = steps if steps is not None else self.roll_val
        if not st or self.winner:
            return []
        opp = 2 if p == 1 else 1
        moves = []
        for pos in range(1, 31):
            if self.board[pos] != p:
                continue
            target = pos + st
            # Обязательная остановка в Тереме Лады (26) перед проходом 27..30
            if pos < 26 and target > 26:
                continue
            if self.has_wall_between(pos, target, opp):
                continue
            # Вывод фишки за пределы 30 клетки
            if (pos in (28, 29, 30) and target >= 31) or (pos == 26 and target == 31):
                moves.append((pos, 31))
                continue
            if target >= 31:
                continue
            occupant = self.board[target]
            if occupant == p:
                continue
            if occupant == opp and self.is_protected(target, opp):
                continue
            moves.append((pos, target))
        if not moves:
            for pos in range(1, 31):
                if self.board[pos] != p:
                    continue
                back = pos - st
                if back < 1 or (pos > 26 and back < 26):
                    continue
                occ = self.board[back]
                if occ == 0 or (occ == opp and not self.is_protected(back, opp)):
                    moves.append((pos, back))
        return moves

    def make_move(self, src, dst):
        p = self.turn
        opp = 2 if p == 1 else 1
        if (src, dst) not in self.valid_moves(p, self.roll_val):
            return False, "Сюда шагнуть нельзя."

        self.board[src] = 0
        msg = ""
        if dst == 31:
            self.out[p] += 1
            msg = f"✦ Фишка стороны {self.side_name(p)} взошла в Свет Прави! ({self.out[p]}/5)"
        elif dst == 27:
            # Река Смородина уносит на 15 (или ближайшую свободную назад)
            safe = next((i for i in range(15, 0, -1) if self.board[i] == 0), None)
            if safe is None:
                safe = next((i for i in range(16, 31) if self.board[i] == 0), src)
            self.board[safe] = p
            msg = f"☯ Река Смородина (27) унесла путника к Живой Воде (клетка {safe})!"
        else:
            if self.board[dst] == opp:
                self.board[src] = opp
                msg = f"⚡ Обмен местами на клетке {dst}! "
            self.board[dst] = p
            if dst in SPECIAL_CELLS:
                title, desc = SPECIAL_CELLS[dst]
                msg += f"❖ {title} ({dst}): {desc}"

        if not msg:
            msg = f"Шаг {src} -> {dst}."

        if self.out[p] >= 5:
            self.winner = p
            self.roll_val = None
            return True, f"☀ Победа! {self.side_name(p)} завершил(а) Пряжу Судьбы!"

        keep_turn = self.extra_turn
        self.roll_val = None
        self.extra_turn = False
        if keep_turn:
            msg += f" ✦ Выпало счастливое число — ещё один бросок для {self.side_name(p)}!"
        else:
            self.turn = opp
        return True, msg

    def pass_turn_if_stuck(self):
        if self.roll_val is not None and not self.valid_moves():
            opp = 2 if self.turn == 1 else 1
            old_name = self.side_name(self.turn)
            keep = self.extra_turn
            self.roll_val = None
            self.extra_turn = False
            if not keep:
                self.turn = opp
                return f"Нет доступных ходов для {old_name}. Ход переходит к {self.side_name(self.turn)}."
            return f"Нет ходов для {old_name}, но жребий дарит повторный бросок!"
        return ""

    def ai_choose_move(self):
        moves = self.valid_moves(self.turn, self.roll_val)
        if not moves:
            return None
        opp = 2 if self.turn == 1 else 1
        best, best_score = moves[0], -999
        for src, dst in moves:
            sc = dst
            if dst == 31: sc += 100
            elif dst == 26: sc += 45
            elif dst == 15: sc += 30
            elif dst == 27: sc -= 80
            if dst <= 30 and self.board[dst] == opp:
                sc += 25
            if dst <= 30 and ((dst > 1 and self.board[dst - 1] == self.turn) or (dst < 30 and self.board[dst + 1] == self.turn)):
                sc += 20
            if sc > best_score:
                best, best_score = (src, dst), sc
        return best

    def to_dict(self, note=""):
        return {
            "board": list(self.board),
            "out": {"1": self.out[1], "2": self.out[2]},
            "turn": self.turn,
            "sticks": list(self.sticks),
            "roll_val": self.roll_val,
            "extra_turn": self.extra_turn,
            "winner": self.winner,
            "note": note or self.last_note,
        }

    def from_dict(self, d):
        self.board = list(d.get("board", self.board))
        o = d.get("out", {})
        self.out = {1: int(o.get("1", 0)), 2: int(o.get("2", 0))}
        self.turn = int(d.get("turn", 1))
        self.sticks = list(d.get("sticks", [1, 0, 1, 0]))
        self.roll_val = d.get("roll_val", None)
        self.extra_turn = bool(d.get("extra_turn", False))
        self.winner = int(d.get("winner", 0))
        if d.get("note"):
            self.last_note = d["note"]
