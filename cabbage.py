"""CABBAGE - a cab service platform simulator (Python + MySQL).

Run:  python cabbage.py
Setup: see README.md and schema.sql
"""

import hashlib
import hmac
import os
import re
import sys
from getpass import getpass

import mysql.connector

# ---------------------------------------------------------------------------
# Database connection.  Credentials are NOT stored in the code, so the file is
# safe to publish.  Set them as environment variables (see README.md), or the
# program will simply ask for the password when it starts.
# ---------------------------------------------------------------------------
DB_CONFIG = {
    "host": os.environ.get("CABBAGE_DB_HOST", "localhost"),
    "user": os.environ.get("CABBAGE_DB_USER", "root"),
    "password": os.environ.get("CABBAGE_DB_PASSWORD"),
    "database": os.environ.get("CABBAGE_DB_NAME", "cabbage"),
    "charset": "utf8mb4",
    # autocommit makes every SELECT see the latest data, so a driver sees new
    # requests even while another terminal is making bookings.
    "autocommit": True,
}

if DB_CONFIG["password"] is None:
    DB_CONFIG["password"] = getpass("MySQL password for user '%s': " % DB_CONFIG["user"])

try:
    mydb = mysql.connector.connect(**DB_CONFIG)
except mysql.connector.Error as err:
    print("Could not connect to the MySQL database:", err)
    sys.exit(1)

cur = mydb.cursor()

MAX_LEN = 20  # name, location, destination columns are varchar(20)
NAME_RE = re.compile(r"^[A-Za-z0-9 _-]+$")  # name becomes part of a table name


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------
def rec_table(name):
    """Safely quoted name of the ride-history table belonging to a driver."""
    return "`" + name.replace("`", "``") + "_rec`"


def ask(prompt):
    return input(prompt).strip()


def ask_text(prompt, what):
    """Ask for a non-empty text of at most MAX_LEN characters."""
    while True:
        value = ask(prompt)
        if value == "":
            print(what, "cannot be empty.")
        elif len(value) > MAX_LEN:
            print(what, "can have at most", MAX_LEN, "characters.")
        else:
            return value


def hash_password(passwd):
    """Return 'salt$hash' (PBKDF2-SHA256).  Plain passwords are never stored."""
    salt = os.urandom(16).hex()
    digest = hashlib.pbkdf2_hmac("sha256", passwd.encode(), bytes.fromhex(salt), 100_000).hex()
    return salt + "$" + digest


def check_password(passwd, stored):
    """Compare a typed password with the stored value (case-sensitive)."""
    if stored is None:
        return False
    if "$" not in stored:  # old account created before hashing was added
        return hmac.compare_digest(passwd.encode(), stored.encode())
    salt, digest = stored.split("$", 1)
    test = hashlib.pbkdf2_hmac("sha256", passwd.encode(), bytes.fromhex(salt), 100_000).hex()
    return hmac.compare_digest(test, digest)


# ---------------------------------------------------------------------------
# Main menu and customer side
# ---------------------------------------------------------------------------
def mainmenu():
    while True:
        print()
        print("_______________________________________")
        print("| MAIN MENU                           |")
        print("|                                     |")
        print("| 1. Book a cab                       |")
        print("| 2. See nearby drivers               |")
        print("| 3. Driver login                     |")
        print("| 4. Register to become a driver      |")
        print("| 5. Contact Us                       |")
        print("| 6. Exit                             |")
        print("|_____________________________________|")
        print()
        choice = ask("Write your choice to continue: ")
        if choice.isdigit() and 1 <= int(choice) <= 6:
            return int(choice)
        print("Invalid choice, please enter a number from 1 to 6.")


def contact():
    print()
    print("``````````````````````````````````````````````````````````````````````````````")
    print("Email id: oxfordschoolvp@gmail.com")
    print("Phone No. 011-45546666")
    print("Office: Oxford Senior Secondary School, E-Block, Vikaspuri, New Delhi")
    print("``````````````````````````````````````````````````````````````````````````````")
    print()


