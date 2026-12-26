import ctypes
import math
import random
import sys
import time
import tkinter as tk
from ctypes import wintypes

WINDOWS = sys.platform == "win32"
FONT = "Segoe UI"


def setup_windows():
    if not WINDOWS:
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except (AttributeError, OSError):
        ctypes.windll.user32.SetProcessDPIAware()
    ctypes.windll.winmm.timeBeginPeriod(1)


class MonitorInfo(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("rcMonitor", wintypes.RECT),
        ("rcWork", wintypes.RECT),
        ("dwFlags", wintypes.DWORD),
        ("szDevice", wintypes.WCHAR * 32),
    ]


def monitor_report(root):
    if not WINDOWS:
        return f"Разрешение: {root.winfo_screenwidth()} × {root.winfo_screenheight()}"
    user32 = ctypes.windll.user32
    gdi32 = ctypes.windll.gdi32
    user32.GetParent.argtypes = [wintypes.HWND]
    user32.GetParent.restype = wintypes.HWND
    user32.MonitorFromWindow.argtypes = [wintypes.HWND, wintypes.DWORD]
    user32.MonitorFromWindow.restype = wintypes.HMONITOR
    user32.GetMonitorInfoW.argtypes = [wintypes.HMONITOR, ctypes.c_void_p]
    gdi32.CreateDCW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.LPCWSTR, ctypes.c_void_p]
    gdi32.CreateDCW.restype = wintypes.HDC
    gdi32.GetDeviceCaps.argtypes = [wintypes.HDC, ctypes.c_int]
    gdi32.DeleteDC.argtypes = [wintypes.HDC]

    hwnd = user32.GetParent(root.winfo_id())
    info = MonitorInfo()
    info.cbSize = ctypes.sizeof(info)
    user32.GetMonitorInfoW(user32.MonitorFromWindow(hwnd, 2), ctypes.byref(info))
    dc = gdi32.CreateDCW(info.szDevice, None, None, None)
    if not dc:
        return "Не удалось получить данные монитора"
    width_mm, height_mm, width, height, depth, hz = (
        gdi32.GetDeviceCaps(dc, index) for index in (4, 6, 8, 10, 12, 116)
    )
    gdi32.DeleteDC(dc)
    diagonal = math.hypot(width_mm, height_mm) / 25.4
    try:
        scale = round(user32.GetDpiForWindow(hwnd) / 96 * 100)
    except AttributeError:
        scale = round(root.winfo_fpixels("1i") / 96 * 100)
    return (
        f"Разрешение: {width} × {height}\n"
        f"Частота обновления: {hz} Гц\n"
        f"Глубина цвета: {depth} бит\n"
        f"Масштаб Windows: {scale}%\n"
        f"Диагональ (по данным драйвера): {diagonal:.1f}″"
    )


def rgb(r, g, b):
    return f"#{r:02x}{g:02x}{b:02x}"


def gray(v):
    return rgb(v, v, v)


def label(c, x, y, text, color, size=12, anchor="center"):
    c.create_text(x, y, text=text, fill=color, font=(FONT, size), anchor=anchor)


def box(c, x0, y0, x1, y1, color):
    c.create_rectangle(x0, y0, x1, y1, fill=color, width=0)


def pattern(c, data, x0, y0, x1, y1):
    image = tk.PhotoImage(master=c, width=x1 - x0, height=y1 - y0)
    image.put(data, to=(0, 0, x1 - x0, y1 - y0))
    c.create_image(x0, y0, image=image, anchor="nw")
    c.images.append(image)


COLORS = [
    ("Чёрный", "#000000"), ("Белый", "#ffffff"), ("Красный", "#ff0000"),
    ("Зелёный", "#00ff00"), ("Синий", "#0000ff"), ("Голубой", "#00ffff"),
    ("Пурпурный", "#ff00ff"), ("Жёлтый", "#ffff00"),
]


def draw_pixels(c, w, h, page):
    name, color = COLORS[page]
    c.configure(bg=color)
    return f"{name}: ищите точки другого цвета"


