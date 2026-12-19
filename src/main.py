# -*- coding: utf-8 -*-
import flet as ft
import sqlite3, os
from datetime import datetime, timedelta
from urllib.parse import quote

DATA_DIR = os.getenv("FLET_APP_STORAGE_DATA", ".")
DB = os.path.join(DATA_DIR, "family.db")

# ألوان فخمة (أبيض + ذهبي) بصيغة HEX لضمان التوافق مع Flet 1.0+
BG = "#F7F8FA"
CARD = "#FFFFFF"
CARD2 = "#FCFAF2"
GOLD = "#C59B27"
GOLD_LIGHT = "#F5E6B8"
GOLD_DARK = "#8C6D14"
TXT = "#1E242B"
MUTED = "#6B7684"
RED = "#D64545"
GREEN = "#2F9E66"
BLUE = "#3B82F6"
WHITE = "#FFFFFF"

# توافق مع إصدارات Flet المختلفة (0.x و 1.x)
FW_BOLD = ft.FontWeight.BOLD if hasattr(ft, "FontWeight") else "bold"
ALIGN_CENTER = ft.Alignment.CENTER if hasattr(ft, "Alignment") else ft.alignment.center
KB_NUM = getattr(getattr(ft, "KeyboardType", object), "NUMBER", "NUMBER")

CATS = [
    ("خضرا", "#2F9E66"),
    ("منظفات", "#3B82F6"),
    ("أواعي", "#8B5CF6"),
    ("ألعاب", "#D97706"),
    ("عام/أخرى", "#C59B27"),
]

def make_border(width, color):
    if hasattr(ft, "Border"):
        return ft.Border.all(width, color)
    return ft.border.all(width, color)

def make_radius(r):
    if hasattr(ft, "BorderRadius"):
        return ft.BorderRadius.all(r)
    return r

def make_opt(val):
    if hasattr(ft, "DropdownOption"):
        return ft.DropdownOption(key=val, text=val)
    return ft.dropdown.Option(key=val, text=val)

def make_ring(value, size, stroke, color, bgcolor):
    try:
        return ft.ProgressRing(value=value, width=size, height=size, stroke_width=stroke, color=color, bgcolor=bgcolor)
    except TypeError:
        return ft.ProgressRing(value=value, width=size, height=size, stroke_width=stroke, bar_color=color, bgcolor=bgcolor)

def make_btn(text, on_click, bgcolor=GOLD, color=WHITE):
    btn_cls = getattr(ft, "ElevatedButton", getattr(ft, "FilledButton", ft.Button))
    return btn_cls(
        content=ft.Text(text, color=color, weight=FW_BOLD, size=13),
        on_click=on_click,
        bgcolor=bgcolor,
        color=color,
    )