def book(name):
    dest = ask_text("Enter destination: ", "Destination")

    # One atomic UPDATE: succeeds only if the driver is still free AND has no
    # other pending request (a driver gets one request at a time).
    cur.execute(
        "update drivers set requests=%s where name=%s and status='free' and requests is null",
        (dest, name),
    )
    mydb.commit()
    if cur.rowcount != 1:
        print("Sorry, that driver is no longer available. Please choose another driver.")
        print()
        return

    print("Congratulations, Your request has been successfully sent to the driver, kindly wait for the driver to accept.")
    print()


def nearby():
    while True:
        loca = ask("Enter your location (press <e> to exit): ")
        if loca.lower() == "e":
            return

        cur.execute(
            "select name, status, rating from drivers "
            "where location=%s and status='free' and requests is null",
            (loca,),
        )
        rows = cur.fetchall()
        if not rows:
            print("Sorry, there are no drivers nearby")
            print("Please try again later")
            print()
            return

        print()
        print("Number of driver(s) nearby =", len(rows))
        print()
        print("Details of available driver(s)")
        print()
        print("______________________________________________")
        for c, row in enumerate(rows, 1):
            rating = row[2] if row[2] is not None else "New"
            print("S. No. ", c, "Name: ", row[0], " Status: ", row[1], "Rating: ", rating)
        print("______________________________________________")
        print()

        while True:
            num = ask("Enter S. No. you wish to continue with. (write <e> to exit): ")
            if num.lower() == "e":
                return
            if num.isdigit() and 1 <= int(num) <= len(rows):
                book(rows[int(num) - 1][0])
                return
            print("Invalid S. No., please try again.")


def drivers():
    while True:
        inp = ask("Enter keywords to search for nearby locations, press <e> to exit. ")
        if inp.lower() == "e":
            return

        cur.execute(
            "select name, location, rating, exp from drivers "
            "where location like %s and status='free' and requests is null",
            ("%" + inp + "%",),
        )
        rows = cur.fetchall()
        if not rows:
            print("No drivers available here, please try another location. ")
            print()
            continue

        print("Name", "     ", "Location", "     ", "Rating(Exp.)")
        for row in rows:
            rating = row[2] if row[2] is not None else "New"
            print(row[0], "     ", row[1], "     ", rating, "(", row[3] or 0, ")")
        print()


# ---------------------------------------------------------------------------
# Driver registration / account handling
# ---------------------------------------------------------------------------
def namecheck(name):
    """True if no driver with this name exists yet."""
    cur.execute("select 1 from drivers where name=%s", (name,))
    return cur.fetchone() is None


def get_details(current_name=None):
    """Collect name, location and password BEFORE touching the database.

    Returns (name, location, password) or None if the person is a minor.
    current_name lets a driver keep the same name while editing details.
    """
    while True:
        name = ask_text("Enter your name: ", "Name")
        if not NAME_RE.match(name):
            print("Name may contain only letters, digits, spaces, '_' and '-'.")
            continue
        if name.lower() != (current_name or "").lower() and not namecheck(name):
            print("Name already exists, try to add initials or surname.")
            continue
        break

    while True:
        raw_age = ask("Enter your age: ")
        if raw_age.isdigit() and 1 <= int(raw_age) <= 120:
            age = int(raw_age)
            break
        print("Please enter a valid age.")

    if age < 18:
        print("Sorry, you are a minor")
        print()
        return None

    loc = ask_text("Enter your location: ", "Location")

    print()
    while True:
        passwd = input("Create a password: ")
        rep = input("Repeat Password: ")
        if passwd != rep:
            print("passwords do not match, Please try again.")
        elif passwd.strip() == "":
            print("Password cannot be empty.")
        else:
            break
    return name, loc, passwd


