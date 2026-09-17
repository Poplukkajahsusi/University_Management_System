"""
config.py

Central configuration file for the University Management System.

Stores application details, file paths for CSV-based data storage,
default admin credentials, user roles, and console color settings.
Also provides small, reusable UI helper functions (clearing the
screen and printing section headers) so every module shares the
same consistent look and feel.

Every other module should import what it needs from here instead of
hardcoding values, so the whole system stays easy to maintain.
"""

import os
from colorama import init, Fore, Style

# Initialise Colorama so ANSI colors render correctly on Windows too.
# autoreset=True means color automatically resets after every print().
init(autoreset=True)


# APPLICATION INFORMATION
APP_NAME = "University Management System"
APP_VERSION = "1.0.0"
APP_AUTHOR = "Ujjoy Kesh"
APP_CLASS = "XII-B"


# FILE & DIRECTORY PATHS
# Root folder of the project (the folder containing this file)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Folder where all CSV data files live
DATABASE_DIR = os.path.join(BASE_DIR, "database")

# Individual CSV file paths
USERS_CSV = os.path.join(DATABASE_DIR, "users.csv")
STUDENTS_CSV = os.path.join(DATABASE_DIR, "students.csv")
TEACHERS_CSV = os.path.join(DATABASE_DIR, "teachers.csv")
ATTENDANCE_CSV = os.path.join(DATABASE_DIR, "attendance.csv")
MARKS_CSV = os.path.join(DATABASE_DIR, "marks.csv")
FEES_CSV = os.path.join(DATABASE_DIR, "fees.csv")
LIBRARY_CSV = os.path.join(DATABASE_DIR, "library.csv")
TIMETABLE_CSV = os.path.join(DATABASE_DIR, "timetable.csv")
DEPARTMENTS_CSV = os.path.join(DATABASE_DIR, "departments.csv")
COURSES_CSV = os.path.join(DATABASE_DIR, "courses.csv")

# All CSV paths grouped together (handy for backup.py and startup checks)
ALL_CSV_FILES = [
    USERS_CSV, STUDENTS_CSV, TEACHERS_CSV, ATTENDANCE_CSV, MARKS_CSV,
    FEES_CSV, LIBRARY_CSV, TIMETABLE_CSV, DEPARTMENTS_CSV, COURSES_CSV,
]

# Ensure the database folder exists the moment config is imported, so
# no other module has to worry about it.
try:
    os.makedirs(DATABASE_DIR, exist_ok=True)
except OSError as error:
    print(f"Warning: could not create database directory -> {error}")


# =============================================================================
# DEFAULT ADMIN CREDENTIALS
# =============================================================================
# Seeds users.csv on first run and guarantees the system always has at
# least one working administrator account.
# NOTE: kept as plain text for simplicity in this academic project; a
# production system would hash and salt this instead.
DEFAULT_ADMIN_USERNAME = "admin"
DEFAULT_ADMIN_PASSWORD = "admin123"
DEFAULT_ADMIN_ROLE = "admin"


# USER ROLES
ROLE_ADMIN = "admin"
ROLE_TEACHER = "teacher"
ROLE_STUDENT = "student"


# =============================================================================
# COLOR CONSTANTS (Colorama)
# =============================================================================
COLOR_SUCCESS = Fore.GREEN
COLOR_ERROR = Fore.RED
COLOR_WARNING = Fore.YELLOW
COLOR_INFO = Fore.CYAN
COLOR_HEADER = Fore.MAGENTA + Style.BRIGHT
COLOR_TITLE = Fore.BLUE + Style.BRIGHT
COLOR_PROMPT = Fore.WHITE + Style.BRIGHT
COLOR_RESET = Style.RESET_ALL

# Width (characters) used for banners/separators across the whole app
SCREEN_WIDTH = 60


# =============================================================================
# UI HELPER FUNCTIONS
# =============================================================================
def clear_screen():
    """
    Clear the console screen.

    Uses 'cls' on Windows and 'clear' on Unix-based systems, so the
    same function works regardless of where the program runs.
    """
    try:
        os.system("cls" if os.name == "nt" else "clear")
    except Exception:
        # Fallback if the OS call is unavailable for any reason
        print("\n" * 100)


def print_header(title):
    """
    Print a uniformly styled section header used by every menu and
    screen in the application, so the program feels consistent.

    Parameters:
        title (str): The heading text to display inside the banner.
    """
    try:
        print(COLOR_HEADER + "=" * SCREEN_WIDTH)
        print(COLOR_HEADER + title.upper().center(SCREEN_WIDTH))
        print(COLOR_HEADER + "=" * SCREEN_WIDTH + COLOR_RESET)
    except Exception:
        # Plain-text fallback so the program never crashes over styling
        print("=" * SCREEN_WIDTH)
        print(title.upper().center(SCREEN_WIDTH))
        print("=" * SCREEN_WIDTH)


# =============================================================================
# SELF-TEST (runs only when this file is executed directly, not on import)
# =============================================================================
if __name__ == "__main__":
    clear_screen()
    print_header(APP_NAME)
    print(COLOR_INFO + f"Version {APP_VERSION}" + COLOR_RESET)
    print(COLOR_INFO + f"Developed by {APP_AUTHOR}, Class {APP_CLASS}" + COLOR_RESET)
    print(COLOR_INFO + f"Database folder: {DATABASE_DIR}" + COLOR_RESET)
