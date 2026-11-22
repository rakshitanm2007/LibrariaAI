import sqlite3

conn = sqlite3.connect("library.db")
cursor = conn.cursor()

print("\nTOTAL BOOKS:")
cursor.execute("SELECT COUNT(*) FROM books")
print(cursor.fetchone()[0])

print("\nAVAILABLE BOOKS:")
cursor.execute("SELECT COUNT(*) FROM books WHERE available = 1")
print(cursor.fetchone()[0])

print("\nUNAVAILABLE BOOKS:")
cursor.execute("SELECT id, title, author FROM books WHERE available = 0")
for book in cursor.fetchall():
    print(book)

print("\nACTIVE BORROWINGS:")
cursor.execute("""
    SELECT id, book_id, borrower_name, status
    FROM borrowings
    WHERE LOWER(TRIM(status)) IN ('issued', 'active')
""")
for borrowing in cursor.fetchall():
    print(borrowing)

conn.close()