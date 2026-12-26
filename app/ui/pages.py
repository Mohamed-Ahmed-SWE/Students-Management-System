"""The five pages of the window. Each page only shows data; the rules are in app/services.py."""
import webbrowser
from pathlib import Path
from tkinter import messagebox

import customtkinter as ctk

from app import graduation
from app.graduation import GraduationSummary, short_program, term
from app.models import Student
from app.reports import write_student_report
from app.services import ValidationError
from app.storage import DataError
from app.ui import charts, theme
from app.ui.widgets import (Card, Form, Table, Tile, choice_box, main_button, search_box, side_button,
                            switch_bar)

ALL_PROGRAMS = "All programs"


class Page(ctk.CTkFrame):
    """A page with a title, a line under it, and a place for buttons on the right."""
    title = ""

    def __init__(self, parent, window):
        super().__init__(parent, fg_color="transparent")
        self.window = window
        self.school = window.school
        head = ctk.CTkFrame(self, fg_color="transparent")
        head.pack(fill="x", pady=(0, 14))
        names = ctk.CTkFrame(head, fg_color="transparent")
        names.pack(side="left")
        ctk.CTkLabel(names, text=self.title, font=theme.font(26, True), text_color=theme.TEXT, anchor="w").pack(
            fill="x")
        self.line = ctk.CTkLabel(names, text="", font=theme.font(13), text_color=theme.MUTED, anchor="w", height=20)
        self.line.pack(fill="x")
        self.buttons = ctk.CTkFrame(head, fg_color="transparent", width=1, height=1)
        self.buttons.pack(side="right")
        self.build()

    def build(self):
        """Make the parts of the page. It runs once."""

    def refresh(self):
        """Show the newest data. It runs every time the page opens, and after a change."""

    def program_filter(self, parent, command):
        self.program = choice_box(parent, [ALL_PROGRAMS], command)
        return self.program

    def fill_programs(self, students):
        names = sorted({short_program(student.program) for student in students if student.program})
        self.program.configure(values=[ALL_PROGRAMS] + names)
        if self.program.get() not in names:
            self.program.set(ALL_PROGRAMS)

    def in_program(self, student):
        return self.program.get() in (ALL_PROGRAMS, short_program(student.program))


def matches(text, *values):
    """True if every word that was typed is in one of the values."""
    everything = " ".join(str(value) for value in values if value).lower()
    return all(word in everything for word in text.lower().split())


class HomePage(Page):
    title = "Overview"

    def build(self):
        main_button(self.buttons, "Import Excel", self.window.import_excel, "import").pack()
        self.empty = Card(self)
        ctk.CTkLabel(self.empty, text="No graduation data yet", font=theme.font(20, True),
                     text_color=theme.TEXT).pack(pady=(90, 4))
        ctk.CTkLabel(self.empty, text="Import the Excel sheet with the students, or add them one by one.",
                     font=theme.font(14), text_color=theme.MUTED).pack()

        self.content = ctk.CTkFrame(self, fg_color="transparent")
        self.content.grid_columnconfigure((0, 1), weight=1, uniform="cards")
        self.content.grid_rowconfigure((1, 2), weight=1)
        row = ctk.CTkFrame(self.content, fg_color="transparent")
        row.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 12))
        self.tiles = []
        for column, name in enumerate(("Expected graduates", "Spring", "Summer", "Need a petition",
                                         "Average CGPA")):
            row.grid_columnconfigure(column, weight=1, uniform="tiles")
            tile = Tile(row, name)
            tile.grid(row=0, column=column, sticky="ew", padx=(12 if column else 0, 0))
            self.tiles.append(tile)
        self.programs = self.chart_card("Students by program", row=1, column=0, rows=2)
        self.terms = self.chart_card("Graduation term by program", row=1, column=1)
        self.cgpa = self.chart_card("Students by CGPA", row=2, column=1)

    def chart_card(self, title, row, column, rows=1):
        card = Card(self.content, title)
        card.grid(row=row, column=column, rowspan=rows, sticky="nsew",
                  padx=(12 if column else 0, 0), pady=(12 if row == 2 else 0, 0))
        view = charts.ChartView(card, height=170)
        view.pack(fill="both", expand=True, padx=12, pady=(4, 12))
        return view

    def refresh(self):
        students = self.school.students.all()
        summary = GraduationSummary(students.values())
        self.line.configure(text=f"{len(students)} students and {len(self.school.courses.all())} courses")
        if not summary.total:
            self.content.pack_forget()
            self.empty.pack(fill="both", expand=True)
            return
        self.empty.pack_forget()
        self.content.pack(fill="both", expand=True)
        for tile, value in zip(self.tiles, (summary.total, summary.spring, summary.summer, summary.petitions,
                                            f"{summary.average_cgpa:.2f}")):
            tile.show(value)
        programs = summary.by_program()
        self.programs.show(charts.draw_programs, programs)
        self.terms.show(charts.draw_terms, programs)
        self.cgpa.show(charts.draw_columns, summary.cgpa_groups())