def init_db():
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY, v TEXT);
    CREATE TABLE IF NOT EXISTS purchases(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        date TEXT, name TEXT, cat TEXT, price REAL, note TEXT
    );
    CREATE TABLE IF NOT EXISTS wishlist(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        date TEXT, name TEXT, cat TEXT, est_price REAL, status TEXT DEFAULT 'مطلوب'
    );
    CREATE TABLE IF NOT EXISTS debts(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        date TEXT, person TEXT, type TEXT, amount REAL, paid REAL DEFAULT 0,
        note TEXT, status TEXT DEFAULT 'غير مسدد'
    );
    """)
    if not c.execute("SELECT v FROM settings WHERE k='budget'").fetchone():
        c.execute("INSERT INTO settings VALUES('budget','300000')")
    if not c.execute("SELECT v FROM settings WHERE k='currency'").fetchone():
        c.execute("INSERT INTO settings VALUES('currency','ل.س')")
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
    end = start + timedelta(days=6)
    return start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d")

def sum_between(s, e):
    return q("SELECT COALESCE(SUM(price),0) FROM purchases WHERE date BETWEEN ? AND ?", (s, e), True)[0][0]

def sum_cat(cat, s, e):
    return q("SELECT COALESCE(SUM(price),0) FROM purchases WHERE cat=? AND date BETWEEN ? AND ?", (cat, s, e), True)[0][0]

def debts_totals():
    lana = q("SELECT COALESCE(SUM(amount-paid),0) FROM debts WHERE type='lana'", fetch=True)[0][0]
    alayna = q("SELECT COALESCE(SUM(amount-paid),0) FROM debts WHERE type='alayna'", fetch=True)[0][0]
    return lana, alayna

def fmt(v):
    try:
        return f"{float(v):,.0f}"
    except Exception:
        return str(v)

def notify(page, msg):
    sb = ft.SnackBar(content=ft.Text(msg, color=WHITE), bgcolor=GOLD_DARK)
    if hasattr(page, "open"):
        page.open(sb)
    else:
        page.snack_bar = sb
        sb.open = True
        page.update()

def open_dlg(page, dlg):
    if hasattr(page, "open"):
        page.open(dlg)
    else:
        page.dialog = dlg
        dlg.open = True
        page.update()

def close_dlg(page, dlg):
    if hasattr(page, "close"):
        page.close(dlg)
    else:
        dlg.open = False
        page.update()

def lux_box(content, border_color=GOLD, bgcolor=CARD, padding=12):
    return ft.Container(
        content=content,
        bgcolor=bgcolor,
        border=make_border(2, border_color),
        border_radius=make_radius(14),
        padding=padding,
    )

def main(page: ft.Page):
    page.title = "👑 مصاريف العائلة"
    page.bgcolor = BG
    try:
        page.rtl = True
    except Exception:
        pass
    try:
        page.text_direction = ft.TextDirection.RTL
    except Exception:
        pass
    init_db()

    def set_view(view):
        page.controls.clear()
        page.add(ft.Column([view], scroll=ft.ScrollMode.AUTO, expand=True))
        page.update()

    # ==================== الرئيسية ====================
    def home_view():
        budget = float(get_s("budget", "300000") or 0)
        curr = get_s("currency", "ل.س")
        ws, we = week_range(0)
        ls, le = week_range(1)
        spent = sum_between(ws, we)
        last_spent = sum_between(ls, le)
        remain = budget - spent
        pct = (spent / budget) if budget > 0 else 0

        today = datetime.now().date()
        start_d = datetime.strptime(ws, "%Y-%m-%d").date()
        elapsed = max(1, (today - start_d).days + 1)
        left = max(1, 7 - elapsed + 1)
        safe_daily = max(0, remain / left)

        cats_vals = [(c[0], sum_cat(c[0], ws, we)) for c in CATS]
        top_cat = max(cats_vals, key=lambda x: x[1])

        if budget > 0 and (spent > budget or pct >= 0.9):
            status_txt, status_col = "⚠️ تنبيه: الميزانية مرتفعة جداً!", RED
        elif budget > 0 and pct >= 0.7:
            status_txt, status_col = "الميزانية متوسطة - انتبه", GOLD_DARK
        else:
            status_txt, status_col = "✔ الميزانية متوازنة وطبيعية", GREEN

        ring_col = RED if pct >= 0.9 else (GOLD_DARK if pct >= 0.7 else GREEN)

        ring = ft.Stack(
            [
                make_ring(min(pct, 1.0), 110, 10, ring_col, "#EAEFF5"),
                ft.Container(
                    width=110, height=110, alignment=ALIGN_CENTER,
                    content=ft.Column(
                        [
                            ft.Text(f"{pct*100:.0f}%", size=18, weight=FW_BOLD, color=TXT),
                            ft.Text(f"{fmt(spent)}/{fmt(budget)}", size=9, color=MUTED),
                        ],
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        alignment=ft.MainAxisAlignment.CENTER,
                        spacing=0,
                    ),
                ),
            ],
            width=110, height=110,
        )

        summary = ft.Column(
            [
                ft.Text(f"💰 الميزانية: {fmt(budget)} {curr}", size=13, weight=FW_BOLD, color=GOLD_DARK),
                ft.Text(f"💸 المصروف: {fmt(spent)} {curr}", size=13, weight=FW_BOLD, color=RED if pct >= 0.9 else TXT),
                ft.Text(f"📉 المتبقي: {fmt(remain)} {curr}", size=13, weight=FW_BOLD, color=GREEN if remain >= 0 else RED),
                ft.Text(f"💡 الآمن يومياً: {fmt(safe_daily)} {curr}", size=12, color=BLUE, weight=FW_BOLD),
                ft.Text(f"📊 أكثر فئة: {top_cat[0]} ({fmt(top_cat[1])})", size=12, color=GOLD_DARK),
            ],
            spacing=5,
            horizontal_alignment=ft.CrossAxisAlignment.START,
            expand=True,
        )

        top_card = lux_box(
            ft.Column(
                [
                    lux_box(ft.Text(status_txt, color=status_col, weight=FW_BOLD, size=13), border_color=status_col, padding=8),
                    ft.Row([ring, summary], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, spacing=8),
                ],
                spacing=8,
            )
        )

        total_c = spent if spent > 0 else 1
        cat_cards = []
        for name, col in CATS:
            v = sum_cat(name, ws, we)
            cp = (v / total_c) if spent > 0 else 0
            cat_cards.append(
                lux_box(
                    ft.Column(
                        [
                            ft.Stack(
                                [
                                    make_ring(cp, 55, 7, col, "#EAEFF5"),
                                    ft.Container(
                                        width=55, height=55, alignment=ALIGN_CENTER,
                                        content=ft.Text(f"{cp*100:.0f}%", size=10, weight=FW_BOLD, color=TXT),
                                    ),
                                ],
                                width=55, height=55,
                            ),
                            ft.Text(name, size=10, weight=FW_BOLD, color=GOLD_DARK),
                            ft.Text(fmt(v), size=10, color=MUTED),
                        ],
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=2,
                    ),
                    padding=6,
                )
            )

        def quick_add(nm, cat, pr):
            q("INSERT INTO purchases(date,name,cat,price,note) VALUES(?,?,?,?,?)",
              (datetime.now().strftime("%Y-%m-%d"), nm, cat, pr, "إضافة سريعة"))
            notify(page, f"تم تسجيل {nm} بمبلغ {fmt(pr)} {curr}")
            set_view(home_view())

        quick_row = ft.Row(
            [
                make_btn("🍞 خبز", lambda e: quick_add("خبز", "عام/أخرى", 5000), bgcolor=CARD2, color=TXT),
                make_btn("🥛 حليب", lambda e: quick_add("حليب", "عام/أخرى", 8000), bgcolor=CARD2, color=TXT),
                make_btn("🥦 خضرا", lambda e: quick_add("خضرا", "خضرا", 10000), bgcolor=CARD2, color=TXT),
                make_btn("🧼 منظف", lambda e: quick_add("منظف", "منظفات", 12000), bgcolor=CARD2, color=TXT),
            ],
            wrap=True,
            alignment=ft.MainAxisAlignment.CENTER,
        )

        nav_btns = ft.Row(
            [
                make_btn("💸 المصاريف", lambda e: set_view(purchases_view()), bgcolor=GOLD, color=WHITE),
                make_btn("🛒 التسوق", lambda e: set_view(wishlist_view()), bgcolor=CARD, color=GOLD_DARK),
                make_btn("💳 الديون", lambda e: set_view(debts_view()), bgcolor=CARD, color=BLUE),
                make_btn("📩 تقرير الأسبوع", lambda e: set_view(weekly_view()), bgcolor=CARD, color=GOLD_DARK),
                make_btn("⚙️ الإعدادات", lambda e: set_view(settings_view()), bgcolor=CARD, color=GOLD_DARK),
            ],
            wrap=True,
            alignment=ft.MainAxisAlignment.CENTER,
        )

        return ft.Column(
            [
                ft.Text("👑 مصاريف العائلة", size=21, weight=FW_BOLD, color=GOLD_DARK),
                ft.Text(f"الأسبوع: {ws} إلى {we}", size=11, color=MUTED),
                top_card,
                ft.Text("✨ دوائر الفئات ✨", size=14, weight=FW_BOLD, color=GOLD_DARK),
                ft.Row(cat_cards, alignment=ft.MainAxisAlignment.SPACE_EVENLY, wrap=True),
                lux_box(ft.Column([ft.Text("⚡ إضافة سريعة", size=13, weight=FW_BOLD, color=GOLD_DARK), quick_row], spacing=6)),
                nav_btns,
            ],
            spacing=10,
        )

    # ==================== المصاريف ====================
    def purchases_view():
        curr = get_s("currency", "ل.س")
        en = ft.TextField(label="الغرض", text_size=13, border_color=GOLD, expand=True)
        ec = ft.Dropdown(
            label="الفئة",
            options=[make_opt(c[0]) for c in CATS],
            value=CATS[0][0],
            text_size=13,
            border_color=GOLD,
        )
        ep = ft.TextField(label="السعر", keyboard_type=KB_NUM, text_size=13, border_color=GOLD)
        em = ft.TextField(label="ملاحظة (اختياري)", text_size=13, border_color=GOLD, expand=True)

        def add_p(e):
            if not (en.value or "").strip():
                return notify(page, "اكتب اسم الغرض")
            try:
                pr = float(ep.value)
            except Exception:
                return notify(page, "أدخل سعراً صحيحاً")
            q("INSERT INTO purchases(date,name,cat,price,note) VALUES(?,?,?,?,?)",
              (datetime.now().strftime("%Y-%m-%d"), en.value.strip(), ec.value, pr, (em.value or "").strip()))
            notify(page, "تم حفظ المصروف")
            set_view(purchases_view())

        rows = q("SELECT id,date,name,cat,price,note FROM purchases ORDER BY id DESC LIMIT 100", fetch=True)
        tot = sum_between("1900-01-01", "2999-12-31")
        items = []
        for r in rows:
            def make_del(rid):
                def _del(e):
                    q("DELETE FROM purchases WHERE id=?", (rid,))
                    notify(page, "تم الحذف")
                    set_view(purchases_view())
                return _del

            items.append(
                lux_box(
                    ft.Row(
                        [
                            ft.Column(
                                [
                                    ft.Text(r[2], weight=FW_BOLD, size=14, color=TXT),
                                    ft.Text(f"{r[3]} | {r[1]} | {r[5] or ''}", size=11, color=MUTED),
                                ],
                                expand=True,
                            ),
                            ft.Text(f"{fmt(r[4])} {curr}", weight=FW_BOLD, size=14, color=GOLD_DARK),
                            ft.TextButton("🗑️", on_click=make_del(r[0])),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    padding=10,
                )
            )

        return ft.Column(
            [
                ft.Row(
                    [
                        ft.TextButton("⬅️ رجوع", on_click=lambda e: set_view(home_view())),
                        ft.Text("💸 شو اشتريت (المصاريف)", size=18, weight=FW_BOLD, color=GOLD_DARK),
                    ]
                ),
                lux_box(
                    ft.Column(
                        [
                            ft.Row([en, ep]),
                            ft.Row([ec, em]),
                            make_btn("➕ حفظ المصروف", add_p, bgcolor=GOLD, color=WHITE),
                        ],
                        spacing=8,
                    )
                ),
                ft.Text(f"المجموع الكلي: {fmt(tot)} {curr}", size=14, weight=FW_BOLD, color=GOLD_DARK),
                ft.Column(items, spacing=8),
            ],
            spacing=10,
        )

    # ==================== قائمة التسوق ====================
    def wishlist_view():
        curr = get_s("currency", "ل.س")
        en = ft.TextField(label="الغرض المطلوب", text_size=13, border_color=GOLD, expand=True)
        ec = ft.Dropdown(
            label="الفئة",
            options=[make_opt(c[0]) for c in CATS],
            value=CATS[0][0],
            text_size=13,
            border_color=GOLD,
        )
        ep = ft.TextField(label="السعر المتوقع", keyboard_type=KB_NUM, text_size=13, border_color=GOLD)

        def add_w(e):
            if not (en.value or "").strip():
                return notify(page, "اكتب اسم الغرض")
            try:
                pr = float(ep.value or 0)
            except Exception:
                pr = 0
            q("INSERT INTO wishlist(date,name,cat,est_price,status) VALUES(?,?,?,?,'مطلوب')",
              (datetime.now().strftime("%Y-%m-%d"), en.value.strip(), ec.value, pr))
            notify(page, "تمت الإضافة لقائمة التسوق")
            set_view(wishlist_view())

        rows = q("SELECT id,date,name,cat,est_price,status FROM wishlist ORDER BY id DESC", fetch=True)
        items = []
        for r in rows:
            def make_bought(rid, nm, cat, pr):
                def _b(e):
                    q("INSERT INTO purchases(date,name,cat,price,note) VALUES(?,?,?,?,?)",
                      (datetime.now().strftime("%Y-%m-%d"), nm, cat, pr, "تم شراؤه من القائمة"))
                    q("UPDATE wishlist SET status='تم الشراء' WHERE id=?", (rid,))
                    notify(page, f"تم تحويل {nm} إلى مصروف")
                    set_view(wishlist_view())
                return _b

            items.append(
                lux_box(
                    ft.Row(
                        [
                            ft.Column(
                                [
                                    ft.Text(r[2], weight=FW_BOLD, size=14, color=TXT),
                                    ft.Text(f"{r[3]} | متوقع: {fmt(r[4])} {curr} | {r[5]}", size=11, color=MUTED),
                                ],
                                expand=True,
                            ),
                            make_btn("✔ تم", make_bought(r[0], r[2], r[3], r[4]), bgcolor=GREEN, color=WHITE),
                        ]
                    ),
                    padding=10,
                )
            )

        return ft.Column(
            [
                ft.Row(
                    [
                        ft.TextButton("⬅️ رجوع", on_click=lambda e: set_view(home_view())),
                        ft.Text("🛒 شو بدي أشتري", size=18, weight=FW_BOLD, color=GOLD_DARK),
                    ]
                ),
                lux_box(
                    ft.Column(
                        [
                            en,
                            ft.Row([ec, ep]),
                            make_btn("➕ إضافة للقائمة", add_w, bgcolor=GOLD, color=WHITE),
                        ],
                        spacing=8,
                    )
                ),
                ft.Column(items, spacing=8),
            ],
            spacing=10,
        )

    # ==================== الديون ====================
    def debts_view():
        curr = get_s("currency", "ل.س")
        lana, alayna = debts_totals()
        eperson = ft.TextField(label="الاسم / الجهة", text_size=13, border_color=GOLD, expand=True)
        etype = ft.Dropdown(
            label="النوع",
            options=[make_opt("متدينين منا (لنا)"), make_opt("نحنا متدينين (علينا)")],
            value="متدينين منا (لنا)",
            text_size=13,
            border_color=GOLD,
        )
        eamt = ft.TextField(label="المبلغ", keyboard_type=KB_NUM, text_size=13, border_color=GOLD)
        epaid = ft.TextField(label="المدفوع", value="0", keyboard_type=KB_NUM, text_size=13, border_color=GOLD)

        def add_d(e):
            if not (eperson.value or "").strip():
                return notify(page, "أدخل الاسم")
            try:
                amt = float(eamt.value)
                paid = float(epaid.value or 0)
            except Exception:
                return notify(page, "أدخل مبالغ صحيحة")
            tp = "lana" if "لنا" in etype.value else "alayna"
            st = "مسدد" if paid >= amt else ("جزئي" if paid > 0 else "غير مسدد")
            q("INSERT INTO debts(date,person,type,amount,paid,note,status) VALUES(?,?,?,?,?,'',?)",
              (datetime.now().strftime("%Y-%m-%d"), eperson.value.strip(), tp, amt, paid, st))
            notify(page, "تمت إضافة الدين")
            set_view(debts_view())

        rows = q("SELECT id,date,person,type,amount,paid,status FROM debts ORDER BY id DESC", fetch=True)
        items = []
        for r in rows:
            rem = r[4] - r[5]
            tlabel = "لنا" if r[3] == "lana" else "علينا"

            def make_pay(rid, amt, paid_old):
                def _pay(e):
                    pay_input = ft.TextField(label="إجمالي المدفوع الآن", value=str(paid_old), keyboard_type=KB_NUM)
                    def do_save(ev):
                        try:
                            val = float(pay_input.value)
                        except Exception:
                            return
                        st = "مسدد" if val >= amt else ("جزئي" if val > 0 else "غير مسدد")
                        q("UPDATE debts SET paid=?, status=? WHERE id=?", (val, st, rid))
                        close_dlg(page, dlg)
                        notify(page, "تم تحديث الدفع")
                        set_view(debts_view())
                    dlg = ft.AlertDialog(
                        title=ft.Text("تسديد دين"),
                        content=pay_input,
                        actions=[
                            ft.TextButton("حفظ", on_click=do_save),
                            ft.TextButton("إلغاء", on_click=lambda ev: close_dlg(page, dlg)),
                        ],
                    )
                    open_dlg(page, dlg)
                return _pay

            def make_wa(person, rem_v):
                def _wa(e):
                    msg = f"مرحباً {person}، تذكير بخصوص المبلغ المتبقي {fmt(rem_v)} {curr}. شكراً لك!"
                    page.launch_url("https://wa.me/?text=" + quote(msg))
                return _wa

            items.append(
                lux_box(
                    ft.Column(
                        [
                            ft.Row(
                                [
                                    ft.Column(
                                        [
                                            ft.Text(f"{r[2]} ({tlabel})", weight=FW_BOLD, size=14, color=TXT),
                                            ft.Text(f"الكلي: {fmt(r[4])} | المدفوع: {fmt(r[5])} | المتبقي: {fmt(rem)} {curr}", size=11, color=MUTED),
                                        ],
                                        expand=True,
                                    ),
                                    ft.Text(r[6], size=11, weight=FW_BOLD, color=GREEN if r[6] == "مسدد" else RED),
                                ]
                            ),
                            ft.Row(
                                [
                                    make_btn("💵 تسديد", make_pay(r[0], r[4], r[5]), bgcolor=GREEN, color=WHITE),
                                    make_btn("📲 تذكير واتساب", make_wa(r[2], rem), bgcolor=BLUE, color=WHITE),
                                ],
                                alignment=ft.MainAxisAlignment.END,
                            ),
                        ],
                        spacing=6,
                    ),
                    padding=10,
                )
            )

        return ft.Column(
            [
                ft.Row(
                    [
                        ft.TextButton("⬅️ رجوع", on_click=lambda e: set_view(home_view())),
                        ft.Text("💳 الديون (لنا / علينا)", size=18, weight=FW_BOLD, color=GOLD_DARK),
                    ]
                ),
                ft.Row(
                    [
                        lux_box(ft.Column([ft.Text("🟢 لنا", size=12, color=MUTED), ft.Text(f"{fmt(lana)} {curr}", weight=FW_BOLD, color=GREEN)])),
                        lux_box(ft.Column([ft.Text("🔴 علينا", size=12, color=MUTED), ft.Text(f"{fmt(alayna)} {curr}", weight=FW_BOLD, color=RED)])),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_EVENLY,
                ),
                lux_box(
                    ft.Column(
                        [
                            eperson,
                            ft.Row([etype, eamt]),
                            epaid,
                            make_btn("➕ إضافة دين", add_d, bgcolor=GOLD, color=WHITE),
                        ],
                        spacing=8,
                    )
                ),
                ft.Column(items, spacing=8),
            ],
            spacing=10,
        )

    # ==================== تقرير الأسبوع ====================
    def weekly_view():
        budget = float(get_s("budget", "300000") or 0)
        curr = get_s("currency", "ل.س")
        ws, we = week_range(0)
        ls, le = week_range(1)
        spent = sum_between(ws, we)
        last_spent = sum_between(ls, le)
        pct = (spent / budget * 100.0) if budget > 0 else 0
        lana, alayna = debts_totals()
        high = (budget > 0 and (spent > budget or pct >= 90 or (last_spent > 0 and spent > last_spent * 1.15)))

        lines = [
            "📊 تقرير مصاريف العائلة الأسبوعي",
            f"📅 الفترة: {ws} إلى {we}",
            f"💰 الميزانية: {fmt(budget)} {curr}",
            f"💸 المصروف: {fmt(spent)} {curr} ({pct:.0f}%)",
            f"📉 المتبقي: {fmt(budget - spent)} {curr}",
            "🔴 تنبيه: الميزانية مرتفعة هذا الأسبوع!" if high else "🟢 التوازن جيد",
            f"💳 الديون: لنا {fmt(lana)} | علينا {fmt(alayna)} {curr}",
            "-" * 30,
        ]
        for cat, _ in CATS:
            lines.append(f" • {cat}: {fmt(sum_cat(cat, ws, we))} {curr}")
        txt = "\n".join(lines)

        def send_wa(e):
            page.launch_url("https://wa.me/?text=" + quote(txt))

        return ft.Column(
            [
                ft.Row(
                    [
                        ft.TextButton("⬅️ رجوع", on_click=lambda e: set_view(home_view())),
                        ft.Text("📩 تقرير الأسبوع", size=18, weight=FW_BOLD, color=GOLD_DARK),
                    ]
                ),
                lux_box(ft.Text(txt, size=13, color=TXT), border_color=RED if high else GREEN),
                ft.Row(
                    [make_btn("🟢 إرسال عبر واتساب", send_wa, bgcolor=GREEN, color=WHITE)],
                    alignment=ft.MainAxisAlignment.CENTER,
                ),
            ],
            spacing=10,
        )

    # ==================== الإعدادات ====================
    def settings_view():
        eb = ft.TextField(label="الميزانية الأسبوعية", value=get_s("budget", "300000"), keyboard_type=KB_NUM, border_color=GOLD)
        ec = ft.TextField(label="رمز العملة", value=get_s("currency", "ل.س"), border_color=GOLD)

        def save(e):
            try:
                float(eb.value)
            except Exception:
                return notify(page, "أدخل ميزانية رقمية")
            set_s("budget", eb.value.strip())
            set_s("currency", (ec.value or "").strip() or "ل.س")
            notify(page, "تم حفظ الإعدادات")
            set_view(home_view())

        return ft.Column(
            [
                ft.Row(
                    [
                        ft.TextButton("⬅️ رجوع", on_click=lambda e: set_view(home_view())),
                        ft.Text("⚙️ الإعدادات", size=18, weight=FW_BOLD, color=GOLD_DARK),
                    ]
                ),
                lux_box(
                    ft.Column(
                        [
                            eb,
                            ec,
                            make_btn("💾 حفظ الإعدادات", save, bgcolor=GOLD, color=WHITE),
                        ],
                        spacing=10,
                    )
                ),
            ],
            spacing=10,
        )

    set_view(home_view())

if __name__ == "__main__":
    if hasattr(ft, "run"):
        ft.run(main)
    else:
        ft.app(target=main)
