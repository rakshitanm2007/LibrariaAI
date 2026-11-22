
import sqlite3
from urllib.parse import quote
from werkzeug.security import generate_password_hash

# Keep the existing database location and all existing primary keys.
DATABASE = "library.db"


def get_db_connection():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


# Existing starter books are retained.
SAMPLE_BOOKS = [
    ("Python Programming", "Reema Thareja", "Programming"),
    ("Java: The Complete Reference", "Herbert Schildt", "Programming"),
    ("C Programming", "E. Balagurusamy", "Programming"),
    ("Data Structures Using C", "Reema Thareja", "Computer Science"),
    ("Computer Organization and Architecture", "William Stallings", "Computer Science"),
    ("Operating System Concepts", "Abraham Silberschatz", "Computer Science"),
    ("Database System Concepts", "Abraham Silberschatz", "Database"),
    ("Introduction to Algorithms", "Thomas H. Cormen", "Computer Science"),
    ("Artificial Intelligence: A Modern Approach", "Stuart Russell", "Artificial Intelligence"),
    ("Hands-On Machine Learning", "Aurélien Géron", "Artificial Intelligence"),
    ("Discrete Mathematics and Its Applications", "Kenneth H. Rosen", "Mathematics"),
    ("Engineering Mathematics", "B. S. Grewal", "Mathematics"),
    ("Computer Networks", "Andrew S. Tanenbaum", "Networking"),
    ("Clean Code", "Robert C. Martin", "Programming"),
    ("The Pragmatic Programmer", "David Thomas", "Programming"),
    ("Digital Logic and Computer Design", "M. Morris Mano", "Computer Science"),
    ("Fundamentals of Database Systems", "Ramez Elmasri", "Database"),
    ("Think Python", "Allen B. Downey", "Programming"),
    ("The Alchemist", "Paulo Coelho", "General"),
    ("Wings of Fire", "A. P. J. Abdul Kalam", "Biography"),
]


DEMO_STUDENTS = [
    ("Poorvi DS", "U25E01AI001", "poorvids@gmail.com", "9876500001", 3, "AIML@2026#001"),
    ("Rakshita NM", "U25E01AI002", "rakshitanm@gmail.com", "9876500002", 3, "AIML@2026#002"),
    ("Sahana MS", "U25E01AI003", "sahanams@gmail.com", "9876500003", 3, "AIML@2026#003"),
    ("Sanjana AM", "U25E01AI004", "sanjanaam@gmail.com", "9876500004", 3, "AIML@2026#004"),
    ("Aarav Kumar", "U25E01AI005", "aaravkumar@gmail.com", "9876500005", 3, "AIML@2026#005"),
    ("Ananya Rao", "U25E01AI006", "ananyarao@gmail.com", "9876500006", 3, "AIML@2026#006"),
    ("Aditya Shetty", "U25E01AI007", "adityashetty@gmail.com", "9876500007", 3, "AIML@2026#007"),
    ("Bhavana R", "U25E01AI008", "bhavanar@gmail.com", "9876500008", 3, "AIML@2026#008"),
    ("Chirag M", "U25E01AI009", "chiragm@gmail.com", "9876500009", 3, "AIML@2026#009"),
    ("Divya P", "U25E01AI010", "divyap@gmail.com", "9876500010", 3, "AIML@2026#010"),
    ("Gagan H", "U25E01AI011", "gaganh@gmail.com", "9876500011", 3, "AIML@2026#011"),
    ("Harshitha K", "U25E01AI012", "harshithak@gmail.com", "9876500012", 3, "AIML@2026#012"),
    ("Kiran S", "U25E01AI013", "kirans@gmail.com", "9876500013", 3, "AIML@2026#013"),
    ("Meghana T", "U25E01AI014", "meghanat@gmail.com", "9876500014", 3, "AIML@2026#014"),
    ("Nikhil B", "U25E01AI015", "nikhilb@gmail.com", "9876500015", 3, "AIML@2026#015"),
    ("Pooja V", "U25E01AI016", "poojav@gmail.com", "9876500016", 3, "AIML@2026#016"),
    ("Rahul D", "U25E01AI017", "rahuld@gmail.com", "9876500017", 3, "AIML@2026#017"),
    ("Sneha G", "U25E01AI018", "snehag@gmail.com", "9876500018", 3, "AIML@2026#018"),
    ("Varun N", "U25E01AI019", "varunn@gmail.com", "9876500019", 3, "AIML@2026#019"),
    ("Yashika L", "U25E01AI020", "yashikal@gmail.com", "9876500020", 3, "AIML@2026#020"),
]


