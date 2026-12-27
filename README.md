# Students Management System

A desktop program for students, courses, grades and graduation, written in **Python** with **CustomTkinter**. It works on Windows and Linux, in light and dark mode, and also as a menu in the terminal.

It was one of my first projects at university. Built alone for the Python course, in the first term of year 1.

![The overview page](docs/screenshots/overview.png)

## Demo video



https://github.com/user-attachments/assets/4d85fbe4-2783-4fc5-a52f-19eacbd1edf8


[Watch the demo](docs/demo.mp4)

## Features

- **Overview:** the number of expected graduates, their programs, terms and CGPA in charts
- **Graduation:** who graduates in spring or summer, who needs a petition, and whose internship is missing
- **Students and courses:** add, edit, remove, search, filter and sort
- **Grades:** a chart for each student, the number of students in each course, and an HTML report
- **Excel import:** read the students from the university's sheet, and update them later from a newer one
- **Light and dark mode:** the program remembers your choice

## Screenshots

| Graduation | Grades |
|---|---|
| ![Students who need a petition](docs/screenshots/graduation.png) | ![One student's grades in a chart](docs/screenshots/grades.png) |

Dark mode:

![The overview page in dark mode](docs/screenshots/dark.png)

The numbers in the pictures and the video are real. The names and codes are replaced, for privacy.

## How it works

```mermaid
flowchart LR
    G[GUI.py<br>window] --> S[services.py<br>rules]
    M[main.py<br>terminal menu] --> S
    X[excel_import.py] --> S
    S --> T[storage.py<br>files]
    T --> D[(data/)]
```

| File | What it does |
|---|---|
| `app/models.py` | Student, Course and Grade |
| `app/storage.py` | Reads and saves the files |
| `app/services.py` | Checks the values and applies the rules |
| `app/graduation.py` | Counts terms, petitions and internships |
| `app/excel_import.py` | Reads the Excel sheet |
| `app/reports.py` | Makes the HTML report |
| `app/menu.py` | The terminal menu |
| `app/ui/` | The window: colours, charts, shared parts and pages |

## How to run

You need Python 3.11 or later. On Linux, also install Tkinter: `sudo apt install python3-tk`

```
pip install -r requirements.txt
python GUI.py
```

To try it with data, press **Import Excel** and choose `sample/students.xlsx`.

For the terminal menu, run `python main.py`. For the tests, run `python -m unittest discover -s tests -t .`

## Your data

Everything is saved in the `data` folder on your computer. Git ignores the students, the grades and your Excel files, so they are not uploaded. The program starts empty, with the courses only.

The Excel sheet needs the columns `ID` and `Name`. It also reads `Program`, `Gender`, `Level`, `CGPA`, `Passed CH`, `Registered CH`, `Remaining CH`, `Remain after fall`, `Internship 1`, `Internship 2`, `Expected Graduation Semester`, `Advisor` and `Program Head`.

The limits for spring hours and petitions are two numbers at the top of `app/graduation.py`.

## License

MIT. See [LICENSE](LICENSE).
