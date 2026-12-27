"""Tests for the rules, the files, the Excel import and the terminal menu. All names are made up."""
import builtins
import contextlib
import io
import json
import os
import tempfile
import unittest
from unittest import mock

from openpyxl import Workbook

from app import graduation
from app.excel_import import ExcelImporter
from app.graduation import GraduationSummary
from app.menu import Menu
from app.models import Student
from app.reports import write_student_report
from app.services import School, ValidationError
from app.storage import DataError

TITLES = ["ID", "Name", "Program", "CGPA", "Passed CH", "Regsitered CH", "Remaining CH", "Remain after fall",
          "Internship 1", "Internship 2", "Expected Graduation Semester"]


class SchoolTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name
        self.school = School(self.folder)
        self.school.courses.add("cs101", "Intro to C++ & Python 2", "50")
        self.school.students.add(Student("00777", "Test One", "2005-03-02"))

    def path(self, name):
        return os.path.join(self.folder, name)

    def write(self, name, text):
        with open(self.path(name), "w", encoding="utf-8") as file:
            file.write(text)

    def read(self, name):
        with open(self.path(name), encoding="utf-8") as file:
            return file.read()


class RulesTest(SchoolTest):
    def refuse(self, action, *values):
        with self.assertRaises(ValidationError):
            action(*values)

    def test_code_keeps_its_zeros(self):
        self.assertEqual(list(self.school.students.all()), ["00777"])

    def test_names(self):
        for code, name in (("A01", "محمد أحمد"), ("A02", "Anne-Marie O'Neil"), ("A03", "مُحمَّد")):
            self.school.students.add(Student(code, name))
            self.assertEqual(self.school.students.get(code).name, name)
        for name in ("", "A", "Bad1", "<b>Bold</b>", "x" * 101):
            self.refuse(self.school.students.add, Student("B01", name))

    def test_wrong_values(self):
        for student in (Student("a b", "Name"), Student("../../x", "Name"), Student("٧٧٧", "Name"),
                        Student("B01", "Name", "2005-13-01"), Student("B01", "Name", "2999-01-01"),
                        Student("B01", "Name", cgpa="nan"), Student("B01", "Name", cgpa="9"),
                        Student("B01", "Name", remaining_hours="many"), Student("00777", "Same Code")):
            self.refuse(self.school.students.add, student)
        self.assertEqual(len(self.school.students.all()), 1)
        self.refuse(self.school.courses.add, "CS101", "Again", "100")
        self.refuse(self.school.courses.add, "CS102", "Zero", "0")
        self.refuse(self.school.courses.add, "CS102", "Empty", "")

    def test_a_second_grade_replaces_the_first(self):
        self.assertFalse(self.school.grades.supply("00777", "cs101", "30"))
        self.assertTrue(self.school.grades.supply("00777", "CS101", "45"))
        self.assertEqual([grade.value for grade in self.school.grades.for_student("00777")], [45])

    def test_wrong_grades(self):
        for values in (("00777", "CS101", "51"), ("00777", "CS101", "-1"), ("00777", "CS101", "abc"),
                       ("00777", "CS101", ""), ("00777", "NONE", "5"), ("999", "CS101", "5")):
            self.refuse(self.school.grades.supply, *values)

    def test_removing_also_removes_the_grades(self):
        self.school.grades.supply("00777", "CS101", "30")
        self.school.students.remove("00777")
        self.assertEqual(self.school.grades.students_per_course(), {})
        self.school.students.add(Student("00777", "Test One"))
        self.school.grades.supply("00777", "CS101", "30")
        self.school.courses.remove("CS101")
        self.assertEqual(self.school.grades.for_student("00777"), [])

    def test_max_grade_cannot_go_under_a_saved_grade(self):
        self.school.grades.supply("00777", "CS101", "40")
        self.refuse(self.school.courses.edit, "CS101", "Intro", "39")

    def test_editing_hours_counts_what_is_left(self):
        student = self.school.students.get("00777")
        student.remaining_hours, student.registered_hours = "47", "18"
        self.school.students.edit(student)
        self.assertEqual(self.school.students.get("00777").after_fall_hours, 29)


class FilesTest(SchoolTest):
    def test_damaged_files_are_never_overwritten(self):
        for text in ("{broken", "[]", '{"1": "text"}'):
            self.write("students.json", text)
            with self.assertRaises(DataError):
                self.school.students.add(Student("A01", "New Student"))
            self.assertEqual(self.read("students.json"), text)
        self.write("grades.csv", "1,CS101,abc\n")
        with self.assertRaises(DataError):
            self.school.grades.for_student("1")

    def test_a_failed_save_keeps_the_old_file(self):
        before = self.read("students.json")
        with mock.patch("app.storage.os.replace", side_effect=OSError(28, "No space left")):
            with self.assertRaises(DataError):
                self.school.students.add(Student("A01", "New Student"))
        self.assertEqual(self.read("students.json"), before)

    def test_old_files_with_two_grades(self):
        self.write("grades.csv", "00777,CS101,10\n00777,CS101,20\n")
        self.assertEqual([grade.value for grade in self.school.grades.for_student("00777")], [20])

    def test_mode_is_remembered(self):
        self.assertEqual(self.school.settings.get("mode", "Light"), "Light")
        self.school.settings.set("mode", "Dark")
        self.assertEqual(School(self.folder).settings.get("mode", "Light"), "Dark")
        self.write("settings.json", "broken")
        self.assertEqual(self.school.settings.get("mode", "Light"), "Light")

    def test_report_shows_text_not_code(self):
        self.write("students.json", json.dumps({"00777": {"name": "<script>x</script>"}}))
        self.write("courses.json", json.dumps({"CS101": {"name": "<img src=x>", "max_grade": "50"}}))
        self.school.grades.supply("00777", "CS101", "30")
        with open(write_student_report(self.school, "00777"), encoding="utf-8") as file:
            page = file.read()
        self.assertNotIn("<script>", page)
        self.assertNotIn("<img", page)
        self.assertIn("&lt;script&gt;", page)


