from urllib.parse import urljoin, urlparse

from html import unescape

from urllib.parse import quote

from flask import (

    Flask, render_template, request, jsonify,

    redirect, url_for, session, Response

)

from urllib.request import Request as URLRequest, urlopen

from urllib.error import URLError, HTTPError



from database import get_db_connection, init_db
from digital_books import (
    get_digital_book as get_catalogue_digital_book,
    get_all_digital_books
)
from werkzeug.security import check_password_hash, generate_password_hash

from functools import wraps

import os

import re

from datetime import datetime, timedelta, timezone



IST = timezone(timedelta(hours=5, minutes=30))

LOAN_PERIOD_DAYS = 14

MAX_ACTIVE_BORROWINGS = 2



app = Flask(__name__)



app.secret_key = os.environ.get(

    "SECRET_KEY",

    "change-this-secret-key-before-deployment"

)



app.config["SESSION_COOKIE_HTTPONLY"] = True

app.config["SESSION_COOKIE_SAMESITE"] = "Lax"



ADMIN_USERNAME = os.environ.get(

    "LIBRARY_ADMIN_USERNAME", "ADMIN"

)



ADMIN_PASSWORD = os.environ.get(

    "LIBRARY_ADMIN_PASSWORD", "Admin@2026#"

)



init_db()





# ==========================================

# ACCESS CONTROL

# ==========================================



def login_required(function):

    @wraps(function)

    def wrapper(*args, **kwargs):



        if "user_type" not in session:



            if request.path.startswith("/api/"):

                return jsonify({

                    "error": "Please log in first."

                }), 401



            return redirect(url_for("login_page"))



        return function(*args, **kwargs)



    return wrapper





def admin_required(function):

    @wraps(function)

    def wrapper(*args, **kwargs):



        if session.get("user_type") != "admin":

            return jsonify({

                "error": "Admin access required."

            }), 403



        return function(*args, **kwargs)



    return wrapper





# ==========================================

# DIGITAL BOOK ACCESS

# ==========================================



# Legacy PDFs are matched by title, not database ID.

# New catalogue PDFs will use the pdf_url database column.



DIGITAL_BOOKS = {

    "think python": {
        "pdf_url": "https://greenteapress.com/thinkpython2/thinkpython2.pdf",
        "language": "English"
    },
    "security engineering": {
        "pdf_url": "https://www.cl.cam.ac.uk/archive/rja14/Papers/SEv3.pdf",
        "language": "English"
    }

}





def get_digital_pdf_url(book):

    book = dict(book)



    # Prefer a PDF URL stored against the exact catalogue record.

    pdf_url = book.get("pdf_url")



    if pdf_url and str(pdf_url).startswith(("https://", "http://")):

        return pdf_url



    # Support a digital_file field only when it contains a web URL.

    digital_file = book.get("digital_file")



    if digital_file and str(digital_file).startswith(("https://", "http://")):

        return digital_file



    # Legacy title-based mapping.

    title = str(book.get("title", "")).strip().lower()

    legacy_book = DIGITAL_BOOKS.get(title)



    if legacy_book:

        return legacy_book.get("pdf_url")



    return None





def evaluate_digital_access(connection, student, book_id):



    logged_in = (

        session.get("user_type") == "student"

        and str(session.get("user_id")) == str(student["id"])

    )



    membership_valid = bool(student["membership_valid"])



    book = connection.execute("""

        SELECT id, title, digital_access_enabled, catalogue_group, catalogue_no

        FROM books

        WHERE id = ?

    """, (book_id,)).fetchone()



    book_exists = book is not None



    # Only the new engineering catalogue is shown for digital reading.

    catalogue_book = (

        book_exists

        and book["catalogue_group"] == "new"

        and 1 <= int(book["catalogue_no"] or 0) <= 60

    )



    access_permission = (

        book_exists

        and catalogue_book

        and bool(book["digital_access_enabled"])

    )



    # PDF availability is checked separately.

    # A missing PDF must not be treated as an invalid student.

    eligible = (

        logged_in

        and membership_valid

        and book_exists

        and catalogue_book

        and access_permission

    )



    reasons = []



    if not logged_in:

        reasons.append("Student login verification failed.")



    if not membership_valid:

        reasons.append("Your library membership is not valid.")



    if not book_exists:

        reasons.append("The selected book does not exist.")



    if book_exists and not catalogue_book:

        reasons.append("This book is not part of the current engineering catalogue.")



    if book_exists and not access_permission:

        reasons.append("Digital access to this book is disabled.")



    if eligible:

        reasons.append("Your student account is eligible for digital reading.")



    return {

        "eligible": eligible,

        "conditions": {

            "logged_in": logged_in,

            "membership_valid": membership_valid,

            "book_exists": book_exists,

            "catalogue_book": catalogue_book,

            "access_permission": access_permission

        },

        "logic": "E = L AND M AND B AND C AND P",

        "selected_book": (

            {

                "id": book["id"],

                "title": book["title"]

            } if book else None

        ),

        "reasons": reasons

    }





# ==========================================

# DIGITAL ACCESS ELIGIBILITY API

# ==========================================



@app.route("/api/eligibility", methods=["POST"])

@login_required

def check_digital_access_eligibility():



    if session.get("user_type") != "student":

        return jsonify({

            "error": "Only students can check digital access."

        }), 403



    data = request.get_json(silent=True) or {}



    try:

        book_id = int(data.get("book_id"))

        if book_id < 1:

            raise ValueError

    except (ValueError, TypeError):

        return jsonify({

            "error": "Please select a valid digital book."

        }), 400



    connection = get_db_connection()



    try:

        student = connection.execute(

            """

            SELECT id, full_name, membership_valid

            FROM students

            WHERE id = ?

            """,

            (session["user_id"],)

        ).fetchone()



        if student is None:

            return jsonify({

                "error": "Student account not found."

            }), 404



        result = evaluate_digital_access(

            connection, student, book_id

        )



        return jsonify(result), 200



    finally:

        connection.close()





# ==========================================

# GET DIGITAL BOOK DETAILS

# ==========================================



@app.route("/api/digital-books/<int:book_id>", methods=["GET"])

@login_required