def create_driver(name, loc, passwd):
    cur.execute("insert into drivers values(%s, %s, %s, NULL, NULL, NULL, NULL)", (name, "free", loc))
    cur.execute("insert into drilog values(%s, %s)", (name, hash_password(passwd)))
    mydb.commit()

    cur.execute("drop table if exists " + rec_table(name))
    cur.execute("create table " + rec_table(name) + " (start varchar(20), end varchar(20), rating int)")
    mydb.commit()


def register():
    details = get_details()
    if details is None:
        return
    create_driver(*details)
    print("Registration successful! ")
    print()


def delete(name):
    cur.execute("delete from drivers where name=%s", (name,))
    cur.execute("delete from drilog where name=%s", (name,))
    cur.execute("drop table if exists " + rec_table(name))
    mydb.commit()


def edit_details(name):
    t = ask("Are you sure want to edit details?(y/n). All your current history and requests shall be erased. ")
    if t.lower() != "y":
        return False
    # Ask for everything first, so an abandoned edit never loses the account.
    details = get_details(current_name=name)
    if details is None:
        return False
    delete(name)
    create_driver(*details)
    print("Details updated successfully! Please log in again.")
    print()
    return True


def terminate(name):
    t = ask("Are you sure want to terminate your driver account? (y/n) ")
    if t.lower() != "y":
        return False
    delete(name)
    print("Account successfully terminated.")
    return True


# ---------------------------------------------------------------------------
# Driver side
# ---------------------------------------------------------------------------
def accept(name, dest):
    cur.execute("update drivers set dest=%s, requests=NULL, status='busy' where name=%s", (dest, name))
    mydb.commit()

    cur.execute("select location from drivers where name=%s", (name,))
    row = cur.fetchone()
    start = row[0] if row is not None else None

    cur.execute("insert into " + rec_table(name) + " values (%s, %s, NULL)", (start, dest))
    mydb.commit()
    print("Accepted successfully !")


def decline(name):
    cur.execute("update drivers set requests=NULL where name=%s", (name,))
    mydb.commit()
    print("Ride declined successfully!")


def btof(name, dest):
    """Busy -> free: take the customer's rating, update average rating and experience."""
    while True:
        raw_rating = ask("Enter the rating by the customer:(1-10) ")
        if raw_rating.isdigit() and 1 <= int(raw_rating) <= 10:
            rating = int(raw_rating)
            break
        print("Rating must be a whole number from 1 to 10.")

    table = rec_table(name)
    cur.execute("update " + table + " set rating=%s where end=%s and rating is null", (rating, dest))
    mydb.commit()
    print("Rating sent successfully! ")

    cur.execute("select avg(rating), count(*), count(rating) from " + table)
    avg, rides, rated = cur.fetchone()
    if rated:
        avg = round(float(avg), 2)
        cur.execute("update drivers set rating=%s, exp=%s where name=%s", (avg, rides, name))
    else:
        cur.execute("update drivers set exp=%s where name=%s", (rides, name))

    cur.execute("update drivers set status='free', location=%s, dest=NULL where name=%s", (dest, name))
    mydb.commit()

    print("Ride ended successfully!")
    print("Time to collect your fare! ")
    print()


def show_history(name):
    try:
        cur.execute("select start, end, rating from " + rec_table(name))
        rows = cur.fetchall()
    except mysql.connector.Error:
        print("No ride history found.")
        return

    if not rows:
        print("No rides yet.")
        return

    print("S.No. Start End Rating")
    for count, row in enumerate(rows, 1):
        rating = row[2] if row[2] is not None else "-"
        print(count, "    ", row[0], "    ", row[1], "    ", rating)


def changeloc(name):
    newloca = ask_text("Enter your current location: ", "Location")
    cur.execute("update drivers set location=%s where name=%s", (newloca, name))
    mydb.commit()
    print("Location changed successfully!")


