from kivy.app import App
from kivy.uix.widget import Widget
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.graphics import Color, Rectangle, Ellipse, Line, Triangle
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.utils import get_color_from_hex
import random
import math
import time

TOTAL_FILES = 12378
STOLEN_INTERVAL = 0.35
GLITCH_INTERVAL = 5.0
GLITCH_DURATION = 0.45
SNOW_INTERVAL = 2.0
CATCH_DURATION = 3.0
CAT_SIZE = 140
SNOW_SIZE = 60
SNOW_SPEED = 320
PAYMENT_TEXT = "bc1qxy2kgdygjrsqtzq2n0yrf2493p83kkfjhx0wlh"


class Cat:
    def __init__(self, widget, x, y, vx, vy, size):
        self.widget = widget
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.size = size
        self.catch_until = 0.0
        self.red = False

    def update(self, dt, w, h):
        self.x += self.vx * dt
        self.y += self.vy * dt
        half = self.size / 2
        if self.x < half: self.x = half; self.vx = abs(self.vx)
        if self.x > w - half: self.x = w - half; self.vx = -abs(self.vx)
        if self.y < half: self.y = half; self.vy = abs(self.vy)
        if self.y > h - half: self.y = h - half; self.vy = -abs(self.vy)

    def hitbox(self):
        r = self.size * 0.42
        return (self.x - r, self.y - r, self.x + r, self.y + r)

    def is_catching(self, now):
        return now < self.catch_until

    def draw(self):
        canvas = self.widget.canvas.after
        r = self.size / 2
        body = get_color_from_hex("#ff3333" if self.red else "#ffcc00")
        ear = get_color_from_hex("#cc0000" if self.red else "#cc9900")
        with canvas:
            Color(*ear)
            Triangle(points=[self.x - r*0.6, self.y + r*0.4, self.x - r*0.2, self.y + r*1.0, self.x - r*0.05, self.y + r*0.5])
            Triangle(points=[self.x + r*0.6, self.y + r*0.4, self.x + r*0.2, self.y + r*1.0, self.x + r*0.05, self.y + r*0.5])
            Color(*body)
            Ellipse(pos=(self.x - r, self.y - r*0.7), size=(r*2, r*1.4))
            Color(0, 0, 0, 1)
            Ellipse(pos=(self.x - r*0.45, self.y - r*0.05), size=(r*0.3, r*0.3))
            Ellipse(pos=(self.x + r*0.15, self.y - r*0.05), size=(r*0.3, r*0.3))
            Color(1, 0, 0.4, 1)
            Ellipse(pos=(self.x - r*0.08, self.y - r*0.3), size=(r*0.16, r*0.16))


class Snowflake:
    def __init__(self, widget, x, size):
        self.widget = widget
        self.x = x
        self.y = -size / 2
        self.size = size

    def update(self, dt):
        self.y += SNOW_SPEED * dt

    def hitbox(self):
        r = self.size * 0.4
        return (self.x - r, self.y - r, self.x + r, self.y + r)

    def offscreen(self, h):
        return self.y > h + self.size

    def draw(self):
        canvas = self.widget.canvas.after
        r = self.size / 2
        with canvas:
            Color(1, 1, 1, 1)
            for i in range(6):
                ang = i * math.pi / 3
                dx = math.cos(ang) * r
                dy = math.sin(ang) * r
                Line(points=[self.x, self.y, self.x + dx, self.y + dy], width=1.5)


def rects_overlap(a, b):
    return not (a[2] < b[0] or a[0] > b[2] or a[3] < b[1] or a[1] > b[3])