def get_digital_book(book_id):



    if session.get("user_type") != "student":

        return jsonify({

            "success": False,

            "message": "Only students can access digital books."

        }), 403



    connection = get_db_connection()



    try:

        student = connection.execute(

            "SELECT * FROM students WHERE id = ?",

            (session.get("user_id"),)

        ).fetchone()



        if not student:

            return jsonify({

                "success": False,

                "message": "Student account not found."

            }), 404



        book = connection.execute("""

            SELECT id, title, digital_access_enabled,

                   catalogue_group, catalogue_no, pdf_url, digital_file

            FROM books

            WHERE id = ?

        """, (book_id,)).fetchone()



        if not book:

            return jsonify({

                "success": False,

                "message": "Book not found."

            }), 404



        eligibility = evaluate_digital_access(

            connection, student, book_id

        )



        if not eligibility["eligible"]:

            return jsonify({

                "success": False,

                "message": "Digital access is not permitted.",

                "eligibility": eligibility

            }), 403



        
        # Find the reading resource using the catalogue number
        catalogue_no = book["catalogue_no"]

        digital_resource = get_catalogue_digital_book(catalogue_no)

        mapped_pdf_url = (
            digital_resource.get("pdf_url")
            if digital_resource else None
        )

        # Use existing PDF URL first, then central mapping
        existing_pdf_url = get_digital_pdf_url(book)

        pdf_url = resolve_digital_pdf_url(
            existing_pdf_url or mapped_pdf_url
        )


        if not pdf_url:
            online_url = (
                digital_resource.get("online_url")
                if digital_resource else None
            )

            if online_url and online_url.startswith("https://"):
                return jsonify({
                    "success": True,
                    "reader_type": "web",
                    "book_id": book_id,
                    "title": book["title"],
                    "external_url": online_url,
                    "language": "English"
                }), 200

            return jsonify({
                "success": False,
                "message": "No reading resource is connected to this book yet."
            }), 404

        return jsonify({
            "success": True,
            "book_id": book_id,
            "title": book["title"],
            "pdf_url": f"/api/digital-books/{book_id}/pdf",
            "language": "English"
        }), 200

    finally:
        connection.close()




# ==========================================

# RESOLVE PUBLISHER PAGE TO DIRECT PDF

# ==========================================



def resolve_digital_pdf_url(pdf_url):



    if not pdf_url or not pdf_url.startswith("https://"):

        return None



    parsed = urlparse(pdf_url)



    allowed_page_hosts = {

        "openstax.org",

        "www.openstax.org"

    }



    allowed_pdf_hosts = {

        "assets.openstax.org",

        "greenteapress.com",

        "www.greenteapress.com",

        "www.cl.cam.ac.uk"

    }



    if parsed.hostname not in allowed_page_hosts | allowed_pdf_hosts:

        return None



    # Already a direct PDF link

    if parsed.path.lower().endswith(".pdf"):

        return pdf_url if parsed.hostname in allowed_pdf_hosts else None



    # Resolve OpenStax book pages

    if parsed.hostname not in allowed_page_hosts:

        return None



    try:

        page_request = URLRequest(

            pdf_url,

            headers={"User-Agent": "Mozilla/5.0"}

        )



        with urlopen(page_request, timeout=30) as response:

            page_html = response.read().decode(

                "utf-8", errors="ignore"

            )

            page_url = response.geturl()



        page_html = unescape(page_html)



        links = re.findall(

            r"""(?:href|data-href)\s*=\s*["']([^"']+)["']""",

            page_html,

            flags=re.IGNORECASE

        )



        for link in links:

            direct_url = urljoin(page_url, link)

            direct_parsed = urlparse(direct_url)



            if (

                direct_parsed.scheme == "https"

                and direct_parsed.hostname in allowed_pdf_hosts

                and direct_parsed.path.lower().endswith(".pdf")

            ):

                return direct_url



        matches = re.findall(

            r"""https?://[^"'\\\s<>]+\.pdf(?:\?[^"'\\\s<>]*)?""",

            page_html,

            flags=re.IGNORECASE

        )



        for link in matches:

            direct_url = unescape(link).replace("\\/", "/")

            direct_parsed = urlparse(direct_url)



            if (

                direct_parsed.scheme == "https"

                and direct_parsed.hostname in allowed_pdf_hosts

                and direct_parsed.path.lower().endswith(".pdf")

            ):

                return direct_url



    except Exception as error:

        print("PDF URL resolution error:", error)



    return None







# ==========================================

# SERVE DIGITAL PDF THROUGH FLASK

# ==========================================



@app.route("/api/digital-books/<int:book_id>/pdf")

@login_required

def serve_digital_book_pdf(book_id):



    if session.get("user_type") != "student":

        return jsonify({

            "success": False,

            "message": "Only students can access digital books."

        }), 403



    connection = get_db_connection()



    try:

        student = connection.execute(

            "SELECT * FROM students WHERE id = ?",

            (session.get("user_id"),)

        ).fetchone()



        if not student:

            return jsonify({

                "success": False,

                "message": "Student account not found."

            }), 404



        book = connection.execute("""

            SELECT id, title, digital_access_enabled,

                   catalogue_group, catalogue_no, pdf_url, digital_file

            FROM books

            WHERE id = ?

        """, (book_id,)).fetchone()



        if not book:

            return jsonify({

                "success": False,

                "message": "Book not found."

            }), 404



        eligibility = evaluate_digital_access(

            connection, student, book_id

        )



        if not eligibility["eligible"]:

            return jsonify({

                "success": False,

                "message": "Digital access is not permitted."

            }), 403


        # Get the resource using the catalogue number, not database ID
        catalogue_no = book["catalogue_no"]

        digital_resource = get_catalogue_digital_book(catalogue_no)

        mapped_pdf_url = (
            digital_resource.get("pdf_url")
            if digital_resource else None
        )

        # Check the existing database URL first, then central mapping
        existing_pdf_url = get_digital_pdf_url(book)

        pdf_url = resolve_digital_pdf_url(
            existing_pdf_url or mapped_pdf_url
        )



        if not pdf_url:
            return jsonify({
                "success": False,
                    "message": (
                        "The English PDF for this book has not been "
                        "connected yet. Please contact the library staff."
             )
        }), 404


    finally:

        connection.close()



    try:

        pdf_request = URLRequest(

            pdf_url,

            headers={

                "User-Agent": "Mozilla/5.0",

                "Accept": "application/pdf"

            }

        )



        with urlopen(pdf_request, timeout=40) as response:

            pdf_data = response.read()



        if not pdf_data.startswith(b"%PDF"):

            return jsonify({

                "success": False,

                "message": "The publisher did not return a valid PDF."

            }), 502



        return Response(

            pdf_data,

            mimetype="application/pdf",

            headers={

                "Content-Disposition": f"inline; filename=book-{book_id}.pdf",

                "Cache-Control": "private, max-age=3600",

                "X-Content-Type-Options": "nosniff"

            }

        )



    except HTTPError as error:

        return jsonify({

            "success": False,

            "message": f"Publisher returned HTTP error {error.code}."

        }), 502



    except (URLError, TimeoutError, OSError) as error:

        return jsonify({

            "success": False,

            "message": "Unable to retrieve the PDF from the publisher.",

            "details": str(error)

        }), 502



# ==========================================

# LOGIN PAGES

# ==========================================



@app.route("/login")

def login_page():



    if session.get("user_type") in ["admin", "student"]:

        return redirect(url_for("home"))



    return render_template("login.html", page="login")





@app.route("/register")

def register_page():



    if session.get("user_type") in ["admin", "student"]:

        return redirect(url_for("home"))



    return render_template("login.html", page="register")





# ==========================================

# STUDENT REGISTRATION

# ==========================================



@app.route("/api/register", methods=["POST"])

