"""One-time login of an athlete to Garmin. Run it from backend/:

    python -m app.garmin_login 1        (1 = the athlete's id in the app)

It asks for the athlete's Garmin email, password and, if enabled, the MFA
code. The password is used only to log in: what stays on disk is a session
token, in garmin_tokens/athlete_<id>/. Repeat only if the token expires.

Why a script and not a web form? Passwords then never travel through our
API or the browser, and MFA is trivial in a terminal. For 2-3 athletes
it is the simplest safe solution.
"""
import getpass
import sys

from garminconnect import Garmin

from .providers.garmin import token_dir_for


def main():
    if len(sys.argv) != 2 or not sys.argv[1].isdigit():
        sys.exit("Usage: python -m app.garmin_login <athlete_id>")
    athlete_id = int(sys.argv[1])

    token_dir = token_dir_for(athlete_id)
    token_dir.mkdir(parents=True, exist_ok=True)
    token_dir.chmod(0o700)  # only your user can read the tokens (Linux/macOS)

    email = input("Garmin email: ")
    password = getpass.getpass("Garmin password: ")  # typed text is not shown

    # prompt_mfa is a function the library calls if Garmin asks for a code.
    client = Garmin(
        email=email,
        password=password,
        prompt_mfa=lambda: input("MFA code: "),
    )
    client.login(tokenstore=str(token_dir))

    print(f"Login OK. Files saved in {token_dir}:")
    for f in token_dir.iterdir():
        print("  ", f.name)


if __name__ == "__main__":
    main()
