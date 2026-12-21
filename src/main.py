# -*- coding: utf-8 -*-
import flet as ft
import sqlite3, os, webbrowser, ast, operator
from datetime import datetime, timedelta
from urllib.parse import quote

DATA_DIR = os.getenv("FLET_APP_STORAGE_DATA", ".")
DB = os.path.join(DATA_DIR, "family.db")

FW_BOLD = ft.FontWeight.BOLD if hasattr(ft, "FontWeight") else "bold"
ALIGN_CENTER = ft.Alignment.CENTER if hasattr(ft, "Alignment") else ft.alignment.center
KB_NUM = getattr(getattr(ft, "KeyboardType", object), "NUMBER", "NUMBER")

CATS = ["خضرا", "منظفات", "أواعي", "ألعاب", "عام/أخرى"]
CAT_META = {
    "خضرا": ("🥦", "#10B981", "#D1FAE5"),
    "منظفات": ("🧼", "#0EA5E9", "#E0F2FE"),
    "أواعي": ("👕", "#8B5CF6", "#EDE9FE"),
    "ألعاب": ("🧸", "#F59E0B", "#FEF3C7"),
    "عام/أخرى": ("✨", "#D4AF37", "#FEF9E7"),
}
DAY_NAMES = ["الإثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"]
SHORT_DAYS = ["إث", "ثل", "أر", "خم", "جم", "سب", "أح"]

THEMES = {
    "light": {
        "bg": "#F3F7F5",
        "shell": "#0A3525",
        "card": "#FFFFFF",
        "card2": "#F7FAF8",
        "border": "#DCE8E2",
        "hero_a": "#073B2A",
        "hero_b": "#0E5A41",
        "hero_c": "#157A59",
        "primary": "#0F5C42",
        "primary_dark": "#083A2A",
        "accent": "#0EA5E9",
        "gold": "#D4AF37",
        "gold_soft": "#FBF3D9",
        "txt": "#0D241B",
        "muted": "#5E776C",
        "soft": "#EAF3EE",
        "white": "#FFFFFF",
        "red": "#DC2626",
        "green": "#15803D",
        "shadow": "#1A000000",
    },
    "dark": {
        "bg": "#070E14",
        "shell": "#020509",
        "card": "#111B26",
        "card2": "#182534",
        "border": "#25374A",
        "hero_a": "#063326",
        "hero_b": "#0A2E3D",
        "hero_c": "#0D3B32",
        "primary": "#10B981",
        "primary_dark": "#065F46",
        "accent": "#38BDF8",
        "gold": "#FBBF24",
        "gold_soft": "#2A2412",
        "txt": "#F8FAFC",
        "muted": "#94A9BE",
        "soft": "#182534",
        "white": "#FFFFFF",
        "red": "#F87171",
        "green": "#34D399",
        "shadow": "#55000000",
    },
}

def border_all(w, color):
    return ft.Border.all(w, color) if hasattr(ft, "Border") else ft.border.all(w, color)

def radius_all(r):
    return ft.BorderRadius.all(r) if hasattr(ft, "BorderRadius") else r

def pad_sym(v=0, h=0):
    if hasattr(ft, "Padding"):
        return ft.Padding.symmetric(vertical=v, horizontal=h)
    return ft.padding.symmetric(vertical=v, horizontal=h)

def pad_only(l=0, r=0, t=0, b=0):
    if hasattr(ft, "Padding"):
        return ft.Padding.only(left=l, right=r, top=t, bottom=b)
    return ft.padding.only(left=l, right=r, top=t, bottom=b)

def make_shadow(color="#1A000000", blur=16, dy=6):
    try:
        if hasattr(ft, "BoxShadow") and hasattr(ft, "Offset"):
            return [ft.BoxShadow(blur_radius=blur, spread_radius=0, color=color, offset=ft.Offset(0, dy))]
    except Exception:
        pass
    return None

def make_gradient(colors, start=(0, -1), end=(0, 1)):
    try:
        if hasattr(ft, "LinearGradient"):
            b = ft.Alignment(start[0], start[1]) if hasattr(ft, "Alignment") else None
            e = ft.Alignment(end[0], end[1]) if hasattr(ft, "Alignment") else None
            return ft.LinearGradient(begin=b, end=e, colors=colors)
    except Exception:
        pass
    return None

def make_ring(value, size, stroke, color, bgcolor="#DCE8E2"):
    try:
        return ft.ProgressRing(value=value, width=size, height=size, stroke_width=stroke, color=color, bgcolor=bgcolor)
    except TypeError:
        return ft.ProgressRing(value=value, width=size, height=size, stroke_width=stroke, bar_color=color, bgcolor=bgcolor)

def now_parts():
    dt = datetime.now()
    day_name = DAY_NAMES[dt.weekday()]
    date_str = dt.strftime("%Y-%m-%d")
    h24 = dt.hour
    period = "ص" if h24 < 12 else "م"
    h12 = h24 % 12 or 12
    time_12 = f"{h12:02d}:{dt.minute:02d} {period}"
    return day_name, date_str, time_12, f"{day_name} {date_str} - {time_12}", dt.strftime("%Y-%m-%d %H:%M:%S")

def format_ts(ts_str, fallback_date=""):
    if ts_str:
        dt = None
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
            try:
                dt = datetime.strptime(ts_str[:19], fmt)
                break
            except Exception:
                pass
        if dt:
            day_name = DAY_NAMES[dt.weekday()]
            date_str = dt.strftime("%Y-%m-%d")
            h24 = dt.hour
            period = "ص" if h24 < 12 else "م"
            h12 = h24 % 12 or 12
            time_12 = f"{h12:02d}:{dt.minute:02d} {period}"
            is_today = (dt.date() == datetime.now().date())
            return f"{'اليوم - ' if is_today else ''}{day_name} {date_str} - {time_12}", is_today
    return fallback_date, False

OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.Mod: operator.mod, ast.Pow: operator.pow}

def safe_eval(expr):
    s = str(expr).replace("×", "*").replace("÷", "/").replace("٪", "/100").replace(" ", "")
    if not s: return None
    try:
        node = ast.parse(s, mode="eval").body
        def _ev(n):
            if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)): return float(n.value)
            elif isinstance(n, ast.BinOp) and type(n.op) in OPS: return OPS[type(n.op)](_ev(n.left), _ev(n.right))
            elif isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub): return -_ev(n.operand)
            elif isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.UAdd): return +_ev(n.operand)
            raise ValueError()
        res = _ev(node)
        return None if (res != res or res in (float("inf"), float("-inf"))) else res
    except Exception:
        return None

