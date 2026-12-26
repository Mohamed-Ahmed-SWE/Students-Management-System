"""Opens the real window and presses its buttons. All names are made up."""
import os
import tempfile
import unittest
from unittest import mock

import customtkinter as ctk

from app.models import Student
from app.services import School
from app.ui.widgets import Form
from app.ui.window import PAGES, StudentsManagementApp


class WindowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.school = School(cls.folder.name)
        cls.school.courses.add("CS101", "Programming", "100")
        for number in range(40):
            cls.school.students.add(Student(f"{number:05}", "Test " + chr(65 + number % 26) * 2, program="Computer Science",
                                            cgpa=2 + number / 20, remaining_hours=20 + number, registered_hours=16))
        cls.app = StudentsManagementApp(cls.folder.name)
        cls.app.update()

    @classmethod
    def tearDownClass(cls):
        cls.app.destroy()
        cls.folder.cleanup()

    def open(self, name):
        self.app.open(name)
        self.app.update()
        return self.app.pages[name]

    def form(self):
        self.app.update()
        return next(child for child in self.app.winfo_children() if isinstance(child, Form))

    def fill(self, form, **values):
        for name, value in values.items():
            form.inputs[name].delete(0, "end")
            form.inputs[name].insert(0, value)

    def test_every_page_in_both_modes(self):
        for _ in range(2):
            for name, icon, page in PAGES:
                self.open(name)
            before = ctk.get_appearance_mode()
            self.app.change_mode()
            self.assertNotEqual(ctk.get_appearance_mode(), before)

    def test_search_filter_and_sort(self):
        page = self.open("Graduation")
        self.assertEqual(len(page.table.rows), 40)
        page.group.set("Needs a petition")
        page.fill()
        self.assertEqual(len(page.table.rows), 16)
        page.table.sort("left")
        page.table.sort("left")
        self.assertEqual(page.table.rows[0][0], "00039")
        page.search.insert(0, "nobody")
        page.fill()
        self.assertEqual(page.table.rows, [])
        page.search.delete(0, "end")
        page.group.set("Everyone")

    def test_edit_keeps_zeros_and_shows_mistakes(self):
        page = self.open("Students")
        page.table.select("00007")
        page.edit()
        form = self.form()
        self.assertEqual(form.inputs["code"].get(), "00007")
        self.fill(form, name="Bad 1")
        form.save()
        self.assertTrue(form.winfo_exists())
        self.assertIn("letters", form.message.cget("text"))
        self.fill(form, name="New Name")
        form.save()
        self.assertEqual(self.school.students.get("00007").name, "New Name")

    def test_grade_and_chart(self):
        page = self.open("Grades")
        page.table.select("00003")
        page.add()
        form = self.form()
        self.fill(form, grade="88")
        form.save()
        self.app.update()
        self.assertEqual(self.school.grades.for_student("00003")[0].value, 88)
        self.assertTrue(page.chart.winfo_ismapped())
        with mock.patch("app.ui.pages.webbrowser.open") as opened:
            page.report()
        self.assertTrue(opened.call_args[0][0].startswith("file:"))

    def test_remove_asks_first(self):
        page = self.open("Students")
        page.table.select("00001")
        with mock.patch("app.ui.pages.messagebox.askyesno", return_value=False):
            page.remove()
        self.assertIn("00001", self.school.students.all())
        with mock.patch("app.ui.pages.messagebox.askyesno", return_value=True):
            page.remove()
        self.assertNotIn("00001", self.school.students.all())
        self.school.students.add(Student("00001", "Test BB", program="Computer Science", remaining_hours=21,
                                         registered_hours=16))

    def test_wrong_file_shows_a_message(self):
        with mock.patch("app.ui.window.messagebox.showerror") as shown:
            self.app.import_file(os.path.join(self.folder.name, "none.xlsx"))
        shown.assert_called_once()


if __name__ == "__main__":
    unittest.main()