def register_student():



    data = request.get_json(silent=True) or {}



    name = str(data.get("full_name", "")).strip()

    usn = str(data.get("usn", "")).strip().upper()

    email = str(data.get("email", "")).strip().lower()

    password = str(data.get("password", ""))

    phone = str(data.get("contact_number", "")).strip()

    semester = data.get("semester")



    if not all([name, usn, email, password, phone, semester]):

        return jsonify({

            "error": "Please fill in all registration fields."

        }), 400



    if len(name) < 2:

        return jsonify({

            "error": "Enter a valid name."

        }), 400



    if not re.fullmatch(r"U25E01AI\d{3}", usn):

        return jsonify({

            "error": "Enter a valid USN such as U25E01AI001."

        }), 400



    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):

        return jsonify({

            "error": "Enter a valid email address."

        }), 400



    if len(password) < 8:

        return jsonify({

            "error": "Password must contain at least 8 characters."

        }), 400



    if not re.fullmatch(r"\d{10}", phone):

        return jsonify({

            "error": "Contact number must contain 10 digits."

        }), 400



    try:

        semester = int(semester)

    except (ValueError, TypeError):

        return jsonify({

            "error": "Invalid semester."

        }), 400



    if not 1 <= semester <= 8:

        return jsonify({

            "error": "Semester must be between 1 and 8."

        }), 400



    connection = get_db_connection()



    try:

        existing = connection.execute(

            """

            SELECT id FROM students

            WHERE LOWER(usn) = LOWER(?)

            OR LOWER(email) = LOWER(?)

            """,

            (usn, email)

        ).fetchone()



        if existing:

            return jsonify({

                "error": "This USN or email is already registered."

            }), 409



        connection.execute(

            """

            INSERT INTO students

            (full_name, usn, email, password_hash,

             contact_number, semester)

            VALUES (?, ?, ?, ?, ?, ?)

            """,

            (

                name,

                usn,

                email,

                generate_password_hash(password),

                phone,

                semester

            )

        )



        connection.commit()



        return jsonify({

            "message": "Registration successful. Please log in."

        }), 201



    finally:

        connection.close()





# ==========================================

# ADMIN REGISTRATION

# ==========================================



@app.route("/api/admin/register", methods=["POST"])

@app.route("/api/staff/register", methods=["POST"])

def register_admin():



    data = request.get_json(silent=True) or {}



    name = str(data.get("full_name", "")).strip()

    username = str(data.get("username", "")).strip().upper()

    email = str(data.get("email", "")).strip().lower()

    password = str(data.get("password", ""))



    registration_key = str(

        data.get("registration_key")

        or data.get("registration_code")

        or ""

    )



    admin_key = os.environ.get(

        "LIBRARY_ADMIN_REGISTRATION_KEY"

    )



    if not admin_key:

        return jsonify({

            "error": "Admin registration is not configured."

        }), 503



    if not all([name, username, email, password, registration_key]):

        return jsonify({

            "error": "Please fill in all registration fields."

        }), 400



    if registration_key != admin_key:

        return jsonify({

            "error": "Invalid admin registration code."

        }), 403



    if len(name) < 2 or len(username) < 3:

        return jsonify({

            "error": "Enter a valid name and username."

        }), 400



    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):

        return jsonify({

            "error": "Enter a valid email address."

        }), 400



    if len(password) < 8:

        return jsonify({

            "error": "Password must contain at least 8 characters."

        }), 400



    connection = get_db_connection()



    try:

        existing = connection.execute(

            """

            SELECT id FROM admins

            WHERE LOWER(username) = LOWER(?)

            OR LOWER(email) = LOWER(?)

            """,

            (username, email)

        ).fetchone()



        if existing:

            return jsonify({

                "error": "Username or email is already registered."

            }), 409



        connection.execute(

            """

            INSERT INTO admins

            (full_name, username, email, password_hash)

            VALUES (?, ?, ?, ?)

            """,

            (

                name,

                username,

                email,

                generate_password_hash(password)

            )

        )



        connection.commit()



        return jsonify({

            "message": "Admin registration successful. Please log in."

        }), 201



    finally:

        connection.close()





# ==========================================

# LOGIN API

# ==========================================



@app.route("/api/login", methods=["POST"])

def login():



    data = request.get_json(silent=True) or {}



    identifier = str(

        data.get("identifier")

        or data.get("username")

        or ""

    ).strip()



    password = str(data.get("password", ""))



    account_type = str(

        data.get("user_type", "student")

    ).strip().lower()



    if not identifier or not password:

        return jsonify({

            "error": "Enter your username and password."

        }), 400



    connection = get_db_connection()



    try:



        if account_type == "admin":



            if (

                identifier.upper() == ADMIN_USERNAME.upper()

                and password == ADMIN_PASSWORD

            ):



                session.clear()

                session["user_type"] = "admin"

                session["full_name"] = "Library Administrator"

                session.modified = True



                return jsonify({

                    "message": "Admin login successful!",

                    "user_type": "admin",

                    "redirect": "/"

                })



            admin = connection.execute(

                """

                SELECT * FROM admins

                WHERE LOWER(username) = LOWER(?)

                OR LOWER(email) = LOWER(?)

                """,

                (identifier, identifier)

            ).fetchone()



            if admin is None or not check_password_hash(

                admin["password_hash"], password

            ):

                return jsonify({

                    "error": "Invalid admin username or password."

                }), 401



            session.clear()

            session["user_type"] = "admin"

            session["full_name"] = admin["full_name"]

            session["admin_id"] = admin["id"]

            session.modified = True



            return jsonify({

                "message": "Admin login successful!",

                "user_type": "admin",

                "name": admin["full_name"],

                "redirect": "/"

            })



        elif account_type == "student":



            student = connection.execute(

                """

                SELECT * FROM students

                WHERE LOWER(usn) = LOWER(?)

                OR LOWER(email) = LOWER(?)

                """,

                (identifier, identifier)

            ).fetchone()



            if student is None or not check_password_hash(

                student["password_hash"], password

            ):

                return jsonify({

                    "error": "Invalid student USN/email or password."

                }), 401



            connection.execute(

                """

                UPDATE students

                SET last_login = CURRENT_TIMESTAMP

                WHERE id = ?

                """,

                (student["id"],)

            )



            connection.commit()



            session.clear()

            session["user_id"] = student["id"]

            session["user_type"] = "student"

            session["full_name"] = student["full_name"]

            session["usn"] = student["usn"]

            session.modified = True



            return jsonify({

                "message": "Student login successful!",

                "user_type": "student",

                "name": student["full_name"],

                "redirect": "/"

            })



        else:

            return jsonify({

                "error": "Invalid account type."

            }), 400



    finally:

        connection.close()





# ==========================================

# CURRENT USER

# ==========================================



@app.route("/api/me")

@login_required