# Catalogue number, title, author, category
ENGINEERING_BOOKS = [
    (1, "Python Crash Course", "Eric Matthes", "Programming"),
    (2, "Automate the Boring Stuff with Python", "Al Sweigart", "Programming"),
    (3, "Think Python", "Allen B. Downey", "Programming"),
    (4, "Java: The Complete Reference", "Herbert Schildt", "Java"),
    (5, "Effective Java", "Joshua Bloch", "Java"),
    (6, "The C Programming Language", "Brian W. Kernighan, Dennis M. Ritchie", "C Programming"),
    (7, "Let Us C", "Yashavant Kanetkar", "C Programming"),
    (8, "C++ Primer", "Stanley B. Lippman, Josée Lajoie, Barbara E. Moo", "C++"),
    (9, "Head First Java", "Kathy Sierra, Bert Bates", "Java"),
    (10, "Data Structures and Algorithms in Java", "Michael T. Goodrich, Roberto Tamassia, Michael H. Goldwasser", "Data Structures"),
    (11, "Introduction to Algorithms", "Thomas H. Cormen, Charles E. Leiserson, Ronald L. Rivest, Clifford Stein", "Algorithms"),
    (12, "Grokking Algorithms", "Aditya Bhargava", "Algorithms"),
    (13, "Operating System Concepts", "Abraham Silberschatz, Peter B. Galvin, Greg Gagne", "Operating Systems"),
    (14, "Modern Operating Systems", "Andrew S. Tanenbaum, Herbert Bos", "Operating Systems"),
    (15, "Computer Organization and Design", "David A. Patterson, John L. Hennessy", "Computer Organization"),
    (16, "Computer Organization and Architecture", "William Stallings", "Computer Organization"),
    (17, "Computer Networks", "Andrew S. Tanenbaum, David J. Wetherall", "Networking"),
    (18, "Data and Computer Communications", "William Stallings", "Networking"),
    (19, "Database System Concepts", "Abraham Silberschatz, Henry F. Korth, S. Sudarshan", "DBMS"),
    (20, "Fundamentals of Database Systems", "Ramez Elmasri, Shamkant B. Navathe", "DBMS"),
    (21, "SQL Queries for Mere Mortals", "John L. Viescas", "DBMS"),
    (22, "Software Engineering", "Ian Sommerville", "Software Engineering"),
    (23, "Software Engineering: A Practitioner's Approach", "Roger S. Pressman, Bruce R. Maxim", "Software Engineering"),
    (24, "Clean Code", "Robert C. Martin", "Software Engineering"),
    (25, "Design Patterns", "Erich Gamma, Richard Helm, Ralph Johnson, John Vlissides", "Software Engineering"),
    (26, "The Pragmatic Programmer", "David Thomas, Andrew Hunt", "Software Engineering"),
    (27, "Artificial Intelligence: A Modern Approach", "Stuart Russell, Peter Norvig", "Artificial Intelligence"),
    (28, "Hands-On Machine Learning", "Aurélien Géron", "Machine Learning"),
    (29, "Deep Learning", "Ian Goodfellow, Yoshua Bengio, Aaron Courville", "Deep Learning"),
    (30, "Pattern Recognition and Machine Learning", "Christopher M. Bishop", "Machine Learning"),
    (31, "Machine Learning", "Tom M. Mitchell", "Machine Learning"),
    (32, "Introduction to Machine Learning with Python", "Andreas C. Müller, Sarah Guido", "Machine Learning"),
    (33, "Python Data Science Handbook", "Jake VanderPlas", "Data Science"),
    (34, "Data Science from Scratch", "Joel Grus", "Data Science"),
    (35, "Practical Statistics for Data Scientists", "Peter Bruce, Andrew Bruce, Peter Gedeck", "Data Science"),
    (36, "Data Mining: Concepts and Techniques", "Jiawei Han, Micheline Kamber, Jian Pei", "Data Mining"),
    (37, "Big Data: Principles and Best Practices", "Nathan Marz, James Warren", "Big Data"),
    (38, "Cloud Computing", "Rajkumar Buyya, Christian Vecchiola, S. Thamarai Selvi", "Cloud Computing"),
    (39, "Distributed Systems", "Andrew S. Tanenbaum, Maarten van Steen", "Distributed Systems"),
    (40, "Computer Security: Principles and Practice", "William Stallings, Lawrie Brown", "Cybersecurity"),
    (41, "Security Engineering", "Ross Anderson", "Cybersecurity"),
    (42, "Cryptography and Network Security", "William Stallings", "Cybersecurity"),
    (43, "Computer Graphics", "Donald Hearn, M. Pauline Baker", "Computer Graphics"),
    (44, "Digital Image Processing", "Rafael C. Gonzalez, Richard E. Woods", "Image Processing"),
    (45, "Signals and Systems", "Alan V. Oppenheim, Alan S. Willsky", "Electronics"),
    (46, "Digital Design", "M. Morris Mano, Michael D. Ciletti", "Digital Electronics"),
    (47, "Digital Logic and Computer Design", "M. Morris Mano", "Digital Electronics"),
    (48, "Microprocessor Architecture, Programming, and Applications", "Ramesh S. Gaonkar", "Microprocessors"),
    (49, "Embedded Systems", "Raj Kamal", "Embedded Systems"),
    (50, "Internet of Things: A Hands-On Approach", "Arshdeep Bahga, Vijay Madisetti", "Internet of Things"),
    (51, "Robotics: Modelling, Planning and Control", "Bruno Siciliano, Lorenzo Sciavicco, Luigi Villani, Giuseppe Oriolo", "Robotics"),
    (52, "Introduction to Robotics: Mechanics and Control", "John J. Craig", "Robotics"),
    (53, "Control Systems Engineering", "Norman S. Nise", "Control Systems"),
    (54, "Higher Engineering Mathematics", "B. S. Grewal", "Engineering Mathematics"),
    (55, "Discrete Mathematics and Its Applications", "Kenneth H. Rosen", "Discrete Mathematics"),
    (56, "Linear Algebra and Its Applications", "David C. Lay", "Mathematics"),
    (57, "Probability and Statistics for Engineers", "Jay L. Devore", "Engineering Mathematics"),
    (58, "Numerical Methods for Engineers", "Steven C. Chapra, Raymond P. Canale", "Engineering Mathematics"),
    (59, "Physics for Scientists and Engineers", "Raymond A. Serway, John W. Jewett", "Engineering Science"),
    (60, "Fundamentals of Electric Circuits", "Charles K. Alexander, Matthew N. O. Sadiku", "Electrical Engineering"),
]


