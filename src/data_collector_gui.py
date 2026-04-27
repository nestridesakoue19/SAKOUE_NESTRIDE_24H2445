"""
Interface Graphique Professionnelle - E-Commerce Intelligence Dashboard
Utilise GTK 3 + Matplotlib intégré

Architecture:
  - ProfessionalGUI : Fenêtre principale, orchestration
  - Sidebar         : Navigation gauche
  - Stack           : Zone de contenu (Dashboard / Plots)
  - DataLayer       : DataCollector + DataAnalyzer (data_collector.py)
"""

import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, Gdk, Pango

import matplotlib
matplotlib.use('GTK3Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_gtk3agg import FigureCanvasGTK3Agg as FigureCanvas

import logging
from data_collector import DataCollector, DataAnalyzer

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
#  CSS
# ─────────────────────────────────────────────────────────────────────────────
APP_CSS = b"""
    window {
        background-color: #f4f6f9;
    }
    .sidebar {
        background-color: #1a2332;
        border-right: 1px solid #0f1923;
    }
    .sidebar row {
        padding: 14px 20px;
        border-bottom: 1px solid #243447;
        color: #b0bec5;
        font-size: 14px;
    }
    .sidebar row:hover {
        background-color: #243447;
        color: #ffffff;
    }
    .sidebar row:selected,
    .sidebar row:selected:hover {
        background-color: #2980b9;
        color: #ffffff;
    }
    .app-logo {
        background-color: #1a2332;
        color: #3498db;
        padding: 20px;
        font-size: 16px;
        font-weight: bold;
        border-bottom: 2px solid #2980b9;
    }
    .section-title {
        font-size: 22px;
        font-weight: bold;
        color: #2c3e50;
    }
    .stat-card {
        background-color: #ffffff;
        border-radius: 10px;
        padding: 18px;
        margin: 8px;
    }
    .stat-card-label {
        color: #7f8c8d;
        font-size: 13px;
    }
    .stat-card-value {
        color: #2c3e50;
        font-size: 30px;
        font-weight: bold;
    }
    .stat-card-accent {
        color: #2980b9;
        font-size: 30px;
        font-weight: bold;
    }
    .product-row {
        background-color: #ffffff;
        border-radius: 6px;
        padding: 12px 18px;
        margin: 4px 0px;
        border-left: 4px solid #3498db;
    }
    .product-name {
        color: #2c3e50;
        font-size: 13px;
    }
    .product-badge {
        color: #2980b9;
        font-size: 13px;
        font-weight: bold;
    }
    .empty-state {
        color: #7f8c8d;
        font-size: 16px;
    }
    .plot-area {
        background-color: #ffffff;
        border-radius: 10px;
    }
"""

# ─────────────────────────────────────────────────────────────────────────────
#  ProfessionalGUI
# ─────────────────────────────────────────────────────────────────────────────
class ProfessionalGUI(Gtk.Window):

    NAV_ITEMS = [
        ("📊  Dashboard",       "dashboard"),
        ("📈  Analyse des Prix", "price"),
        ("⭐  Notes & Avis",     "rating"),
        ("🔗  Corrélations",     "corr"),
    ]

    def __init__(self):
        super().__init__(title="E-Commerce Intelligence")
        self.set_default_size(1200, 760)
        self.set_border_width(0)

        # Data layer
        self.collector = DataCollector()
        self.analyzer  = DataAnalyzer()

        self._apply_css()
        self._build_header()
        self._build_layout()

        self.connect("destroy", Gtk.main_quit)
        self.show_all()

        # Select first nav item
        self.sidebar.select_row(self.sidebar.get_row_at_index(0))
        self._show_dashboard()

    # ── CSS ──────────────────────────────────────────────────────────────────
    def _apply_css(self):
        provider = Gtk.CssProvider()
        provider.load_from_data(APP_CSS)
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(),
            provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )

    # ── Header ───────────────────────────────────────────────────────────────
    def _build_header(self):
        hb = Gtk.HeaderBar()
        hb.set_show_close_button(True)
        hb.props.title    = "E-Commerce Intelligence"
        hb.props.subtitle = "Tableau de bord analytique"
        self.set_titlebar(hb)

        # Collect button
        btn_collect = Gtk.Button()
        btn_collect.add(
            Gtk.Image.new_from_icon_name("view-refresh-symbolic", Gtk.IconSize.BUTTON)
        )
        btn_collect.set_tooltip_text("Collecter de nouvelles données")
        btn_collect.connect("clicked", self._on_collect)
        hb.pack_start(btn_collect)

        # Export CSV button
        btn_csv = Gtk.Button()
        btn_csv.add(
            Gtk.Image.new_from_icon_name("document-save-symbolic", Gtk.IconSize.BUTTON)
        )
        btn_csv.set_tooltip_text("Exporter les données en CSV")
        btn_csv.connect("clicked", self._on_export_csv)
        hb.pack_end(btn_csv)

        # Report button
        btn_report = Gtk.Button()
        btn_report.add(
            Gtk.Image.new_from_icon_name("document-new-symbolic", Gtk.IconSize.BUTTON)
        )
        btn_report.set_tooltip_text("Générer le rapport texte")
        btn_report.connect("clicked", self._on_generate_report)
        hb.pack_end(btn_report)

    # ── Layout ───────────────────────────────────────────────────────────────
    def _build_layout(self):
        root = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        self.add(root)

        # ── Sidebar
        sidebar_wrapper = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        sidebar_wrapper.get_style_context().add_class("sidebar")

        logo_lbl = Gtk.Label(label="📦  E-Commerce\n      Intelligence")
        logo_lbl.get_style_context().add_class("app-logo")
        logo_lbl.set_justify(Gtk.Justification.LEFT)
        logo_lbl.set_xalign(0)
        sidebar_wrapper.pack_start(logo_lbl, False, False, 0)

        self.sidebar = Gtk.ListBox()
        self.sidebar.get_style_context().add_class("sidebar")
        self.sidebar.connect("row-activated", self._on_nav_changed)

        for label, name in self.NAV_ITEMS:
            row = Gtk.ListBoxRow()
            row.name = name
            lbl = Gtk.Label(label=label, xalign=0)
            row.add(lbl)
            self.sidebar.add(row)

        sidebar_scroll = Gtk.ScrolledWindow()
        sidebar_scroll.set_size_request(230, -1)
        sidebar_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        sidebar_scroll.add(self.sidebar)
        sidebar_wrapper.pack_start(sidebar_scroll, True, True, 0)
        root.pack_start(sidebar_wrapper, False, False, 0)

        # ── Content Stack
        self.stack = Gtk.Stack()
        self.stack.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        self.stack.set_transition_duration(250)
        root.pack_start(self.stack, True, True, 0)

    # ── Navigation ───────────────────────────────────────────────────────────
    def _on_nav_changed(self, _listbox, row):
        dispatch = {
            "dashboard": self._show_dashboard,
            "price":     self._show_price,
            "rating":    self._show_rating,
            "corr":      self._show_corr,
        }
        dispatch.get(row.name, self._show_dashboard)()

    def _replace_stack(self, name, widget):
        """Remove old child by name then add new one."""
        old = self.stack.get_child_by_name(name)
        if old:
            self.stack.remove(old)
        self.stack.add_named(widget, name)
        self.stack.set_visible_child_name(name)
        widget.show_all()

    # ── Dashboard ────────────────────────────────────────────────────────────
    def _show_dashboard(self):
        self.analyzer._load_data()
        stats = self.analyzer.descriptive_statistics()

        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        vbox.set_margin_top(24)
        vbox.set_margin_bottom(24)
        vbox.set_margin_start(24)
        vbox.set_margin_end(24)
        scroll.add(vbox)

        # Title
        title = Gtk.Label(xalign=0)
        title.set_markup("<span font_desc='20' weight='bold' color='#2c3e50'>Tableau de Bord</span>")
        vbox.pack_start(title, False, False, 0)

        if not stats:
            # ── Empty state
            empty_box = Gtk.Box(
                orientation=Gtk.Orientation.VERTICAL,
                spacing=12,
            )
            empty_box.set_valign(Gtk.Align.CENTER)
            empty_box.set_halign(Gtk.Align.CENTER)
            empty_icon = Gtk.Label(label="📭")
            empty_icon.set_markup("<span font_desc='48'>📭</span>")
            empty_msg = Gtk.Label(
                label="Aucune donnée disponible.\nCliquez sur ↺ pour lancer la première collecte."
            )
            empty_msg.get_style_context().add_class("empty-state")
            empty_msg.set_justify(Gtk.Justification.CENTER)
            empty_box.pack_start(empty_icon, False, False, 0)
            empty_box.pack_start(empty_msg,  False, False, 0)
            vbox.pack_start(empty_box, True, True, 0)
            self._replace_stack("dashboard", scroll)
            return

        # ── KPI Cards
        kpi_label = Gtk.Label(xalign=0)
        kpi_label.set_markup("<span font_desc='13' weight='bold' color='#7f8c8d'>VUE D'ENSEMBLE</span>")
        vbox.pack_start(kpi_label, False, False, 0)

        grid = Gtk.Grid()
        grid.set_column_spacing(0)
        grid.set_row_spacing(0)
        grid.set_column_homogeneous(True)

        kpis = [
            ("📦 Produits",   str(stats['total_produits']),      "stat-card-value",  0, 0),
            ("💰 Prix Moyen", f"{stats['prix_moyen']:.2f} €",    "stat-card-accent", 0, 1),
            ("⭐ Note Moy.",  f"{stats['note_moyenne']:.2f}/5",  "stat-card-value",  0, 2),
            ("💬 Total Avis", f"{stats['total_avis']:,}",        "stat-card-accent", 0, 3),
            ("📉 Prix Min",   f"{stats['prix_min']:.2f} €",      "stat-card-value",  1, 0),
            ("📈 Prix Max",   f"{stats['prix_max']:.2f} €",      "stat-card-accent", 1, 1),
            ("📊 Écart-type", f"{stats['prix_std']:.2f} €",      "stat-card-value",  1, 2),
            ("🏷️ Catégories", str(len(stats['categories'])),     "stat-card-accent", 1, 3),
        ]
        for label, value, css_cls, r, c in kpis:
            card = self._make_stat_card(label, value, css_cls)
            grid.attach(card, c, r, 1, 1)

        vbox.pack_start(grid, False, False, 0)

        # ── Categories breakdown
        cat_label = Gtk.Label(xalign=0)
        cat_label.set_markup("<span font_desc='13' weight='bold' color='#7f8c8d'>RÉPARTITION PAR CATÉGORIE</span>")
        vbox.pack_start(cat_label, False, False, 4)

        cat_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        total = stats['total_produits']
        for cat, count in sorted(stats['categories'].items(), key=lambda x: -x[1]):
            row_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
            row_box.get_style_context().add_class("product-row")

            lbl_name = Gtk.Label(label=cat, xalign=0)
            lbl_name.get_style_context().add_class("product-name")
            row_box.pack_start(lbl_name, True, True, 0)

            pct = (count / total) * 100
            lbl_count = Gtk.Label(xalign=1)
            lbl_count.set_markup(
                f"<span foreground='#2980b9' weight='bold'>{count} produit{'s' if count > 1 else ''}"
                f"  ({pct:.0f}%)</span>"
            )
            row_box.pack_end(lbl_count, False, False, 0)
            cat_box.pack_start(row_box, False, False, 0)

        vbox.pack_start(cat_box, False, False, 0)

        # ── Top 3 products
        top_label = Gtk.Label(xalign=0)
        top_label.set_markup("<span font_desc='13' weight='bold' color='#7f8c8d'>TOP 3 PRODUITS (PAR NOTE)</span>")
        vbox.pack_start(top_label, False, False, 4)

        medals = ["🥇", "🥈", "🥉"]
        for i, prod in enumerate(stats['top_produits']):
            row_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
            row_box.get_style_context().add_class("product-row")
            row_box.set_margin_bottom(4)

            medal_lbl = Gtk.Label(label=medals[i])
            row_box.pack_start(medal_lbl, False, False, 0)

            name_lbl = Gtk.Label(label=prod['name'], xalign=0)
            name_lbl.get_style_context().add_class("product-name")
            name_lbl.set_ellipsize(Pango.EllipsizeMode.END)
            name_lbl.set_max_width_chars(50)
            row_box.pack_start(name_lbl, True, True, 0)

            val_lbl = Gtk.Label(xalign=1)
            val_lbl.set_markup(
                f"<span foreground='#2980b9' weight='bold'>"
                f"{prod['rating']} ⭐  |  {prod['price']:.2f} €"
                f"</span>"
            )
            val_lbl.get_style_context().add_class("product-badge")
            row_box.pack_end(val_lbl, False, False, 0)

            vbox.pack_start(row_box, False, False, 0)

        self._replace_stack("dashboard", scroll)

    # ── Plot helpers ─────────────────────────────────────────────────────────
    def _show_plot(self, name, plot_func):
        """Generic: render a matplotlib figure into the stack."""
        self.analyzer._load_data()

        wrapper = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        wrapper.get_style_context().add_class("plot-area")
        wrapper.set_margin_top(12)
        wrapper.set_margin_bottom(12)
        wrapper.set_margin_start(12)
        wrapper.set_margin_end(12)

        if self.analyzer.df is None or self.analyzer.df.empty:
            empty = Gtk.Label(
                label="📭  Aucune donnée disponible.\nLancez d'abord une collecte via le bouton ↺."
            )
            empty.get_style_context().add_class("empty-state")
            empty.set_justify(Gtk.Justification.CENTER)
            empty.set_valign(Gtk.Align.CENTER)
            wrapper.pack_start(empty, True, True, 0)
        else:
            plt.close("all")
            try:
                plot_func(show=False)
                fig = plt.gcf()
                canvas = FigureCanvas(fig)
                wrapper.pack_start(canvas, True, True, 0)
            except Exception as e:
                logger.error(f"Erreur génération graphique: {e}")
                err_lbl = Gtk.Label(label=f"Erreur lors de la génération du graphique:\n{e}")
                err_lbl.get_style_context().add_class("empty-state")
                wrapper.pack_start(err_lbl, True, True, 0)

        self._replace_stack(name, wrapper)

    def _show_price(self):
        self._show_plot("price", self.analyzer.price_distribution_analysis)

    def _show_rating(self):
        self._show_plot("rating", self.analyzer.rating_analysis)

    def _show_corr(self):
        self._show_plot("corr", self.analyzer.correlation_matrix)

    # ── Actions ──────────────────────────────────────────────────────────────
    def _on_collect(self, _btn):
        dialog = Gtk.MessageDialog(
            transient_for=self,
            flags=0,
            message_type=Gtk.MessageType.QUESTION,
            buttons=Gtk.ButtonsType.YES_NO,
            text="Lancer une nouvelle collecte de données ?",
            secondary_text="15 produits seront générés et sauvegardés en base.",
        )
        response = dialog.run()
        dialog.destroy()

        if response != Gtk.ResponseType.YES:
            return

        products = self.collector.scrape_products()
        self.collector.save_to_database(products)
        self.analyzer._load_data()

        # Refresh current visible view
        current = self.stack.get_visible_child_name()
        if current == "price":
            self._show_price()
        elif current == "rating":
            self._show_rating()
        elif current == "corr":
            self._show_corr()
        else:
            self._show_dashboard()

        self._show_info(f"{len(products)} produits collectés et sauvegardés avec succès !")

    def _on_export_csv(self, _btn):
        self.collector.export_to_csv()
        self._show_info("Export réussi → products_export.csv")

    def _on_generate_report(self, _btn):
        self.analyzer.generate_report()
        self._show_info("Rapport généré → rapport_analyse.txt")

    # ── Widgets helpers ──────────────────────────────────────────────────────
    def _make_stat_card(self, label: str, value: str, value_css: str) -> Gtk.Frame:
        frame = Gtk.Frame()
        frame.get_style_context().add_class("stat-card")

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        box.set_margin_top(12)
        box.set_margin_bottom(12)
        box.set_margin_start(16)
        box.set_margin_end(16)
        frame.add(box)

        lbl_l = Gtk.Label(label=label, xalign=0)
        lbl_l.get_style_context().add_class("stat-card-label")
        box.pack_start(lbl_l, False, False, 0)

        lbl_v = Gtk.Label(label=value, xalign=0)
        lbl_v.get_style_context().add_class(value_css)
        box.pack_start(lbl_v, False, False, 0)

        return frame

    def _show_info(self, text: str):
        msg = Gtk.MessageDialog(
            transient_for=self,
            flags=0,
            message_type=Gtk.MessageType.INFO,
            buttons=Gtk.ButtonsType.OK,
            text=text,
        )
        msg.run()
        msg.destroy()


# ─────────────────────────────────────────────────────────────────────────────
#  Entry point
# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import logging
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
        handlers=[
            logging.FileHandler("data_collector.log"),
            logging.StreamHandler(),
        ],
    )
    win = ProfessionalGUI()
    Gtk.main()
