"""Counts who can graduate and what is still missing."""

SPRING_LIMIT = 23    # The most hours a student can take in spring, as in the university's sheet
PETITION_FROM = 28   # With this many hours left after fall, the student needs an exception

SPRING, SUMMER = "Spring", "Summer"


def short_program(name):
    """"Computer Science Technology" -> "Computer Science", to fit in charts and tables."""
    for ending in (" Program", " Technology"):
        name = name.removesuffix(ending)
    return name


def term(student):
    """Spring, Summer, or nothing if it is not known."""
    for name in (SPRING, SUMMER):
        if student.semester.startswith(name):
            return name
    if student.after_fall_hours is None:
        return ""
    return SPRING if student.after_fall_hours <= SPRING_LIMIT else SUMMER


def needs_petition(student):
    return (student.after_fall_hours or 0) >= PETITION_FROM


def missing_internships(student):
    return [number for number, state in ((1, student.internship1), (2, student.internship2))
            if state and state != "Complete"]


def needs(student):
    """What the student still has to do, in words."""
    parts = ["Petition"] if needs_petition(student) else []
    missing = missing_internships(student)
    if missing:
        parts.append("Internship " + " and ".join(map(str, missing)))
    return ", ".join(parts)


class GraduationSummary:
    """Totals for the students who are expected to graduate."""

    def __init__(self, students):
        self.students = [student for student in students if term(student)]

    def count(self, test):
        return sum(1 for student in self.students if test(student))

    @property
    def total(self):
        return len(self.students)

    @property
    def spring(self):
        return self.count(lambda student: term(student) == SPRING)

    @property
    def summer(self):
        return self.count(lambda student: term(student) == SUMMER)

    @property
    def petitions(self):
        return self.count(needs_petition)

    @property
    def internships(self):
        return self.count(missing_internships)

    @property
    def average_cgpa(self):
        values = [student.cgpa for student in self.students if student.cgpa is not None]
        return sum(values) / len(values) if values else 0

    def by_program(self):
        """{program: (spring, summer)}, the biggest program first."""
        counts = {}
        for student in self.students:
            pair = counts.setdefault(short_program(student.program) or "Not set", [0, 0])
            pair[term(student) == SUMMER] += 1
        return dict(sorted(counts.items(), key=lambda item: (-sum(item[1]), item[0])))

    def cgpa_groups(self):
        """How many students are in each half point of CGPA."""
        groups = {"Below 2.0": 0, "2.0 - 2.4": 0, "2.5 - 2.9": 0, "3.0 - 3.4": 0, "3.5 - 3.9": 0, "4.0 +": 0}
        names = list(groups)
        for student in self.students:
            if student.cgpa is not None:
                groups[names[min(5, max(0, int(round(student.cgpa * 10) // 5) - 3))]] += 1
        return groups
