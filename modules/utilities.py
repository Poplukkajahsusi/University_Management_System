"""
modules/utilities.py

Shared helper functions used across the University Management System.

Covers three things every other module needs:
    1. Generic CSV read / write / append operations
    2. Auto-incrementing ID generation (one scheme, reused for every table)
    3. Reusable input validation and small console UI helpers

Keeping these in one place means every module reads and writes CSVs
the same way, generates IDs the same way, and validates input the
same way, instead of each module reinventing (and slightly
mis-implementing) its own version.
"""

import csv
import os
import re
from datetime import datetime
import os
import sys
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_ROOT_DIR = os.path.dirname(_THIS_DIR)
for _path in (_ROOT_DIR, _THIS_DIR):
    if _path not in sys.path:
        sys.path.append(_path)

import config


# =============================================================================
# CSV READ / WRITE / APPEND
# =============================================================================
def read_csv(filepath):
    """
    Read a CSV file and return its rows as a list of dictionaries.

    Parameters:
        filepath (str): Full path to the CSV file.

    Returns:
        list[dict]: One dict per row, keyed by the CSV's header row.
                     Empty list if the file is missing or has no data rows.
    """
    rows = []
    try:
        with open(filepath, mode="r", newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            for row in reader:
                rows.append(row)
    except FileNotFoundError:
        print(config.COLOR_ERROR + f"File not found: {filepath}" + config.COLOR_RESET)
    except Exception as error:
        print(config.COLOR_ERROR + f"Error reading {filepath}: {error}" + config.COLOR_RESET)
    return rows


def write_csv(filepath, fieldnames, rows):
    """
    Overwrite a CSV file completely with the given rows.

    Used for updates and deletes, where an existing row changes or
    disappears, rather than a new one being added.

    Parameters:
        filepath (str): Full path to the CSV file.
        fieldnames (list[str]): Column headers, in order.
        rows (list[dict]): Every row the file should contain after this call.

    Returns:
        bool: True if the write succeeded, False otherwise.
    """
    try:
        with open(filepath, mode="w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
        return True
    except Exception as error:
        print(config.COLOR_ERROR + f"Error writing {filepath}: {error}" + config.COLOR_RESET)
        return False


def append_csv_row(filepath, fieldnames, row):
    """
    Append a single new row to an existing CSV file.

    Parameters:
        filepath (str): Full path to the CSV file.
        fieldnames (list[str]): Column headers, in order (must match the file).
        row (dict): The new row to add.

    Returns:
        bool: True if the row was added successfully, False otherwise.
    """
    try:
        file_is_new = not os.path.exists(filepath) or os.path.getsize(filepath) == 0
        with open(filepath, mode="a", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=fieldnames)
            if file_is_new:
                writer.writeheader()
            writer.writerow(row)
        return True
    except Exception as error:
        print(config.COLOR_ERROR + f"Error updating {filepath}: {error}" + config.COLOR_RESET)
        return False


# =============================================================================
# ID GENERATION
# =============================================================================
def generate_next_id(filepath, id_field, prefix, padding=4):
    """
    Generate the next auto-incrementing ID for a CSV file.

    Scans every existing ID that starts with `prefix`, finds the
    highest number used, and returns the next one in the sequence.

    Example: if students.csv already has STU0001 and STU0002, calling
        generate_next_id(config.STUDENTS_CSV, "student_id", "STU", 4)
    returns "STU0003".

    Parameters:
        filepath (str): CSV file to scan.
        id_field (str): Name of the ID column in that file.
        prefix (str): ID prefix, e.g. "STU", "TCH", "ATT".
        padding (int): How many digits to zero-pad the number to.

    Returns:
        str: The next ID in the sequence, e.g. "STU0003".
    """
    rows = read_csv(filepath)
    highest_number = 0

    for row in rows:
        existing_id = row.get(id_field, "")
        if existing_id.startswith(prefix):
            number_part = existing_id[len(prefix):]
            try:
                number = int(number_part)
                highest_number = max(highest_number, number)
            except ValueError:
                # Skip a malformed ID rather than letting it crash generation
                continue

    next_number = highest_number + 1
    return f"{prefix}{str(next_number).zfill(padding)}"


# =============================================================================
# LOOKUPS
# =============================================================================
def is_duplicate(filepath, field_name, value):
    """
    Check whether a value already exists in a given column of a CSV file.

    Commonly used to stop duplicate usernames, emails, etc. at signup.

    Parameters:
        filepath (str): CSV file to check.
        field_name (str): Column to check.
        value (str): Value to look for (case-insensitive).

    Returns:
        bool: True if a matching row already exists, False otherwise.
    """
    rows = read_csv(filepath)
    for row in rows:
        if row.get(field_name, "").strip().lower() == value.strip().lower():
            return True
    return False


def find_row(filepath, field_name, value):
    """
    Find and return the first row where a column matches a given value.

    Parameters:
        filepath (str): CSV file to search.
        field_name (str): Column to match on.
        value (str): Value to look for (case-insensitive).

    Returns:
        dict | None: The matching row, or None if nothing matches.
    """
    rows = read_csv(filepath)
    for row in rows:
        if row.get(field_name, "").strip().lower() == value.strip().lower():
            return row
    return None


# =============================================================================
# INPUT VALIDATION
# =============================================================================
def get_non_empty_input(prompt):
    """
    Keep asking until the user enters something other than blank/whitespace.

    Parameters:
        prompt (str): The text shown to the user.

    Returns:
        str: The validated, stripped input.
    """
    while True:
        try:
            value = input(config.COLOR_PROMPT + prompt + config.COLOR_RESET).strip()
            if value:
                return value
            print(config.COLOR_ERROR + "This field cannot be empty." + config.COLOR_RESET)
        except (KeyboardInterrupt, EOFError):
            print(config.COLOR_WARNING + "\nInput cancelled." + config.COLOR_RESET)
            raise


def get_valid_email(prompt):
    """
    Keep asking until the user enters a plausibly valid email address.

    Parameters:
        prompt (str): The text shown to the user.

    Returns:
        str: The validated email address.
    """
    pattern = r"^[\w\.\-]+@[\w\-]+\.[a-zA-Z]{2,}$"
    while True:
        email = get_non_empty_input(prompt)
        if re.match(pattern, email):
            return email
        print(config.COLOR_ERROR + "Please enter a valid email address." + config.COLOR_RESET)


def get_valid_phone(prompt, length=10):
    """
    Keep asking until the user enters a phone number of the expected
    length containing only digits.

    Parameters:
        prompt (str): The text shown to the user.
        length (int): Required number of digits (default 10).

    Returns:
        str: The validated phone number.
    """
    while True:
        phone = get_non_empty_input(prompt)
        if phone.isdigit() and len(phone) == length:
            return phone
        print(config.COLOR_ERROR + f"Please enter a valid {length}-digit phone number." + config.COLOR_RESET)


def get_valid_date(prompt, date_format="%Y-%m-%d", future_only=False):
    """
    Keep asking until the user enters a real, correctly formatted date.
    If future_only is True, dates in the past will be rejected.
    """
    while True:
        date_text = get_non_empty_input(prompt)
        try:
            # Parse the text into an actual date object so we can compare it
            parsed_date = datetime.strptime(date_text, date_format).date()
            
            # Check if the date is in the past
            if future_only and parsed_date < datetime.today().date():
                print(config.COLOR_ERROR + "Date cannot be in the past. Please enter a valid future date." + config.COLOR_RESET)
                continue
                
            return date_text
        except ValueError:
            print(config.COLOR_ERROR + f"Please enter a valid date in {date_format} format." + config.COLOR_RESET)

def get_valid_number(prompt, number_type=float, min_value=None, max_value=None):
    """
    Keep asking until the user enters a number of the given type,
    optionally within a min/max range.

    Parameters:
        prompt (str): The text shown to the user.
        number_type (type): int or float.
        min_value (int | float | None): Minimum allowed value, if any.
        max_value (int | float | None): Maximum allowed value, if any.

    Returns:
        int | float: The validated number.
    """
    while True:
        text = get_non_empty_input(prompt)
        try:
            number = number_type(text)
            if min_value is not None and number < min_value:
                print(config.COLOR_ERROR + f"Value must be at least {min_value}." + config.COLOR_RESET)
                continue
            if max_value is not None and number > max_value:
                print(config.COLOR_ERROR + f"Value must be at most {max_value}." + config.COLOR_RESET)
                continue
            return number
        except ValueError:
            print(config.COLOR_ERROR + "Please enter a valid number." + config.COLOR_RESET)


def get_valid_choice(prompt, valid_choices):
    """
    Keep asking until the user enters one of a fixed set of choices.

    Parameters:
        prompt (str): The text shown to the user.
        valid_choices (list[str] | set[str]): Accepted values (case-insensitive).

    Returns:
        str: The validated choice, in its original casing from valid_choices.
    """
    lowered_map = {choice.lower(): choice for choice in valid_choices}
    while True:
        value = get_non_empty_input(prompt).lower()
        if value in lowered_map:
            return lowered_map[value]
        options = ", ".join(valid_choices)
        print(config.COLOR_ERROR + f"Please choose one of: {options}" + config.COLOR_RESET)


# =============================================================================
# CONSOLE UI HELPERS
# =============================================================================
def pause():
    """Pause execution until the user presses Enter, then continue."""
    input(config.COLOR_PROMPT + "\nPress Enter to continue..." + config.COLOR_RESET)


def print_table(headers, rows):
    """
    Print a list of rows as a neatly aligned table.

    Parameters:
        headers (list[str]): Column headers.
        rows (list[list]): Row data, each inner list matching the headers.
    """
    if not rows:
        print(config.COLOR_WARNING + "No records to display." + config.COLOR_RESET)
        return

    widths = [len(str(header)) for header in headers]
    for row in rows:
        for index, cell in enumerate(row):
            widths[index] = max(widths[index], len(str(cell)))

    def format_row(row_values):
        return "  ".join(str(value).ljust(widths[index]) for index, value in enumerate(row_values))

    print(config.COLOR_HEADER + format_row(headers) + config.COLOR_RESET)
    print(config.COLOR_HEADER + "-" * (sum(widths) + 2 * (len(headers) - 1)) + config.COLOR_RESET)
    for row in rows:
        print(format_row(row))


# =============================================================================
# SELF-TEST (runs only when this file is executed directly, not on import)
# =============================================================================
if __name__ == "__main__":
    print(config.COLOR_INFO + "Testing generate_next_id()..." + config.COLOR_RESET)
    print("Next student ID:", generate_next_id(config.STUDENTS_CSV, "student_id", "STU", 4))
    print("Next teacher ID:", generate_next_id(config.TEACHERS_CSV, "teacher_id", "TCH", 4))

    print(config.COLOR_INFO + "\nTesting is_duplicate()..." + config.COLOR_RESET)
    print("Is 'admin' a duplicate username?", is_duplicate(config.USERS_CSV, "username", "admin"))

    print(config.COLOR_INFO + "\nTesting print_table()..." + config.COLOR_RESET)
    sample_headers = ["Course ID", "Course Name", "Seats"]
    sample_rows = [
        ["CRS001", "B.Tech Computer Science", "60"],
        ["CRS002", "B.Com", "80"],
    ]
    print_table(sample_headers, sample_rows)
