"""The same program as a menu in the terminal."""
import os

from app.excel_import import ExcelImporter
from app.graduation import GraduationSummary
from app.models import Student
from app.reports import write_student_report
from app.services import ValidationError
from app.storage import DataError


class Menu:
    def __init__(self, school):
        self.school = school

    def run(self):
        self.choose("Main menu", {"Students": self.students, "Courses": self.courses, "Grades": self.grades,
                                  "Graduation": self.graduation}, "Exit")

    def choose(self, title, options, last="Back"):
        """Show the options until the user goes back. A mistake shows a message and the menu stays."""
        names = list(options)
        while True:
            print(f"\n{title}\n{'-' * len(title)}")
            for number, name in enumerate(names + [last], start=1):
                print(f"{number}. {name}")
            choice = input("Enter your choice: ").strip()
            if choice == str(len(names) + 1):
                return
            if not choice.isascii() or not choice.isdigit() or not 1 <= int(choice) <= len(names):
                print("Invalid choice. Please try again.")
                continue
            os.system("cls" if os.name == "nt" else "clear")
            try:
                options[names[int(choice) - 1]]()
            except (ValidationError, DataError) as error:
                print(error)

    def students(self):
        self.choose("Students", {"List students": self.list_students, "Add student": self.add_student,
                                 "Edit student": self.edit_student, "Remove student": self.remove_student})

    def courses(self):
        self.choose("Courses", {"List courses": self.list_courses, "Add course": self.add_course,
                                "Edit course": self.edit_course, "Remove course": self.remove_course})

    def grades(self):
        self.choose("Grades", {"Supply grade": self.supply_grade, "Print student result (HTML)": self.report,
                               "Show student results": self.show_results,
                               "Show students in each course": self.show_registration})

    def graduation(self):
        self.choose("Graduation", {"Summary": self.summary, "Import from Excel": self.import_excel})

    def list_students(self):
        students = self.school.students.all()
        for student in students.values():
            print(f"{student.code:<14}{student.name:<45}{student.birthdate}")
        print(f"{len(students)} students")

    def add_student(self):
        self.school.students.add(Student(input("Student code: "), input("Name: "),
                                         input("Birthdate (YYYY-MM-DD): ")))
        print("Student added.")

    def edit_student(self):
        student = self.school.students.get(input("Student code: "))
        student.name = input(f"New name [{student.name}]: ").strip() or student.name
        student.birthdate = input(f"New birthdate [{student.birthdate}]: ").strip() or student.birthdate
        self.school.students.edit(student)
        print("Student updated.")

    def remove_student(self):
        student = self.school.students.get(input("Student code: "))
        if self.sure(f"Remove {student.name} and their grades?"):
            self.school.students.remove(student.code)
            print("Student removed.")

    def list_courses(self):
        for course in self.school.courses.all().values():
            print(f"{course.code:<10}{course.name:<45}{course.max_grade}")

    def add_course(self):
        self.school.courses.add(input("Course code: "), input("Name: "), input("Max grade: "))
        print("Course added.")

    def edit_course(self):
        self.school.courses.edit(input("Course code: "), input("New name: "), input("New max grade: "))
        print("Course updated.")

    def remove_course(self):
        code = input("Course code: ").strip().upper()
        if self.sure(f"Remove {code} and its grades?"):
            self.school.courses.remove(code)
            print("Course removed.")

    def supply_grade(self):
        replaced = self.school.grades.supply(input("Student code: "), input("Course code: "), input("Grade: "))
        print("The old grade was replaced." if replaced else "Grade saved.")

    def report(self):
        print("Report saved:", write_student_report(self.school, input("Student code: ")))

    def show_results(self):
        student = self.school.students.get(input("Student code: "))
        grades = self.school.grades.for_student(student.code)
        self.bars({grade.course_code: grade.value for grade in grades}, 100)

    def show_registration(self):
        counts = self.school.grades.students_per_course()
        self.bars(counts, max(counts.values(), default=1))

    def summary(self):
        summary = GraduationSummary(self.school.students.all().values())
        print(f"Expected graduates: {summary.total}\nSpring: {summary.spring}\nSummer: {summary.summer}\n"
              f"Need a petition: {summary.petitions}\nInternship missing: {summary.internships}\n"
              f"Average CGPA: {summary.average_cgpa:.2f}\n")
        for program, (spring, summer) in summary.by_program().items():
            print(f"{program:<42}{spring + summer:>4}")

    def import_excel(self):
        students, problems = ExcelImporter(input("Excel file: ").strip().strip('"')).read()
        added, updated = self.school.students.merge(students)
        print(f"{added} students added, {updated} updated, {len(problems)} rows skipped.")
        for problem in problems:
            print(problem)

    @staticmethod
    def sure(question):
        return input(f"{question} (y/n): ").strip().lower() == "y"

    @staticmethod
    def bars(values, highest):
        if not values:
            print("Nothing to show yet.")
        for name, value in values.items():
            print(f"{name:<10}{'#' * round(30 * value / highest):<31}{value}")
