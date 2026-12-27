"""Run this file to open the window."""
import os
import sys
from tkinter import messagebox

from app.storage import DataError
from app.ui.window import StudentsManagementApp

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")

if __name__ == "__main__":
    try:
        app = StudentsManagementApp(DATA)
    except DataError as error:
        messagebox.showerror("Students Management System", str(error))
        sys.exit(1)
    app.mainloop()