class GraduationPage(Page):
    title = "Graduation"
    TESTS = {
        "Everyone": lambda student: True,
        "Spring": lambda student: term(student) == graduation.SPRING,
        "Summer": lambda student: term(student) == graduation.SUMMER,
        "Needs a petition": graduation.needs_petition,
        "Internship missing": graduation.missing_internships,
    }

    def build(self):
        self.group = switch_bar(self, list(self.TESTS), self.fill)
        self.group.pack(anchor="w", pady=(0, 12))
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", pady=(0, 12))
        self.search = search_box(bar, "Search by name, code or advisor", self.fill)
        self.search.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.program_filter(bar, self.fill).pack(side="left")
        card = Card(self)
        card.pack(fill="both", expand=True)
        self.table = Table(card, (("code", "Code", 95, False), ("name", "Name", 215, False),
                                  ("program", "Program", 200, False), ("cgpa", "CGPA", 62, True),
                                  ("passed", "Passed", 72, True), ("left", "After fall", 85, True),
                                  ("term", "Term", 80, False), ("needs", "Still needs", 150, False)),
                           on_open=lambda: self.window.open_student(self.table.selected()))
        self.table.pack(fill="both", expand=True, padx=10, pady=10)

    def refresh(self):
        self.students = GraduationSummary(self.school.students.all().values()).students
        self.fill_programs(self.students)
        self.table.colour_rows()
        self.fill()

    def fill(self):
        test, typed = self.TESTS[self.group.get()], self.search.get()
        rows = [(student.code, (student.code, student.name, short_program(student.program), student.cgpa,
                                student.passed_hours, student.after_fall_hours, term(student),
                                graduation.needs(student) or "Nothing"))
                for student in self.students
                if test(student) and self.in_program(student)
                and matches(typed, student.code, student.name, student.advisor)]
        self.line.configure(text=f"{len(rows)} of {len(self.students)} students. "
                                 f"A petition is for {graduation.PETITION_FROM} hours or more left after fall.")
        self.table.show(rows, "No students here")


