import os
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, RoundedRectangle, Line
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from senet_engine import SenetGame, SPECIAL_CELLS, WISDOM_NOTES

Window.clearcolor = (0.14, 0.10, 0.07, 1)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SKY_FONT = os.path.abspath(os.path.join(BASE_DIR, "..", "SkyDaT_APK", "DejaVuSans.ttf"))
FONT_MAIN = SKY_FONT if os.path.exists(SKY_FONT) else "DejaVuSans.ttf"

GOLD = (0.95, 0.78, 0.35, 1)
AZURE = (0.55, 0.85, 0.96, 1)
PARCHMENT = (0.95, 0.90, 0.80, 1)
WOOD_DARK = (0.22, 0.15, 0.10, 1)
WOOD_CELL = (0.30, 0.21, 0.14, 1)
WOOD_SPEC = (0.42, 0.25, 0.14, 1)

# Порядок клеток 3x10 змейкой: 1..10 ->, 11..20 <-, 21..30 ->
BOARD_GRID_ORDER = (
    list(range(1, 11)) +
    list(range(20, 10, -1)) +
    list(range(21, 31))
)

class CellButton(Button):
    def __init__(self, cell_num, **kwargs):
        super().__init__(**kwargs)
        self.cell_num = cell_num
        self.background_normal = ""
        self.background_color = (0, 0, 0, 0)
        self.font_name = FONT_MAIN
        self.halign = "center"
        self.valign = "middle"
        self.is_highlight = False
        self.is_selected = False
        self.bind(pos=self._redraw, size=self._redraw)

    def _redraw(self, *args):
        self.text_size = (self.width - dp(4), self.height - dp(4))
        self.canvas.before.clear()
        with self.canvas.before:
            if self.is_selected:
                Color(0.75, 0.52, 0.16, 1)
            elif self.is_highlight:
                Color(0.22, 0.52, 0.32, 1)
            elif self.cell_num in SPECIAL_CELLS:
                Color(*WOOD_SPEC)
            else:
                Color(*WOOD_CELL)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(7)])
            Color(0.68, 0.52, 0.30, 0.65)
            Line(rounded_rectangle=(self.x, self.y, self.width, self.height, dp(7)), width=1.1)