def init_db():
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY, v TEXT);
    CREATE TABLE IF NOT EXISTS purchases(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        date TEXT, name TEXT, cat TEXT, price REAL, note TEXT, ts TEXT DEFAULT ''
    );
    CREATE TABLE IF NOT EXISTS wishlist(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        date TEXT, name TEXT, cat TEXT, est_price REAL, status TEXT DEFAULT 'مطلوب', ts TEXT DEFAULT ''
    );
    CREATE TABLE IF NOT EXISTS debts(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        date TEXT, person TEXT, type TEXT, amount REAL, paid REAL DEFAULT 0,
        note TEXT, status TEXT DEFAULT 'غير مسدد', ts TEXT DEFAULT ''
    );
    """)
    for tbl, col, dfn in [
        ("debts", "paid", "REAL DEFAULT 0"),
        ("debts", "status", "TEXT DEFAULT 'غير مسدد'"),
        ("debts", "note", "TEXT DEFAULT ''"),
        ("debts", "ts", "TEXT DEFAULT ''"),
        ("purchases", "note", "TEXT DEFAULT ''"),
        ("purchases", "ts", "TEXT DEFAULT ''"),
        ("wishlist", "ts", "TEXT DEFAULT ''"),
    ]:
        cols = [r[1] for r in c.execute(f"PRAGMA table_info({tbl})").fetchall()]
        if cols and col not in cols:
            c.execute(f"ALTER TABLE {tbl} ADD COLUMN {col} {dfn}")

    for k, v in [("budget", "300000"), ("currency", "ل.س"), ("theme", "light")]:
        if not c.execute("SELECT v FROM settings WHERE k=?", (k,)).fetchone():
            c.execute("INSERT INTO settings VALUES(?,?)", (k, v))
    conn.commit()
    conn.close()

def q(sql, args=(), fetch=False):
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute(sql, args)
    res = c.fetchall() if fetch else None
    conn.commit()
    conn.close()
    return res

def get_s(k, d=""):
    r = q("SELECT v FROM settings WHERE k=?", (k,), True)
    return r[0][0] if r else d

def set_s(k, v):
    q("INSERT INTO settings VALUES(?,?) ON CONFLICT(k) DO UPDATE SET v=?", (k, str(v), str(v)))

def week_range(offset=0):
    today = datetime.now().date()
    start = today - timedelta(days=today.weekday()) - timedelta(weeks=offset)
    return start.strftime("%Y-%m-%d"), (start + timedelta(days=6)).strftime("%Y-%m-%d")

def sum_between(s, e):
    return q("SELECT COALESCE(SUM(price),0) FROM purchases WHERE date BETWEEN ? AND ?", (s, e), True)[0][0]

def sum_cat(cat, s, e):
    return q("SELECT COALESCE(SUM(price),0) FROM purchases WHERE cat=? AND date BETWEEN ? AND ?", (cat, s, e), True)[0][0]

def debts_totals():
    lana = q("SELECT COALESCE(SUM(amount - COALESCE(paid,0)),0) FROM debts WHERE type='lana'", fetch=True)[0][0]
    alayna = q("SELECT COALESCE(SUM(amount - COALESCE(paid,0)),0) FROM debts WHERE type='alayna'", fetch=True)[0][0]
    return lana, alayna

def fmt(v):
    try: return f"{float(v):,.0f}"
    except Exception: return str(v)

def parse_num(val):
    if val is None: return 0.0
    s = str(val).strip().replace(",", "").replace(" ", "")
    return float(s) if s else 0.0

def main(page: ft.Page):
    page.title = "مصاريفي"
    page.bgcolor = "#0A3525"
    try:
        if hasattr(page, "window") and page.window:
            page.window.width = 425; page.window.height = 865
        else:
            page.window_width = 425; page.window_height = 865
    except Exception:
        pass
    try: page.rtl = True
    except Exception: pass
    try: page.text_direction = ft.TextDirection.RTL
    except Exception: pass
    init_db()

    def open_url(url):
        try:
            if hasattr(page, "launch_url"):
                page.launch_url(url); return
        except Exception: pass
        try: webbrowser.open(url)
        except Exception: pass

    state = {
        "tab": 0, "cat": CATS[0],
        "filter_cat": "الكل", "filter_period": "الكل", "search": "",
        "debt_type": "lana",
        "pay_debt_id": None,
        "edit_purchase_id": None, "edit_purchase_cat": CATS[0],
        "calc_expr": "", "calc_res": "0", "calc_cat": CATS[0], "calc_name": "مصروف من الحاسبة",
        "toast": "",
    }

    def TH():
        return THEMES.get(get_s("theme", "light"), THEMES["light"])

    def notify(msg):
        state["toast"] = msg; render()

    def card(content, border_color=None, padding=12, bg=None, expand=None):
        th = TH()
        kw = dict(
            content=content,
            bgcolor=bg if bg else th["card"],
            border=border_all(1, border_color or th["border"]),
            border_radius=radius_all(20),
            padding=padding,
            shadow=make_shadow(th["shadow"], 14, 5),
        )
        if expand is not None: kw["expand"] = expand
        return ft.Container(**kw)

    def btn(text, on_click, bgcolor=None, color=None, size=12, pad_v=9, pad_h=12, expand=None):
        th = TH()
        bg = bgcolor or th["primary"]
        fg = color or (th["white"] if bg in (th["primary"], th["primary_dark"], th["green"], th["red"]) else th["txt"])
        kw = dict(
            content=ft.Text(text, color=fg, weight=FW_BOLD, size=size, text_align=ft.TextAlign.CENTER),
            bgcolor=bg,
            border_radius=radius_all(13),
            padding=pad_sym(pad_v, pad_h),
            alignment=ALIGN_CENTER,
            on_click=on_click,
        )
        if expand is not None: kw["expand"] = expand
        return ft.Container(**kw)

    def inp(label, val="", width=None, expand=None, kb=None):
        th = TH()
        kw = dict(
            label=label, value=str(val), text_size=13, color=th["txt"],
            label_style=ft.TextStyle(color=th["muted"], size=11),
            border_color=th["border"], focused_border_color=th["primary"], border_width=1.5,
            bgcolor=th["card2"], border_radius=radius_all(13),
            keyboard_type=kb if kb else ft.KeyboardType.TEXT,
        )
        if width is not None: kw["width"] = width
        if expand is not None: kw["expand"] = expand
        return ft.TextField(**kw)

    def cat_chips(active_cat, on_pick, allow_all=False):
        th = TH()
        cats = (["الكل"] if allow_all else []) + CATS
        row = ft.Row(spacing=6, wrap=True, alignment=ft.MainAxisAlignment.CENTER)
        for cat in cats:
            is_sel = (cat == active_cat)
            bg = th["primary"] if is_sel else th["soft"]
            fg = th["white"] if is_sel else th["txt"]
            row.controls.append(
                ft.Container(
                    content=ft.Text(cat, size=10, weight=FW_BOLD, color=fg),
                    bgcolor=bg,
                    border=border_all(1, th["primary"] if is_sel else th["border"]),
                    border_radius=radius_all(16),
                    padding=pad_sym(6, 11),
                    on_click=lambda e, x=cat: on_pick(x),
                )
            )
        return row

    def period_chips(active_p, on_pick):
        th = TH()
        row = ft.Row(spacing=6)
        for p in ["الكل", "اليوم", "الأسبوع"]:
            is_sel = (p == active_p)
            row.controls.append(
                ft.Container(
                    content=ft.Text(p, size=10, weight=FW_BOLD, color=th["white"] if is_sel else th["muted"]),
                    bgcolor=th["primary"] if is_sel else th["card2"],
                    border=border_all(1, th["border"]),
                    border_radius=radius_all(11),
                    padding=pad_sym(6, 10),
                    alignment=ALIGN_CENTER,
                    on_click=lambda e, x=p: on_pick(x),
                    expand=True,
                )
            )
        return row

    body_col = ft.Column(spacing=11, scroll=ft.ScrollMode.AUTO, expand=True)
    nav_holder = ft.Container()
    top_holder = ft.Container()

    def build_header():
        th = TH()
        cur_th = get_s("theme", "light")
        def toggle(e):
            set_s("theme", "dark" if cur_th == "light" else "light")
            render()
        return ft.Row(
            [
                ft.Row([
                    ft.Container(
                        content=ft.Text("💎", size=16),
                        bgcolor=th["primary"],
                        border_radius=radius_all(12),
                        padding=7,
                        shadow=make_shadow(th["shadow"], 10, 3),
                    ),
                    ft.Column([
                        ft.Text("مصاريفي", size=18, weight=FW_BOLD, color=th["txt"]),
                        ft.Text("إدارة ذكية وأنيقة لمصاريفك", size=9, color=th["muted"], weight=FW_BOLD),
                    ], spacing=0),
                ], spacing=9),
                ft.Row([
                    ft.Container(
                        content=ft.Text("⚙️", size=15),
                        bgcolor=th["card"],
                        border=border_all(1, th["border"]),
                        border_radius=radius_all(12),
                        padding=pad_sym(6, 9),
                        on_click=lambda e: switch_tab(5),
                    ),
                    ft.Container(
                        content=ft.Text("🌙" if cur_th == "light" else "☀️", size=15),
                        bgcolor=th["card"],
                        border=border_all(1, th["border"]),
                        border_radius=radius_all(12),
                        padding=pad_sym(6, 9),
                        on_click=toggle,
                    ),
                ], spacing=6),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        )

    def build_nav():
        th = TH()
        items = [("🏠", "الرئيسية"), ("💸", "المصاريف"), ("🛒", "التسوق"), ("💳", "الديون"), ("🧮", "الحاسبة")]
        row = ft.Row(spacing=5, alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
        for i, (ic, lbl) in enumerate(items):
            is_act = (state["tab"] == i)
            row.controls.append(
                ft.Container(
                    content=ft.Column([
                        ft.Text(ic, size=16, color=th["white"] if is_act else th["muted"]),
                        ft.Text(lbl, size=8, weight=FW_BOLD, color=th["white"] if is_act else th["muted"]),
                    ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=1),
                    bgcolor=th["primary"] if is_act else th["card"],
                    border=border_all(1, th["gold"] if is_act else th["border"]),
                    border_radius=radius_all(16),
                    padding=pad_sym(7, 4),
                    alignment=ALIGN_CENTER,
                    on_click=lambda e, idx=i: switch_tab(idx),
                    expand=True,
                )
            )
        return ft.Container(
            content=row,
            bgcolor=th["card"],
            border=border_all(1.2, th["border"]),
            border_radius=radius_all(22),
            padding=6,
            shadow=make_shadow(th["shadow"], 16, 4),
        )

    def render():
        th = TH()
        top_holder.content = build_header()
        body_col.controls.clear()
        t = state["tab"]
        if t == 0: body_col.controls.append(view_home())
        elif t == 1: body_col.controls.append(view_purchases())
        elif t == 2: body_col.controls.append(view_wishlist())
        elif t == 3: body_col.controls.append(view_debts())
        elif t == 4: body_col.controls.append(view_calculator())
        else: body_col.controls.append(view_settings())

        if state["toast"]:
            body_col.controls.append(
                ft.Container(
                    content=ft.Text(state["toast"], color=th["white"], weight=FW_BOLD, size=11, text_align=ft.TextAlign.CENTER),
                    bgcolor=th["primary_dark"],
                    border=border_all(1, th["gold"]),
                    border_radius=radius_all(13),
                    padding=pad_sym(9, 12),
                    alignment=ALIGN_CENTER,
                )
            )
            state["toast"] = ""
        nav_holder.content = build_nav()
        page.update()

    # ==================== 1. الرئيسية ====================
    def view_home():
        th = TH()
        curr = get_s("currency", "ل.س")
        budget = float(get_s("budget", "300000") or 0)
        day_name, today_str, time_12, _, _ = now_parts()
        ws, we = week_range(0)
        ls, le = week_range(1)
        spent = sum_between(ws, we)
        last_spent = sum_between(ls, le)
        today_spent = sum_between(today_str, today_str)
        today_cnt = q("SELECT COUNT(*) FROM purchases WHERE date=?", (today_str,), True)[0][0]
        remain = budget - spent
        pct = (spent / budget) if budget > 0 else 0

        today_d = datetime.now().date()
        start_d = datetime.strptime(ws, "%Y-%m-%d").date()
        elapsed = max(1, (today_d - start_d).days + 1)
        left = max(1, 7 - elapsed + 1)
        safe_daily = max(0, remain / left)
        daily_avg = spent / elapsed
        forecast = spent + daily_avg * (7 - elapsed)

        if budget > 0 and (spent > budget or pct >= 0.9):
            st_txt, st_bg = "⚠️ مرتفعة", th["red"]
        elif budget > 0 and pct >= 0.7:
            st_txt, st_bg = "متوسطة", th["gold"]
        else:
            st_txt, st_bg = "✔ متوازنة", th["green"]

        # بطاقة رصيد فخمة بتدرج لوني وزخرفة خلفية
        hero_inner = ft.Column([
            ft.Row([
                ft.Column([
                    ft.Row([
                        ft.Container(content=ft.Text("👑", size=13), bgcolor="#22FFFFFF", border_radius=radius_all(8), padding=4),
                        ft.Text("مصاريفي الملكي", size=14, weight=FW_BOLD, color=th["white"]),
                    ], spacing=6),
                    ft.Text(f"🕒 {day_name} {today_str} - {time_12}", size=10, color="#D1FAE5", weight=FW_BOLD),
                ], spacing=2),
                ft.Container(
                    content=ft.Text(st_txt, size=10, weight=FW_BOLD, color=th["white"]),
                    bgcolor=st_bg, border_radius=radius_all(16), padding=pad_sym(4, 11),
                ),
            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            ft.Divider(height=1, color="#33FFFFFF"),
            ft.Text("المتبقي من ميزانية الأسبوع", size=11, color="#D1FAE5", weight=FW_BOLD),
            ft.Text(f"{fmt(remain)} {curr}", size=29, weight=FW_BOLD, color=th["white"]),
            ft.Row([
                ft.Container(
                    content=ft.Text(f"الميزانية: {fmt(budget)} {curr}", size=10, color=th["white"], weight=FW_BOLD),
                    bgcolor="#22FFFFFF", border_radius=radius_all(10), padding=pad_sym(4, 9),
                ),
                ft.Container(
                    content=ft.Text(f"المصروف: {fmt(spent)} {curr}", size=10, color=th["gold"], weight=FW_BOLD),
                    bgcolor="#22FFFFFF", border_radius=radius_all(10), padding=pad_sym(4, 9),
                ),
            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            ft.ProgressBar(value=min(pct, 1.0), color=th["gold"], bgcolor="#33FFFFFF", height=8),
            ft.Row([
                ft.Text(f"💡 آمن يومياً: {fmt(safe_daily)} {curr}", size=10, color="#E2F5EE", weight=FW_BOLD),
                ft.Text(f"📊 {pct*100:.0f}% مستهلك", size=10, color="#E2F5EE", weight=FW_BOLD),
            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
        ], spacing=7)

        grad = make_gradient([th["hero_a"], th["hero_b"], th["hero_c"]])
        hero_kw = dict(
            content=hero_inner,
            bgcolor=th["hero_a"] if not grad else None,
            gradient=grad,
            border=border_all(1.5, th["gold"]),
            border_radius=radius_all(24),
            padding=16,
            shadow=make_shadow(th["shadow"], 18, 7),
        )
        try:
            hero = ft.Container(**hero_kw)
        except Exception:
            hero_kw.pop("gradient", None)
            hero_kw["bgcolor"] = th["hero_b"]
            hero = ft.Container(**hero_kw)

        today_card = card(
            ft.Row([
                ft.Row([
                    ft.Container(content=ft.Text("📅", size=16), bgcolor=th["soft"], border_radius=radius_all(10), padding=7),
                    ft.Column([ft.Text("مصروف اليوم", size=10, weight=FW_BOLD, color=th["muted"]), ft.Text(f"{fmt(today_spent)} {curr}", size=15, weight=FW_BOLD, color=th["txt"])], spacing=0),
                ], spacing=8, expand=True),
                ft.Row([
                    ft.Container(content=ft.Text("🛒", size=16), bgcolor=th["soft"], border_radius=radius_all(10), padding=7),
                    ft.Column([ft.Text("عمليات اليوم", size=10, weight=FW_BOLD, color=th["muted"]), ft.Text(f"{today_cnt} عملية", size=14, weight=FW_BOLD, color=th["accent"])], spacing=0, horizontal_alignment=ft.CrossAxisAlignment.END),
                ], spacing=8),
            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            padding=11,
        )

        def quick_add(nm, cat, pr):
            _, ds, _, _, db_ts = now_parts()
            q("INSERT INTO purchases(date,name,cat,price,note,ts) VALUES(?,?,?,?,?,?)", (ds, nm, cat, pr, "إضافة سريعة", db_ts))
            _, _, _, full_now, _ = now_parts()
            notify(f"✅ {nm} ({fmt(pr)} {curr})\n🕒 {full_now}")
            render()

        quick_items = [
            ("🍞", "خبز", "عام/أخرى", 5000),
            ("🥛", "حليب", "عام/أخرى", 8000),
            ("🥦", "خضرا", "خضرا", 10000),
            ("🧼", "منظف", "منظفات", 12000),
        ]
        quick_row = ft.Row(spacing=7)
        for ic, nm, cat, pr in quick_items:
            ico_col = CAT_META.get(cat, ("✨", th["accent"], th["soft"]))[1]
            quick_row.controls.append(
                ft.Container(
                    content=ft.Column([
                        ft.Container(content=ft.Text(ic, size=17), bgcolor=th["soft"], border_radius=radius_all(12), padding=6),
                        ft.Text(nm, size=11, weight=FW_BOLD, color=th["txt"]),
                        ft.Text(fmt(pr), size=8, color=ico_col, weight=FW_BOLD),
                    ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=2),
                    bgcolor=th["card"],
                    border=border_all(1, th["border"]),
                    border_radius=radius_all(16),
                    padding=pad_sym(8, 4),
                    alignment=ALIGN_CENTER,
                    on_click=lambda e, n=nm, c=cat, p=pr: quick_add(n, c, p),
                    expand=True,
                    shadow=make_shadow(th["shadow"], 8, 3),
                )
            )

        # دوائر الفئات الأنيقة
        total_c = spent if spent > 0 else 1
        cat_row = ft.Row(spacing=4, alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
        for cat in CATS:
            v = sum_cat(cat, ws, we)
            cp = (v / total_c) if spent > 0 else 0
            ic, col_cat, _ = CAT_META.get(cat, ("✨", th["accent"], th["soft"]))
            def open_cat(c_name):
                state["filter_cat"] = c_name; state["tab"] = 1; render()
            cat_row.controls.append(
                ft.Container(
                    content=ft.Column([
                        ft.Stack([
                            make_ring(cp, 40, 4.5, col_cat if v > 0 else th["border"], th["soft"]),
                            ft.Container(width=40, height=40, alignment=ALIGN_CENTER, content=ft.Text(f"{cp*100:.0f}%", size=8, weight=FW_BOLD, color=th["txt"])),
                        ], width=40, height=40),
                        ft.Text(f"{ic} {cat}", size=8, weight=FW_BOLD, color=th["txt"]),
                        ft.Text(fmt(v), size=7, color=th["muted"], weight=FW_BOLD),
                    ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=1),
                    padding=3, on_click=lambda e, c=cat: open_cat(c),
                )
            )
        cats_card = card(ft.Column([
            ft.Row([
                ft.Text("دوائر الفئات", size=12, weight=FW_BOLD, color=th["txt"]),
                ft.Text("اضغط للتفلتر ✨", size=9, color=th["accent"], weight=FW_BOLD),
            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            cat_row,
        ], spacing=7), padding=11)

        # رسم 7 أيام فخم
        days_data = []
        for i in range(6, -1, -1):
            d = today_d - timedelta(days=i)
            ds = d.strftime("%Y-%m-%d")
            days_data.append((SHORT_DAYS[d.weekday()], sum_between(ds, ds), i == 0))
        max_day = max([x[1] for x in days_data] + [1])
        bars = ft.Row(spacing=4, alignment=ft.MainAxisAlignment.SPACE_EVENLY)
        for lbl_d, val, is_tdy in days_data:
            hb = max(7, int((val / max_day) * 48))
            bar_col = th["gold"] if is_tdy else (th["primary"] if val > 0 else th["soft"])
            bars.controls.append(
                ft.Column([
                    ft.Text(fmt(val) if val > 0 else "", size=7, color=th["muted"], weight=FW_BOLD),
                    ft.Container(width=20, height=hb, bgcolor=bar_col, border_radius=radius_all(6)),
                    ft.Text(lbl_d, size=8, weight=FW_BOLD if is_tdy else None, color=th["txt"] if is_tdy else th["muted"]),
                ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=2)
            )
        chart_card = card(ft.Column([
            ft.Row([ft.Text("📊 مصاريف آخر 7 أيام", size=12, weight=FW_BOLD, color=th["txt"]), ft.Text("تحديث لحظي", size=8, color=th["muted"])], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            bars,
        ], spacing=7), padding=12)

        # المساعد الذكي
        advice = f"توقع صرف نهاية الأسبوع: {fmt(forecast)} {curr} • " + ("حاول تقليل المصاريف." if pct > 0.6 else "انضباطك ممتاز، استمر!")
        smart_card = card(
            ft.Column([
                ft.Row([
                    ft.Container(content=ft.Text("🤖", size=15), bgcolor=th["soft"], border_radius=radius_all(10), padding=6),
                    ft.Text("المساعد المالي الذكي", size=12, weight=FW_BOLD, color=th["txt"]),
                    ft.Container(content=ft.Text("AI", size=9, weight=FW_BOLD, color=th["primary"]), bgcolor=th["soft"], border_radius=radius_all(8), padding=pad_sym(2, 7)),
                ], spacing=6),
                ft.Text(advice, size=11, color=th["muted"], weight=FW_BOLD),
            ], spacing=5),
            border_color=th["accent"], padding=11,
        )

        return ft.Column([
            hero, today_card,
            ft.Text("⚡ إضافة سريعة بلمسة", size=12, weight=FW_BOLD, color=th["txt"]),
            quick_row, cats_card, chart_card, smart_card,
        ], spacing=10)

    # ==================== 2. المصاريف ====================
    def view_purchases():
        th = TH(); curr = get_s("currency", "ل.س")
        en = inp("اسم الغرض", width=148); ep = inp("السعر", kb=KB_NUM, width=95); em = inp("ملاحظة", width=95)
        kw = state["search"]; fcat = state["filter_cat"]; fper = state["filter_period"]

        def add_p(e):
            nm = (en.value or "").strip()
            if not nm: return notify("⚠️ اكتب اسم الغرض")
            try:
                pr = parse_num(ep.value)
                if pr <= 0: raise ValueError()
            except Exception: return notify("⚠️ سعر غير صحيح")
            _, ds, _, _, db_ts = now_parts()
            q("INSERT INTO purchases(date,name,cat,price,note,ts) VALUES(?,?,?,?,?,?)", (ds, nm, state["cat"], pr, (em.value or "").strip(), db_ts))
            _, _, _, full_now, _ = now_parts()
            notify(f"✅ {nm} ({fmt(pr)} {curr})\n🕒 {full_now}"); render()

        search_box = inp("🔍 بحث...", kw, width=215)
        today_str = datetime.now().strftime("%Y-%m-%d"); ws, we = week_range(0)
        sql = "SELECT id,date,name,cat,price,COALESCE(note,''),COALESCE(ts,'') FROM purchases WHERE name LIKE ?"
        args = [f"%{kw}%"]
        if fcat != "الكل": sql += " AND cat=?"; args.append(fcat)
        if fper == "اليوم": sql += " AND date=?"; args.append(today_str)
        elif fper == "الأسبوع": sql += " AND date BETWEEN ? AND ?"; args.extend([ws, we])
        sql += " ORDER BY id DESC LIMIT 100"
        rows = q(sql, tuple(args), True)
        tot_f = sum(float(r[4] or 0) for r in rows)

        items = []
        for r in rows:
            rid = r[0]; ts_disp, is_today = format_ts(r[6], r[1])
            ic, col_cat, _ = CAT_META.get(r[3], ("✨", th["accent"], th["soft"]))
            def make_del(x):
                def _d(e):
                    q("DELETE FROM purchases WHERE id=?", (x,)); notify("🗑️ تم الحذف"); render()
                return _d
            def make_edit(x):
                def _e(e):
                    state["edit_purchase_id"] = None if state["edit_purchase_id"] == x else x
                    state["edit_purchase_cat"] = r[3]; render()
                return _e
            ch = [
                ft.Row([
                    ft.Container(content=ft.Text(ic, size=16), bgcolor=th["soft"], border_radius=radius_all(12), padding=7),
                    ft.Column([
                        ft.Text(r[2], weight=FW_BOLD, size=13, color=th["txt"]),
                        ft.Text(f"{r[3]} {('• ' + r[5]) if r[5] else ''}", size=10, color=th["muted"], weight=FW_BOLD),
                    ], expand=True, spacing=1),
                    ft.Text(f"{fmt(r[4])} {curr}", weight=FW_BOLD, size=13, color=th["primary"]),
                    btn("✏️", make_edit(rid), bgcolor=th["soft"], color=th["txt"], size=10, pad_v=5, pad_h=7),
                    btn("✖", make_del(rid), bgcolor=th["soft"], color=th["red"], size=10, pad_v=5, pad_h=7),
                ], spacing=6),
                ft.Row([
                    ft.Container(content=ft.Text("اليوم", size=8, weight=FW_BOLD, color=th["white"]), bgcolor=th["accent"], border_radius=radius_all(7), padding=pad_sym(2, 6)) if is_today else ft.Container(width=4, height=4, bgcolor=col_cat, border_radius=radius_all(2)),
                    ft.Text(f"🕒 {ts_disp}", size=9, color=th["accent"] if is_today else th["muted"], weight=FW_BOLD),
                ], spacing=5),
            ]
            if state["edit_purchase_id"] == rid:
                e_nm = inp("الاسم", r[2], width=140); e_pr = inp("السعر", fmt(r[4]).replace(",", ""), kb=KB_NUM, width=90); e_nt = inp("ملاحظة", r[5], width=90)
                def save_edit(x, n_ref, p_ref, nt_ref):
                    def _se(e):
                        try:
                            np = parse_num(p_ref.value)
                            if np <= 0: raise ValueError()
                        except Exception: return notify("⚠️ سعر غير صحيح")
                        q("UPDATE purchases SET name=?, cat=?, price=?, note=? WHERE id=?", ((n_ref.value or "").strip() or "غرض", state["edit_purchase_cat"], np, (nt_ref.value or "").strip(), x))
                        state["edit_purchase_id"] = None; notify("✅ تم التعديل"); render()
                    return _se
                ch.extend([ft.Divider(height=1, color=th["border"]), ft.Row([e_nm, e_pr]), cat_chips(state["edit_purchase_cat"], lambda c: (state.update({"edit_purchase_cat": c}), render())), ft.Row([e_nt, btn("💾 حفظ", save_edit(rid, e_nm, e_pr, e_nt), bgcolor=th["green"], size=10, pad_v=8), btn("إلغاء", lambda e: (state.update({"edit_purchase_id": None}), render()), bgcolor=th["soft"], color=th["txt"], size=10, pad_v=8)], spacing=5)])
            items.append(card(ft.Column(ch, spacing=6), padding=11))

        return ft.Column([
            ft.Text(f"💸 سجل المصاريف — المعروض: {fmt(tot_f)} {curr}", size=14, weight=FW_BOLD, color=th["txt"]),
            card(ft.Column([ft.Row([en, ep]), cat_chips(state["cat"], lambda c: (state.update({"cat": c}), render())), ft.Row([em, btn("➕ حفظ المصروف", add_p, size=12, pad_v=9, expand=True)], spacing=6)], spacing=7)),
            period_chips(fper, lambda p: (state.update({"filter_period": p}), render())),
            ft.Row([search_box, btn("بحث", lambda e: (state.update({"search": search_box.value or ""}), render()), size=11, pad_v=10, pad_h=10)], spacing=6),
            cat_chips(fcat, lambda c: (state.update({"filter_cat": c}), render()), allow_all=True),
            ft.Column(items, spacing=8),
        ], spacing=9)

    # ==================== 3. التسوق ====================
    def view_wishlist():
        th = TH(); curr = get_s("currency", "ل.س")
        budget = float(get_s("budget", "300000") or 0); ws, we = week_range(0); remain = budget - sum_between(ws, we)
        en = inp("الغرض المطلوب", width=175); ep = inp("السعر المتوقع", kb=KB_NUM, width=105)
        def add_w(e):
            nm = (en.value or "").strip()
            if not nm: return notify("⚠️ اكتب الغرض")
            try: pr = parse_num(ep.value)
            except Exception: pr = 0.0
            _, ds, _, _, db_ts = now_parts()
            q("INSERT INTO wishlist(date,name,cat,est_price,status,ts) VALUES(?,?,?,?,'مطلوب',?)", (ds, nm, state["cat"], pr, db_ts))
            notify("✅ تمت الإضافة للتسوق"); render()
        rows = q("SELECT id,date,name,cat,est_price,status,COALESCE(ts,'') FROM wishlist ORDER BY id DESC", fetch=True)
        wtot = sum(r[4] for r in rows if r[5] == "مطلوب")
        items = []
        for r in rows:
            rid = r[0]; ts_disp, _ = format_ts(r[6], r[1])
            ic, _, _ = CAT_META.get(r[3], ("✨", th["accent"], th["soft"]))
            def make_b(x, nm, cat, pr):
                def _b(e):
                    _, ds, _, _, db_ts = now_parts()
                    q("INSERT INTO purchases(date,name,cat,price,note,ts) VALUES(?,?,?,?,?,?)", (ds, nm, cat, pr, "تم شراؤه", db_ts))
                    q("UPDATE wishlist SET status='تم الشراء' WHERE id=?", (x,))
                    notify(f"✅ تحول {nm} لمصروف"); render()
                return _b
            def make_d(x):
                def _d(e): q("DELETE FROM wishlist WHERE id=?", (x,)); render()
                return _d
            items.append(card(ft.Column([
                ft.Row([
                    ft.Container(content=ft.Text(ic, size=15), bgcolor=th["soft"], border_radius=radius_all(10), padding=6),
                    ft.Column([ft.Text(r[2], weight=FW_BOLD, size=13, color=th["txt"]), ft.Text(f"{r[3]} • متوقع: {fmt(r[4])} {curr} • {r[5]}", size=10, color=th["muted"], weight=FW_BOLD)], expand=True, spacing=1),
                    btn("✔ تم", make_b(rid, r[2], r[3], r[4]), bgcolor=th["green"], size=10, pad_v=6, pad_h=8),
                    btn("✖", make_d(rid), bgcolor=th["soft"], color=th["red"], size=10, pad_v=6, pad_h=8),
                ], spacing=6),
                ft.Text(f"🕒 {ts_disp}", size=9, color=th["muted"], weight=FW_BOLD),
            ], spacing=4), padding=10))
        return ft.Column([
            ft.Text("🛒 قائمة التسوق (شو بدي أشتري)", size=15, weight=FW_BOLD, color=th["txt"]),
            card(ft.Column([ft.Text(f"إجمالي المطلوب: {fmt(wtot)} {curr} ({'يكفي ✔' if wtot <= remain else 'يتجاوز المتبقي ⚠️'})", size=11, weight=FW_BOLD, color=th["green"] if wtot <= remain else th["red"]), ft.Row([en, ep]), cat_chips(state["cat"], lambda c: (state.update({"cat": c}), render())), btn("➕ إضافة للقائمة", add_w, size=12, pad_v=9)], spacing=7), border_color=th["accent"]),
            ft.Column(items, spacing=8),
        ], spacing=9)

    # ==================== 4. الديون ====================
    def view_debts():
        th = TH(); curr = get_s("currency", "ل.س"); lana, alayna = debts_totals()
        ep = inp("اسم الشخص / الجهة", width=320); ea = inp("المبلغ", kb=KB_NUM, width=154); epd = inp("المدفوع (اختياري)", "0", kb=KB_NUM, width=154)
        is_lana = (state["debt_type"] == "lana")

        def add_d(e):
            person = (ep.value or "").strip()
            if not person: return notify("⚠️ أدخل الاسم")
            try:
                amt = parse_num(ea.value); paid = parse_num(epd.value)
                if amt <= 0: raise ValueError()
            except Exception: return notify("⚠️ مبالغ غير صحيحة")
            tp = state["debt_type"]; st = "مسدد" if paid >= amt else ("جزئي" if paid > 0 else "غير مسدد")
            _, ds, _, _, db_ts = now_parts()
            q("INSERT INTO debts(date,person,type,amount,paid,note,status,ts) VALUES(?,?,?,?,?,'',?,?)", (ds, person, tp, amt, paid, st, db_ts))
            notify(f"✅ تم حفظ دين {person}"); render()

        type_row = ft.Row([
            btn("🟢 لنا (متدينين منا)", lambda e: (state.update({"debt_type": "lana"}), render()), bgcolor=th["green"] if is_lana else th["soft"], color=th["white"] if is_lana else th["txt"], size=10, pad_v=9, expand=True),
            btn("🔴 علينا (نحنا مدينين)", lambda e: (state.update({"debt_type": "alayna"}), render()), bgcolor=th["red"] if not is_lana else th["soft"], color=th["white"] if not is_lana else th["txt"], size=10, pad_v=9, expand=True),
        ], spacing=6)
        rows = q("SELECT id,date,person,type,amount,COALESCE(paid,0),COALESCE(status,'غير مسدد'),COALESCE(ts,'') FROM debts ORDER BY id DESC", fetch=True)

        items = []
        for r in rows:
            rid, dt, person, tp, amt, paid, st, tsc = r
            amt = float(amt or 0); paid = float(paid or 0); rem = max(0, amt - paid); ratio = (paid / amt) if amt > 0 else 0
            tlabel = "لنا" if tp == "lana" else "علينا"; ts_disp, _ = format_ts(tsc, dt)

            def toggle_pay(x):
                def _t(e): state["pay_debt_id"] = None if state["pay_debt_id"] == x else x; render()
                return _t
            def make_pay(x, amt_tot, paid_cur, exact=None):
                def _p(e):
                    val = exact if exact is not None else amt_tot
                    nst = "مسدد" if val >= amt_tot else ("جزئي" if val > 0 else "غير مسدد")
                    q("UPDATE debts SET paid=?, status=? WHERE id=?", (val, nst, x))
                    state["pay_debt_id"] = None; notify(f"✅ تم التسديد ({fmt(val)} {curr})"); render()
                return _p
            def del_d(x):
                def _d(e): q("DELETE FROM debts WHERE id=?", (x,)); render()
                return _d
            def wa_rem(p_nm, rem_v):
                def _w(e):
                    msg = f"مرحباً {p_nm}، تذكير بالمبلغ المتبقي وقدره {fmt(rem_v)} {curr}. شكراً لك!"
                    open_url("https://wa.me/?text=" + quote(msg)); notify("📲 تم فتح واتساب")
                return _w

            ch = [
                ft.Row([
                    ft.Container(content=ft.Text("🟢" if tp == "lana" else "🔴", size=15), bgcolor=th["soft"], border_radius=radius_all(10), padding=6),
                    ft.Column([
                        ft.Text(f"{person} ({tlabel})", weight=FW_BOLD, size=13, color=th["txt"]),
                        ft.Text(f"الكلي: {fmt(amt)} | المدفوع: {fmt(paid)} | المتبقي: {fmt(rem)} {curr}", size=10, color=th["muted"], weight=FW_BOLD),
                        ft.Text(f"🕒 {ts_disp}", size=9, color=th["accent"], weight=FW_BOLD),
                    ], expand=True, spacing=1),
                    ft.Container(content=ft.Text(st, size=10, weight=FW_BOLD, color=th["white"]), bgcolor=th["green"] if st == "مسدد" else th["red"], border_radius=radius_all(9), padding=pad_sym(3, 8)),
                ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, spacing=6),
                ft.ProgressBar(value=ratio, color=th["green"], bgcolor=th["soft"], height=6),
                ft.Row([
                    btn("💵 تسديد", toggle_pay(rid), bgcolor=th["green"], color=th["white"], size=10, pad_v=7, pad_h=9, expand=True),
                    btn("📲 واتساب", wa_rem(person, rem), bgcolor=th["accent"], color=th["white"], size=10, pad_v=7, pad_h=9, expand=True),
                    btn("🗑️", del_d(rid), bgcolor=th["soft"], color=th["red"], size=10, pad_v=7, pad_h=9),
                ], spacing=5),
            ]
            if state["pay_debt_id"] == rid:
                pay_in = inp("المبلغ المدفوع الكلي", fmt(paid).replace(",", ""), kb=KB_NUM, width=145)
                def custom_save(x, amt_tot, f_ref):
                    def _cs(e):
                        try: v = parse_num(f_ref.value)
                        except Exception: return notify("⚠️ رقم غير صحيح")
                        nst = "مسدد" if v >= amt_tot else ("جزئي" if v > 0 else "غير مسدد")
                        q("UPDATE debts SET paid=?, status=? WHERE id=?", (v, nst, x))
                        state["pay_debt_id"] = None; notify("✅ تم تحديث الدفع"); render()
                    return _cs
                ch.append(ft.Divider(height=1, color=th["border"]))
                ch.append(ft.Row([
                    btn("سداد كامل", make_pay(rid, amt, paid, amt), bgcolor=th["green"], color=th["white"], size=10, pad_v=7, expand=True),
                    btn("نصف", make_pay(rid, amt, paid, paid + rem * 0.5), bgcolor=th["soft"], color=th["txt"], size=10, pad_v=7, expand=True),
                    btn("25%", make_pay(rid, amt, paid, paid + rem * 0.25), bgcolor=th["soft"], color=th["txt"], size=10, pad_v=7, expand=True),
                ], spacing=4))
                ch.append(ft.Row([pay_in, btn("💾 حفظ", custom_save(rid, amt, pay_in), bgcolor=th["primary"], size=10, pad_v=8)], spacing=5))
            items.append(card(ft.Column(ch, spacing=6), padding=11))

        return ft.Column([
            ft.Text("💳 الديون (لنا / علينا)", size=15, weight=FW_BOLD, color=th["txt"]),
            ft.Row([
                card(ft.Column([ft.Text("🟢 لنا", size=11, weight=FW_BOLD, color=th["muted"]), ft.Text(f"{fmt(lana)} {curr}", weight=FW_BOLD, size=15, color=th["green"])]), padding=10, expand=True, border_color=th["green"]),
                card(ft.Column([ft.Text("🔴 علينا", size=11, weight=FW_BOLD, color=th["muted"]), ft.Text(f"{fmt(alayna)} {curr}", weight=FW_BOLD, size=15, color=th["red"])]), padding=10, expand=True, border_color=th["red"]),
            ], spacing=8),
            card(ft.Column([ft.Text("➕ إضافة دين جديد", size=12, weight=FW_BOLD, color=th["txt"]), ep, ft.Row([ea, epd]), type_row, btn("➕ حفظ الدين", add_d, size=12, pad_v=10)], spacing=7)),
            ft.Column(items, spacing=8) if items else ft.Text("لا توجد ديون مسجلة", size=11, color=th["muted"]),
        ], spacing=9)

    # ==================== 5. الحاسبة ====================
    def view_calculator():
        th = TH(); curr = get_s("currency", "ل.س")
        def press(val):
            expr = state["calc_expr"]
            if val == "C": state["calc_expr"] = ""; state["calc_res"] = "0"
            elif val == "⌫":
                state["calc_expr"] = expr[:-1]; r = safe_eval(state["calc_expr"]); state["calc_res"] = f"{r:,.2f}".rstrip("0").rstrip(".") if r is not None else "0"
            elif val == "=":
                r = safe_eval(expr)
                if r is not None: state["calc_res"] = f"{r:,.2f}".rstrip("0").rstrip("."); state["calc_expr"] = str(round(r, 6)).rstrip("0").rstrip(".")
                else: notify("⚠️ معادلة غير مكتملة")
            elif val == "%":
                r = safe_eval(expr)
                if r is not None: r /= 100.0; state["calc_expr"] = str(round(r, 6)); state["calc_res"] = f"{r:,.4f}".rstrip("0").rstrip(".")
                else: state["calc_expr"] = expr + "/100"
            else:
                state["calc_expr"] = expr + val; r = safe_eval(state["calc_expr"]); state["calc_res"] = f"{r:,.2f}".rstrip("0").rstrip(".") if r is not None else state["calc_res"]
            render()

        disp = ft.Container(
            content=ft.Column([
                ft.Text("🧮 آلة حاسبة ذكية", size=12, weight=FW_BOLD, color="#D1FAE5"),
                ft.Text(state["calc_expr"] or "0", size=16, color=th["accent"], weight=FW_BOLD),
                ft.Text(state["calc_res"], size=31, weight=FW_BOLD, color=th["white"]),
            ], horizontal_alignment=ft.CrossAxisAlignment.END, spacing=3),
            bgcolor=th["hero_a"], border=border_all(1.5, th["gold"]), border_radius=radius_all(22), padding=16, shadow=make_shadow(th["shadow"], 14, 5)
        )
        keys = [["C","⌫","%","÷"],["7","8","9","×"],["4","5","6","-"],["1","2","3","+"],["00","0",".","="]]
        grid = []
        for rk in keys:
            r = ft.Row(spacing=6)
            for k in rk:
                is_op = k in ("÷","×","-","+","=")
                bg = th["gold"] if k == "=" else (th["primary"] if is_op else th["card"])
                fg = "#0D241B" if k == "=" else (th["white"] if is_op else th["txt"])
                r.controls.append(ft.Container(content=ft.Text(k, size=18, weight=FW_BOLD, color=fg, text_align=ft.TextAlign.CENTER), bgcolor=bg, border=border_all(1, th["border"] if not is_op else th["primary"]), border_radius=radius_all(15), alignment=ALIGN_CENTER, padding=pad_sym(11, 4), on_click=lambda e, x=k: press(x), expand=True))
            grid.append(r)

        calc_nm = inp("اسم المصروف الناتج", state["calc_name"], expand=True)
        def save_exp(e):
            r = safe_eval(state["calc_res"].replace(",", "")) or safe_eval(state["calc_expr"])
            if r is None or r <= 0: return notify("⚠️ النتيجة غير صالحة")
            nm = (calc_nm.value or "").strip() or "مصروف من الحاسبة"
            _, ds, _, _, db_ts = now_parts()
            q("INSERT INTO purchases(date,name,cat,price,note,ts) VALUES(?,?,?,?,?,?)", (ds, nm, state["calc_cat"], r, f"من الحاسبة: {state['calc_expr']}", db_ts))
            notify(f"✅ تم حفظ {fmt(r)} {curr} كمصروف"); state["calc_expr"] = ""; state["calc_res"] = "0"; render()

        save_panel = card(ft.Column([
            ft.Text("💸 حفظ النتيجة كمصروف فوراً", size=12, weight=FW_BOLD, color=th["txt"]),
            calc_nm,
            cat_chips(state["calc_cat"], lambda c: (state.update({"calc_cat": c}), render())),
            btn("💸 حفظ كمصروف", save_exp, bgcolor=th["green"], color=th["white"], size=12, pad_v=10),
        ], spacing=7), border_color=th["accent"], padding=11)
        return ft.Column([disp, ft.Column(grid, spacing=6), save_panel], spacing=10)

    # ==================== 6. الإعدادات + التقرير ====================
    def build_report_txt():
        budget = float(get_s("budget", "300000") or 0); curr = get_s("currency", "ل.س")
        _, _, _, full_12, _ = now_parts(); ws, we = week_range(0); ls, le = week_range(1)
        spent = sum_between(ws, we); last_spent = sum_between(ls, le); pct = (spent / budget * 100) if budget > 0 else 0
        lana, alayna = debts_totals(); high = (budget > 0 and (spent > budget or pct >= 90 or (last_spent > 0 and spent > last_spent * 1.15)))
        lines = [
            "👑 تقرير مصاريفي الأسبوعي",
            f"🕒 {full_12}",
            f"📅 الفترة: {ws} إلى {we}",
            f"💰 الميزانية: {fmt(budget)} {curr}",
            f"💸 المصروف: {fmt(spent)} {curr} ({pct:.0f}%)",
            f"📉 المتبقي: {fmt(budget - spent)} {curr}",
            "🔴 تنبيه: الميزانية مرتفعة!" if high else "🟢 التوازن ممتاز",
            f"💳 الديون: لنا {fmt(lana)} | علينا {fmt(alayna)} {curr}",
            "-" * 22,
        ]
        for cat in CATS: lines.append(f" • {cat}: {fmt(sum_cat(cat, ws, we))} {curr}")
        return "\n".join(lines), high

    def view_settings():
        th = TH()
        eb = inp("الميزانية الأسبوعية", get_s("budget", "300000"), kb=KB_NUM, width=320)
        ec = inp("رمز العملة", get_s("currency", "ل.س"), width=320)
        def save(e):
            try: float(eb.value)
            except Exception: return notify("⚠️ أدخل ميزانية رقمية")
            set_s("budget", eb.value.strip()); set_s("currency", (ec.value or "").strip() or "ل.س")
            notify("✅ تم حفظ الإعدادات"); render()
        rep_txt, high = build_report_txt()
        def send_rep(e): open_url("https://wa.me/?text=" + quote(rep_txt)); notify("📲 تم فتح واتساب")
        return ft.Column([
            ft.Text("⚙️ الإعدادات والتقرير الملكي", size=15, weight=FW_BOLD, color=th["txt"]),
            card(ft.Column([eb, ec, btn("💾 حفظ الإعدادات", save, size=12, pad_v=10)], spacing=8)),
            card(ft.Column([ft.Text("📩 تقرير الأسبوع الذكي", size=13, weight=FW_BOLD, color=th["txt"]), ft.Text(rep_txt, size=11, color=th["muted"], weight=FW_BOLD), btn("🟢 إرسال التقرير عبر واتساب", send_rep, bgcolor=th["primary"], size=12, pad_v=10)], spacing=7), border_color=th["red"] if high else th["green"]),
            btn("⬅️ رجوع للرئيسية", lambda e: switch_tab(0), bgcolor=th["soft"], color=th["txt"], size=11, pad_v=9),
        ], spacing=9)

    def switch_tab(idx):
        state["tab"] = idx; state["pay_debt_id"] = None; state["edit_purchase_id"] = None
        render()

    th = TH()
    mobile_frame = ft.Container(
        content=ft.Column([
            top_holder,
            ft.Container(content=body_col, expand=True, padding=pad_only(2, 2, 0, 0)),
            nav_holder,
        ], spacing=6, expand=True),
        width=405, height=750, bgcolor=th["bg"], border=border_all(4, th["shell"]), border_radius=radius_all(28), padding=9,
    )
    page.add(ft.Container(content=mobile_frame, alignment=ALIGN_CENTER, expand=True))
    render()

if __name__ == "__main__":
    ft.run(main) if hasattr(ft, "run") else ft.app(target=main)
