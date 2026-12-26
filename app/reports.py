"""Makes the HTML page with one student's results."""
import os
from html import escape

from app.storage import write_safely

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Results for {name}</title>
<style>
body {{ font-family: "Segoe UI", Arial, sans-serif; background: #f3f6f4; color: #17251e; margin: 0; padding: 40px 16px; }}
main {{ max-width: 720px; margin: auto; background: #fff; border: 1px solid #dfe7e2; border-radius: 14px; padding: 28px 32px; }}
h1 {{ margin: 0 0 4px; font-size: 24px; }}
p {{ margin: 0 0 20px; color: #5c6b63; }}
table {{ border-collapse: collapse; width: 100%; }}
th, td {{ text-align: left; padding: 10px 8px; border-bottom: 1px solid #e6ece8; }}
th {{ color: #5c6b63; font-size: 13px; }}
.number {{ text-align: right; font-variant-numeric: tabular-nums; }}
</style>
</head>
<body>
<main>
<h1>{name}</h1>
<p>Student code {code}</p>
<table>
<tr><th>Code</th><th>Course</th><th class="number">Grade</th><th class="number">Out of</th></tr>
{rows}
</table>
</main>
</body>
</html>
"""


def write_student_report(school, code):
    """Write the page and give back where it is."""
    student = school.students.get(code)
    courses = school.courses.all()
    rows = []
    for grade in school.grades.for_student(student.code):
        course = courses.get(grade.course_code)
        rows.append("<tr><td>{}</td><td>{}</td><td class=\"number\">{}</td><td class=\"number\">{}</td></tr>".format(
            escape(grade.course_code), escape(course.name if course else ""), grade.value,
            course.max_grade if course else ""))
    if not rows:
        rows = ['<tr><td colspan="4">No grades yet</td></tr>']
    page = PAGE.format(name=escape(student.name), code=escape(student.code), rows="\n".join(rows))
    path = os.path.abspath(os.path.join(school.folder, "reports", f"{student.code}_results.html"))
    write_safely(path, lambda file: file.write(page))
    return path