def current_user():



    if session.get("user_type") == "admin":

        return jsonify({

            "name": session.get("full_name"),

            "user_type": "admin"

        })



    connection = get_db_connection()



    try:

        student = connection.execute(

            """

            SELECT full_name, usn, email,

                   contact_number, semester,

                   created_at, last_login

            FROM students

            WHERE id = ?

            """,

            (session["user_id"],)

        ).fetchone()



        if student:

            return jsonify({

                "name": student["full_name"],

                "full_name": student["full_name"],

                "usn": student["usn"],

                "email": student["email"],

                "contact_number": student["contact_number"],

                "semester": student["semester"],

                "created_at": student["created_at"],

                "last_login": student["last_login"],

                "user_type": "student"

            })



        return jsonify({

            "error": "Student not found"

        }), 404



    finally:

        connection.close()





# ==========================================

# STUDENT PROFILE API

# ==========================================



@app.route("/api/profile")

@login_required

def get_student_profile():



    if session.get("user_type") != "student":

        return jsonify({

            "error": "Only students can access this profile"

        }), 403



    connection = get_db_connection()



    try:

        student = connection.execute(

            """

            SELECT full_name, usn, email,

                   contact_number, semester,

                   created_at, last_login,

                   membership_valid

            FROM students

            WHERE id = ?

            """,

            (session["user_id"],)

        ).fetchone()



        if not student:

            return jsonify({

                "error": "Student not found"

            }), 404



        borrowings = connection.execute(

            """

            SELECT

                books.title,

                books.author,

                borrowings.issue_date,

                borrowings.return_date,

                borrowings.status

            FROM borrowings

            LEFT JOIN books ON borrowings.book_id = books.id

            WHERE borrowings.borrower_name = ?

            ORDER BY borrowings.id DESC

            """,

            (student["full_name"],)

        ).fetchall()



        complaints = connection.execute(

            """

            SELECT

                category,

                issue_type,

                description,

                priority,

                status,

                created_at

            FROM complaints

            WHERE student_name = ?

            ORDER BY id DESC

            """,

            (student["full_name"],)

        ).fetchall()



        total_borrowings = len(borrowings)



        active_borrowings = sum(

            1 for item in borrowings

            if item["status"] == "Issued"

        )



        returned_borrowings = sum(

            1 for item in borrowings

            if item["status"] == "Returned"

        )



        total_complaints = len(complaints)



        return jsonify({

            "student": dict(student),



            "borrowings": [

                dict(item) for item in borrowings

            ],



            "complaints": [

                dict(item) for item in complaints

            ],



            "statistics": {

                "total_borrowings": total_borrowings,

                "active_borrowings": active_borrowings,

                "returned_borrowings": returned_borrowings,

                "total_complaints": total_complaints

            }

        })



    finally:

        connection.close()





# ==========================================

# ADMIN PROFILE API

# ==========================================



@app.route("/api/admin/profile")

@login_required

@admin_required

def get_admin_profile():



    connection = get_db_connection()



    try:

        admin_id = session.get("admin_id")



        if admin_id:

            admin = connection.execute(

                """

                SELECT id, full_name, username, email, created_at

                FROM admins

                WHERE id = ?

                """,

                (admin_id,)

            ).fetchone()



            if admin is None:

                return jsonify({

                    "error": "Admin account not found."

                }), 404



            admin_details = dict(admin)



        else:

            admin_details = {

                "id": "System Admin",

                "full_name": session.get(

                    "full_name", "Library Administrator"

                ),

                "username": ADMIN_USERNAME,

                "email": "Not configured",

                "created_at": "System account"

            }



        statistics = {

            "total_books": connection.execute(

                "SELECT COUNT(*) FROM books WHERE catalogue_group = 'new' AND catalogue_no BETWEEN 1 AND 60"

            ).fetchone()[0],



            "available_books": connection.execute(

                "SELECT COUNT(*) FROM books WHERE available = 1 AND catalogue_group = 'new' AND catalogue_no BETWEEN 1 AND 60"

            ).fetchone()[0],



            "issued_books": connection.execute(

                "SELECT COUNT(*) FROM borrowings br JOIN books b ON b.id = br.book_id WHERE br.status = 'Issued' AND b.catalogue_group = 'new' AND b.catalogue_no BETWEEN 1 AND 60"

            ).fetchone()[0],



            "total_students": connection.execute(

                "SELECT COUNT(*) FROM students"

            ).fetchone()[0],



            "total_complaints": connection.execute(

                "SELECT COUNT(*) FROM complaints"

            ).fetchone()[0]

        }



        return jsonify({

            "admin": admin_details,

            "statistics": statistics

        })



    finally:

        connection.close()





# ==========================================

# LOGOUT

# ==========================================



@app.route("/logout")

def logout():



    session.clear()



    return redirect(url_for("login_page"))





# ==========================================

# PAGE ROUTES

# ==========================================



@app.route("/")

@login_required

def home():

    return render_template("index.html", page="dashboard")





@app.route("/library")

@login_required

def library_page():

    return render_template("index.html", page="library")





@app.route("/dsc")

@login_required

def dsc_page():

    return redirect(url_for("dsc_unit2_page"))





@app.route("/dsc/unit-2")

@login_required

def dsc_unit2_page():

    return render_template("index.html", page="dsc-unit-2")

@app.route("/dsc/unit-3")

@login_required

def dsc_unit3_page():

    return render_template("index.html", page="dsc-unit-3")

@app.route("/dsc/unit-4")

@login_required

def dsc_unit_4():

    return render_template("index.html", page="dsc-unit-4")
@app.route("/dsc/unit-5")
@login_required
def dsc_unit5_page():
    return render_template("index.html", page="dsc-unit-5")


# ============================================================

# UNIT 3 - MY READING LIST PAGE

# ============================================================

@app.route("/my-reading-list")

@login_required

def my_reading_list_page():

    if session.get("user_type") != "student":

        return "Only students can access My Reading List.", 403



    return render_template("index.html", page="my-reading-list")



@app.route("/complaints")

@login_required

def complaints_page():

    return render_template("index.html", page="complaints")





@app.route("/borrowings")

@login_required

def borrowings_page():

    return render_template("borrowings.html", page="borrowings")





# ==========================================

# STUDENT PROFILE PAGE

# ==========================================



@app.route("/profile")

@login_required

def profile_page():



    if session.get("user_type") != "student":

        return redirect(url_for("home"))



    return render_template("profile.html")





# ==========================================

# ADMIN PROFILE PAGE

# ==========================================



@app.route("/admin-profile")

@login_required

def admin_profile_page():



    if session.get("user_type") != "admin":

        return redirect(url_for("home"))



    return render_template("admin_profile.html")

# ==========================================

# BOOK COVER IMAGE HELPER

# ==========================================