class StudentsPage(Page):
    title = "Students"

    def build(self):
        main_button(self.buttons, "Add student", self.add, "add").pack(side="right")
        side_button(self.buttons, "Remove", self.remove, "remove", theme.DANGER).pack(side="right", padx=8)
        side_button(self.buttons, "Edit", self.edit, "edit").pack(side="right")
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", pady=(0, 12))
        self.search = search_box(bar, "Search by name, code or birthdate", self.fill)
        self.search.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.program_filter(bar, self.fill).pack(side="left")
        card = Card(self)
        card.pack(fill="both", expand=True)
        self.table = Table(card, (("code", "Code", 110, False), ("name", "Name", 300, False),
                                  ("birthdate", "Birthdate", 110, False), ("program", "Program", 240, False),
                                  ("level", "Level", 80, False), ("cgpa", "CGPA", 80, True)), on_open=self.edit)
        self.table.pack(fill="both", expand=True, padx=10, pady=10)

    def refresh(self):
        self.students = self.school.students.all()
        self.fill_programs(self.students.values())
        self.table.colour_rows()
        self.fill()

    def fill(self):
        typed = self.search.get()
        rows = [(student.code, (student.code, student.name, student.birthdate, short_program(student.program),
                                student.level, student.cgpa))
                for student in self.students.values()
                if self.in_program(student) and matches(typed, student.code, student.name, student.birthdate)]
        self.line.configure(text=f"{len(rows)} of {len(self.students)} students. Double-click one to edit it.")
        self.table.show(rows, "No students here")

    def add(self):
        self.open_form("Add student", Student("", ""), self.school.students.add)

    def edit(self):
        code = self.table.selected()
        if not code:
            self.window.say("Choose a student from the table first.")
            return
        self.open_form("Edit student", self.students[code], self.school.students.edit)

    def open_form(self, title, student, save):
        def options(field, *always):
            found = {getattr(other, field) for other in self.students.values()}
            return [""] + sorted((found | set(always)) - {""})
        states = ["", "Complete", "Incomplete"]
        choices = {"program": options("program"), "gender": ["", "Male", "Female"],
                   "level": options("level", "Level 1", "Level 2", "Level 3", "Level 4"),
                   "semester": options("semester"), "internship1": states, "internship2": states}
        labels = (("code", "Student code"), ("name", "Name"), ("birthdate", "Birthdate (YYYY-MM-DD)"),
                  ("gender", "Gender"), ("program", "Program"), ("level", "Level"), ("cgpa", "CGPA"),
                  ("passed_hours", "Passed hours"), ("registered_hours", "Registered hours in fall"),
                  ("remaining_hours", "Remaining hours"), ("internship1", "Internship 1"),
                  ("internship2", "Internship 2"), ("semester", "Graduation semester"), ("advisor", "Advisor"))
        fields = []
        for key, label in labels:
            value = getattr(student, key)
            fields.append((key, label, "" if value is None else str(value), choices.get(key),
                           key != "code" or not student.code))

        def save_form(values):
            data = {**student.to_dict(), **{key: value.strip() for key, value in values.items() if key != "code"}}
            save(Student.from_dict(student.code or values["code"], data))
            self.window.say(f"{title}: saved.")
            self.window.refresh()
        Form(self.window, title, fields, save_form)

    def remove(self):
        code = self.table.selected()
        if not code:
            self.window.say("Choose a student from the table first.")
            return
        count = len(self.school.grades.for_student(code))
        if messagebox.askyesno("Remove student", f"Remove {self.students[code].name}?\n"
                                                 f"Their {count} grades will be removed too.", icon="warning"):
            self.school.students.remove(code)
            self.window.say("Student removed.")
            self.refresh()


class CoursesPage(Page):
    title = "Courses"

    def build(self):
        main_button(self.buttons, "Add course", self.add, "add").pack(side="right")
        side_button(self.buttons, "Remove", self.remove, "remove", theme.DANGER).pack(side="right", padx=8)
        side_button(self.buttons, "Edit", self.edit, "edit").pack(side="right")
        self.search = search_box(self, "Search by name or code", self.fill)
        self.search.pack(fill="x", pady=(0, 12))
        card = Card(self)
        card.pack(fill="both", expand=True)
        self.table = Table(card, (("code", "Code", 140, False), ("name", "Name", 420, False),
                                  ("max", "Max grade", 110, True), ("students", "Students", 110, True)),
                           on_open=self.edit)
        self.table.pack(fill="both", expand=True, padx=10, pady=10)

    def refresh(self):
        self.courses = self.school.courses.all()
        self.counts = self.school.grades.students_per_course()
        self.table.colour_rows()
        self.fill()

    def fill(self):
        rows = [(course.code, (course.code, course.name, course.max_grade, self.counts.get(course.code, 0)))
                for course in self.courses.values() if matches(self.search.get(), course.code, course.name)]
        self.line.configure(text=f"{len(rows)} of {len(self.courses)} courses. Double-click one to edit it.")
        self.table.show(rows, "No courses here")

    def add(self):
        self.open_form("Add course", None, self.school.courses.add)

    def edit(self):
        code = self.table.selected()
        if not code:
            self.window.say("Choose a course from the table first.")
            return
        self.open_form("Edit course", self.courses[code], self.school.courses.edit)

    def open_form(self, title, course, save):
        def save_form(values):
            save(values["code"], values["name"], values["max_grade"])
            self.window.say(f"{title}: saved.")
            self.refresh()
        Form(self.window, title, (("code", "Course code", course.code if course else "", None, course is None),
                                  ("name", "Name", course.name if course else "", None, True),
                                  ("max_grade", "Max grade", str(course.max_grade if course else 100), None, True)),
             save_form)

    def remove(self):
        code = self.table.selected()
        if not code:
            self.window.say("Choose a course from the table first.")
            return
        if messagebox.askyesno("Remove course", f"Remove {self.courses[code].name}?\n"
                                                f"Its {self.counts.get(code, 0)} grades will be removed too.",
                               icon="warning"):
            self.school.courses.remove(code)
            self.window.say("Course removed.")
            self.refresh()


