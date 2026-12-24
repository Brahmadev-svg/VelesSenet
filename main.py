import os, py_compile
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, RoundedRectangle, Line, Ellipse
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.core.image import Image as CoreImage
from kivy.graphics import Rectangle
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image as KivyImage
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from senet_engine import SenetGame, SPECIAL_CELLS
from net_room import TeremRoom

Window.clearcolor = (0.11, 0.08, 0.06, 1)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FONT_MAIN = os.path.join(BASE_DIR, "DejaVuSans.ttf") if os.path.exists(os.path.join(BASE_DIR, "DejaVuSans.ttf")) else "Roboto"
EMBLEM_PATH = os.path.join(BASE_DIR, "emblem.png")
BORDER_PATH = os.path.join(BASE_DIR, "border.png")

GOLD, AZURE, PARCHMENT = (0.98, 0.80, 0.34, 1), (0.45, 0.88, 0.98, 1), (0.96, 0.91, 0.82, 1)
WOOD_CELL, WOOD_SPEC = (0.24, 0.17, 0.12, 1), (0.36, 0.21, 0.13, 1)
ARROWS = {
    1:"1↓",2:"2↓",3:"3↓",4:"4↓",5:"5↓",6:"6↓",7:"7↓",8:"8↓",9:"9↓",10:"10→",
    11:"11↑",12:"12↑",13:"13↑",14:"14↑",15:"15✡↑",16:"16↑",17:"17↑",18:"18↑",19:"19↑",20:"20→",
    21:"21↓",22:"22↓",23:"23↓",24:"24↓",25:"25↓",26:"26ᛟ↓",27:"27≈↓",28:"28Ꙁ Явь",29:"29ꙋ Навь",30:"30Ѧ Правь"
}

class CellButton(Button):
    def __init__(self, cell_num, **kwargs):
        super().__init__(**kwargs)
        self.cell_num, self.occ = cell_num, 0
        self.background_normal, self.background_color = "", (0, 0, 0, 0)
        self.font_name, self.halign, self.valign = FONT_MAIN, "center", "middle"
        self.is_highlight = self.is_selected = False
        self.bind(pos=self._redraw, size=self._redraw)

    def _redraw(self, *args):
        self.text_size = (self.width - dp(6), self.height - dp(4))
        self.canvas.before.clear()
        with self.canvas.before:
            Color(*( (0.76,0.52,0.15,1) if self.is_selected else (0.18,0.50,0.30,1) if self.is_highlight else WOOD_SPEC if self.cell_num in SPECIAL_CELLS else WOOD_CELL ))
            RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(8)])
            Color(0.74, 0.56, 0.32, 0.65)
            Line(rounded_rectangle=(self.x, self.y, self.width, self.height, dp(8)), width=1.15)
            if self.occ in (1, 2):
                Color(*( (0.98,0.78,0.28,0.22) if self.occ == 1 else (0.35,0.85,0.96,0.22) ))
                d = min(self.width, self.height) - dp(8)
                Ellipse(pos=(self.center_x - d/2, self.center_y - d/2), size=(d, d))

