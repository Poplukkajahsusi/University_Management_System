"""
main.py

Entry point for the University Management System.

Displays the welcome screen and the main menu, and handles menu
navigation. Login routes to the correct role-based menu
(admin_menu, teacher_menu, or student_menu); sign-up creates a new
account and logs it straight in, same as a returning user's login
would.
"""

import sys

import config
from modules import login, signup, admin_menu, student_menu, teacher_menu, utilities


def show_welcome_screen():
    """
    Display the one-time ASCII welcome banner shown when the
    application first starts, then wait for the user to continue.
    """
    config.clear_screen()
    title_line = "   ".join(config.APP_NAME.upper().split())

    print(config.COLOR_TITLE + "=" * config.SCREEN_WIDTH)
    print()
    print(config.COLOR_TITLE + title_line.center(config.SCREEN_WIDTH))
    print()
    print(config.COLOR_TITLE + "=" * config.SCREEN_WIDTH + config.COLOR_RESET)
    print(config.COLOR_INFO + f"Version {config.APP_VERSION}".center(config.SCREEN_WIDTH))
    print(config.COLOR_INFO + f"Developed by {config.APP_AUTHOR} | Class {config.APP_CLASS}".center(config.SCREEN_WIDTH) + config.COLOR_RESET)
    print(config.COLOR_TITLE + "=" * config.SCREEN_WIDTH + config.COLOR_RESET)

    input(config.COLOR_PROMPT + "\nPress Enter to continue...".center(config.SCREEN_WIDTH) + config.COLOR_RESET)


def display_main_menu():
    """Clear the screen and print the main menu."""
    config.clear_screen()
    config.print_header(f"{config.APP_NAME} - MAIN MENU")
    print(config.COLOR_PROMPT + "\n  1. Login")
    print(config.COLOR_PROMPT + "  2. Sign Up")
    print(config.COLOR_PROMPT + "  3. Exit" + config.COLOR_RESET)
    print(config.COLOR_HEADER + "-" * config.SCREEN_WIDTH + config.COLOR_RESET)


def get_menu_choice():
    """
    Prompt the user for a menu choice and validate that it is one
    of the allowed options (1-3). Keeps asking until valid input
    is given.
    """
    valid_choices = {"1", "2", "3"}
    while True:
        try:
            choice = input(config.COLOR_PROMPT + "Enter your choice (1-3): " + config.COLOR_RESET).strip()
            if choice in valid_choices:
                return choice
            print(config.COLOR_ERROR + "Invalid choice. Please enter 1, 2, or 3." + config.COLOR_RESET)
        except (KeyboardInterrupt, EOFError):
            print(config.COLOR_WARNING + "\nInput interrupted. Please try again." + config.COLOR_RESET)


def _route_to_menu(user):
    """
    Send a logged-in (or freshly signed-up) user to their role's menu.

    Parameters:
        user (dict): {user_id, username, role, full_name, email}, as
                      returned by login.login() or signup.signup().
    """
    role = user.get("role")
    if role == config.ROLE_ADMIN:
        admin_menu.admin_menu(user)
    elif role == config.ROLE_TEACHER:
        teacher_menu.teacher_menu(user)
    elif role == config.ROLE_STUDENT:
        student_menu.student_menu(user)
    else:
        print(config.COLOR_ERROR + f"Unrecognized role '{role}'. Please contact the administrator." + config.COLOR_RESET)
        utilities.pause()


def handle_login():
    """Run the login flow, then route to the correct role-based menu."""
    user = login.login()
    if user:
        _route_to_menu(user)


def handle_signup():
    """
    Run the sign-up flow. On success, the new account is routed
    straight into its menu -- no need to re-enter the credentials
    they just typed a moment ago.
    """
    new_user = signup.signup()
    if new_user:
        _route_to_menu(new_user)


def handle_exit():
    """Display a goodbye message before the program closes."""
    config.clear_screen()
    config.print_header("GOODBYE")
    print(config.COLOR_SUCCESS + f"\nThank you for using {config.APP_NAME}!" + config.COLOR_RESET)
    print(config.COLOR_SUCCESS + "Exiting the system...\n" + config.COLOR_RESET)


def main():
    """Application entry point: show welcome screen, then run the main menu loop."""
    try:
        show_welcome_screen()
        while True:
            display_main_menu()
            choice = get_menu_choice()

            if choice == "1":
                handle_login()
            elif choice == "2":
                handle_signup()
            elif choice == "3":
                handle_exit()
                break
    except KeyboardInterrupt:
        print(config.COLOR_WARNING + "\n\nProgram interrupted by user. Exiting safely..." + config.COLOR_RESET)
        sys.exit(0)
    except Exception as error:
        print(config.COLOR_ERROR + f"\nAn unexpected error occurred: {error}" + config.COLOR_RESET)
        sys.exit(1)


if __name__ == "__main__":
    main()