class GraduationTest(unittest.TestCase):
    def test_terms_and_needs(self):
        def student(left, first="Complete", second="Complete", semester=""):
            return Student("1", "Test", after_fall_hours=left, internship1=first, internship2=second,
                           semester=semester, program="Computer Science Technology", cgpa=3.0)
        self.assertEqual([graduation.term(student(left)) for left in (23, 24, None)], ["Spring", "Summer", ""])
        self.assertEqual(graduation.term(student(10, semester="Summer 2027")), "Summer")
        self.assertEqual([graduation.needs_petition(student(left)) for left in (27, 28)], [False, True])
        self.assertEqual(graduation.needs(student(30, "Incomplete", "Not Complete")), "Petition, Internship 1 and 2")
        self.assertEqual(graduation.needs(student(10)), "")
        summary = GraduationSummary([student(10), student(30), student(None)])
        self.assertEqual((summary.total, summary.spring, summary.summer, summary.petitions), (2, 1, 1, 1))
        self.assertEqual(summary.by_program(), {"Computer Science": [1, 1]})

    def test_cgpa_groups(self):
        values = (1.9, 2.0, 2.4, 2.5, 2.9, 3.5, 3.9, 4.0, 4.2, 0.0)
        groups = GraduationSummary([Student("1", "T", cgpa=value, after_fall_hours=1) for value in values]).cgpa_groups()
        self.assertEqual(list(groups.values()), [2, 2, 2, 0, 2, 2])

    def test_no_students(self):
        summary = GraduationSummary([])
        self.assertEqual((summary.total, summary.average_cgpa, summary.by_program()), (0, 0, {}))


class ExcelTest(SchoolTest):
    def sheet(self, *rows, titles=TITLES):
        book = Workbook()
        book.active.append(["Notes"])
        page = book.create_sheet("all")
        page.append(titles)
        for row in rows:
            page.append(row)
        path = self.path("sheet.xlsx")
        book.save(path)
        return path

    def test_import_keeps_what_the_sheet_does_not_have(self):
        path = self.sheet(["00777", "Test  One Full", "Computer Science Technology", 3.2, 105, 16, 32, 16,
                           "Complete", "Incomplete", "Spring 2027"],
                          [999900001, "Test Two", "Computer Science Technology", 2.1, 85, 19, 52, 33,
                           "Complete", "Complete", "Summer 2027"], [None] * 11,
                          [999900001, "Twice", "", 2, 1, 1, 1, 1, "", "", ""],
                          [999900002, "Bad Number", "", "high", 1, 1, 1, 1, "", "", ""],
                          [999900003, "=1+1", "", 2, 1, 1, 1, 1, "", "", ""])
        students, problems = ExcelImporter(path).read()
        self.assertEqual(len(problems), 3)
        self.assertEqual(self.school.students.merge(students), (1, 1))
        first = self.school.students.get("00777")
        self.assertEqual((first.name, first.birthdate, first.after_fall_hours), ("Test One Full", "2005-03-02", 16))
        self.assertTrue(graduation.needs_petition(self.school.students.get("999900001")))

    def test_files_that_are_not_the_sheet(self):
        self.write("fake.xlsx", "not excel")
        self.write("notes.txt", "text")
        for path in (self.path("fake.xlsx"), self.path("notes.txt"), self.path("none.xlsx"),
                     self.sheet([1], titles=["Something"])):
            with self.assertRaises(ValidationError):
                ExcelImporter(path).read()


class MenuTest(SchoolTest):
    def type(self, *answers):
        out = io.StringIO()
        with mock.patch.object(builtins, "input", side_effect=answers), mock.patch("app.menu.os.system"), \
                contextlib.redirect_stdout(out):
            Menu(self.school).run()
        return out.getvalue()

    def test_mistakes_do_not_close_the_menu(self):
        text = self.type("9", "x", "²", "3", "1", "00777", "NONE", "5", "1", "00777", "CS101", "abc", "5", "5")
        self.assertIn("Course not found.", text)
        self.assertIn("Grade must be a number.", text)

    def test_every_option(self):
        text = self.type("1", "2", "A01", "Name With Spaces", "2004-01-01", "3", "A01", "New Name", "", "1",
                         "4", "A01", "y", "5",
                         "2", "2", "CS102", "Networks", "100", "3", "CS102", "Networks 2", "90", "1", "4", "CS102",
                         "y", "5",
                         "3", "1", "00777", "CS101", "40", "2", "00777", "3", "00777", "4", "5",
                         "4", "1", "3", "5")
        for part in ("Student added.", "New Name", "2004-01-01", "Student removed.", "Networks 2", "Course removed.",
                     "Grade saved.", "00777_results.html", "Expected graduates: 0"):
            self.assertIn(part, text)
        self.assertIn("already exists", self.type("1", "2", "00777", "Test One", "", "5", "5"))


if __name__ == "__main__":
    unittest.main()