def draw_gradient(c, w, h, page):
    channels = [(1, 1, 1), (1, 0, 0), (0, 1, 0), (0, 0, 1)]
    steps = 256 if page == 0 else 32
    for row, channel in enumerate(channels):
        for i in range(steps):
            v = i * 255 // (steps - 1)
            color = rgb(*(v * k for k in channel))
            box(c, i * w // steps, row * h // 4, (i + 1) * w // steps, (row + 1) * h // 4, color)
    return f"{steps} ступеней: переходы должны быть ровными, без лишних оттенков"


def draw_levels(c, w, h, page):
    dark = page == 0
    base = 0 if dark else 255
    c.configure(bg=gray(base))
    size = min(w // 9, h // 5)
    for i in range(1, 17):
        v = i * 2 if dark else 255 - i * 2
        col, row = (i - 1) % 8, (i - 1) // 8
        x = w // 2 + (col - 4) * size
        y = h // 2 + (row - 1) * size
        box(c, x + 6, y + 6, x + size - 6, y + size - 6, gray(v))
        label(c, x + size // 2, y + size + 2, str(v), gray(110))
    name = "Уровни чёрного" if dark else "Уровни белого"
    return f"{name}: в идеале различимы почти все квадраты"


def draw_gamma(c, w, h, page):
    c.configure(bg="#000000")
    size = min(w // 5, h // 3)
    y = h // 2 - size // 2
    for i, gamma in enumerate((1.8, 2.0, 2.2, 2.4)):
        x = w // 2 + (i - 2) * (size + 20) + 10
        pattern(c, "{#000000} {#ffffff}", x, y, x + size, y + size)
        v = round(255 * 0.5 ** (1 / gamma))
        inner = size // 4
        box(c, x + inner, y + inner, x + size - inner, y + size - inner, gray(v))
        label(c, x + size // 2, y + size + 24, f"Гамма {gamma}", "#ffffff", 16)
    return "Отойдите или прищурьтесь: квадрат, слившийся с фоном, показывает гамму"


def draw_uniformity(c, w, h, page):
    v = (0, 64, 128, 192, 255)[page]
    c.configure(bg=gray(v))
    return f"Яркость {v}: ищите пятна и засветы по краям (в тёмной комнате)"


def draw_geometry(c, w, h, page):
    c.configure(bg="#000000")
    step = max(h // 12, 1)
    for x in range(w // 2 % step, w, step):
        c.create_line(x, 0, x, h, fill="#666666")
    for y in range(h // 2 % step, h, step):
        c.create_line(0, y, w, y, fill="#666666")
    r = h // 2 - 2
    c.create_oval(w // 2 - r, h // 2 - r, w // 2 + r, h // 2 + r, outline="#ffffff", width=2)
    for x, y in ((step, step), (w - step, step), (step, h - step), (w - step, h - step)):
        c.create_oval(x - step, y - step, x + step, y + step, outline="#00ff00")
    c.create_rectangle(0, 0, w - 1, h - 1, outline="#ff0000")
    return "Круги должны быть круглыми, красная рамка видна со всех сторон"


def draw_sharpness(c, w, h, page):
    fg, bg = ("#000000", "#ffffff") if page == 0 else ("#ffffff", "#000000")
    c.configure(bg=bg)
    y = h // 12
    for size in (7, 8, 9, 10, 12, 16, 22):
        label(c, w // 2, y, f"{size} пт: Съешь же ещё этих мягких французских булок. 0123456789", fg, size)
        y += h // 16
    side = min(w // 5, h // 4)
    top = h * 3 // 5
    patterns = ["{#000000 #ffffff}", "{#000000} {#ffffff}", "{#000000 #ffffff} {#ffffff #000000}"]
    for i, data in enumerate(patterns):
        x = w // 2 + (i * 2 - 3) * side // 2 + (i - 1) * 20
        pattern(c, data, x, top, x + side, top + side)
    return "Линии и шахматка шириной 1 пиксель: без ряби, разводов и мыла"


def draw_motion(c, w, h, page):
    c.configure(bg=gray((0, 128, 255)[page]))
    size = h // 9
    for i, color in enumerate(("#ffffff", "#ff0000", "#00ff00", "#000000")):
        y = (i * 2 + 1) * h // 9
        item = c.create_rectangle(0, y, size, y + size, fill=color, width=0)
        c.movers.append((item, y, size))
    return "Смотрите на шлейфы за квадратами. Стрелки вверх и вниз меняют скорость"


def draw_repair(c, w, h, page):
    c.configure(bg="#000000")
    side = min(w, h) // 4
    item = c.create_rectangle(0, 0, side, side, fill="#ff0000", width=0)
    c.flasher = item
    return "Мигание! Перетащите квадрат мышью на зависший пиксель и оставьте на 10–20 минут"


TESTS = [
    ("Битые пиксели", draw_pixels, len(COLORS)),
    ("Градиенты", draw_gradient, 2),
    ("Уровни чёрного и белого", draw_levels, 2),
    ("Гамма", draw_gamma, 1),
    ("Равномерность и засветы", draw_uniformity, 5),
    ("Геометрия", draw_geometry, 1),
    ("Чёткость", draw_sharpness, 2),
    ("Отклик и шлейфы", draw_motion, 3),
    ("Лечение зависших пикселей", draw_repair, 1),
]


class TestWindow:
    def __init__(self, root, index):
        self.index = index
        self.page = 0
        self.hint = True
        self.speed = 960
        self.job = None
        self.start = time.perf_counter()
        self.win = tk.Toplevel(root)
        self.win.geometry(f"+{root.winfo_x()}+{root.winfo_y()}")
        self.win.update_idletasks()
        self.win.attributes("-fullscreen", True)
        self.canvas = tk.Canvas(self.win, highlightthickness=0, bg="#000000")
        self.canvas.pack(fill="both", expand=True)
        self.win.bind("<Escape>", lambda e: self.close())
        for key in ("<Right>", "<space>"):
            self.win.bind(key, lambda e: self.turn(1))
        self.win.bind("<Left>", lambda e: self.turn(-1))
        self.win.bind("<Up>", lambda e: self.change_speed(240))
        self.win.bind("<Down>", lambda e: self.change_speed(-240))
        self.win.bind("<Key>", self.on_key)
        self.canvas.bind("<Button-1>", self.on_click)
        self.canvas.bind("<Button-3>", lambda e: self.turn(-1))
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<Configure>", lambda e: self.redraw())
        self.win.focus_force()

    def on_key(self, event):
        if event.keycode == 72:
            self.hint = not self.hint
            self.redraw()

    def on_click(self, event):
        if TESTS[self.index][1] is draw_repair:
            self.on_drag(event)
        else:
            self.turn(1)

    def on_drag(self, event):
        if TESTS[self.index][1] is draw_repair:
            x0, y0, x1, y1 = self.canvas.coords(self.canvas.flasher)
            half = (x1 - x0) / 2
            self.canvas.coords(self.canvas.flasher, event.x - half, event.y - half, event.x + half, event.y + half)

    def turn(self, delta):
        self.page = (self.page + delta) % TESTS[self.index][2]
        self.redraw()

    def change_speed(self, delta):
        self.speed = min(max(self.speed + delta, 240), 3840)
        self.redraw()

    def redraw(self):
        if self.job:
            self.win.after_cancel(self.job)
            self.job = None
        c = self.canvas
        c.delete("all")
        c.images = []
        c.movers = []
        c.flasher = None
        w, h = c.winfo_width(), c.winfo_height()
        if w < 100 or h < 100:
            return
        text = TESTS[self.index][1](c, w, h, self.page)
        if self.hint:
            if c.movers:
                text += f" ({self.speed} пикс/с)"
            text += "\nКлик или →: дальше. ←: назад. H: скрыть подсказку. Esc: выход"
            item = c.create_text(w // 2, h - 40, text=text, fill="#ffffff", font=(FONT, 12), justify="center")
            back = c.create_rectangle(c.bbox(item), fill="#202020", outline="#808080")
            c.tag_raise(item, back)
        if c.movers or c.flasher:
            self.animate()

    def animate(self):
        c = self.canvas
        if c.flasher:
            color = random.choice(("#ff0000", "#00ff00", "#0000ff", "#ffffff"))
            c.itemconfigure(c.flasher, fill=color)
        else:
            elapsed = time.perf_counter() - self.start
            for item, y, size in c.movers:
                x = (elapsed * self.speed) % (c.winfo_width() + size) - size
                c.coords(item, x, y, x + size, y + size)
        self.job = self.win.after(16 if c.flasher else 4, self.animate)

    def close(self):
        if self.job:
            self.win.after_cancel(self.job)
        self.win.destroy()


def main():
    setup_windows()
    root = tk.Tk()
    root.title("Диагностика экрана")
    root.configure(bg="#1d2228", padx=24, pady=16)
    root.resizable(False, False)
    tk.Label(root, text="Диагностика экрана", bg="#1d2228", fg="#ffffff", font=(FONT, 18, "bold")).pack(anchor="w")
    info = tk.Label(root, bg="#1d2228", fg="#b8c4cf", font=(FONT, 10), justify="left")
    info.pack(anchor="w", pady=(4, 12))

    def refresh():
        info.configure(text=monitor_report(root))

    def button(text, command):
        tk.Button(
            root, text=text, command=command, font=(FONT, 11), width=32,
            bg="#2e3742", fg="#ffffff", activebackground="#46586b",
            activeforeground="#ffffff", relief="flat", cursor="hand2",
        ).pack(fill="x", pady=2)

    for index, test in enumerate(TESTS):
        button(test[0], lambda i=index: TestWindow(root, i))
    button("Обновить данные монитора", refresh)
    tk.Label(
        root, text="Для проверки второго монитора перетащите это окно на него.",
        bg="#1d2228", fg="#8795a3", font=(FONT, 9),
    ).pack(pady=(8, 0))
    root.update()
    refresh()
    root.mainloop()


if __name__ == "__main__":
    main()
