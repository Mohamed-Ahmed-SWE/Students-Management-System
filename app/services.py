"""The rules of the program. The window and the menu both use these classes."""
import os
import re
import unicodedata
from datetime import datetime

from app.models import Course, Grade
from app.storage import CourseStore, GradeStore, Settings, StudentStore


class ValidationError(Exception):
    """Something the user typed is not right."""


def check_code(code, what):
    code = code.strip()
    if len(code) < 3:
        raise ValidationError(f"{what} code must be at least 3 characters.")
    if not re.fullmatch(r"[A-Za-z0-9_-]{3,30}", code):
        raise ValidationError(f"{what} code can only have English letters, numbers, - and _.")
    return code


def check_person_name(name):
    name = " ".join(name.split())
    if not 2 <= len(name) <= 100:
        raise ValidationError("Name must be between 2 and 100 characters.")
    # Letters and their marks in any language, so Arabic names work too
    if not all(unicodedata.category(letter)[0] in "LM" or letter in " .'-" for letter in name):
        raise ValidationError("Name can only have letters and spaces.")
    return name


def check_course_name(name):
    name = " ".join(name.split())
    if not 2 <= len(name) <= 100 or not name.isprintable():
        raise ValidationError("Course name must be between 2 and 100 characters.")
    return name


def check_birthdate(text):
    text = text.strip()
    if not text:
        return ""
    try:
        date = datetime.strptime(text, "%Y-%m-%d")
    except ValueError:
        raise ValidationError("Birthdate must look like 2005-03-12.")
    if not 1900 <= date.year or date > datetime.now():
        raise ValidationError("Birthdate must be between 1900 and today.")
    return date.strftime("%Y-%m-%d")


def check_number(text, what, low, high, kind=int):
    """An empty text is allowed and means "not known"."""
    text = str(text).strip()
    if not text:
        return None
    try:
        number = kind(text)
    except ValueError:
        raise ValidationError(f"{what} must be a number.")
    if not low <= number <= high:
        raise ValidationError(f"{what} must be between {low} and {high}.")
    return number


class StudentService:
    def __init__(self, store, grades):
        self.store = store
        self.grades = grades

    def all(self):
        return self.store.load()

    def get(self, code):
        students = self.all()
        if code.strip() not in students:
            raise ValidationError("Student not found.")
        return students[code.strip()]

    def _checked(self, student):
        student.code = check_code(student.code, "Student")
        student.name = check_person_name(student.name)
        student.birthdate = check_birthdate(student.birthdate)
        student.cgpa = check_number(student.cgpa or "", "CGPA", 0, 5, float)
        for name, label in (("passed_hours", "Passed hours"), ("registered_hours", "Registered hours"),
                            ("remaining_hours", "Remaining hours")):
            value = getattr(student, name)
            setattr(student, name, check_number("" if value is None else value, label, 0, 300))
        return student

    def add(self, student):
        student = self._checked(student)
        students = self.all()
        if student.code in students:
            raise ValidationError("A student with this code already exists.")
        self._count_after_fall(student)
        students[student.code] = student
        self.store.save(students)

    def edit(self, student):
        student = self._checked(student)
        students = self.all()
        if student.code not in students:
            raise ValidationError("Student not found.")
        old = students[student.code]
        if (old.registered_hours, old.remaining_hours) != (student.registered_hours, student.remaining_hours):
            self._count_after_fall(student)
        students[student.code] = student
        self.store.save(students)

    @staticmethod
    def _count_after_fall(student):
        if student.remaining_hours is None:
            student.after_fall_hours = None
        else:
            student.after_fall_hours = max(0, student.remaining_hours - (student.registered_hours or 0))

    def remove(self, code):
        """Remove the student and their grades."""
        students = self.all()
        if code not in students:
            raise ValidationError("Student not found.")
        del students[code]
        grades = {key: grade for key, grade in self.grades.load().items() if grade.student_code != code}
        self.store.save(students)
        self.grades.save(grades)

    def merge(self, imported):
        """Add new students and update the old ones. Values that the sheet does not have stay."""
        students = self.all()
        added = 0
        for code, student in imported.items():
            if code in students:
                values = {**students[code].to_dict(), **student.to_dict()}
                student = type(student).from_dict(code, values)
            else:
                added += 1
            students[code] = student
        self.store.save(students)
        return added, len(imported) - added


class CourseService:
    def __init__(self, store, grades):
        self.store = store
        self.grades = grades

    def all(self):
        return self.store.load()

    def _checked(self, code, name, max_grade):
        code = check_code(code, "Course").upper()
        max_grade = check_number(max_grade, "Max grade", 1, 1000)
        if max_grade is None:
            raise ValidationError("Max grade is required.")
        return Course(code, check_course_name(name), max_grade)

    def add(self, code, name, max_grade):
        course = self._checked(code, name, max_grade)
        courses = self.all()
        if course.code in courses:
            raise ValidationError("A course with this code already exists.")
        courses[course.code] = course
        self.store.save(courses)

    def edit(self, code, name, max_grade):
        course = self._checked(code, name, max_grade)
        courses = self.all()
        if course.code not in courses:
            raise ValidationError("Course not found.")
        highest = max((grade.value for grade in self.grades.load().values()
                       if grade.course_code == course.code), default=0)
        if course.max_grade < highest:
            raise ValidationError(f"A student already has {highest} in this course.")
        courses[course.code] = course
        self.store.save(courses)

    def remove(self, code):
        """Remove the course and its grades."""
        courses = self.all()
        if code not in courses:
            raise ValidationError("Course not found.")
        del courses[code]
        grades = {key: grade for key, grade in self.grades.load().items() if grade.course_code != code}
        self.store.save(courses)
        self.grades.save(grades)


class GradeService:
    def __init__(self, store, students, courses):
        self.store = store
        self.students = students
        self.courses = courses

    def for_student(self, code):
        return [grade for grade in self.store.load().values() if grade.student_code == code]

    def supply(self, student_code, course_code, value):
        """Save a grade. A second grade for the same course replaces the first."""
        student = self.students.get(student_code)
        course = self.courses.all().get(course_code.strip().upper())
        if course is None:
            raise ValidationError("Course not found.")
        value = check_number(value, "Grade", 0, course.max_grade)
        if value is None:
            raise ValidationError("Grade is required.")
        grades = self.store.load()
        replaced = (student.code, course.code) in grades
        grades[student.code, course.code] = Grade(student.code, course.code, value)
        self.store.save(grades)
        return replaced

    def students_per_course(self):
        counts = {}
        for grade in self.store.load().values():
            counts[grade.course_code] = counts.get(grade.course_code, 0) + 1
        return counts


class School:
    """Connects the files with the rules. The window and the menu start from here."""

    def __init__(self, folder):
        self.folder = folder
        grades = GradeStore(os.path.join(folder, "grades.csv"))
        self.students = StudentService(StudentStore(os.path.join(folder, "students.json")), grades)
        self.courses = CourseService(CourseStore(os.path.join(folder, "courses.json")), grades)
        self.grades = GradeService(grades, self.students, self.courses)
        self.settings = Settings(os.path.join(folder, "settings.json"))