class VelesSenetApp(App):
    def build(self):
        self.title = "Пряжа Судьбы: Велес и Макошь"
        self.game = SenetGame(vs_ai=True)
        self.selected_src = None
        self.cells = {}

        root = BoxLayout(orientation="vertical", padding=dp(8), spacing=dp(6))

        # Верхняя панель
        top = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(5))
        self.btn_mode = Button(text="Режим: С Макошью (ИИ)", font_name=FONT_MAIN, font_size=dp(11.5), background_normal="", background_color=(0.25, 0.45, 0.32, 1), color=PARCHMENT)
        self.btn_mode.bind(on_release=lambda *a: self.toggle_mode())
        btn_rules = Button(text="Свиток Правил", font_name=FONT_MAIN, font_size=dp(11.5), size_hint_x=0.34, background_normal="", background_color=(0.48, 0.26, 0.16, 1), color=PARCHMENT)
        btn_rules.bind(on_release=lambda *a: self.show_rules())
        btn_new = Button(text="Новая игра", font_name=FONT_MAIN, font_size=dp(11.5), size_hint_x=0.30, background_normal="", background_color=(0.35, 0.22, 0.42, 1), color=PARCHMENT)
        btn_new.bind(on_release=lambda *a: self.new_game())
        top.add_widget(self.btn_mode)
        top.add_widget(btn_rules)
        top.add_widget(btn_new)
        root.add_widget(top)

        # Счёт и статус
        self.lbl_score = Label(text="", font_name=FONT_MAIN, font_size=dp(13), color=PARCHMENT, size_hint_y=None, height=dp(26))
        root.add_widget(self.lbl_score)

        # Доска 3x10 (в портретной ориентации 3 столбца по 10 рядов или 10x3 — делаем 3 столбца x 10 рядов, чтобы крупно помещалось на экране смарта!)
        grid = GridLayout(cols=3, rows=10, spacing=dp(4), size_hint_y=1)
        # Разворачиваем змейку вертикально: 3 столбца (Путь 1..10 вниз, 11..20 вверх, 21..30 вниз)
        for r in range(10):
            c1 = r + 1
            c2 = 20 - r
            c3 = 21 + r
            for num in (c1, c2, c3):
                cb = CellButton(num, font_size=dp(12))
                cb.bind(on_release=lambda inst, n=num: self.on_cell_tap(n))
                self.cells[num] = cb
                grid.add_widget(cb)
        root.add_widget(grid)

        # Нижняя панель: 4 рунические палочки, кнопка броска и строка мудрости
        bot = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(124), spacing=dp(5))

        sticks_row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
        self.lbl_sticks = Label(text="Жребий: ▯ ▯ ▯ ▯", font_name=FONT_MAIN, font_size=dp(15), color=GOLD, size_hint_x=0.52)
        self.btn_throw = Button(text="✦ Бросить 4 палочки", font_name=FONT_MAIN, font_size=dp(13), bold=True, background_normal="", background_color=(0.62, 0.34, 0.14, 1), color=PARCHMENT, size_hint_x=0.48)
        self.btn_throw.bind(on_release=lambda *a: self.do_throw())
        sticks_row.add_widget(self.lbl_sticks)
        sticks_row.add_widget(self.btn_throw)
        bot.add_widget(sticks_row)

        self.lbl_msg = Label(
            text="☀ Путь Велеса (Шивы) и Макоши (Шакти). Бросай жребий!",
            font_name=FONT_MAIN, font_size=dp(12), color=PARCHMENT,
            halign="center", valign="middle", size_hint_y=1
        )
        self.lbl_msg.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0] - dp(8), val[1])))
        bot.add_widget(self.lbl_msg)

        root.add_widget(bot)
        self.refresh_ui()
        return root

    def toggle_mode(self):
        self.game.vs_ai = not self.game.vs_ai
        self.btn_mode.text = "Режим: С Макошью (ИИ)" if self.game.vs_ai else "Режим: На двоих"
        self.new_game()

    def new_game(self):
        self.game.reset()
        self.selected_src = None
        self.lbl_msg.text = self.game.last_note
        self.refresh_ui()

    def do_throw(self):
        if self.game.winner or self.game.roll_val is not None:
            return
        if self.game.vs_ai and self.game.turn == 2:
            return
        val = self.game.throw_sticks()
        pass_msg = self.game.pass_turn_if_stuck()
        if pass_msg:
            self.lbl_msg.text = pass_msg
            self.selected_src = None
            self.refresh_ui()
            if self.game.vs_ai and self.game.turn == 2 and not self.game.winner:
                Clock.schedule_once(lambda dt: self.ai_step(), 0.9)
            return
        self.lbl_msg.text = f"Выпало {val}! Коснись своей фишки, чтобы сделать шаг."
        self.refresh_ui()

    def on_cell_tap(self, num):
        if self.game.winner or self.game.roll_val is None:
            return
        if self.game.vs_ai and self.game.turn == 2:
            return
        moves = self.game.valid_moves()
        srcs = {m[0] for m in moves}

        # Если нажали на свою фишку с доступным ходом
        if num in srcs:
            self.selected_src = num
            dests = [d for s, d in moves if s == num]
            if len(dests) == 1 and dests[0] == 31:
                ok, msg = self.game.make_move(num, 31)
                self.selected_src = None
                self.lbl_msg.text = msg
                self.refresh_ui()
                if ok and self.game.vs_ai and self.game.turn == 2 and not self.game.winner:
                    Clock.schedule_once(lambda dt: self.ai_step(), 0.9)
                return
            self.lbl_msg.text = f"Выбрана клетка {num} -> шагай на подсвеченную клетку."
            self.refresh_ui()
            return

        # Если выбрана исходная клетка и нажали на целевую
        if self.selected_src is not None:
            for s, d in moves:
                if s == self.selected_src and (d == num or (d == 31 and num == 30)):
                    ok, msg = self.game.make_move(s, d)
                    self.selected_src = None
                    self.lbl_msg.text = msg
                    self.refresh_ui()
                    if ok and self.game.vs_ai and self.game.turn == 2 and not self.game.winner:
                        Clock.schedule_once(lambda dt: self.ai_step(), 0.9)
                    return

    def ai_step(self):
        if self.game.winner or self.game.turn != 2:
            return
        val = self.game.throw_sticks()
        pass_msg = self.game.pass_turn_if_stuck()
        if pass_msg:
            self.lbl_msg.text = f"Макошь (Шакти) бросила {val}. {pass_msg}"
            self.refresh_ui()
            if self.game.turn == 2 and not self.game.winner:
                Clock.schedule_once(lambda dt: self.ai_step(), 0.9)
            return
        mv = self.game.ai_choose_move()
        if mv:
            ok, msg = self.game.make_move(mv[0], mv[1])
            self.lbl_msg.text = f"Макошь (Шакти) [{val}]: {msg}"
            self.refresh_ui()
            if ok and self.game.turn == 2 and not self.game.winner:
                Clock.schedule_once(lambda dt: self.ai_step(), 1.0)

    def refresh_ui(self):
        g = self.game
        turn_lbl = f"Ход: {g.side_name(g.turn)}" if not g.winner else f"Победил(а): {g.side_name(g.winner)}!"
        self.lbl_score.text = f"⚡ Велес: {g.out[1]}/5   |   {turn_lbl}   |   ❖ Макошь: {g.out[2]}/5"

        vis = "  ".join("☀" if x else "▪" for x in g.sticks)
        r_txt = f" ({g.roll_val})" if g.roll_val else ""
        self.lbl_sticks.text = f"Жребий: {vis}{r_txt}"

        moves = g.valid_moves() if g.roll_val else []
        valid_srcs = {m[0] for m in moves}
        valid_dsts = {m[1] for m in moves if self.selected_src is None or m[0] == self.selected_src}

        spec_icons = {15: "♥15", 26: "❀26", 27: "≈27", 28: "Явь28", 29: "Навь29", 30: "Правь30"}
        for num, cb in self.cells.items():
            occ = g.board[num]
            tag = spec_icons.get(num, str(num))
            if occ == 1:
                cb.text = f"⚡ Велес\n[{tag}]"
                cb.color = GOLD
            elif occ == 2:
                cb.text = f"❖ Макошь\n[{tag}]"
                cb.color = AZURE
            else:
                cb.text = tag
                cb.color = (0.78, 0.70, 0.58, 0.85)

            cb.is_selected = (num == self.selected_src)
            cb.is_highlight = (num in valid_srcs and self.selected_src is None) or (num in valid_dsts and self.selected_src is not None) or (31 in valid_dsts and num == 30 and self.selected_src is not None)
            cb._redraw()

    def show_rules(self):
        txt = (
            "☀ ПРЯЖА СУДЬБЫ: ВЕЛЕС (ШИВА) И МАКОШЬ (ШАКТИ)\n\n"
            "• Древняя игра на 30 клетках (3 столбика змейкой: 1->10 вниз, 11->20 вверх, 21->30 вниз к Свету Прави).\n"
            "• Вместо кубика бросаем 4 рунические палочки: 1, 2, 3 или 4 светлых стороны дают столько же шагов, а 4 тёмных = 5 шагов! Числа 1, 4 и 5 дарят повторный бросок.\n"
            "• Оберег Рода: две свои фишки на соседних клетках защищают друг друга от обмена, а три подряд строят нерушимый тын.\n"
            "• Священные клетки:\n"
            "  - 15 (Живая Вода): оберег и место возрождения.\n"
            "  - 26 (Терем Лады): обязательная остановка перед вратами.\n"
            "  - 27 (Река Смородина): поток уносит на клетку 15.\n"
            "  - 28, 29, 30 (Три Неба: Явь, Навь, Правь): вывод фишки за пределы 30-й клетки (нужно выбросить 3, 2 или 1).\n"
            "• Кто первым проведёт все 5 фишек в Свет Прави — завершил Пряжу Судьбы!"
        )
        box = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(8))
        sc = ScrollView()
        lbl = Label(text=txt, font_name=FONT_MAIN, font_size=dp(12.5), color=PARCHMENT, size_hint_y=None, halign="left", valign="top")
        lbl.bind(width=lambda inst, w: setattr(inst, "text_size", (w - dp(10), None)))
        lbl.bind(texture_size=lambda inst, ts: setattr(inst, "height", ts[1] + dp(10)))
        sc.add_widget(lbl)
        btn = Button(text="Понятно ✦", font_name=FONT_MAIN, size_hint_y=None, height=dp(40), background_normal="", background_color=(0.24, 0.52, 0.34, 1), color=PARCHMENT)
        box.add_widget(sc)
        box.add_widget(btn)
        pop = Popup(title="Свиток Правил", title_font=FONT_MAIN, content=box, size_hint=(0.92, 0.82))
        btn.bind(on_release=pop.dismiss)
        pop.open()

if __name__ == "__main__":
    VelesSenetApp().run()
