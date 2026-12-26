"""Parts that every page uses: cards, buttons, tables and forms."""
import sys
import tkinter.ttk as ttk

import customtkinter as ctk

from app.services import ValidationError
from app.storage import DataError
from app.ui import theme


class Card(ctk.CTkFrame):
    def __init__(self, parent, title=None):
        super().__init__(parent, fg_color=theme.CARD, border_color=theme.BORDER, border_width=1, corner_radius=14)
        if title:
            ctk.CTkLabel(self, text=title, font=theme.font(14, True), text_color=theme.TEXT, anchor="w").pack(
                fill="x", padx=18, pady=(12, 0))


class Tile(Card):
    """One number with its name."""

    def __init__(self, parent, name):
        super().__init__(parent)
        ctk.CTkLabel(self, text=name, font=theme.font(13), text_color=theme.MUTED, anchor="w").pack(
            fill="x", padx=18, pady=(12, 0))
        self.number = ctk.CTkLabel(self, text="", font=theme.font(28, True), text_color=theme.TEXT, anchor="w")
        self.number.pack(fill="x", padx=18, pady=(0, 12))

    def show(self, value):
        self.number.configure(text=value)


def main_button(parent, text, command, icon=None):
    return ctk.CTkButton(parent, text=text, command=command, height=36, corner_radius=9, font=theme.font(13, True),
                         image=theme.icon(icon, theme.ON_ACCENT, 16) if icon else None, fg_color=theme.ACCENT,
                         hover_color=theme.ACCENT_HOVER, text_color=theme.ON_ACCENT, width=100)


def side_button(parent, text, command, icon=None, colour=theme.TEXT):
    return ctk.CTkButton(parent, text=text, command=command, height=36, corner_radius=9, font=theme.font(13),
                         image=theme.icon(icon, colour, 16) if icon else None, fg_color=theme.CARD,
                         hover_color=theme.SOFT, text_color=colour, border_width=1, border_color=theme.BORDER,
                         width=90)


def search_box(parent, hint, command):
    box = ctk.CTkEntry(parent, placeholder_text=hint, height=36, corner_radius=9, font=theme.font(13),
                       fg_color=theme.CARD, border_color=theme.BORDER, border_width=1, text_color=theme.TEXT,
                       placeholder_text_color=theme.MUTED)
    box.bind("<KeyRelease>", lambda event: command())
    return box


def fix_arrow(box):
    """CustomTkinter 6.0.0 draws this arrow with holes in it, so use a normal letter for it."""
    box._canvas.itemconfigure("dropdown_arrow", text="\u25bc")
    return box


def choice_box(parent, values, command, width=230):
    return fix_arrow(ctk.CTkOptionMenu(parent, values=values, command=lambda value: command(), height=36, corner_radius=9,
                             width=width, dynamic_resizing=False, font=theme.font(13),
                             dropdown_font=theme.font(13), fg_color=theme.CARD, button_color=theme.CARD,
                             button_hover_color=theme.SOFT, text_color=theme.TEXT, dropdown_fg_color=theme.CARD,
                             dropdown_text_color=theme.TEXT, dropdown_hover_color=theme.SOFT))


def switch_bar(parent, values, command):
    bar = ctk.CTkSegmentedButton(parent, values=values, command=lambda value: command(), height=36,
                                 corner_radius=9, font=theme.font(13), fg_color=theme.BORDER,
                                 selected_color=theme.CHOSEN, selected_hover_color=theme.CHOSEN,
                                 unselected_color=theme.CARD, unselected_hover_color=theme.SOFT,
                                 text_color=theme.TEXT)
    bar.set(values[0])
    return bar


def style_tables(window):
    """The table is a standard Tk one, so its colours and size are set here for each mode."""
    scale = ctk.ScalingTracker.get_window_scaling(window)
    family = theme.FAMILY or "TkDefaultFont"
    style = ttk.Style(window)
    style.theme_use("clam")
    card, text, border = theme.pick(theme.CARD), theme.pick(theme.TEXT), theme.pick(theme.BORDER)
    style.configure("Treeview", background=card, fieldbackground=card, foreground=text, bordercolor=card,
                    lightcolor=card, darkcolor=card, borderwidth=0, rowheight=int(34 * scale),
                    font=(family, -int(13 * scale)))
    style.configure("Treeview.Cell", padding=(int(8 * scale), 0))
    style.map("Treeview", background=[("selected", theme.pick(theme.SOFT))], foreground=[("selected", text)])
    style.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
    style.configure("Treeview.Heading", background=card, foreground=theme.pick(theme.MUTED), relief="flat",
                    borderwidth=0, padding=(int(8 * scale), int(8 * scale)),
                    font=(family, -int(12 * scale), "bold"))
    style.map("Treeview.Heading", background=[("active", theme.pick(theme.SOFT))])