class GradesPage(Page):
    title = "Grades"

    def build(self):
        main_button(self.buttons, "Add grade", self.add, "add").pack(side="right")
        side_button(self.buttons, "HTML report", self.report, "report").pack(side="right", padx=8)
        self.view = switch_bar(self, ["By student", "By course"], self.fill)
        self.view.pack(anchor="w", pady=(0, 12))
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True)
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(0, weight=2, uniform="halves")
        body.grid_columnconfigure(1, weight=3, uniform="halves")
        left = ctk.CTkFrame(body, fg_color="transparent")
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        self.search = search_box(left, "Search by name or code", self.fill_students)
        self.search.pack(fill="x", pady=(0, 12))
        card = Card(left)
        card.pack(fill="both", expand=True)
        self.table = Table(card, (("name", "Name", 200, False), ("grades", "Grades", 70, True)),
                           on_open=self.add, on_select=self.fill)
        self.table.pack(fill="both", expand=True, padx=10, pady=10)
        right = Card(body)
        right.grid(row=0, column=1, sticky="nsew")
        self.heading = ctk.CTkLabel(right, text="", font=theme.font(16, True), text_color=theme.TEXT, anchor="w")
        self.heading.pack(fill="x", padx=18, pady=(14, 0))
        self.hint = ctk.CTkLabel(right, text="", font=theme.font(13), text_color=theme.MUTED, anchor="w", height=20)
        self.hint.pack(fill="x", padx=18)
        self.chart = charts.ChartView(right, height=360)

    def refresh(self):
        self.students = self.school.students.all()
        self.courses = self.school.courses.all()
        self.table.colour_rows()
        self.fill_students()
        self.fill()

    def fill_students(self):
        counts = {}
        for grade in self.school.grades.store.load().values():
            counts[grade.student_code] = counts.get(grade.student_code, 0) + 1
        found = [student for student in self.students.values()
                 if matches(self.search.get(), student.code, student.name)]
        # Students who have grades come first
        found.sort(key=lambda student: (-counts.get(student.code, 0), student.name))
        self.line.configure(text=f"{sum(counts.values())} grades for {len(counts)} students")
        self.table.show([(student.code, (student.name, counts.get(student.code, 0))) for student in found],
                        "No students here")

    def fill(self):
        if self.view.get() == "By course":
            counts = self.school.grades.students_per_course()
            names = {self.course_name(code): count for code, count in counts.items()}
            self.show_chart("Students in each course", "How many students have a grade in it", names,
                            charts.draw_rows)
            return
        code = self.table.selected()
        if not code or code not in self.students:
            self.show_chart("Choose a student", "Their grades will show here", {}, None)
            return
        grades = self.school.grades.for_student(code)
        hint = f"Code {code}"
        if grades:
            share = [grade.value / self.courses[grade.course_code].max_grade for grade in grades
                     if grade.course_code in self.courses]
            hint += f"   Average {sum(share) / len(share):.0%}" if share else ""
        else:
            hint += "   No grades yet"
        self.show_chart(self.students[code].name, hint, {grade.course_code: grade.value for grade in grades},
                        lambda figure, values: charts.draw_columns(figure, values, 100))

    def course_name(self, code):
        return f"{code}  {self.courses[code].name}" if code in self.courses else code

    def show_chart(self, heading, hint, values, draw):
        self.heading.configure(text=heading)
        self.hint.configure(text=hint)
        if values:
            self.chart.pack(fill="both", expand=True, padx=12, pady=(8, 12))
            self.chart.show(draw, values)
        else:
            self.chart.pack_forget()

    def add(self):
        def save(values):
            code = values["student"].strip()
            course = values["course"].split("  ")[0]
            replaced = self.school.grades.supply(code, course, values["grade"])
            self.window.say("The old grade was replaced." if replaced else "Grade saved.")
            self.refresh()
            if self.table.tree.exists(code):
                self.table.select(code)
        courses = [self.course_name(code) for code in self.courses]
        if not courses:
            self.window.say("Add a course first.")
            return
        Form(self.window, "Add grade", (("student", "Student code", self.table.selected() or "", None, True),
                                        ("course", "Course", courses[0], courses, True),
                                        ("grade", "Grade", "", None, True)), save)

    def report(self):
        code = self.table.selected()
        if not code:
            self.window.say("Choose a student from the table first.")
            return
        try:
            path = write_student_report(self.school, code)
        except (ValidationError, DataError) as error:
            messagebox.showerror("HTML report", str(error))
            return
        self.window.say(f"Report saved: {path}")
        webbrowser.open(Path(path).as_uri())