def get_book_cover(book):

    book = dict(book)



    title = book.get("title", "").strip().lower()

    saved_cover = book.get("cover_image")



    if saved_cover and saved_cover.strip():

        return saved_cover.strip()



    def google_cover(volume_id):

        return (

            f"https://books.google.com/books/content?id={volume_id}"

            "&printsec=frontcover&img=1&zoom=1&source=gbs_api"

        )



    # Real published textbook covers, matched by subject

    special_covers = {

        "mathematical induction":

            "https://covers.openlibrary.org/b/title/How%20to%20Prove%20It-L.jpg",



        "introduction to set theory":

            "https://covers.openlibrary.org/b/title/Set%20Theory%20and%20Logic-L.jpg",



        "statistics for engineers":

            google_cover("q428bwAACAAJ"),



        "mathematical foundations of neural networks":

            "https://covers.openlibrary.org/b/title/Mathematics%20for%20Machine%20Learning-L.jpg",



        "trees and graph connectivity":

            "https://covers.openlibrary.org/b/title/Introduction%20to%20Graph%20Theory-L.jpg",



        "graph theory fundamentals":

            "https://covers.openlibrary.org/b/title/Introduction%20to%20Graph%20Theory-L.jpg",



        "recurrence relations in computer science":

            google_cover("fA0aQwAACAAJ"),



        "solving linear recurrence relations":

            google_cover("fA0aQwAACAAJ"),



        "fundamentals of recurrence relations":

            google_cover("fA0aQwAACAAJ"),



        "the pigeonhole principle and its applications":

            google_cover("xqWWSAAACAAJ"),



        "relations and functions":

            "https://covers.openlibrary.org/b/title/Discrete%20Mathematical%20Structures-L.jpg",



        "permutations and combinations":

            google_cover("xqWWSAAACAAJ"),



        "combinatorics":

            google_cover("xqWWSAAACAAJ"),



        "properties of integers":

            "https://covers.openlibrary.org/b/title/Elementary%20Number%20Theory-L.jpg",



        "counting techniques":

            google_cover("xqWWSAAACAAJ"),



        "mathematical proof techniques":

            "https://covers.openlibrary.org/b/title/How%20to%20Prove%20It-L.jpg",



        "logical equivalences and boolean algebra":

            "https://covers.openlibrary.org/b/title/Set%20Theory%20and%20Logic-L.jpg",



        "fundamentals of mathematical logic":

            google_cover("xA6D8o72qAgC"),



        "propositional and predicate logic":

            google_cover("xA6D8o72qAgC"),



        "digital logic and computer design":

            google_cover("CxEwDwAAQBAJ"),



       "hands-on machine learning":

    "https://covers3.booksamillion.com/covers/bam/1/09/812/597/1098125975_b.jpg",

        "operating system concepts":

            google_cover("W_IazQEACAAJ"),



        "java: the complete reference":

            google_cover("h4U-tgEACAAJ"),

        "fundamentals of data structures":

    "https://covers.openlibrary.org/b/isbn/9789387034761-M.jpg",

"introduction to computer science":

    "https://covers.openlibrary.org/b/title/Introduction%20to%20Computer%20Science-L.jpg",  

    }



    # Use a matched cover for the listed books

    if title in special_covers:

        return special_covers[title]





    # Otherwise try Open Library

    encoded_title = quote(book.get("title", "").strip())



    return (

        f"https://covers.openlibrary.org/b/title/"

        f"{encoded_title}-L.jpg?default=false"

    )



# ==========================================

# BOOK API

# ==========================================



@app.route("/api/books", methods=["GET"])

@login_required

def get_books():



    connection = get_db_connection()



    try:

        books = connection.execute("""

            SELECT *

            FROM books

            WHERE catalogue_group = 'new'
              AND catalogue_no BETWEEN 1 AND 60
            ORDER BY catalogue_no ASC

        """).fetchall()



        result = []



        for book in books:

            item = dict(book)

            item["cover_image"] = get_book_cover(item)

            result.append(item)



        return jsonify(result)



    finally:

        connection.close()





@app.route("/api/books/<int:book_id>", methods=["PUT"])

@login_required

@admin_required

def update_book(book_id):



    data = request.get_json(silent=True) or {}



    title = str(data.get("title", "")).strip()

    author = str(data.get("author", "")).strip()

    category = str(data.get("category", "General")).strip() or "General"



    if not title or not author:

        return jsonify({

            "error": "Title and author are required."

        }), 400



    connection = get_db_connection()



    try:

        cursor = connection.execute(

            """

            UPDATE books

            SET title = ?, author = ?, category = ?

            WHERE id = ?

            """,

            (title, author, category, book_id)

        )



        connection.commit()



        if cursor.rowcount == 0:

            return jsonify({

                "error": "Book not found."

            }), 404



        return jsonify({

            "message": "Book updated successfully."

        })



    finally:

        connection.close()





@app.route("/api/books/<int:book_id>", methods=["DELETE"])

@login_required

@admin_required

def delete_book(book_id):



    connection = get_db_connection()



    try:

        cursor = connection.execute(

            "DELETE FROM books WHERE id = ?",

            (book_id,)

        )



        connection.commit()



        if cursor.rowcount == 0:

            return jsonify({

                "error": "Book not found."

            }), 404



        return jsonify({

            "message": "Book deleted successfully."

        })



    finally:

        connection.close()





# ==========================================

# ISSUE BOOK

# ==========================================




def evaluate_issue_eligibility(connection, student, book_id):
    """Apply membership, availability, overdue, and borrowing-limit rules."""
    book = connection.execute(
        "SELECT id, title, available, catalogue_group, catalogue_no FROM books WHERE id = ?",
        (book_id,),
    ).fetchone()

    active_records = connection.execute(
        """
        SELECT b.id, b.title, br.issue_date
        FROM borrowings br
        JOIN books b ON b.id = br.book_id
        WHERE br.borrower_name = ? AND br.status = 'Issued'
        ORDER BY br.id DESC
        """,
        (student["full_name"],),
    ).fetchall()

    now = datetime.now(IST)
    overdue_books = []
    for record in active_records:
        try:
            issued_at = datetime.fromisoformat(str(record["issue_date"]))
            if issued_at.tzinfo is None:
                issued_at = issued_at.replace(tzinfo=IST)
            else:
                issued_at = issued_at.astimezone(IST)
            due_at = issued_at + timedelta(days=LOAN_PERIOD_DAYS)
            if due_at < now:
                overdue_books.append({
                    "book_id": record["id"],
                    "title": record["title"],
                    "due_date": due_at.strftime("%Y-%m-%d"),
                })
        except (TypeError, ValueError):
            continue

    book_exists = book is not None
    catalogue_book = bool(
        book_exists
        and book["catalogue_group"] == "new"
        and 1 <= int(book["catalogue_no"] or 0) <= 60
    )
    conditions = {
        "membership_valid": bool(student["membership_valid"]),
        "book_exists": book_exists,
        "catalogue_book": catalogue_book,
        "book_available": bool(
            book_exists
            and int(book["available"]) == 1
            and not any(int(record["id"]) == int(book["id"]) for record in active_records)
        ),
        "within_borrowing_limit": len(active_records) < MAX_ACTIVE_BORROWINGS,
        "no_overdue_books": not overdue_books,
    }
    eligible = all(conditions.values())

    reasons = []
    if not conditions["membership_valid"]:
        reasons.append("Your library membership is not valid.")
    if not book_exists:
        reasons.append("The selected book does not exist.")
    elif not catalogue_book:
        reasons.append("Only books numbered 1 to 60 in the engineering catalogue can be issued.")
    if book_exists and not conditions["book_available"]:
        reasons.append("This book is currently issued.")
    if not conditions["within_borrowing_limit"]:
        reasons.append(f"You can have a maximum of {MAX_ACTIVE_BORROWINGS} active borrowings.")
    if overdue_books:
        reasons.append("Please return your overdue book(s) before borrowing another book.")

    return {
        "eligible": eligible,
        "conditions": conditions,
        "logic": "M AND B AND C AND A AND L AND O",
        "active_borrowings": len(active_records),
        "maximum_active_borrowings": MAX_ACTIVE_BORROWINGS,
        "overdue_books": overdue_books,
        "selected_book": {"id": book["id"], "title": book["title"]} if book else None,
        "reasons": reasons,
    }