class BorderFrame(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        with self.canvas.before:
            Color(0.11, 0.08, 0.06, 1)
            self.bg_r = Rectangle(pos=self.pos, size=self.size)
            Color(1, 1, 1, 1)
            self.tr, self.br, self.lr, self.rr = Rectangle(), Rectangle(), Rectangle(), Rectangle()
        if os.path.exists(BORDER_PATH):
            tex = CoreImage(BORDER_PATH).texture
            w, h = tex.size
            b = max(12, int(min(w, h) * 0.048))
            self.tr.texture = tex.get_region(0, h - b, w, b)
            self.br.texture = tex.get_region(0, 0, w, b)
            self.lr.texture = tex.get_region(0, b, b, h - 2 * b)
            self.rr.texture = tex.get_region(w - b, b, b, h - 2 * b)
        self.bind(pos=self._uf, size=self._uf)
    def _uf(self, *a):
        self.bg_r.pos, self.bg_r.size = self.pos, self.size
        bw, x, y, w, h = dp(11), self.x, self.y, self.width, self.height
        self.tr.pos, self.tr.size = (x, y + h - bw), (w, bw)
        self.br.pos, self.br.size = (x, y), (w, bw)
        self.lr.pos, self.lr.size = (x, y + bw), (bw, max(0, h - 2 * bw))
        self.rr.pos, self.rr.size = (x + w - bw, y + bw), (bw, max(0, h - 2 * bw))

class VelesSenetApp(App):
    def build(self):
        self.title = "Пряжа Судьбы: Велес и Макошь"
        self.game, self.selected_src, self.cells = SenetGame(vs_ai=True), None, {}
        self.play_mode, self.net_room, self.net_side = 'ai', None, 1
        root = BorderFrame(orientation="vertical", padding=dp(14), spacing=dp(4))
        top = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
        if os.path.exists(EMBLEM_PATH):
            top.add_widget(KivyImage(source=EMBLEM_PATH, size_hint_x=None, width=dp(42)))
        self.btn_mode = Button(text="С Макошью (ИИ)", font_name=FONT_MAIN, font_size=dp(11.5), background_normal="", background_color=(0.22,0.44,0.31,1), color=PARCHMENT)
        self.btn_mode.bind(on_release=lambda *a: self.toggle_mode())
        btn_rules = Button(text="Правила ✦", font_name=FONT_MAIN, font_size=dp(10.5), size_hint_x=0.26, background_normal="", background_color=(0.50,0.27,0.16,1), color=PARCHMENT)
        btn_rules.bind(on_release=lambda *a: self.show_rules())
        btn_about = Button(text="Об авторе ♥", font_name=FONT_MAIN, font_size=dp(10.5), size_hint_x=0.27, background_normal="", background_color=(0.46,0.24,0.34,1), color=PARCHMENT)
        btn_about.bind(on_release=lambda *a: self.show_about())
        btn_new = Button(text="Заново", font_name=FONT_MAIN, font_size=dp(10.5), size_hint_x=0.21, background_normal="", background_color=(0.35,0.22,0.44,1), color=PARCHMENT)
        btn_new.bind(on_release=lambda *a: self.new_game())
        for w in (self.btn_mode, btn_rules, btn_about, btn_new): top.add_widget(w)
        root.add_widget(top)

        self.lbl_score = Label(text="", font_name=FONT_MAIN, font_size=dp(12.5), color=PARCHMENT, size_hint_y=None, height=dp(26))
        root.add_widget(self.lbl_score)

        grid = GridLayout(cols=3, rows=10, spacing=dp(4), size_hint_y=1)
        for r in range(10):
            for num in (r + 1, 20 - r, 21 + r):
                cb = CellButton(num, font_size=dp(11.5))
                cb.bind(on_release=lambda inst, n=num: self.on_cell_tap(n))
                self.cells[num] = cb
                grid.add_widget(cb)
        root.add_widget(grid)

        bot = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(112), spacing=dp(4))
        srow = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
        self.lbl_sticks = Label(text="Жребий: [ᚠ][•][ᛉ][•]", font_name=FONT_MAIN, font_size=dp(14), color=GOLD, size_hint_x=0.54)
        self.btn_throw = Button(text="✦ Бросить плашки", font_name=FONT_MAIN, font_size=dp(12.5), bold=True, background_normal="", background_color=(0.64,0.34,0.14,1), color=PARCHMENT, size_hint_x=0.46)
        self.btn_throw.bind(on_release=lambda *a: self.do_throw())
        srow.add_widget(self.lbl_sticks); srow.add_widget(self.btn_throw)
        bot.add_widget(srow)

        self.lbl_msg = Label(text="☀ Проведи 5 фишек по 30 вёрстам змейкой в Свет Ирия. Бросай плашки!", font_name=FONT_MAIN, font_size=dp(11.8), color=PARCHMENT, halign="center", valign="middle", size_hint_y=1)
        self.lbl_msg.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0] - dp(8), val[1])))
        bot.add_widget(self.lbl_msg)
        root.add_widget(bot)
        self._win_shown = False
        self.refresh_ui()
        return root

    def _check_victory_popup(self):
        if not self.game.winner or getattr(self, "_win_shown", False): return
        self._win_shown = True
        wname = self.game.side_name(self.game.winner); lname = self.game.side_name(2 if self.game.winner == 1 else 1)
        box = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(10))
        lbl = Label(text=f"☀ ПАРТИЯ ЗАВЕРШЕНА!\n\nПобедитель: {wname}\nВсе 5 фишек взошли в Белый Свет Ирия!\n\nСчёт — Велес: {self.game.out[1]}/5 | Макошь: {self.game.out[2]}/5", font_name=FONT_MAIN, font_size=dp(14), color=GOLD, halign="center", valign="middle")
        lbl.bind(size=lambda inst, v: setattr(inst, "text_size", (v[0] - dp(8), v[1])))
        btn = Button(text="✦ Сыграть новую партию", font_name=FONT_MAIN, font_size=dp(13), bold=True, size_hint_y=None, height=dp(44), background_normal="", background_color=(0.22,0.52,0.32,1), color=PARCHMENT)
        pop = Popup(title="Итог Пряжи Судьбы", title_font=FONT_MAIN, content=box, size_hint=(0.88, 0.48), auto_dismiss=False)
        btn.bind(on_release=lambda *a: (pop.dismiss(), self.new_game()))
        box.add_widget(lbl); box.add_widget(btn); pop.open()

    def _close_net(self):
        if self.net_room:
            self.net_room.close()
            self.net_room = None

    def _net_sync(self, note=""):
        if self.play_mode == "net" and self.net_room:
            self.net_room.send_state(self.game.to_dict(note or self.lbl_msg.text))

    def _on_net_state(self, st, sender_side):
        def _apply(dt):
            self.game.from_dict(st)
            if not self.game.winner:
                self._win_shown = False
            self.selected_src = None
            self.lbl_msg.text = st.get("note", self.game.last_note)
            self.refresh_ui()
        Clock.schedule_once(_apply, 0)

    def _on_net_status(self, text):
        Clock.schedule_once(lambda dt: setattr(self.lbl_msg, "text", text), 0)

    def _can_act(self):
        if self.game.winner: return False
        if self.play_mode == "ai" and self.game.turn == 2: return False
        if self.play_mode == "net" and self.game.turn != self.net_side: return False
        return True

    def toggle_mode(self):
        if self.play_mode == "ai":
            self._close_net(); self.play_mode = "local"; self.game.vs_ai = False
            self.btn_mode.text = "На двоих"; self.new_game()
        elif self.play_mode == "local":
            self.open_net_dialog()
        else:
            self._close_net(); self.play_mode = "ai"; self.game.vs_ai = True
            self.btn_mode.text = "С Макошью (ИИ)"; self.new_game()

    def open_net_dialog(self):
        box = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(8))
        info = Label(text="Введи общее имя терема и выбери свою сторону:", font_name=FONT_MAIN, font_size=dp(12), color=PARCHMENT, size_hint_y=None, height=dp(36))
        inp = TextInput(text="Лада777", multiline=False, font_name=FONT_MAIN, font_size=dp(15), size_hint_y=None, height=dp(42))
        row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        b1 = Button(text="Ψ Велес (1-й)", font_name=FONT_MAIN, font_size=dp(12), background_normal="", background_color=(0.64,0.34,0.14,1), color=GOLD)
        b2 = Button(text="✡ Макошь (2-й)", font_name=FONT_MAIN, font_size=dp(12), background_normal="", background_color=(0.16,0.38,0.48,1), color=AZURE)
        row.add_widget(b1); row.add_widget(b2)
        box.add_widget(info); box.add_widget(inp); box.add_widget(row)
        pop = Popup(title="По Сети ✦ — Сетевой Терем", title_font=FONT_MAIN, content=box, size_hint=(0.90, 0.42))
        def _join(side):
            rname = (inp.text or "Лада777").strip()
            pop.dismiss()
            self._close_net()
            self.play_mode = "net"; self.game.vs_ai = False; self.net_side = side
            self.btn_mode.text = f"По Сети ✦ ({'Ψ' if side==1 else '✡'})"
            self._win_shown = False; self.game.reset(); self.selected_src = None; self.refresh_ui()
            self.net_room = TeremRoom(rname, side, self._on_net_state, self._on_net_status)
        b1.bind(on_release=lambda *a: _join(1))
        b2.bind(on_release=lambda *a: _join(2))
        pop.open()

    def new_game(self):
        self._win_shown = False; self.game.reset(); self.selected_src = None; self.lbl_msg.text = self.game.last_note; self.refresh_ui()
        self._net_sync(self.game.last_note)

    def do_throw(self):
        if self.game.roll_val is not None or not self._can_act(): return
        val = self.game.throw_sticks()
        pmsg = self.game.pass_turn_if_stuck()
        if pmsg:
            self.lbl_msg.text = pmsg; self.selected_src = None; self.refresh_ui(); self._net_sync(pmsg)
            if self.play_mode == "ai" and self.game.turn == 2 and not self.game.winner: Clock.schedule_once(lambda dt: self.ai_step(), 0.9)
            return
        sayings = {
            1: "Помирать собрался — поле-то засей!",
            2: "Грибник грибника зрит издалека да стороной обходит!",
            3: "Старое помянешь — то ложкой по лбу, а забудешь… забывай!",
            4: "От работы пони пухнут, ну а люди Духом тухнут!",
            5: "У соседа за сортиром — малина всегда слаще!",
        }
        msg = f"Выпало {val}! {sayings[val]} (+{val})"
        self.lbl_msg.text = msg; self.refresh_ui(); self._net_sync(msg)

    def on_cell_tap(self, num):
        if self.game.roll_val is None or not self._can_act(): return
        moves = self.game.valid_moves()
        if num in {m[0] for m in moves}:
            self.selected_src = num
            dests = [d for s, d in moves if s == num]
            if len(dests) == 1 and dests[0] == 31:
                ok, msg = self.game.make_move(num, 31)
                self.selected_src = None; self.lbl_msg.text = msg; self.refresh_ui(); self._net_sync(msg)
                if ok and self.play_mode == "ai" and self.game.turn == 2 and not self.game.winner: Clock.schedule_once(lambda dt: self.ai_step(), 0.9)
                return
            d_hint = "Свет Прави (выход)" if dests[0]==31 else f"клетку {dests[0]}"; self.lbl_msg.text = f"Выбрана фишка {num} → нажми зелёную {d_hint}."; self.refresh_ui(); return
        if self.selected_src is not None:
            for s, d in moves:
                if s == self.selected_src and (d == num or (d == 31 and num == 30)):
                    ok, msg = self.game.make_move(s, d)
                    self.selected_src = None; self.lbl_msg.text = msg; self.refresh_ui(); self._net_sync(msg)
                    if ok and self.play_mode == "ai" and self.game.turn == 2 and not self.game.winner: Clock.schedule_once(lambda dt: self.ai_step(), 0.9)
                    return

    def ai_step(self):
        if self.game.winner or self.game.turn != 2: return
        val = self.game.throw_sticks()
        pmsg = self.game.pass_turn_if_stuck()
        if pmsg:
            self.lbl_msg.text = f"Макошь [{val}]: {pmsg}"; self.refresh_ui()
            if self.game.turn == 2 and not self.game.winner: Clock.schedule_once(lambda dt: self.ai_step(), 0.9)
            return
        mv = self.game.ai_choose_move()
        if mv:
            ok, msg = self.game.make_move(mv[0], mv[1])
            self.lbl_msg.text = f"Макошь [{val}]: {msg}"; self.refresh_ui()
            if ok and self.game.turn == 2 and not self.game.winner: Clock.schedule_once(lambda dt: self.ai_step(), 1.0)

    def refresh_ui(self):
        g = self.game
        tl = f"Ход: {g.side_name(g.turn)}" if not g.winner else f"Победа: {g.side_name(g.winner)}!"
        self.lbl_score.text = f"Ψ Велес: {g.out[1]}/5  |  {tl}  |  ✡ Макошь: {g.out[2]}/5"
        runes = ["ᚠ", "ᚱ", "ᛉ", "ᛟ"]
        vis = "".join(f"[{runes[i]}]" if g.sticks[i] else "[•]" for i in range(4))
        self.lbl_sticks.text = f"Жребий: {vis}{' = '+str(g.roll_val) if g.roll_val else ''}"
        self.btn_throw.background_color = (0.72,0.38,0.12,1) if (g.roll_val is None and self._can_act()) else (0.30,0.24,0.20,1)
        if g.roll_val is None and self._can_act() and not g.winner and "Победа" not in self.lbl_msg.text: self.lbl_msg.text = f"Ход: {g.side_name(g.turn)}. Нажми «✦ Бросить плашки»!"
        moves = g.valid_moves() if g.roll_val else []
        v_src, v_dst = {m[0] for m in moves}, {m[1] for m in moves if self.selected_src is None or m[0] == self.selected_src}
        for num, cb in self.cells.items():
            occ = g.board[num]; cb.occ = occ; tag = ARROWS[num]
            if occ == 1: cb.text, cb.color = f"Ψ Велес\n{tag}", GOLD
            elif occ == 2: cb.text, cb.color = f"✡ Макошь\n{tag}", AZURE
            else: cb.text, cb.color = tag, (0.82, 0.74, 0.62, 0.88)
            cb.is_selected = (num == self.selected_src)
            cb.is_highlight = (num in v_src and self.selected_src is None) or (num in v_dst and self.selected_src is not None) or (31 in v_dst and num == 30 and self.selected_src is not None)
            if self.selected_src is not None and num in v_dst and occ == 0: cb.text = f"{tag}\n→ СЮДА"
            cb._redraw()
        self._check_victory_popup()

    def show_about(self):
        lines = [
            "♥ ОБ АВТОРЕ",
            "",
            "Автор: ДживанМукта Ата Брахмадев (Сергеев С.В.)",
            "при поддержке Ебипетской Силушки.",
            "",
            "Поддержали бырам автора:",
            "Карта Ozon Банка: 2204 3213 3862 7243",
        ]
        box = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(10))
        lbl = Label(text="\n".join(lines), font_name=FONT_MAIN, font_size=dp(13), color=PARCHMENT, halign="center", valign="middle")
        lbl.bind(size=lambda inst, v: setattr(inst, "text_size", (max(dp(140), v[0] - dp(12)), None)))
        btn = Button(text="Благодарю ♥", font_name=FONT_MAIN, size_hint_y=None, height=dp(42), background_normal="", background_color=(0.24,0.52,0.34,1), color=PARCHMENT)
        box.add_widget(lbl); box.add_widget(btn)
        pop = Popup(title="Об авторе", title_font=FONT_MAIN, content=box, size_hint=(0.90, 0.50))
        btn.bind(on_release=pop.dismiss); pop.open()

    def show_rules(self):
        txt = '☀ СКАЗКА О ПРЯЖЕ СУДЬБЫ\n\nИграет Абсолютное Сознание — АС, т.е. — Ты! ♥\nЖили-были две Силушки: Велес (Батюшка, Ψ) да Макошь (Матушка, ✡). У каждого — по 5 светлячков: Ты ведёшь их змейкой через 30 вёрст (1↓10 → 11↑20 → 21↓30) домой в Ирий — к Центральной Звезде ПраРода и праБабушке ВсЕлене Прекрасной.\n\n═══ КАК ИГРАТЬ ПО ШАГАМ ═══\n1. Жми «Бросить плашки» — выпадет от 1 до 5 шагов. Коли все 4 плашки легли точкой [•] — выпадает целых 5 шагов! А числа 1, 4 и 5 дарят ещё один бросок подряд.\n2. Коснись своего подсвеченного светлячка, а потом зелёной клетки.\n3. Коли вперёд пути нет, светлячок шагает назад на столько же вёрст, чтобы обходную тропку сыскать. Ход пропускается, только если совсем тесно.\n4. Кто первым проведёт всех 5 своих светлячков через 30-ю вёрсту в Свет Ирия — тот и завершил узор сказки!\n\n═══ ДОРОЖНЫЕ ХИТРОСТИ ═══\n• Рядом с родным (Оберег): 2 своих светлячка плечом к плечу берегут друг дружку — с места их не сдвинуть и местами не поменять.\n• Стена из троих: 3 своих светлячка подряд в одном ряду никому не перепрыгнуть.\n• Встреча на тропе: коли встал на одного светлячка другой Силушки, вы просто меняетесь местами — никто из сказки не выбывает!\n\n═══ ЗАВЕТНЫЕ КЛЕТКИ ═══\n• 15 — Родник Живой Воды: тихая полянка, тут светлячок под оберегом отдыхает.\n• 26 — Терем Лады: обязательный привал у Яги-проводницы, мимо не проскочишь. А коли выпало 5 шагов — прямо отсюда можно взлететь в Свет Ирия!\n• 27 — Река Смородина: быстрый поток уносит назад к Роднику (15) али на ближайшую свободную полянку.\n• 28 (Явь), 29 (Навь), 30 (Правь): порог Кощея — хранителя памяти и ступенек в небо! С 28-й хватит 3 и больше, с 29-й — 2 и больше, а с 30-й — любого броска.'
        box = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(8))
        sc = ScrollView()
        lbl = Label(text=txt, font_name=FONT_MAIN, font_size=dp(12.2), color=PARCHMENT, size_hint=(1, None), halign="left", valign="top")
        lbl.bind(width=lambda inst, w: setattr(inst, "text_size", (max(dp(140), w - dp(16)), None)))
        lbl.bind(texture_size=lambda inst, ts: setattr(inst, "height", ts[1] + dp(10)))
        sc.add_widget(lbl)
        btn = Button(text="Понятно ✦", font_name=FONT_MAIN, size_hint_y=None, height=dp(42), background_normal="", background_color=(0.24,0.52,0.34,1), color=PARCHMENT)
        box.add_widget(sc); box.add_widget(btn)
        pop = Popup(title="Свиток Правил", title_font=FONT_MAIN, content=box, size_hint=(0.94, 0.86))
        btn.bind(on_release=pop.dismiss); pop.open()

if __name__ == "__main__":
    VelesSenetApp().run()
