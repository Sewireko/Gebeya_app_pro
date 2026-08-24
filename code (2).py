import sqlite3
import csv
from datetime import datetime

# KivyMD UI Imports
from kivymd.app import MDApp
from kivymd.uix.screen import MDScreen
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.card import MDCard
from kivymd.uix.label import MDLabel
from kivymd.uix.textfield import MDTextField
from kivymd.uix.button import MDRaisedButton
from kivymd.uix.toolbar import MDTopAppBar
from kivymd.uix.tab import MDTabsBase, MDTabs
from kivymd.uix.floatlayout import MDFloatLayout
from kivymd.uix.scrollview import MDScrollView
from kivymd.uix.list import MDList
from kivy.metrics import dp

# ==============================================================================
# DATABASE ENGINE (Offline SQLite Trade Ledger)
# ==============================================================================
DB_NAME = "gebeya_trade.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    # Sales Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS daily_sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name TEXT,
            sale_amount REAL,
            cost_amount REAL,
            net_profit REAL,
            entry_date TEXT
        )
    ''')
    # Credit Ledger Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS customer_credit (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT,
            phone TEXT,
            credit_amount REAL,
            status TEXT,
            entry_date TEXT
        )
    ''')
    conn.commit()
    conn.close()

init_db()

# ==============================================================================
# UI TAB CLASS
# ==============================================================================
class Tab(MDFloatLayout, MDTabsBase):
    pass

