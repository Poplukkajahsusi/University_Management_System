"""
modules/login.py

Handles user authentication for all three roles (admin, teacher,
student). Looks up credentials against users.csv and returns the
logged-in user's details on success.

This module only handles authentication itself -- it does not route
to admin_menu.py / teacher_menu.py / student_menu.py, since those
don't exist yet. main.py's handle_login() will be updated to call
login() and do the routing once the menu modules are built.
"""

import os
import sys

# Make sure both the project root (for config.py) and this modules/
# folder (for sibling imports like utilities.py) are on the import
# path -- this way the file behaves the same whether it's run
# directly (python modules/login.py) or imported from main.py later.
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_ROOT_DIR = os.path.dirname(_THIS_DIR)
for _path in (_ROOT_DIR, _THIS_DIR):
    if _path not in sys.path:
        sys.path.append(_path)

try:
    from getpass import getpass
except ImportError:
    getpass = None

import config
import utilities


MAX_LOGIN_ATTEMPTS = 3


def _read_password(prompt):
    """
    Read a password with the input masked, if the environment
    supports it. Falls back to plain input() if getpass isn't
    available or fails (this can happen in some IDEs).

    Parameters:
        prompt (str): The text shown to the user.

    Returns:
        str: The entered password.
    """
    if getpass is not None:
        try:
            return getpass(prompt)
        except Exception:
            print(config.COLOR_WARNING + "(Masked input unavailable here -- password will be visible.)" + config.COLOR_RESET)
    return input(prompt)


def login():
    """
    Prompt for a username and password, validate them against
    users.csv, and return the authenticated user's details.

    Gives the user up to MAX_LOGIN_ATTEMPTS tries before giving up.

    Returns:
        dict | None: {user_id, username, role, full_name, email} on
                      success, or None if login failed or was cancelled.
    """
    config.clear_screen()
    config.print_header("LOGIN")

    attempts_left = MAX_LOGIN_ATTEMPTS

    while attempts_left > 0:
        try:
            username = utilities.get_non_empty_input("\nUsername: ")
            password = _read_password(config.COLOR_PROMPT + "Password: " + config.COLOR_RESET)

            user_record = utilities.find_row(config.USERS_CSV, "username", username)

            if user_record is None or user_record.get("password") != password:
                attempts_left -= 1
                print(config.COLOR_ERROR + f"\nInvalid username or password. "
                      f"{attempts_left} attempt(s) remaining." + config.COLOR_RESET)
                continue

            if user_record.get("status", "").lower() != "active":
                print(config.COLOR_ERROR + "\nThis account is inactive. Please contact the administrator." + config.COLOR_RESET)
                return None

            print(config.COLOR_SUCCESS + f"\nWelcome back, {user_record.get('full_name', username)}!" + config.COLOR_RESET)
            return {
                "user_id": user_record.get("user_id"),
                "username": user_record.get("username"),
                "role": user_record.get("role"),
                "full_name": user_record.get("full_name"),
                "email": user_record.get("email"),
            }

        except (KeyboardInterrupt, EOFError):
            print(config.COLOR_WARNING + "\nLogin cancelled." + config.COLOR_RESET)
            return None
        except Exception as error:
            print(config.COLOR_ERROR + f"\nAn unexpected error occurred during login: {error}" + config.COLOR_RESET)
            return None

    print(config.COLOR_ERROR + "\nToo many failed attempts. Returning to the main menu." + config.COLOR_RESET)
    return None


# =============================================================================
# SELF-TEST (runs only when this file is executed directly, not on import)
# =============================================================================
if __name__ == "__main__":
    result = login()
    if result:
        print(config.COLOR_INFO + f"\nLogged in as: {result}" + config.COLOR_RESET)
    else:
        print(config.COLOR_WARNING + "\nNo user logged in." + config.COLOR_RESET)