def _columns(connection, table_name):
    return {
        row["name"]
        for row in connection.execute(
            f"PRAGMA table_info({table_name})"
        ).fetchall()
    }


def _add_column_if_missing(connection, table, column, declaration):
    if column not in _columns(connection, table):
        connection.execute(
            f"ALTER TABLE {table} ADD COLUMN {column} {declaration}"
        )


def migrate_existing_tables(connection):
    # Student fields used by login, profile and digital access.
    _add_column_if_missing(connection, "students", "created_at", "TEXT")
    _add_column_if_missing(connection, "students", "last_login", "TEXT")
    _add_column_if_missing(
        connection,
        "students",
        "membership_valid",
        "INTEGER NOT NULL DEFAULT 1"
    )

    connection.execute("""
        UPDATE students
        SET created_at = CURRENT_TIMESTAMP
        WHERE created_at IS NULL
    """)

    connection.execute("""
        UPDATE students
        SET membership_valid = 1
        WHERE membership_valid IS NULL
    """)

    # Book metadata used by the Digital Library.
    _add_column_if_missing(connection, "books", "cover_image", "TEXT")
    _add_column_if_missing(connection, "books", "digital_file", "TEXT")
    _add_column_if_missing(
        connection,
        "books",
        "digital_access_enabled",
        "INTEGER NOT NULL DEFAULT 1"
    )
    _add_column_if_missing(
        connection,
        "books",
        "catalogue_group",
        "TEXT NOT NULL DEFAULT 'legacy'"
    )
    _add_column_if_missing(connection, "books", "pdf_url", "TEXT")
    _add_column_if_missing(connection, "books", "catalogue_no", "INTEGER")
    _add_column_if_missing(connection, "books", "added_at", "TEXT")

    connection.execute("""
        UPDATE books
        SET added_at = CURRENT_TIMESTAMP
        WHERE added_at IS NULL
    """)