class GebeyaProApp(MDApp):
    def build(self):
        self.theme_cls.primary_palette = "Green"
        self.theme_cls.primary_hue = "800"
        self.theme_cls.accent_palette = "Amber"
        self.theme_cls.theme_style = "Light"

        screen = MDScreen()
        main_layout = MDBoxLayout(orientation="vertical")

        # Header Toolbar
        self.toolbar = MDTopAppBar(
            title="ገበያ-Pro: የእብናት ንግድና ገቢዎች መዝገብ",
            elevation=4,
            pos_hint={"top": 1}
        )
        main_layout.add_widget(self.toolbar)

        self.tabs = MDTabs()
        
        # Tab 1: Sales & Net Profit
        self.tab_sales = Tab(title="💰 ሽያጭና ትርፍ")
        self.build_sales_ui()
        self.tabs.add_widget(self.tab_sales)

        # Tab 2: Customer Credit Ledger
        self.tab_credit = Tab(title="📖 የብድር መዝገብ")
        self.build_credit_ui()
        self.tabs.add_widget(self.tab_credit)

        # Tab 3: Tax Summary
        self.tab_tax = Tab(title="📊 የገቢዎች የግብር ደረጃ")
        self.build_tax_ui()
        self.tabs.add_widget(self.tab_tax)

        main_layout.add_widget(self.tabs)
        screen.add_widget(main_layout)

        return screen

    # --------------------------------------------------------------------------
    # TAB 1: SALES & NET PROFIT ENGINE
    # --------------------------------------------------------------------------
    def build_sales_ui(self):
        scroll = MDScrollView()
        layout = MDBoxLayout(orientation="vertical", padding=dp(15), spacing=dp(10), size_hint_y=None)
        layout.bind(minimum_height=layout.setter('height'))

        self.in_item = MDTextField(hint_text="የዕቃው/ምርቱ ስም (Item Name)", mode="rectangle", icon_left="cart")
        self.in_sale = MDTextField(hint_text="የተሸጠበት ዋጋ (Sale Amount ETB)", mode="rectangle", text="1500", icon_left="cash-plus")
        self.in_cost = MDTextField(hint_text="የግዥ/የወጪ ዋጋ (Cost ETB)", mode="rectangle", text="1100", icon_left="cash-minus")

        self.card_profit = MDCard(
            orientation="vertical", padding=dp(12), spacing=dp(4),
            size_hint_y=None, height=dp(80), elevation=2, md_bg_color=(0.94, 0.98, 0.94, 1)
        )
        self.lbl_profit = MDLabel(text="የዕለቱ ነጠላ ትርፍ: 400.00 ETB", font_style="H6", bold=True, theme_text_color="Custom", text_color=(0.1, 0.5, 0.2, 1))
        self.card_profit.add_widget(self.lbl_profit)

        btn_save = MDRaisedButton(
            text="💾 የዕለቱን ሽያጭና ትርፍ መዝግብ",
            size_hint_x=1, height=dp(48),
            md_bg_color=(0.12, 0.45, 0.25, 1),
            on_release=self.save_sale
        )

        self.sales_list = MDList(spacing=dp(5))

        layout.add_widget(self.in_item)
        layout.add_widget(self.in_sale)
        layout.add_widget(self.in_cost)
        layout.add_widget(self.card_profit)
        layout.add_widget(btn_save)
        layout.add_widget(self.sales_list)

        scroll.add_widget(layout)
        self.tab_sales.add_widget(scroll)
        self.load_sales_history()

    def save_sale(self, instance):
        item = self.in_item.text.strip()
        try:
            sale = float(self.in_sale.text.strip())
            cost = float(self.in_cost.text.strip())
        except ValueError:
            self.toolbar.title = "❌ ስህተት: እባክዎን ቁጥር ያስገቡ!"
            return

        profit = sale - cost
        date_str = datetime.now().strftime("%Y-%m-%d %H:%M")

        if item:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO daily_sales (item_name, sale_amount, cost_amount, net_profit, entry_date)
                VALUES (?, ?, ?, ?, ?)
            ''', (item, sale, cost, profit, date_str))
            conn.commit()
            conn.close()

            self.lbl_profit.text = f"የዕለቱ ነጠላ ትርፍ: {profit:,.2f} ETB"
            self.toolbar.title = f"✅ የ{item} ሽያጭ ተመዝግቧል!"
            self.in_item.text = ""
            self.load_sales_history()
            self.update_tax_summary()

    def load_sales_history(self):
        self.sales_list.clear_widgets()
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute("SELECT item_name, sale_amount, net_profit, entry_date FROM daily_sales ORDER BY id DESC LIMIT 5")
        for rec in cursor.fetchall():
            item, sale, profit, dt = rec
            card = MDCard(orientation="vertical", padding=dp(8), spacing=dp(2), size_hint_y=None, height=dp(60), elevation=1)
            card.add_widget(MDLabel(text=f"🛒 {item} — ሽያጭ: {sale:,.2f} ETB", bold=True))
            card.add_widget(MDLabel(text=f"📈 ትርፍ: {profit:,.2f} ETB | {dt}", font_style="Caption", theme_text_color="Secondary"))
            self.sales_list.add_widget(card)
        conn.close()

    # --------------------------------------------------------------------------
    # TAB 2: CUSTOMER CREDIT LEDGER
    # --------------------------------------------------------------------------
    def build_credit_ui(self):
        scroll = MDScrollView()
        layout = MDBoxLayout(orientation="vertical", padding=dp(15), spacing=dp(10), size_hint_y=None)
        layout.bind(minimum_height=layout.setter('height'))

        self.in_cred_name = MDTextField(hint_text="የተበዳሪው ሙሉ ስም (Name)", mode="rectangle", icon_left="account-clock")
        self.in_cred_phone = MDTextField(hint_text="ስልክ ቁጥር (Phone)", mode="rectangle", text="09", icon_left="phone")
        self.in_cred_amount = MDTextField(hint_text="የብድር መጠን (Amount ETB)", mode="rectangle", text="500", icon_left="cash-remove")

        btn_save_cred = MDRaisedButton(
            text="📖 ብድሩን መዝግብ",
            size_hint_x=1, height=dp(48),
            md_bg_color=(0.8, 0.4, 0.1, 1),
            on_release=self.save_credit
        )

        self.credit_list = MDList(spacing=dp(5))

        layout.add_widget(self.in_cred_name)
        layout.add_widget(self.in_cred_phone)
        layout.add_widget(self.in_cred_amount)
        layout.add_widget(btn_save_cred)
        layout.add_widget(self.credit_list)

        scroll.add_widget(layout)
        self.tab_credit.add_widget(scroll)
        self.load_credit_history()

    def save_credit(self, instance):
        name = self.in_cred_name.text.strip()
        phone = self.in_cred_phone.text.strip()
        try:
            amount = float(self.in_cred_amount.text.strip())
        except ValueError:
            return

        date_str = datetime.now().strftime("%Y-%m-%d")

        if name:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO customer_credit (customer_name, phone, credit_amount, status, entry_date)
                VALUES (?, ?, ?, 'Unpaid', ?)
            ''', (name, phone, amount, date_str))
            conn.commit()
            conn.close()

            self.toolbar.title = f"✅ የ{name} ብድር ተመዝግቧል!"
            self.in_cred_name.text = ""
            self.load_credit_history()

    def load_credit_history(self):
        self.credit_list.clear_widgets()
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute("SELECT customer_name, phone, credit_amount, entry_date FROM customer_credit WHERE status='Unpaid' ORDER BY id DESC")
        for rec in cursor.fetchall():
            name, phone, amt, dt = rec
            card = MDCard(orientation="vertical", padding=dp(8), spacing=dp(2), size_hint_y=None, height=dp(60), elevation=1, md_bg_color=(1, 0.95, 0.95, 1))
            card.add_widget(MDLabel(text=f"👤 {name} ({phone})", bold=True))
            card.add_widget(MDLabel(text=f"🔴 ያልተከፈለ ብድር: {amt:,.2f} ETB | {dt}", font_style="Caption", theme_text_color="Custom", text_color=(0.8, 0.2, 0.2, 1)))
            self.credit_list.add_widget(card)
        conn.close()

    # --------------------------------------------------------------------------
    # TAB 3: TAX SUMMARY
    # --------------------------------------------------------------------------
    def build_tax_ui(self):
        scroll = MDScrollView()
        layout = MDBoxLayout(orientation="vertical", padding=dp(15), spacing=dp(10), size_hint_y=None)
        layout.bind(minimum_height=layout.setter('height'))

        self.card_tax = MDCard(orientation="vertical", padding=dp(15), spacing=dp(6), size_hint_y=None, height=dp(160), elevation=2, md_bg_color=(0.95, 0.96, 0.98, 1))
        self.lbl_sales = MDLabel(text="ጠቅላላ ሽያጭ: 0.00 ETB", bold=True)
        self.lbl_profit_tot = MDLabel(text="ጠቅላላ ትርፍ: 0.00 ETB", bold=True, theme_text_color="Custom", text_color=(0.1, 0.5, 0.2, 1))
        self.lbl_cat = MDLabel(text="የግብር ደረጃ: ደረጃ 'ሐ'", font_style="Subtitle1", bold=True, theme_text_color="Custom", text_color=(0.2, 0.4, 0.8, 1))
        self.lbl_est_tax = MDLabel(text="ግምታዊ የሥራ ግብር: 0.00 ETB", font_style="Body2", theme_text_color="Secondary")

        self.card_tax.add_widget(self.lbl_sales)
        self.card_tax.add_widget(self.lbl_profit_tot)
        self.card_tax.add_widget(self.lbl_cat)
        self.card_tax.add_widget(self.lbl_est_tax)

        btn_refresh = MDRaisedButton(
            text="🔄 የግብር መረጃ አዝምን",
            size_hint_x=1, height=dp(48),
            md_bg_color=(0.2, 0.4, 0.7, 1),
            on_release=lambda x: self.update_tax_summary()
        )

        layout.add_widget(self.card_tax)
        layout.add_widget(btn_refresh)

        scroll.add_widget(layout)
        self.tab_tax.add_widget(scroll)
        self.update_tax_summary()

    def update_tax_summary(self):
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute("SELECT SUM(sale_amount), SUM(net_profit) FROM daily_sales")
        res = cursor.fetchone()
        conn.close()

        total_sales = res[0] if res[0] else 0.0
        total_profit = res[1] if res[1] else 0.0

        annual = total_sales * 12
        if annual < 500000:
            cat = "ደረጃ 'ሐ' (Category C)"
            est_tax = total_profit * 0.10
        elif annual <= 1000000:
            cat = "ደረጃ 'በ' (Category B)"
            est_tax = total_profit * 0.15
        else:
            cat = "ደረጃ 'ሀ' (Category A)"
            est_tax = total_profit * 0.25

        self.lbl_sales.text = f"ጠቅላላ ሽያጭ: {total_sales:,.2f} ETB"
        self.lbl_profit_tot.text = f"ጠቅላላ ትርፍ: {total_profit:,.2f} ETB"
        self.lbl_cat.text = f"የግብር ደረጃ: {cat}"
        self.lbl_est_tax.text = f"ግምታዊ የሥራ ግብር: {est_tax:,.2f} ETB"

if __name__ == "__main__":
    GebeyaProApp().run()