def driver(name):
    while True:
        cur.execute("select status, location, requests, dest from drivers where name=%s", (name,))
        row = cur.fetchone()
        if row is None:
            print("This driver account no longer exists.")
            return

        st, loca, req, dest = row

        print()
        if req is not None and st == "free":
            print("____________________________________")
            print("DRIVER MENU for ", name)
            print("1. Accept the request")
            print("2. Decline the request")
            print("3. Edit details.")
            print("4. View history")
            print("5. Change location. ")
            print("6. Log out")
            print("7. Terminate account")
            print("____________________________________")
            print()
            print("Pending request: ", req)
            print()

            inp = ask("Enter your choice: ")
            if inp == "1":
                accept(name, req)
                print("Ride accepted successfully!")
                print("Hurry up! The passenger is waiting for you. ")
                print()
            elif inp == "2":
                decline(name)
            elif inp == "3":
                if edit_details(name):
                    return
            elif inp == "4":
                show_history(name)
            elif inp == "5":
                changeloc(name)
            elif inp == "6":
                print("Logged out successfully! ")
                return
            elif inp == "7":
                if terminate(name):
                    return
            else:
                print("Invalid choice.")
        else:
            print("____________________________________")
            print("DRIVER MENU for ", name)
            print("1. Edit Details")
            print("2. View history")
            print("3. Change location")
            print("4. Log Out")
            print("5. Terminate Account")
            print("____________________________________")
            print()

            if st == "busy":
                inp = input("Enter your choice: (press <space> to end ride) ").strip()
                if inp == "":
                    if dest is None:
                        print("There is no active ride to end.")
                    else:
                        btof(name, dest)
                    continue
            else:
                inp = ask("Enter your choice: ")

            if inp in ("1", "5") and st == "busy":
                print("Please end your current ride first.")
            elif inp == "1":
                if edit_details(name):
                    return
            elif inp == "2":
                show_history(name)
            elif inp == "3":
                changeloc(name)
            elif inp == "4":
                print("Logged out successfully! ")
                return
            elif inp == "5":
                if terminate(name):
                    return
            else:
                print("Invalid choice.")


def predriver(name):
    print("Hi ", name)
    print()

    cur.execute("select requests from drivers where name=%s", (name,))
    row = cur.fetchone()
    req = row[0] if row is not None else None

    print("Your pending requests: ")
    if req is not None:
        print(req)
    else:
        print("No pending requests")
    print()

    driver(name)


def login():
    name = ask("Enter name: ")
    pas = input("Enter password: ")

    cur.execute(
        "select drivers.name, drilog.passwd from drivers "
        "join drilog on drilog.name = drivers.name where drivers.name=%s",
        (name,),
    )
    row = cur.fetchone()
    if row is None or not check_password(pas, row[1]):
        print("Incorrect name or password, try again. ")
        print()
        return

    stored_name, stored_pass = row
    if "$" not in stored_pass:  # silently upgrade an old plain-text password
        cur.execute("update drilog set passwd=%s where name=%s", (hash_password(pas), stored_name))
        mydb.commit()

    # use the name exactly as stored (so table names always match)
    predriver(stored_name)


# ---------------------------------------------------------------------------
# Start-up
# ---------------------------------------------------------------------------
def welcome():
    print()
    print("|~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~|")
    print("|                   Welcome to CABBAGE !                  |")
    print("|~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~|")
    print()

    while True:
        choice = mainmenu()
        if choice == 1:
            nearby()
        elif choice == 2:
            drivers()
        elif choice == 3:
            login()
        elif choice == 4:
            register()
        elif choice == 5:
            contact()
        else:
            print("Thanks for using Cabbage! ")
            return


def main():
    try:
        welcome()
    except mysql.connector.Error as err:
        print()
        print("Database error:", err)
    except (KeyboardInterrupt, EOFError):
        print()
        print("Thanks for using Cabbage! ")
    finally:
        try:
            cur.close()
            mydb.close()
        except mysql.connector.Error:
            pass


if __name__ == "__main__":
    main()