class LockerWidget(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.cats = []
        self.snowflakes = []
        self.stolen = 0
        self.remaining = TOTAL_FILES
        self.percent = 0.0
        self.timer_start = time.time()
        self.cats_spawned = False
        self.glitch_active = False
        self.glitch_lines = []
        self.last_snow = time.time()

        with self.canvas:
            Color(0.04, 0, 0, 1)
            self.bg = Rectangle(pos=(0, 0), size=Window.size)

        self.btn = Button(text="ВКЛ", size_hint=(0.18, 0.08), pos=(Window.width*0.4, Window.height*0.45), background_color=(0, 0.7, 0, 1), font_size='20sp')
        self.btn.bind(on_press=self.on_btn_press)
        self.add_widget(self.btn)

        self.exit_btn = Button(text="X", size_hint=(0.08, 0.06), pos=(Window.width*0.92, Window.height*0.94), background_color=(1, 0, 0, 1), font_size='18sp')
        self.exit_btn.bind(on_press=self.close_app)
        self.add_widget(self.exit_btn)

        self.title_lbl = Label(text="ВАШИ ФАЙЛЫ ЗАШИФРОВАНЫ", pos=(Window.width*0.1, Window.height*0.88), size=(Window.width*0.8, Window.height*0.06), color=(1, 0.1, 0.1, 1), font_size='22sp', bold=True)
        self.add_widget(self.title_lbl)

        self.timer_lbl = Label(text="ДО УНИЧТОЖЕНИЯ КЛЮЧА: 72:00:00", pos=(Window.width*0.1, Window.height*0.80), size=(Window.width*0.8, Window.height*0.05), color=(1, 0.8, 0, 1), font_size='16sp', bold=True)
        self.add_widget(self.timer_lbl)

        self.stolen_lbl = Label(text="Украдено: 0", pos=(Window.width*0.05, Window.height*0.70), size=(Window.width*0.45, Window.height*0.04), color=(1, 0.3, 0.3, 1), font_size='14sp', bold=True)
        self.add_widget(self.stolen_lbl)

        self.remaining_lbl = Label(text=f"Осталось: {TOTAL_FILES:,}".replace(",", " "), pos=(Window.width*0.50, Window.height*0.70), size=(Window.width*0.45, Window.height*0.04), color=(1, 0.8, 0, 1), font_size='14sp', bold=True)
        self.add_widget(self.remaining_lbl)

        self.percent_lbl = Label(text="0.0%", pos=(Window.width*0.35, Window.height*0.60), size=(Window.width*0.3, Window.height*0.04), color=(1, 1, 1, 1), font_size='14sp', bold=True)
        self.add_widget(self.percent_lbl)

        Clock.schedule_interval(self.update_game, 1/60)
        Clock.schedule_interval(self.steal_tick, STOLEN_INTERVAL)
        Clock.schedule_interval(self.glitch_tick, GLITCH_INTERVAL)
        Clock.schedule_interval(self.timer_tick, 0.5)

    def on_btn_press(self, instance):
        if not self.cats_spawned:
            self.cats_spawned = True
            self.btn.opacity = 0
            self.btn.disabled = True
            self.spawn_cats()

    def close_app(self, instance):
        App.get_running_app().stop()

    def spawn_cats(self):
        w, h = Window.size
        for _ in range(6):
            x = random.uniform(CAT_SIZE, w - CAT_SIZE)
            y = random.uniform(CAT_SIZE, h - CAT_SIZE)
            vx = random.choice([-1, 1]) * random.uniform(80, 180)
            vy = random.choice([-1, 1]) * random.uniform(80, 180)
            self.cats.append(Cat(self, x, y, vx, vy, CAT_SIZE))

    def steal_tick(self, dt):
        if self.stolen < TOTAL_FILES:
            self.stolen = min(TOTAL_FILES, self.stolen + random.randint(1, 7))
            self.remaining = max(0, TOTAL_FILES - self.stolen)
            self.percent = (self.stolen / TOTAL_FILES) * 100
            self.stolen_lbl.text = f"Украдено: {self.stolen:,}".replace(",", " ")
            self.remaining_lbl.text = f"Осталось: {self.remaining:,}".replace(",", " ")
            self.percent_lbl.text = f"{self.percent:.1f}%"

    def timer_tick(self, dt):
        elapsed = int(time.time() - self.timer_start)
        total = max(0, 72 * 3600 - elapsed)
        h, m, s = total // 3600, (total % 3600) // 60, total % 60
        self.timer_lbl.text = f"ДО УНИЧТОЖЕНИЯ КЛЮЧА: {h:02d}:{m:02d}:{s:02d}"

    def glitch_tick(self, dt):
        if self.glitch_active: return
        self.glitch_active = True
        self.glitch_lines = []
        w, h = Window.size
        for _ in range(12):
            y = random.uniform(0, h)
            lh = random.uniform(2, 8)
            col = random.choice([(1,0,0.2,1), (0,1,1,1), (1,0,1,1), (0,1,0.4,1)])
            self.glitch_lines.append((y, lh, col))
        Clock.schedule_once(self.glitch_off, GLITCH_DURATION)

    def glitch_off(self, dt):
        self.glitch_active = False
        self.glitch_lines = []

    def update_game(self, dt):
        now = time.time()
        w, h = Window.size
        for cat in self.cats: cat.update(dt, w, h)
        if now - self.last_snow >= SNOW_INTERVAL:
            self.snowflakes.append(Snowflake(self, random.uniform(SNOW_SIZE, w - SNOW_SIZE), SNOW_SIZE))
            self.last_snow = now
        for snow in self.snowflakes[:]:
            snow.update(dt)
            for cat in self.cats:
                if not cat.is_catching(now) and rects_overlap(cat.hitbox(), snow.hitbox()):
                    cat.catch_until = now + CATCH_DURATION
                    cat.red = True
                    self.snowflakes.remove(snow)
                    break
            else:
                if snow.offscreen(h): self.snowflakes.remove(snow)
        for cat in self.cats:
            if cat.red and not cat.is_catching(now): cat.red = False

        self.canvas.after.clear()
        for cat in self.cats: cat.draw()
        for snow in self.snowflakes: snow.draw()

        with self.canvas.after:
            Color(0, 0.4, 0, 1)
            Rectangle(pos=(w*0.05, h*0.63), size=(w*0.6, h*0.03))
            Color(0, 1, 0.4, 1)
            Rectangle(pos=(w*0.05, h*0.63), size=(w*0.6*self.percent/100, h*0.03))
            Color(1, 0, 0, 1)
            Line(rectangle=(w*0.05, h*0.63, w*0.6, h*0.03), width=1.2)
            Color(1, 0, 0, 1)
            Line(rectangle=(5, 5, w-10, h-10), width=3)
            if self.glitch_active:
                for y, lh, col in self.glitch_lines:
                    Color(*col)
                    Rectangle(pos=(0, y), size=(w, lh))


class FunLockerApp(App):
    def build(self):
        Window.clearcolor = (0.04, 0, 0, 1)
        Window.fullscreen = 'auto'
        return LockerWidget()


if __name__ == "__main__":
    FunLockerApp().run()