@app.route("/api/issue", methods=["POST"])

@login_required

def issue_book():



    if session.get("user_type") != "student":

        return jsonify({

            "error": "Only students can issue books."

        }), 403



    data = request.get_json(silent=True) or {}



    try:

        book_id = int(data.get("book_id"))



        if book_id < 1:

            raise ValueError



    except (ValueError, TypeError):

        return jsonify({

            "error": "Please select a valid book."

        }), 400



    borrower = session["full_name"]



    connection = get_db_connection()



    try:

        # Lock the SQLite database for this transaction.

        # This prevents simultaneous issue requests from

        # passing the same eligibility check.



        connection.execute("BEGIN IMMEDIATE")



        columns = connection.execute(

            "PRAGMA table_info(students)"

        ).fetchall()



        if "membership_valid" not in [

            column["name"] for column in columns

        ]:

            connection.rollback()



            return jsonify({

                "error": "Please update the database migration first."

            }), 500



        student = connection.execute(

            """

            SELECT id, full_name, membership_valid

            FROM students

            WHERE id = ?

            """,

            (session["user_id"],)

        ).fetchone()



        if student is None:

            connection.rollback()



            return jsonify({

                "error": "Student account not found."

            }), 404



        eligibility = evaluate_issue_eligibility(

            connection,

            student,

            book_id

        )



        if not eligibility["eligible"]:

            connection.rollback()



            return jsonify({

                "message": "Book issue is not permitted.",

                "eligible": False,

                "conditions": eligibility["conditions"],

                "reasons": eligibility["reasons"],

                "overdue_books": eligibility["overdue_books"]

            }), 409



        issue_time = datetime.now(IST).strftime(

            "%Y-%m-%d %H:%M:%S"

        )



        connection.execute(

            """

            INSERT INTO borrowings

            (book_id, borrower_name, issue_date, status)

            VALUES (?, ?, ?, 'Issued')

            """,

            (book_id, borrower, issue_time)

        )



        connection.execute(

            "UPDATE books SET available = 0 WHERE id = ?",

            (book_id,)

        )



        connection.commit()



        return jsonify({

            "message": "Book issued successfully!",

            "eligible": True

        }), 201



    except Exception:

        connection.rollback()

        raise



    finally:

        connection.close()





# ==========================================

# RETURN BOOK

# ==========================================



@app.route("/api/return/<int:book_id>", methods=["POST"])

@login_required

def return_book(book_id):



    connection = get_db_connection()



    try:

        if session.get("user_type") == "admin":



            borrowing = connection.execute(

                """

                SELECT * FROM borrowings

                WHERE book_id = ? AND status = 'Issued'

                ORDER BY id DESC LIMIT 1

                """,

                (book_id,)

            ).fetchone()



        else:



            borrowing = connection.execute(

                """

                SELECT * FROM borrowings

                WHERE book_id = ?

                AND borrower_name = ?

                AND status = 'Issued'

                ORDER BY id DESC LIMIT 1

                """,

                (book_id, session["full_name"])

            ).fetchone()



        if borrowing is None:

            return jsonify({

                "error": "No active issue record found for this book."

            }), 404



        return_time = datetime.now(IST).strftime(

            "%Y-%m-%d %H:%M:%S"

        )



        connection.execute(

            """

            UPDATE borrowings

            SET status = 'Returned',

                return_date = ?

            WHERE id = ?

            """,

            (return_time, borrowing["id"])

        )



        connection.execute(

            "UPDATE books SET available = 1 WHERE id = ?",

            (book_id,)

        )



        connection.commit()



        return jsonify({

            "message": "Book returned successfully!"

        })



    finally:

        connection.close()





# ==========================================
# UNIT 6 - SMART BOOK DEMAND ASSISTANT
# ==========================================

@app.route("/api/unit6/demand-assistant", methods=["GET"])
@login_required
def unit6_demand_assistant():

    search_text = request.args.get("search", "").strip().lower()

    connection = get_db_connection()

    try:
        rows = connection.execute("""
            SELECT
                books.id,
                books.title,
                books.author,
                books.category,
                books.available,
                COUNT(borrowings.id) AS total_requests,
                SUM(
                    CASE
                        WHEN LOWER(COALESCE(borrowings.status, '')) = 'issued'
                        THEN 1
                        ELSE 0
                    END
                ) AS active_issues
            FROM books
            LEFT JOIN borrowings
                ON books.id = borrowings.book_id
            WHERE books.catalogue_group = 'new'
              AND books.catalogue_no BETWEEN 1 AND 60
            GROUP BY books.id
            ORDER BY total_requests DESC
        """).fetchall()

        books = [dict(row) for row in rows]

        demand_values = sorted(
            book["total_requests"] or 0
            for book in books
        )

        total_books = len(demand_values)

        for book in books:
            demand = book["total_requests"] or 0

            if total_books <= 1:
                demand_level = "Low"
            else:
                rank = demand_values.index(demand) / (total_books - 1)

                if rank >= 0.70:
                    demand_level = "High"
                elif rank >= 0.35:
                    demand_level = "Moderate"
                else:
                    demand_level = "Low"

            book["demand_level"] = demand_level
            book["available"] = bool(book["available"])

        matching_books = [
            book for book in books
            if search_text in book["title"].lower()
        ] if search_text else []

        alternatives = []

        if matching_books:
            selected_book = matching_books[0]

            if not selected_book["available"]:
                alternatives = [
                    book for book in books
                    if book["available"]
                    and book["id"] != selected_book["id"]
                    and book["category"] == selected_book["category"]
                ][:5]

        return jsonify({
            "books": books,
            "matching_books": matching_books,
            "alternatives": alternatives,
            "search": search_text
        })

    finally:
        connection.close()



# ==========================================

# BORROWING RECORDS

# ==========================================



@app.route("/api/borrowings", methods=["GET"])

@login_required

