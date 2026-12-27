"""The things the program works with: a student, a course and a grade."""
from dataclasses import asdict, dataclass, fields


@dataclass
class Student:
    code: str
    name: str
    birthdate: str = ""
    program: str = ""
    gender: str = ""
    level: str = ""
    cgpa: float = None
    passed_hours: int = None
    registered_hours: int = None
    remaining_hours: int = None
    after_fall_hours: int = None
    internship1: str = ""
    internship2: str = ""
    semester: str = ""
    advisor: str = ""
    program_head: str = ""

    @classmethod
    def from_dict(cls, code, data):
        known = {field.name for field in fields(cls)} - {"code"}
        values = {key: value for key, value in data.items() if key in known}
        values.setdefault("name", "")
        return cls(code=code, **values)

    def to_dict(self):
        """Only the filled values, without the code, which is the key in the file."""
        return {key: value for key, value in asdict(self).items()
                if key != "code" and value not in (None, "")}


@dataclass
class Course:
    code: str
    name: str
    max_grade: int = 100


@dataclass
class Grade:
    student_code: str
    course_code: str
    value: int
