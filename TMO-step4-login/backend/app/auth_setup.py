"""Creates the two secrets the login needs. Run it on YOUR computer:

    cd backend
    python3 -m app.auth_setup

It asks for the shared password (typed twice, not shown) and prints two lines
to paste into the .env file. It uses only the Python standard library, so it
works without installing anything.
"""
import getpass
import secrets
import sys

from .passwords import hash_password


def main() -> None:
    print("Choose the shared password. Use a long passphrase (at least 12 characters).")
    password = getpass.getpass("Password: ")
    if len(password) < 12:
        sys.exit("Too short: use at least 12 characters (for example 4 random words).")
    if getpass.getpass("Repeat it:  ") != password:
        sys.exit("The two entries differ. Nothing was created.")

    print("\nPaste these two lines into your .env file (never into git, never into chat):\n")
    print(f"APP_SECRET_KEY={secrets.token_hex(32)}")
    print(f"APP_PASSWORD_HASH={hash_password(password)}")
    print(
        "\nTo change the password later, run this again and replace BOTH lines.\n"
        "Replacing APP_SECRET_KEY logs everybody out; that is how you cancel sessions."
    )


if __name__ == "__main__":
    main()