def get_borrowings():



    connection = get_db_connection()



    try:

        if session.get("user_type") == "admin":



            records = connection.execute("""

                SELECT

                    borrowings.id,

                    borrowings.book_id,

                    books.title,

                    books.cover_image,

                    borrowings.borrower_name,

                    borrowings.issue_date,

                    borrowings.return_date,

                    borrowings.status

                FROM borrowings

                JOIN books ON books.id = borrowings.book_id

                ORDER BY borrowings.id DESC

            """).fetchall()



        else:



            records = connection.execute("""

                SELECT

                    borrowings.id,

                    borrowings.book_id,

                    books.title,

                    books.cover_image,

                    borrowings.borrower_name,

                    borrowings.issue_date,

                    borrowings.return_date,

                    borrowings.status

                FROM borrowings

                JOIN books ON books.id = borrowings.book_id

                WHERE borrowings.borrower_name = ?

                ORDER BY borrowings.id DESC

            """, (session["full_name"],)).fetchall()



        result = []



        for record in records:



            item = dict(record)



            if not item.get("cover_image"):

                item["cover_image"] = get_book_cover(item)



            result.append(item)



        return jsonify(result)



    finally:

        connection.close()

# ============================================================

# DIGITAL READING PROGRESS API

# Uses the existing reading_progress table

# ============================================================



@app.route("/api/reading-progress", methods=["GET"])

@login_required

def get_reading_progress():



    if session.get("user_type") != "student":

        return jsonify({

            "success": False,

            "message": "Only students can view reading activity."

        }), 403



    student_id = session.get("user_id")



    connection = get_db_connection()



    try:

        records = connection.execute("""

            SELECT

                rp.id,

                rp.book_id,

                rp.progress_percent,

                rp.updated_at,

                b.title,

                b.author,

                b.category,

                b.cover_image

            FROM reading_progress rp

            JOIN books b ON b.id = rp.book_id

            WHERE rp.student_id = ?
              AND b.catalogue_group = 'new'
              AND b.catalogue_no BETWEEN 1 AND 60
            ORDER BY rp.updated_at DESC, rp.id DESC

        """, (student_id,)).fetchall()



        activities = [dict(record) for record in records]



        return jsonify({

            "success": True,

            "activities": activities,

            "count": len(activities)

        })



    except Exception as error:

        print("Reading progress error:", error)



        return jsonify({

            "success": False,

            "message": "Unable to load reading activity."

        }), 500



    finally:

        connection.close()





@app.route("/api/reading-progress", methods=["POST"])

@login_required

def save_reading_progress():



    if session.get("user_type") != "student":

        return jsonify({

            "success": False,

            "message": "Only students can save reading progress."

        }), 403



    data = request.get_json(silent=True) or {}



    try:

        book_id = int(data.get("book_id"))

        progress = int(data.get("progress_percent"))

    except (TypeError, ValueError):

        return jsonify({

            "success": False,

            "message": "Please select a valid book and progress."

        }), 400



    if progress < 0 or progress > 100:

        return jsonify({

            "success": False,

            "message": "Progress must be between 0 and 100."

        }), 400



    student_id = session.get("user_id")



    connection = get_db_connection()



    try:

        student = connection.execute("""

            SELECT id, membership_valid

            FROM students

            WHERE id = ?

        """, (student_id,)).fetchone()



        if not student:

            return jsonify({

                "success": False,

                "message": "Student account not found."

            }), 404



        if not student["membership_valid"]:

            return jsonify({

                "success": False,

                "message": "Your membership is not currently valid."

            }), 403



        book = connection.execute("""

            SELECT id, title, digital_access_enabled, catalogue_group, catalogue_no

            FROM books

            WHERE id = ?

        """, (book_id,)).fetchone()



        if not book:

            return jsonify({

                "success": False,

                "message": "Book not found."

            }), 404



        if (
            not book["digital_access_enabled"]
            or book["catalogue_group"] != "new"
            or not 1 <= int(book["catalogue_no"] or 0) <= 60
        ):

            return jsonify({

                "success": False,

                "message": "Digital access is disabled for this book."

            }), 403



        connection.execute("""

            INSERT INTO reading_progress

                (student_id, book_id, progress_percent, updated_at)

            VALUES (?, ?, ?, CURRENT_TIMESTAMP)

            ON CONFLICT(student_id, book_id)

            DO UPDATE SET

                progress_percent = excluded.progress_percent,

                updated_at = CURRENT_TIMESTAMP

        """, (student_id, book_id, progress))



        connection.commit()



        return jsonify({

            "success": True,

            "message": "Reading progress saved successfully."

        })



    except Exception as error:

        connection.rollback()

        print("Save reading progress error:", error)



        return jsonify({

            "success": False,

            "message": "Unable to save reading progress."

        }), 500



    finally:

        connection.close()



# ============================================================

# UNIT 3 - MY READING LIST API

# ============================================================



# GET AND ADD BOOKS TO MY READING LIST



@app.route("/api/reading-list", methods=["GET", "POST"])

@login_required

def my_reading_list():



    if session.get("user_type") != "student":

        return jsonify({

            "success": False,

            "message": "Only students can access My Reading List."

        }), 403



    student_id = session.get("user_id")



    connection = get_db_connection()



    try:



        # DISPLAY THE STUDENT'S SAVED BOOKS

        if request.method == "GET":



            records = connection.execute("""

                SELECT

                    rl.id AS reading_list_id,

                    rl.book_id,

                    rl.added_at,

                    b.title,

                    b.author,

                    b.category,

                    b.cover_image,

                    b.available

                FROM reading_list rl

                JOIN books b ON b.id = rl.book_id

                WHERE rl.student_id = ?
                  AND b.catalogue_group = 'new'
                  AND b.catalogue_no BETWEEN 1 AND 60
                ORDER BY rl.added_at DESC, rl.id DESC

            """, (student_id,)).fetchall()



            books = []



            for record in records:

                item = dict(record)

                item["cover_image"] = get_book_cover(item)

                books.append(item)



            return jsonify({

                "success": True,

                "books": books,

                "count": len(books)

            })



        # ADD A BOOK TO THE STUDENT'S LIST

        data = request.get_json(silent=True) or {}



        try:

            book_id = int(data.get("book_id"))



            if book_id < 1:

                raise ValueError



        except (TypeError, ValueError):

            return jsonify({

                "success": False,

                "message": "Please select a valid book."

            }), 400



        book = connection.execute("""

            SELECT id FROM books

            WHERE id = ?
              AND catalogue_group = 'new'
              AND catalogue_no BETWEEN 1 AND 60

        """, (book_id,)).fetchone()



        if not book:

            return jsonify({

                "success": False,

                "message": "Book not found."

            }), 404



        cursor = connection.execute("""

            INSERT OR IGNORE INTO reading_list

                (student_id, book_id)

            VALUES (?, ?)

        """, (student_id, book_id))



        connection.commit()



        if cursor.rowcount == 0:

            return jsonify({

                "success": True,

                "already_added": True,

                "message": "This book is already in your reading list."

            })



        return jsonify({

            "success": True,

            "already_added": False,

            "message": "Book added to My Reading List!"

        }), 201



    except Exception as error:

        connection.rollback()

        print("My Reading List error:", error)



        return jsonify({

            "success": False,

            "message": "Unable to process your reading list."

        }), 500



    finally:

        connection.close()





# REMOVE A BOOK FROM MY READING LIST



