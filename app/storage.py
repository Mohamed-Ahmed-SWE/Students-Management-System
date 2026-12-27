"""Reads and writes the data files. Nothing else in the program opens them."""
import csv
import json
import os

from app.models import Course, Grade, Student


class DataError(Exception):
    """A data file cannot be read or saved."""


def write_safely(path, write):
    """Write to a new file first, so a crash never leaves half a file."""
    temporary = path + ".tmp"
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(temporary, "w", encoding="utf-8", newline="") as file:
            write(file)
        os.replace(temporary, path)
    except OSError as error:
        raise DataError(f"Could not save {os.path.basename(path)}: {error.strerror}")


class JsonFile:
    def __init__(self, path):
        self.path = path

    def read(self):
        if not os.path.exists(self.path):
            return {}
        try:
            with open(self.path, encoding="utf-8") as file:
                text = file.read()
            data = json.loads(text) if text.strip() else {}
        except (OSError, ValueError):
            data = None
        if not isinstance(data, dict) or not all(isinstance(value, dict) for value in data.values()):
            # Stop here. Going on with an empty list would erase everything on the next save.
            raise DataError(f"{os.path.basename(self.path)} is damaged. Nothing was changed. "
                            "Fix the file or restore a copy of it.")
        return data

    def write(self, data):
        write_safely(self.path, lambda file: json.dump(data, file, indent=4, ensure_ascii=False))


class StudentStore(JsonFile):
    def load(self):
        return {code: Student.from_dict(code, data) for code, data in self.read().items()}

    def save(self, students):
        self.write({code: student.to_dict() for code, student in students.items()})


class CourseStore(JsonFile):
    def load(self):
        try:
            return {code: Course(code, data["name"], int(data["max_grade"]))
                    for code, data in self.read().items()}
        except (KeyError, ValueError, TypeError):
            raise DataError(f"{os.path.basename(self.path)} is damaged. Nothing was changed.")

    def save(self, courses):
        self.write({code: {"name": course.name, "max_grade": course.max_grade}
                    for code, course in courses.items()})


class GradeStore:
    def __init__(self, path):
        self.path = path

    def load(self):
        """One grade for each student and course. If the file has two, the last one counts."""
        if not os.path.exists(self.path):
            return {}
        grades = {}
        try:
            with open(self.path, encoding="utf-8", newline="") as file:
                for row in csv.reader(file):
                    if row:
                        grades[row[0], row[1]] = Grade(row[0], row[1], int(row[2]))
        except (OSError, ValueError, IndexError):
            raise DataError(f"{os.path.basename(self.path)} is damaged. Nothing was changed.")
        return grades

    def save(self, grades):
        rows = [(grade.student_code, grade.course_code, grade.value) for grade in grades.values()]
        write_safely(self.path, lambda file: csv.writer(file).writerows(rows))


class Settings(JsonFile):
    """Small choices to remember, such as dark mode."""

    def get(self, name, default):
        try:
            return self.read().get("settings", {}).get(name, default)
        except DataError:
            return default

    def set(self, name, value):
        self.write({"settings": {name: value}})