class Table(ctk.CTkFrame):
    """A table. Press a title to sort. Every row keeps its code, so 00777 stays 00777."""

    def __init__(self, parent, columns, on_open=None, on_select=None):
        """columns: (key, title, width, is_number)"""
        super().__init__(parent, fg_color="transparent")
        self.columns = columns
        self.rows = []
        self.sorted_by, self.backwards = None, False
        scale = ctk.ScalingTracker.get_window_scaling(self)
        self.tree = ttk.Treeview(self, columns=[column[0] for column in columns], show="headings",
                                 selectmode="browse")
        for key, title, width, is_number in columns:
            side = "e" if is_number else "w"
            self.tree.heading(key, text=title, anchor=side, command=lambda key=key: self.sort(key))
            self.tree.column(key, width=int(width * scale), minwidth=int(50 * scale), anchor=side,
                             stretch=not is_number)
        bar = ctk.CTkScrollbar(self, command=self.tree.yview, button_color=theme.BORDER,
                               button_hover_color=theme.MUTED)
        self.tree.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
        self.tree.pack(side="left", fill="both", expand=True)
        self.empty = ctk.CTkLabel(self, text="", font=theme.font(14), text_color=theme.MUTED)
        if on_open:
            self.tree.bind("<Double-1>", lambda event: self.tree.identify_row(event.y) and on_open())
            self.tree.bind("<Return>", lambda event: self.selected() and on_open())
        if on_select:
            self.tree.bind("<<TreeviewSelect>>", lambda event: on_select())
        self.colour_rows()

    def colour_rows(self):
        self.tree.tag_configure("odd", background=theme.pick(theme.STRIPE))
        self.tree.tag_configure("even", background=theme.pick(theme.CARD))

    def show(self, rows, empty_text="Nothing to show"):
        """rows: (code, values)"""
        self.rows = list(rows)
        self.empty.configure(text=empty_text)
        if self.rows:
            self.empty.place_forget()
        else:
            self.empty.place(relx=0.5, rely=0.5, anchor="center")
        self._fill()

    def sort(self, key):
        self.backwards = not self.backwards if self.sorted_by == key else False
        self.sorted_by = key
        self._fill()

    def _fill(self):
        chosen = self.selected()
        if self.sorted_by:
            position = [column[0] for column in self.columns].index(self.sorted_by)
            is_number = self.columns[position][3]

            def value(row):
                cell = row[1][position]
                if is_number:
                    return float(cell) if cell not in (None, "") else -1
                return str(cell).lower()
            self.rows.sort(key=value, reverse=self.backwards)
        self.tree.delete(*self.tree.get_children())
        for number, (code, values) in enumerate(self.rows):
            self.tree.insert("", "end", iid=code, values=["" if value is None else value for value in values],
                             tags=("odd" if number % 2 else "even",))
        if chosen and self.tree.exists(chosen):
            self.select(chosen)

    def select(self, code):
        self.tree.selection_set(code)
        self.tree.see(code)

    def selected(self):
        chosen = self.tree.selection()
        return chosen[0] if chosen else None


class Form(ctk.CTkToplevel):
    """A small window that asks for some values and shows mistakes inside it."""

    def __init__(self, parent, title, fields, on_save):
        """fields: (key, label, value, choices or None, can be changed)"""
        super().__init__(parent, fg_color=theme.PAGE)
        self.title(title)
        self.resizable(False, False)
        self.on_save = on_save
        self.inputs = {}
        ctk.CTkLabel(self, text=title, font=theme.font(20, True), text_color=theme.TEXT, anchor="w").grid(
            row=0, column=0, columnspan=2, sticky="w", padx=24, pady=(20, 8))
        two_columns = len(fields) > 5
        for place, (key, label, value, choices, can_change) in enumerate(fields):
            row, column = divmod(place, 2) if two_columns else (place, 0)
            box = ctk.CTkFrame(self, fg_color="transparent")
            box.grid(row=row + 1, column=column, sticky="ew", padx=24 if not column else (0, 24), pady=5)
            ctk.CTkLabel(box, text=label, font=theme.font(12), text_color=theme.MUTED, anchor="w", height=20).pack(
                fill="x")
            if choices:
                entry = ctk.CTkComboBox(box, values=choices, width=300, height=36, corner_radius=9,
                                        font=theme.font(13), dropdown_font=theme.font(13), fg_color=theme.CARD,
                                        border_color=theme.BORDER, button_color=theme.BORDER, border_width=1,
                                        button_hover_color=theme.SOFT, text_color=theme.TEXT,
                                        dropdown_fg_color=theme.CARD, dropdown_text_color=theme.TEXT,
                                        dropdown_hover_color=theme.SOFT)
                entry.set(value)
                fix_arrow(entry)
            else:
                entry = ctk.CTkEntry(box, width=300, height=36, corner_radius=9, font=theme.font(13),
                                     fg_color=theme.CARD, border_color=theme.BORDER, border_width=1,
                                     text_color=theme.TEXT)
                entry.insert(0, value)
            if not can_change:
                entry.configure(state="disabled", text_color=theme.MUTED)
            entry.pack(fill="x")
            self.inputs[key] = entry
        last = len(fields) + 1
        self.message = ctk.CTkLabel(self, text="", font=theme.font(13), text_color=theme.DANGER, anchor="w",
                                    wraplength=420, justify="left")
        self.message.grid(row=last, column=0, columnspan=2, sticky="w", padx=24)
        buttons = ctk.CTkFrame(self, fg_color="transparent")
        buttons.grid(row=last + 1, column=0, columnspan=2, sticky="e", padx=24, pady=(4, 20))
        side_button(buttons, "Cancel", self.destroy).pack(side="left", padx=(0, 8))
        main_button(buttons, "Save", self.save).pack(side="left")
        self.bind("<Return>", lambda event: self.save())
        self.bind("<Escape>", lambda event: self.destroy())
        self.transient(parent)
        if sys.platform == "win32":
            # CustomTkinter sets its own icon a moment after the window opens
            self.after(250, lambda: self.iconbitmap(theme.WINDOW_ICON))
        self.after(120, self._take_focus)

    def _take_focus(self):
        if self.winfo_exists():
            self.lift()
            self.grab_set()
            first = next((entry for entry in self.inputs.values() if entry.cget("state") != "disabled"), None)
            if first:
                first.focus()

    def save(self):
        try:
            self.on_save({key: entry.get() for key, entry in self.inputs.items()})
        except (ValidationError, DataError) as error:
            self.message.configure(text=str(error))
        else:
            self.destroy()
