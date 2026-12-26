"""The main window: the menu on the left and the open page on the right."""
import sys
import webbrowser
from tkinter import filedialog, messagebox

import customtkinter as ctk

from app.excel_import import ExcelImporter
from app.services import School, ValidationError
from app.storage import DataError
from app.ui import theme
from app.ui.pages import CoursesPage, GradesPage, GraduationPage, HomePage, StudentsPage
from app.ui.widgets import style_tables

GITHUB = "https://github.com/Mohamed-Ahmed-SWE"
PAGES = (("Overview", "home", HomePage), ("Graduation", "graduation", GraduationPage),
         ("Students", "students", StudentsPage), ("Courses", "courses", CoursesPage),
         ("Grades", "grades", GradesPage))


class StudentsManagementApp(ctk.CTk):
    def __init__(self, folder):
        self.school = School(folder)
        ctk.set_appearance_mode(self.school.settings.get("mode", "Light"))
        super().__init__(fg_color=theme.PAGE)
        self.title("Students Management System")
        self.fit_screen()
        if sys.platform == "win32":
            self.iconbitmap(theme.WINDOW_ICON)
        style_tables(self)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.create_menu()
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=0, column=1, sticky="nsew", padx=26, pady=(22, 8))
        self.message = ctk.CTkLabel(self, text="", font=theme.font(12), text_color=theme.MUTED, anchor="w", height=22)
        self.message.grid(row=1, column=1, sticky="ew", padx=28, pady=(0, 8))
        self.message_timer = None
        self.pages = {name: page(body, self) for name, icon, page in PAGES}
        self.current = None
        self.open("Overview")

    def fit_screen(self):
        """Choose the window size. On a small screen, draw everything a little smaller too."""
        # This size is already divided by the screen's zoom
        width, height = self.winfo_screenwidth(), self.winfo_screenheight()
        size = max(0.75, min(1, width / 1360))
        ctk.set_widget_scaling(size)
        ctk.set_window_scaling(size)
        width = min(1400, int(width / size) - 60)
        height = min(860, int(height / size) - 110)
        self.geometry(f"{width}x{height}+40+20")
        self.minsize(min(1080, width), min(640, height))

    def create_menu(self):
        menu = ctk.CTkFrame(self, width=224, corner_radius=0, fg_color=theme.CARD)
        menu.grid(row=0, column=0, rowspan=2, sticky="ns")
        menu.pack_propagate(False)
        ctk.CTkLabel(menu, text="  Students\n  Management", image=theme.logo(42), compound="left", justify="left",
                     font=theme.font(15, True), text_color=theme.TEXT, anchor="w").pack(fill="x", padx=18, pady=(22, 24))
        self.menu_buttons = {}
        for name, icon, page in PAGES:
            button = ctk.CTkButton(menu, text="  " + name, anchor="w", height=42, corner_radius=10,
                                   font=theme.font(14), fg_color="transparent", hover_color=theme.SOFT,
                                   text_color=theme.TEXT, command=lambda name=name: self.open(name))
            button.icons = {False: theme.icon(icon, theme.MUTED, 20), True: theme.icon(icon, theme.ACCENT, 20)}
            button.pack(fill="x", padx=14, pady=2)
            self.menu_buttons[name] = button
        ctk.CTkButton(menu, text="View on GitHub", height=36, corner_radius=10, font=theme.font(13),
                      fg_color="transparent", hover_color=theme.SOFT, text_color=theme.MUTED,
                      command=lambda: webbrowser.open(GITHUB)).pack(side="bottom", fill="x", padx=14, pady=(4, 18))
        self.mode_button = ctk.CTkButton(menu, height=42, corner_radius=10, font=theme.font(14),
                                         fg_color="transparent", hover_color=theme.SOFT, text_color=theme.TEXT,
                                         border_width=1, border_color=theme.BORDER, command=self.change_mode)
        self.mode_button.pack(side="bottom", fill="x", padx=14)
        self.mode_icons = {"Light": theme.icon("moon", theme.SUMMER, 20),
                           "Dark": theme.icon("sun", ("#F2A600", "#F5B93A"), 20)}
        self.show_mode()

    def show_mode(self):
        mode = ctk.get_appearance_mode()
        self.mode_button.configure(image=self.mode_icons[mode],
                                   text="  Dark mode" if mode == "Light" else "  Light mode")

    def change_mode(self):
        mode = "Light" if ctk.get_appearance_mode() == "Dark" else "Dark"
        ctk.set_appearance_mode(mode)
        self.show_mode()
        style_tables(self)
        self.refresh()
        try:
            self.school.settings.set("mode", mode)
        except DataError as error:
            self.say(str(error))

    def open(self, name):
        for other, button in self.menu_buttons.items():
            is_open = other == name
            button.configure(image=button.icons[is_open], fg_color=theme.SOFT if is_open else "transparent",
                             text_color=theme.ACCENT if is_open else theme.TEXT)
        if self.current:
            self.pages[self.current].pack_forget()
        self.current = name
        self.pages[name].pack(fill="both", expand=True)
        self.refresh()

    def refresh(self):
        self.pages[self.current].refresh()

    def open_student(self, code):
        """Open a student's form from another page."""
        page = self.pages["Students"]
        page.students = self.school.students.all()
        page.open_form("Edit student", page.students[code], self.school.students.edit)

    def say(self, text):
        """Show a short message at the bottom for a few seconds."""
        self.message.configure(text=text)
        if self.message_timer:
            self.after_cancel(self.message_timer)
        self.message_timer = self.after(7000, lambda: self.message.configure(text=""))

    def import_excel(self):
        path = filedialog.askopenfilename(title="Choose the students sheet", filetypes=[("Excel", "*.xlsx")])
        if path:
            self.import_file(path)

    def import_file(self, path):
        try:
            students, problems = ExcelImporter(path).read()
            added, updated = self.school.students.merge(students)
        except (ValidationError, DataError) as error:
            messagebox.showerror("Import Excel", str(error))
            return
        self.refresh()
        self.say(f"{added} students added, {updated} updated.")
        if problems:
            more = f"\nand {len(problems) - 10} more" if len(problems) > 10 else ""
            messagebox.showwarning("Import Excel", f"{len(problems)} rows were skipped:\n\n"
                                   + "\n".join(problems[:10]) + more)

    def report_callback_exception(self, kind, error, trace):
        """A mistake inside a button shows a message, and the window stays open."""
        if isinstance(error, (ValidationError, DataError)):
            messagebox.showerror("Students Management System", str(error))
        else:
            super().report_callback_exception(kind, error, trace)
            messagebox.showerror("Students Management System", "Something went wrong. Your saved data is safe.")
