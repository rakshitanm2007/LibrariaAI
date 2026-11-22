import sqlite3
import json

connection = sqlite3.connect("library.db")
connection.row_factory = sqlite3.Row

books = connection.execute("""
    SELECT id, title, author
    FROM books
    ORDER BY id
""").fetchall()

result = [dict(book) for book in books]

with open("books_list.txt", "w", encoding="utf-8") as file:
    json.dump(result, file, indent=4, ensure_ascii=False)

connection.close()

print(f"Successfully exported {len(result)} books!")
print("File created: books_list.txt")