def create_reading_tables(connection):
    connection.execute("""
        CREATE TABLE IF NOT EXISTS reading_progress (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            book_id INTEGER NOT NULL,
            progress_percent INTEGER NOT NULL DEFAULT 0
                CHECK(progress_percent BETWEEN 0 AND 100),
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(student_id, book_id),
            FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE,
            FOREIGN KEY(book_id) REFERENCES books(id) ON DELETE CASCADE
        )
    """)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS reading_list (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            book_id INTEGER NOT NULL,
            added_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(student_id, book_id),
            FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE,
            FOREIGN KEY(book_id) REFERENCES books(id) ON DELETE CASCADE
        )
    """)


def add_sample_books(connection):
    for title, author, category in SAMPLE_BOOKS:
        existing = connection.execute(
            """
            SELECT id FROM books
            WHERE LOWER(title)=LOWER(?) AND LOWER(author)=LOWER(?)
            """,
            (title, author)
        ).fetchone()

        if existing is None:
            connection.execute(
                """
                INSERT INTO books (title, author, category, available)
                VALUES (?, ?, ?, 1)
                """,
                (title, author, category)
            )


def add_demo_students(connection):
    for name, usn, email, phone, semester, password in DEMO_STUDENTS:
        existing = connection.execute(
            "SELECT id FROM students WHERE usn=? OR email=?",
            (usn, email)
        ).fetchone()

        if existing is None:
            connection.execute(
                """
                INSERT INTO students
                (full_name, usn, email, password_hash,
                 contact_number, semester, membership_valid)
                VALUES (?, ?, ?, ?, ?, ?, 1)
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


def add_engineering_catalogue(connection):
    """
    Add or update catalogue metadata without changing existing books.id.
    """

    for catalogue_no, title, author, category in ENGINEERING_BOOKS:

        existing = connection.execute(
            """
            SELECT id FROM books
            WHERE LOWER(TRIM(title))=LOWER(TRIM(?))
            ORDER BY id
            LIMIT 1
            """,
            (title,)
        ).fetchone()

        # This is a title-based cover lookup.
        # Exact edition matching will be verified separately.
        cover = (
            f"https://covers.openlibrary.org/b/title/"
            f"{quote(title)}-L.jpg?default=false"
        )

        if existing:
            book_id = existing["id"]

            connection.execute(
                """
                UPDATE books
                SET author=?,
                    category=?,
                    catalogue_no=?,
                    catalogue_group='new',
                    cover_image=COALESCE(
                        NULLIF(cover_image, ''),
                        ?
                    ),
                    digital_access_enabled=COALESCE(
                        digital_access_enabled,
                        1
                    )
                WHERE id=?
                """,
                (author, category, catalogue_no, cover, book_id)
            )

        else:
            connection.execute(
                """
                INSERT INTO books
                (
                    title,
                    author,
                    category,
                    available,
                    cover_image,
                    digital_access_enabled,
                    catalogue_group,
                    catalogue_no,
                    added_at
                )
                VALUES (?, ?, ?, 1, ?, 1, 'new', ?, CURRENT_TIMESTAMP)
                """,
                (title, author, category, cover, catalogue_no)
            )


def migrate_student_table(connection):
    # Compatibility wrapper for older imports.
    migrate_existing_tables(connection)


def update_student_login(connection, student_id):
    connection.execute(
        """
        UPDATE students
        SET last_login=CURRENT_TIMESTAMP
        WHERE id=?
        """,
        (student_id,)
    )


def init_db():
    connection = get_db_connection()

    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS books (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                author TEXT NOT NULL,
                category TEXT NOT NULL DEFAULT 'General',
                available INTEGER NOT NULL DEFAULT 1
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS borrowings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                book_id INTEGER NOT NULL,
                borrower_name TEXT NOT NULL,
                issue_date TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                return_date TEXT,
                status TEXT NOT NULL DEFAULT 'Issued',
                FOREIGN KEY(book_id) REFERENCES books(id)
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS complaints (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_name TEXT NOT NULL,
                category TEXT NOT NULL,
                issue_type TEXT NOT NULL,
                book_id INTEGER,
                description TEXT NOT NULL,
                priority TEXT NOT NULL DEFAULT 'Medium',
                status TEXT NOT NULL DEFAULT 'Not Resolved',
                verification_message TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                last_checked_at TEXT
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                usn TEXT NOT NULL UNIQUE,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                contact_number TEXT NOT NULL,
                semester INTEGER NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                last_login TEXT,
                membership_valid INTEGER NOT NULL DEFAULT 1
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS admins (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                username TEXT NOT NULL UNIQUE,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)

        migrate_existing_tables(connection)
        create_reading_tables(connection)
        add_sample_books(connection)
        add_demo_students(connection)
        add_engineering_catalogue(connection)

        connection.commit()

        print("Database initialized successfully.")
        print("Existing records and primary keys preserved.")
        print("Engineering catalogue entries 1-60 checked.")
        print("Reading progress and reading list tables checked.")

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


if __name__ == "__main__":
    init_db()
