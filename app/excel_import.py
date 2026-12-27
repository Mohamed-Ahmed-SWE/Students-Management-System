"""Reads students from the university's Excel sheet."""
import os

from openpyxl import load_workbook

from app.models import Student
from app.services import ValidationError, check_code, check_number, check_person_name

MAX_SIZE = 20 * 1024 * 1024
MAX_EMPTY_ROWS = 50

# The column titles as they are in the sheet, in small letters. "regsitered" is a typo in it.
COLUMNS = {
    "id": "code", "name": "name", "program": "program", "gender": "gender", "level": "level",
    "cgpa": "cgpa", "passed ch": "passed_hours", "regsitered ch": "registered_hours",
    "registered ch": "registered_hours", "remaining ch": "remaining_hours",
    "remain after fall": "after_fall_hours", "internship 1": "internship1", "internship 2": "internship2",
    "expected graduation semester": "semester", "advisor": "advisor", "program head": "program_head",
}
HOURS = ("passed_hours", "registered_hours", "remaining_hours", "after_fall_hours")


class ExcelImporter:
    def __init__(self, path):
        self.path = path

    def read(self):
        """Give back the students, and a list of the rows that could not be read."""
        if not self.path.lower().endswith(".xlsx"):
            raise ValidationError("Choose an Excel file that ends with .xlsx")
        try:
            if os.path.getsize(self.path) > MAX_SIZE:
                raise ValidationError("This file is too big.")
            book = load_workbook(self.path, read_only=True, data_only=True)
        except ValidationError:
            raise
        except Exception:  # openpyxl raises many kinds of errors for a file that is not Excel
            raise ValidationError("This file could not be opened. Is it a real Excel file, and is it closed in Excel?")
        try:
            for sheet in book.worksheets:
                rows = sheet.iter_rows(max_col=40, values_only=True)
                fields = [COLUMNS.get(str(title or "").strip().lower()) for title in next(rows, ())]
                if "code" in fields and "name" in fields:
                    return self._read_rows(rows, fields)
        finally:
            book.close()
        raise ValidationError('No sheet has the columns "ID" and "Name".')

    def _read_rows(self, rows, fields):
        students, problems, empty = {}, [], 0
        for number, row in enumerate(rows, start=2):
            values = {field: value for field, value in zip(fields, row) if field and value is not None}
            if not values:
                empty += 1
                if empty > MAX_EMPTY_ROWS:
                    break
                continue
            empty = 0
            try:
                student = self._student(values)
                if student.code in students:
                    raise ValidationError("This ID is in the sheet twice.")
                students[student.code] = student
            except ValidationError as error:
                problems.append(f"Row {number}: {error}")
        return students, problems

    @staticmethod
    def _student(values):
        code = values.pop("code", "")
        if isinstance(code, float) and code.is_integer():
            code = int(code)
        student = Student(check_code(str(code), "Student"), check_person_name(str(values.pop("name", ""))))
        for field, value in values.items():
            if field == "cgpa":
                value = check_number(value, "CGPA", 0, 5, float)
            elif field in HOURS:
                value = check_number(value, "Hours", 0, 300, lambda text: int(float(text)))
            else:
                value = " ".join(str(value).split())
            setattr(student, field, value)
        if student.after_fall_hours is None and student.remaining_hours is not None:
            student.after_fall_hours = max(0, student.remaining_hours - (student.registered_hours or 0))
        return student
