import os, sqlite3, csv
from datetime import datetime
from kivy.app import App
from kivy.lang import Builder
from kivy.properties import StringProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.utils import platform

DB = "estera.db"

KV = r"""
<Root>:
    orientation: "vertical"
    padding: "12dp"
    spacing: "8dp"
    canvas.before:
        Color:
            rgba: (0.035, 0.045, 0.08, 1)
        Rectangle:
            pos: self.pos
            size: self.size
    Label:
        text: "Estera PSN UAE"
        font_size: "25sp"
        bold: True
        size_hint_y: None
        height: "48dp"
        color: (0.4, 0.8, 1, 1)
    Label:
        text: root.msg
        size_hint_y: None
        height: "30dp"
        color: (0.8, 0.85, 0.95, 1)
    TextInput:
        id: search
        hint_text: "بحث / Search: اسم البطاقة أو الكود"
        multiline: False
        size_hint_y: None
        height: "46dp"
        on_text: root.refresh_list(self.text)
    BoxLayout:
        size_hint_y: None
        height: "46dp"
        spacing: "6dp"
        TextInput:
            id: name
            hint_text: "اسم البطاقة / Card name"
            multiline: False
        TextInput:
            id: value
            hint_text: "القيمة AED"
            multiline: False
            input_filter: "int"
    TextInput:
        id: code
        hint_text: "كود البطاقة / Voucher code"
        multiline: False
        size_hint_y: None
        height: "46dp"
    BoxLayout:
        size_hint_y: None
        height: "46dp"
        spacing: "6dp"
        Button:
            text: "إضافة / Add"
            on_release: root.add_card()
        Button:
            text: "تصدير CSV"
            on_release: root.export_csv()
    ScrollView:
        do_scroll_x: False
        GridLayout:
            id: cards
            cols: 1
            spacing: "6dp"
            size_hint_y: None
            height: self.minimum_height
    Label:
        text: "تُحفظ البيانات على هذا الجهاز. لا تشارك أكواد البطاقات مع الآخرين."
        size_hint_y: None
        height: "34dp"
        font_size: "11sp"
        color: (0.7, 0.72, 0.78, 1)
"""

class Root(BoxLayout):
    msg = StringProperty("إدارة بطاقات PlayStation UAE | Manage your cards")

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.db = sqlite3.connect(DB)
        self.db.execute("""CREATE TABLE IF NOT EXISTS cards
            (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, value INTEGER,
             code TEXT UNIQUE, created TEXT)""")
        self.db.commit()

    def add_card(self):
        name = self.ids.name.text.strip()
        value = self.ids.value.text.strip()
        code = self.ids.code.text.strip()
        if not name or not value or not code:
            self.msg = "أكمل اسم البطاقة والقيمة والكود أولاً."
            return
        try:
            self.db.execute("INSERT INTO cards(name,value,code,created) VALUES(?,?,?,?)",
                            (name, int(value), code, datetime.now().isoformat(timespec="seconds")))
            self.db.commit()
            self.ids.name.text = ""
            self.ids.value.text = ""
            self.ids.code.text = ""
            self.msg = "تمت إضافة البطاقة بنجاح."
            self.refresh_list("")
        except sqlite3.IntegrityError:
            self.msg = "هذا الكود موجود مسبقاً."

    def refresh_list(self, query=""):
        box = self.ids.cards
        box.clear_widgets()
        from kivy.uix.label import Label
        q = "%" + query.strip() + "%"
        rows = self.db.execute(
            "SELECT id,name,value,code FROM cards WHERE name LIKE ? OR code LIKE ? ORDER BY value DESC",
            (q, q)).fetchall()
        for card_id, name, value, code in rows:
            row = BoxLayout(size_hint_y=None, height="58dp", spacing="6dp")
            label = Label(text=f"{name}  |  {value} AED\\n{code}", halign="left", valign="middle")
            label.bind(size=lambda inst, val: setattr(inst, "text_size", val))
            from kivy.uix.button import Button
            delete = Button(text="حذف", size_hint_x=None, width="72dp")
            delete.bind(on_release=lambda btn, cid=card_id: self.delete_card(cid))
            row.add_widget(label)
            row.add_widget(delete)
            box.add_widget(row)
        if not rows:
            box.add_widget(Label(text="لا توجد بطاقات بعد / No cards yet",
                                 size_hint_y=None, height="45dp"))

    def delete_card(self, card_id):
        self.db.execute("DELETE FROM cards WHERE id=?", (card_id,))
        self.db.commit()
        self.msg = "تم حذف البطاقة."
        self.refresh_list(self.ids.search.text)

    def export_csv(self):
        path = os.path.join(App.get_running_app().user_data_dir, "estera_cards.csv")
        rows = self.db.execute("SELECT name,value,code,created FROM cards ORDER BY value DESC").fetchall()
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(["Name", "Value AED", "Code", "Created"])
            writer.writerows(rows)
        self.msg = "تم حفظ ملف CSV داخل مجلد بيانات التطبيق: " + path

class EsteraApp(App):
    def build(self):
        Builder.load_string(KV)
        root = Root()
        root.refresh_list("")
        return root

if __name__ == "__main__":
    EsteraApp().run()