@app.route(

    "/api/reading-list/<int:book_id>",

    methods=["DELETE"]

)

@login_required

def remove_from_reading_list(book_id):



    if session.get("user_type") != "student":

        return jsonify({

            "success": False,

            "message": "Only students can modify My Reading List."

        }), 403



    connection = get_db_connection()



    try:

        cursor = connection.execute("""

            DELETE FROM reading_list

            WHERE student_id = ?

            AND book_id = ?

        """, (session["user_id"], book_id))



        connection.commit()



        if cursor.rowcount == 0:

            return jsonify({

                "success": False,

                "message": "Book not found in your reading list."

            }), 404



        return jsonify({

            "success": True,

            "message": "Book removed from My Reading List."

        })



    except Exception as error:

        connection.rollback()

        print("Remove reading list error:", error)



        return jsonify({

            "success": False,

            "message": "Unable to remove this book."

        }), 500



    finally:

        connection.close()





# ==========================================

# COMPLAINT SUBMISSION

# ==========================================



@app.route("/api/complaints", methods=["POST"])

@login_required

def add_complaint():



    if session.get("user_type") != "student":

        return jsonify({

            "error": "Only students can submit complaints."

        }), 403



    data = request.get_json(silent=True) or {}



    student_name = session["full_name"]

    category = str(data.get("category", "")).strip()

    issue_type = str(data.get("issue_type", "")).strip()

    description = str(data.get("description", "")).strip()

    book_id = data.get("book_id")

    priority = str(data.get("priority", "Medium")).strip()



    allowed_categories = [

        "Book Availability",

        "Issue & Return",

        "Website Technical"

    ]



    if not category or not issue_type or not description:

        return jsonify({

            "error": "Please fill in all required fields."

        }), 400



    if category not in allowed_categories:

        return jsonify({

            "error": "Invalid complaint category."

        }), 400



    if priority not in ["Low", "Medium", "High"]:

        priority = "Medium"



    if book_id in ("", None):

        book_id = None

    else:

        try:

            book_id = int(book_id)



            if book_id < 1:

                raise ValueError



        except (ValueError, TypeError):

            return jsonify({

                "error": "Book ID must be a positive number."

            }), 400



    connection = get_db_connection()



    try:

        cursor = connection.execute(

            """

            INSERT INTO complaints

            (student_name, category, issue_type,

             book_id, description, priority, status)

            VALUES (?, ?, ?, ?, ?, ?, 'Pending')

            """,

            (

                student_name,

                category,

                issue_type,

                book_id,

                description,

                priority

            )

        )



        connection.commit()



        complaint = connection.execute(

            "SELECT * FROM complaints WHERE id = ?",

            (cursor.lastrowid,)

        ).fetchone()



        return jsonify(dict(complaint)), 201



    finally:

        connection.close()





# ==========================================

# VIEW COMPLAINTS

# ==========================================



@app.route("/api/complaints", methods=["GET"])

@login_required

def get_complaints():



    connection = get_db_connection()



    try:

        if session.get("user_type") == "admin":



            complaints = connection.execute(

                "SELECT * FROM complaints ORDER BY id DESC"

            ).fetchall()



        else:



            complaints = connection.execute(

                """

                SELECT * FROM complaints

                WHERE student_name = ?

                ORDER BY id DESC

                """,

                (session["full_name"],)

            ).fetchall()



        return jsonify([dict(item) for item in complaints])



    finally:

        connection.close()





# ==========================================

# ADMIN: UPDATE COMPLAINT STATUS

# ==========================================



@app.route(

    "/api/complaints/<int:complaint_id>/status",

    methods=["PUT"]

)

@login_required

@admin_required

def update_complaint_status(complaint_id):



    data = request.get_json(silent=True) or {}



    status = str(data.get("status", "")).strip()



    allowed_statuses = [

        "Pending",

        "In Progress",

        "Resolved"

    ]



    if status not in allowed_statuses:

        return jsonify({

            "error": "Invalid complaint status."

        }), 400



    connection = get_db_connection()



    try:

        complaint = connection.execute(

            "SELECT id FROM complaints WHERE id = ?",

            (complaint_id,)

        ).fetchone()



        if complaint is None:

            return jsonify({

                "error": "Complaint not found."

            }), 404



        connection.execute(

            """

            UPDATE complaints

            SET status = ?,

                updated_at = CURRENT_TIMESTAMP

            WHERE id = ?

            """,

            (status, complaint_id)

        )



        connection.commit()



        return jsonify({

            "message": "Complaint status updated successfully!",

            "status": status

        })



    finally:

        connection.close()





# ==========================================

# ADMIN: VIEW STUDENTS

# ==========================================



@app.route("/api/students", methods=["GET"])

@login_required

@admin_required

def get_students():



    connection = get_db_connection()



    try:

        students = connection.execute("""

            SELECT id, full_name, usn, email,

                   contact_number, semester,

                   created_at, last_login,

                   membership_valid

            FROM students

            ORDER BY id ASC

        """).fetchall()



        return jsonify([dict(student) for student in students])



    finally:

        connection.close()



# ============================================================
# ADMIN - VIEW ALL STUDENT READING LISTS
# ============================================================

@app.route("/api/admin/student-reading-lists", methods=["GET"])
@login_required
@admin_required
def admin_student_reading_lists():

    connection = get_db_connection()

    try:
        records = connection.execute("""
            SELECT
                s.id AS student_id,
                s.full_name,
                s.usn,
                rl.id AS reading_list_id,
                rl.added_at,
                b.id AS book_id,
                b.title,
                b.author,
                b.category,
                b.cover_image,
                b.available
            FROM students s
            LEFT JOIN reading_list rl
                ON rl.student_id = s.id
            LEFT JOIN books b
                ON b.id = rl.book_id
                AND b.catalogue_group = 'new'
                AND b.catalogue_no BETWEEN 1 AND 60
            ORDER BY s.full_name ASC, rl.added_at DESC
        """).fetchall()

        students = {}

        for record in records:
            item = dict(record)
            student_id = item["student_id"]

            if student_id not in students:
                students[student_id] = {
                    "student_id": student_id,
                    "full_name": item["full_name"],
                    "usn": item["usn"],
                    "books": []
                }

            if item["book_id"] is not None:
                book = {
                    "book_id": item["book_id"],
                    "title": item["title"],
                    "author": item["author"],
                    "category": item["category"],
                    "cover_image": get_book_cover(item),
                    "available": item["available"],
                    "added_at": item["added_at"]
                }

                students[student_id]["books"].append(book)

        result = list(students.values())

        return jsonify({
            "success": True,
            "students": result,
            "total_students": len(result),
            "total_saved_books": sum(
                len(student["books"]) for student in result
            )
        })

    except Exception as error:
        print("Admin reading list error:", error)

        return jsonify({
            "success": False,
            "error": "Unable to load student reading lists."
        }), 500

    finally:
        connection.close()



# ==========================================

# RUN APPLICATION

# ==========================================



if __name__ == "__main__":

    app.run(debug=True)
