
let books = [];
let complaints = 0;

// ==========================================
// COMMON HTML SAFETY FUNCTION
// ==========================================

function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, char => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    })[char]);
}


// ==========================================
// COMMON API REQUEST FUNCTION
// ==========================================

async function apiRequest(url, options = {}) {
    const response = await fetch(url, {
        credentials: "same-origin",
        ...options,
        headers: {
            ...(options.body ? { "Content-Type": "application/json" } : {}),
            ...(options.headers || {})
        }
    });

    let data = {};

    try {
        data = await response.json();
    } catch {
        data = {};
    }

    if (!response.ok) {
        throw new Error(
            data.error || data.message || `Request failed (${response.status})`
        );
    }

    return data;
}


// ==========================================
// DATE AND TIME FORMATTER
// ==========================================

function formatBorrowingDateTime(value) {
    if (!value) {
        return {
            date: "Not returned",
            time: "Not available"
        };
    }

    const text = String(value).trim();
    const parts = text.split(/[T ]/);

    const rawDate = parts[0] || "";
    const rawTime = parts[1] || "";

    let formattedDate = rawDate || "Not available";

    if (/^\d{4}-\d{2}-\d{2}$/.test(rawDate)) {
        const [year, month, day] = rawDate.split("-");
        formattedDate = `${day}-${month}-${year}`;
    }

    let formattedTime = rawTime || "Not available";

    if (/^\d{2}:\d{2}/.test(rawTime)) {
        const [hours, minutes] = rawTime.split(":");
        const hour = Number(hours);
        const suffix = hour >= 12 ? "PM" : "AM";
        const displayHour = hour % 12 || 12;

        formattedTime = `${displayHour}:${minutes} ${suffix}`;
    }

    return {
        date: formattedDate,
        time: formattedTime
    };
}


// ==========================================
// DIGITAL LIBRARY DISPLAY
// ==========================================
// ==========================================
// DIGITAL LIBRARY - CLICKABLE BOOK COVERS
// STEP 9
// ==========================================

// DISPLAY BOOKS WITH CLICKABLE PDF COVERS

function displayBooks(booksToDisplay = allBooks) {

    const container = document.getElementById("bookGrid");

    if (!allBooks.length) {
        container.innerHTML =
            '<p class="empty">No books are available.</p>';
        document.getElementById("bookResults").textContent =
            "Your library collection is currently empty.";
        return;
    }

    if (!booksToDisplay.length) {
        container.innerHTML =
            '<p class="empty">No matching books found.</p>';
        return;
    }

    container.innerHTML = booksToDisplay.map(book => {

        const admin = currentUser.user_type === "admin";

        return `
            <article class="book-card">

                <div style="
                    height:190px;
                    width:100%;
                    display:flex;
                    align-items:center;
                    justify-content:center;
                    overflow:hidden;
                    border-radius:10px;
                    background:#F3E8EF;
                ">

                    <img
                        class="book-cover"
                        src="${escapeHTML(book.cover_image || "")}"
                        alt="${escapeHTML(book.title)} book cover"
                        loading="lazy"
                        onclick="openDigitalBook(${Number(book.id)})"
                        title="Click to read this book"
                        style="
                            width:100%;
                            height:190px;
                            object-fit:contain;
                        "
                        onerror="
                            this.style.display='none';
                            this.nextElementSibling.style.display='flex';
                        "
                    >

                    <div
                        onclick="openDigitalBook(${Number(book.id)})"
                        style="
                            display:none;
                            width:100%;
                            height:190px;
                            flex-direction:column;
                            align-items:center;
                            justify-content:center;
                            text-align:center;
                            padding:12px;
                            box-sizing:border-box;
                            color:#40213F;
                            cursor:pointer;
                        ">

                        <span style="font-size:38px;">📖</span>

                        <strong style="margin-top:12px;">
                            ${escapeHTML(book.title)}
                        </strong>

                        <span style="font-size:11px;margin-top:10px;">
                            AIML INTELLIB
                        </span>

                        <span style="font-size:12px;margin-top:8px;">
                            Click to Read
                        </span>

                    </div>

                </div>

                <h3>${escapeHTML(book.title)}</h3>

                <p>Author: ${escapeHTML(book.author)}</p>

                <p>Category: ${escapeHTML(book.category || "General")}</p>

                <p>Book ID: ${escapeHTML(book.id)}</p>

                <span class="status">
                    Digital Library
                </span>

                ${
                    !admin
                    ? `
                        <button class="small-btn"
                            onclick="openDigitalBook(${Number(book.id)})">
                            📖 Read Book
                        </button>

                        <button class="small-btn"
                            onclick="checkBookEligibilityForBook(${Number(book.id)})">
                            Check Digital Access
                        </button>

                        <button class="small-btn"
                            onclick="addToReadingList(${Number(book.id)}, this)">
                            ♡ Add to My Reading List
                        </button>
                    `
                    : `
                        <button class="danger-btn"
                            onclick="deleteBook(${Number(book.id)})">
                            Delete Book
                        </button>
                    `
                }

            </article>
        `;

    }).join("");
}

// ==========================================
// LOAD BOOKS FROM DATABASE
// ==========================================

async function renderBooks() {
    const list = document.getElementById("bookList");

    try {
        const data = await apiRequest("/api/books");

        books = Array.isArray(data) ? data : [];

        displayBooks();

        const total = document.getElementById("totalBooks");

        if (total) {
            total.textContent = books.length;
        }

    } catch (error) {
        if (list) {
            list.innerHTML =
                "<p>Could not load books. Please refresh the page.</p>";
        }

        console.error("Book loading error:", error);
    }
}


// ==========================================
// LIVE SEARCH BOOKS
// ==========================================

function searchBooks() {
    displayBooks();
}


// ==========================================
// ADD NEW BOOK
// ==========================================

async function addBook(event) {
    event.preventDefault();

    const titleInput = document.getElementById("newBookTitle");
    const authorInput = document.getElementById("newBookAuthor");
    const message = document.getElementById("addBookMessage");
    const form = document.getElementById("addBookForm");

    if (!titleInput || !authorInput || !message || !form) return;

    const title = titleInput.value.trim();
    const author = authorInput.value.trim();

    if (!title || !author) {
        message.textContent =
            "Please enter both book title and author.";
        return;
    }

    message.textContent = "Adding book...";

    try {
        await apiRequest("/api/books", {
            method: "POST",
            body: JSON.stringify({
                title,
                author,
                category: "General"
            })
        });

        form.reset();

        await renderBooks();

        message.textContent =
            "Book added successfully to your Digital Library!";

    } catch (error) {
        console.error("Add book error:", error);

        message.textContent =
            error.message || "Could not add book.";
    }
}


// ==========================================
// EDIT BOOK
// ==========================================

async function editBook(id) {
    const book = books.find(
        item => Number(item.id) === Number(id)
    );

    if (!book) return;

    const title = prompt("Edit book title:", book.title);

    if (title === null || !title.trim()) return;

    const author = prompt("Edit author:", book.author);

    if (author === null || !author.trim()) return;

    const category = prompt(
        "Edit category:",
        book.category || "General"
    );

    if (category === null) return;

    try {
        await apiRequest(`/api/books/${id}`, {
            method: "PUT",
            body: JSON.stringify({
                title: title.trim(),
                author: author.trim(),
                category: category.trim() || "General"
            })
        });

        await renderBooks();

        alert("Book updated successfully!");

    } catch (error) {
        console.error("Edit book error:", error);
        alert(error.message || "Could not update book.");
    }
}


// ==========================================
// DELETE BOOK
// ==========================================

async function deleteBook(id) {
    if (!confirm("Permanently delete this book?")) return;

    try {
        await apiRequest(`/api/books/${id}`, {
            method: "DELETE"
        });

        await renderBooks();

        alert("Book deleted successfully.");

    } catch (error) {
        console.error("Delete book error:", error);
        alert(error.message || "Could not delete book.");
    }
}


// ==========================================
// COMPLAINT CATEGORY SETUP
// ==========================================

function setupComplaintCategories() {
    const category = document.getElementById("complaintCategory");
    const issueType = document.getElementById("complaintIssueType");
    const bookGroup = document.getElementById("complaintBookIdGroup");

    if (!category || !issueType || !bookGroup) return;

    const issueOptions = {
        "Book Availability": [
            ["book_unavailable", "Book cannot be issued"],
            ["book_not_found", "Book cannot be found"],
            ["wrong_availability_status", "Incorrect availability status"]
        ],

        "Issue & Return": [
            ["issue_failed", "Issue Book operation failed"],
            ["return_failed", "Return Book operation failed"],
            ["borrowing_status_wrong", "Borrowing status is incorrect"]
        ],

        "Website Technical": [
            ["books_not_loading", "Books are not loading"],
            ["borrowing_records_not_loading", "Borrowing records are not loading"],
            ["button_not_working", "A website button is not working"]
        ]
    };

    function updateIssueOptions() {
        const options = issueOptions[category.value] || [];

        issueType.innerHTML =
            '<option value="">Select an issue</option>' +
            options.map(([value, label]) =>
                `<option value="${escapeHTML(value)}">${escapeHTML(label)}</option>`
            ).join("");

        bookGroup.hidden = ![
            "Book Availability",
            "Issue & Return"
        ].includes(category.value);
    }

    category.addEventListener("change", updateIssueOptions);

    updateIssueOptions();
}


// ==========================================
// SUBMIT COMPLAINT
// ==========================================

async function submitComplaint(event) {
    if (event) event.preventDefault();

    const message = document.getElementById("complaintMessage");
    const form = document.getElementById("complaintForm");

    if (!message || !form) return;

    const studentName =
        document.getElementById("complaintStudentName")?.value.trim() || "";

    const category =
        document.getElementById("complaintCategory")?.value || "";

    const issueType =
        document.getElementById("complaintIssueType")?.value || "";

    const description =
        document.getElementById("complaintText")?.value.trim() || "";

    const priority =
        document.getElementById("complaintPriority")?.value || "";

    const bookIdValue =
        document.getElementById("complaintBookId")?.value.trim() || "";

    if (!studentName || !category || !issueType || !description) {
        message.textContent =
            "Please complete all required fields.";
        return;
    }

    const payload = {
        student_name: studentName,
        category,
        issue_type: issueType,
        description,
        priority,
        book_id: bookIdValue ? Number(bookIdValue) : null
    };

    message.textContent = "Submitting your complaint...";

    try {
        const result = await apiRequest("/api/complaints", {
            method: "POST",
            body: JSON.stringify(payload)
        });

        message.textContent =
            `Complaint #${result.id} submitted successfully. Status: ${result.status}.`;

        form.reset();

        const issueTypeElement =
            document.getElementById("complaintIssueType");

        const bookGroup =
            document.getElementById("complaintBookIdGroup");

        if (issueTypeElement) {
            issueTypeElement.innerHTML =
                '<option value="">Select an issue</option>';
        }

        if (bookGroup) {
            bookGroup.hidden = true;
        }

        await loadComplaints();

    } catch (error) {
        console.error("Complaint submission error:", error);

        message.textContent =
            error.message || "Could not submit the complaint.";
    }
}


// ==========================================
// LOAD COMPLAINTS
// ==========================================

async function loadComplaints() {
    const container = document.getElementById("complaintList");
    const count = document.getElementById("complaintsCount");

    try {
        const records = await apiRequest("/api/complaints");

        if (!Array.isArray(records)) {
            throw new Error("Invalid complaint data received.");
        }

        complaints = records.filter(record =>
            String(record.status || "").trim().toLowerCase() !== "resolved"
        ).length;

        if (count) {
            count.textContent = complaints;
        }

        if (!container) return;

        if (records.length === 0) {
            container.innerHTML =
                "<p>No complaints submitted yet.</p>";
            return;
        }

        container.innerHTML = records.map(complaint => {
            const allowedStatuses = [
                "Not Resolved",
                "Under Progress",
                "Resolved"
            ];

            const status = allowedStatuses.includes(complaint.status)
                ? complaint.status
                : "Not Resolved";

            const statusClass = {
                "Not Resolved": "status-not-resolved",
                "Under Progress": "status-under-progress",
                "Resolved": "status-resolved"
            }[status];

            return `
                <article class="complaint-card">

                    <div class="section-heading">
                        <div>
                            <h3>Complaint #${Number(complaint.id)}</h3>
                            <p>${escapeHTML(complaint.category)}</p>
                        </div>

                        <span class="complaint-status ${statusClass}">
                            ${escapeHTML(status)}
                        </span>
                    </div>

                    <p>
                        <strong>Student:</strong>
                        ${escapeHTML(complaint.student_name)}
                    </p>

                    <p>
                        <strong>Issue:</strong>
                        ${escapeHTML(
                            String(complaint.issue_type || "")
                                .replaceAll("_", " ")
                        )}
                    </p>

                    <p>${escapeHTML(complaint.description)}</p>

                    <p>
                        <strong>Priority:</strong>
                        ${escapeHTML(complaint.priority)}
                    </p>

                    <p>
                        <strong>Verification:</strong>
                        ${escapeHTML(
                            complaint.verification_message ||
                            "Waiting for automatic verification."
                        )}
                    </p>

                    <small>
                        Submitted: ${escapeHTML(complaint.created_at)}
                    </small>

                </article>
            `;
        }).join("");

    } catch (error) {
        console.error("Complaint loading error:", error);

        if (container) {
            container.innerHTML =
                "<p>Could not load complaints. Please try refreshing.</p>";
        }
    }
}


// ==========================================
// ISSUE BOOK
// TEMPORARILY RETAINED FOR CURRENT BACKEND
// ==========================================

async function issueBook() {
    const bookId = document.getElementById("issueBookId");
    const borrower = document.getElementById("borrowerName");
    const message = document.getElementById("borrowingMessage");

    if (!bookId || !borrower || !message) return;

    const id = bookId.value.trim();
    const student = borrower.value.trim();

    if (!id || !Number.isInteger(Number(id)) ||
        Number(id) < 1 || !student) {
        message.textContent =
            "Please enter a valid book ID and student name.";
        return;
    }

    message.textContent = "Processing book issue...";

    try {
        const data = await apiRequest("/api/issue", {
            method: "POST",
            body: JSON.stringify({
                book_id: Number(id),
                borrower_name: student
            })
        });

        message.textContent =
            data.message || "Book issued successfully.";

        bookId.value = "";

        await renderBooks();
        await loadBorrowings();

    } catch (error) {
        console.error("Issue book error:", error);

        message.textContent =
            error.message || "Could not issue the book.";
    }
}


// ==========================================
// RETURN BOOK
// TEMPORARILY RETAINED FOR CURRENT BACKEND
// ==========================================

async function returnBook() {
    const bookId = document.getElementById("returnBookId");

    const message =
        document.getElementById("returnMessage") ||
        document.getElementById("borrowingMessage");

    if (!bookId || !message) return;

    const id = bookId.value.trim();

    if (!id || !Number.isInteger(Number(id)) || Number(id) < 1) {
        message.textContent = "Please enter a valid book ID.";
        return;
    }

    message.textContent = "Processing book return...";

    try {
        const data = await apiRequest(
            `/api/return/${Number(id)}`,
            { method: "POST" }
        );

        message.textContent =
            data.message || "Book returned successfully.";

        bookId.value = "";

        await renderBooks();
        await loadBorrowings();

    } catch (error) {
        console.error("Return book error:", error);

        message.textContent =
            error.message || "Could not return the book.";
    }
}


// ==========================================
// BORROWING RECORDS
// ==========================================

async function loadBorrowings() {
    const container = document.getElementById("borrowingRecords");

    try {
        const records = await apiRequest("/api/borrowings");

        if (!Array.isArray(records)) {
            throw new Error("Invalid borrowing records received.");
        }

        const activeRecords = records.filter(record =>
            String(record.status || "").trim().toLowerCase() === "issued"
        );

        const issuedCount = document.getElementById("issuedBooks");

        if (issuedCount) {
            issuedCount.textContent = activeRecords.length;
        }

        if (!container) return;

        if (records.length === 0) {
            container.innerHTML = `
                <div class="borrowing-empty">
                    <div style="font-size:32px;margin-bottom:12px;">
                        📚
                    </div>

                    <h3 style="margin-bottom:8px;color:#39204f;">
                        No Borrowing Records Yet
                    </h3>

                    <p>
                        Issued and returned books will appear here.
                    </p>
                </div>
            `;
            return;
        }

        container.innerHTML = `
            <div class="borrowing-list">

                ${records.map(record => {
                    const status = String(record.status || "Issued");

                    const isReturned =
                        status.trim().toLowerCase() === "returned";

                    const issued = formatBorrowingDateTime(
                        record.issue_date
                    );

                    const returned = formatBorrowingDateTime(
                        record.return_date
                    );

                    return `
                        <article class="borrowing-card">

                            <div class="borrowing-card-heading">

                                <div>
                                    <div style="
                                        color:#7040cf;
                                        font-size:11px;
                                        margin-bottom:7px;
                                        letter-spacing:1px;
                                        font-weight:bold;
                                    ">
                                        📚 LIBRARY BORROWING
                                    </div>

                                    <h3>
                                        ${escapeHTML(record.title || "Book")}
                                    </h3>
                                </div>

                                <span class="borrowing-status ${
                                    isReturned ? "returned" : "issued"
                                }">
                                    ${isReturned ? "✓ RETURNED" : "● ISSUED"}
                                </span>

                            </div>

                            <div class="borrowing-details">

                                <div class="borrowing-info">
                                    <span>BOOK ID</span>
                                    <strong>
                                        ${escapeHTML(record.book_id)}
                                    </strong>
                                </div>

                                <div class="borrowing-info">
                                    <span>STUDENT NAME</span>
                                    <strong>
                                        ${escapeHTML(record.borrower_name)}
                                    </strong>
                                </div>

                                <div class="borrowing-info">
                                    <span>ISSUE DATE</span>
                                    <strong>
                                        ${escapeHTML(issued.date)}
                                    </strong>
                                </div>

                                <div class="borrowing-info">
                                    <span>RETURN DATE</span>
                                    <strong>
                                        ${escapeHTML(returned.date)}
                                    </strong>
                                </div>

                            </div>

                            <div class="time-section">

                                <h4>DATE & TIME DETAILS</h4>

                                <div class="time-row">
                                    <span>Issue Time</span>
                                    <strong>
                                        ${escapeHTML(issued.time)}
                                    </strong>
                                </div>

                                <div class="time-row">
                                    <span>Return Time</span>
                                    <strong>
                                        ${escapeHTML(returned.time)}
                                    </strong>
                                </div>

                            </div>

                        </article>
                    `;
                }).join("")}

            </div>
        `;

    } catch (error) {
        console.error("Borrowing records error:", error);

        if (container) {
            container.innerHTML = `
                <div class="borrowing-empty">
                    Could not load borrowing records.
                    Please refresh the page.
                </div>
            `;
        }
    }
}


// ============================================
// UNIT 1 - DIGITAL BOOK ACCESS ELIGIBILITY
// ============================================
async function checkDigitalEligibility(bookId) {
    try {
        const result = await apiRequest("/api/eligibility", {
            method: "POST",
            body: JSON.stringify({
                book_id: Number(bookId)
            })
        });

        alert(
            result.eligible
                ? "Digital Access Granted"
                : "Digital Access Denied"
        );

    } catch (error) {
        alert(error.message || "Unable to check digital access.");
    }
}


// ==========================================
// PAGE INITIALIZATION
// ==========================================

document.addEventListener("DOMContentLoaded", () => {

    setupComplaintCategories();

    const complaintForm =
        document.getElementById("complaintForm");

    if (complaintForm) {
        complaintForm.addEventListener(
            "submit",
            submitComplaint
        );
    }

    const addBookForm =
        document.getElementById("addBookForm");

    if (addBookForm) {
        addBookForm.addEventListener("submit", addBook);
    }

    const searchInput =
        document.getElementById("bookSearch");

    if (searchInput) {
        searchInput.addEventListener("input", searchBooks);
    }

    renderBooks();
    loadBorrowings();
    loadComplaints();

    // Refresh complaint status periodically.
    setInterval(loadComplaints, 5000);

});
// ==========================================
// AIML INTELLIB - DIGITAL PDF READER
// STEP 7: READER INTERFACE
// ==========================================

function createPDFReader() {

    if (document.getElementById("pdfReaderModal")) return;

    const reader = document.createElement("div");

    reader.id = "pdfReaderModal";

    reader.innerHTML = `
        <div class="pdf-reader-container">

            <div class="pdf-reader-header">

                <div>
                    <h2 id="pdfReaderTitle">Digital Book Reader</h2>
                    <small>English PDF Reader</small>
                </div>

                <button id="closePDFReader" title="Close Reader">
                    ✕
                </button>

            </div>

            <div class="pdf-reader-toolbar">

                <button id="pdfPreviousPage">Previous</button>

                <span>
                    Page
                    <input
                        type="number"
                        id="pdfCurrentPage"
                        value="1"
                        min="1"
                    >
                    / <span id="pdfTotalPages">0</span>
                </span>

                <button id="pdfNextPage">Next</button>

                <button id="pdfZoomOut">−</button>

                <span id="pdfZoomValue">100%</span>

                <button id="pdfZoomIn">+</button>

                <button id="pdfFullscreen">Fullscreen</button>

            </div>

            <div class="pdf-reader-content" id="pdfReaderContent">

                <div id="pdfLoadingMessage">
                    Your book will appear here.
                </div>

                <canvas id="pdfCanvas"></canvas>

            </div>

            <div class="pdf-reader-footer">
                <span id="pdfReaderStatus">
                    Ready to read
                </span>
            </div>

        </div>
    `;

    document.body.appendChild(reader);

    const style = document.createElement("style");

    style.id = "pdfReaderStyles";

    style.textContent = `

        #pdfReaderModal {
            display: none;
            position: fixed;
            inset: 0;
            z-index: 99999;
            background: rgba(10, 10, 20, 0.96);
            padding: 15px;
            box-sizing: border-box;
        }

        .pdf-reader-container {
            width: 100%;
            height: 100%;
            background: #F3E8EF;
            border-radius: 12px;
            display: flex;
            flex-direction: column;
            overflow: hidden;
        }

        .pdf-reader-header {
            background: #40213F;
            color: white;
            padding: 14px 20px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }

        .pdf-reader-header h2 {
            margin: 0;
            font-size: 19px;
        }

        .pdf-reader-header small {
            color: #EADCE6;
        }

        .pdf-reader-header button {
            background: transparent;
            color: white;
            border: none;
            font-size: 24px;
            cursor: pointer;
        }

        .pdf-reader-toolbar {
            display: flex;
            justify-content: center;
            align-items: center;
            flex-wrap: wrap;
            gap: 10px;
            padding: 12px;
            background: #EADCE6;
        }

        .pdf-reader-toolbar button {
            padding: 8px 13px;
            border: none;
            border-radius: 6px;
            background: #75446E;
            color: white;
            cursor: pointer;
        }

        .pdf-reader-toolbar input {
            width: 48px;
            padding: 6px;
            border: 1px solid #887987;
            border-radius: 5px;
        }

        .pdf-reader-content {
            flex: 1;
            overflow: auto;
            display: flex;
            justify-content: center;
            align-items: flex-start;
            padding: 20px;
            background: #887987;
        }

        #pdfCanvas {
            display: none;
            max-width: 100%;
            height: auto;
            background: white;
            box-shadow: 0 3px 15px rgba(0,0,0,0.25);
        }

        #pdfLoadingMessage {
            color: white;
            padding: 30px;
            text-align: center;
        }

        .pdf-reader-footer {
            padding: 10px 15px;
            background: #40213F;
            color: white;
            text-align: center;
        }

        @media(max-width: 600px) {
            #pdfReaderModal {
                padding: 4px;
            }

            .pdf-reader-toolbar {
                gap: 6px;
            }

            .pdf-reader-toolbar button {
                padding: 7px;
                font-size: 12px;
            }
        }

    `;

    document.head.appendChild(style);

    document.getElementById("closePDFReader")
        .addEventListener("click", closePDFReader);
}


function closePDFReader() {

    const reader = document.getElementById("pdfReaderModal");

    if (reader) {
        reader.style.display = "none";
    }

}
// ==========================================
// STEP 8 - LOAD AND DISPLAY PDF
// ==========================================

let currentPDFDocument = null;
let currentPDFPage = 1;
let currentPDFZoom = 1;
let currentPDFBookId = null;
let currentPDFRenderTask = null;


// Load PDF.js library
function loadPDFLibrary() {

    return new Promise((resolve, reject) => {

        if (window.pdfjsLib) {
            resolve();
            return;
        }

        const script = document.createElement("script");

        script.src =
            "https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.min.js";

        script.onload = () => {

            if (!window.pdfjsLib) {
                reject(new Error("PDF.js could not be loaded."));
                return;
            }

            window.pdfjsLib.GlobalWorkerOptions.workerSrc =
                "https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js";

            resolve();

        };

        script.onerror = () => {
            reject(new Error("Unable to load the PDF reader library."));
        };

        document.head.appendChild(script);

    });

}


// Render the selected PDF page
async function renderPDFPage() {

    if (!currentPDFDocument) return;

    const canvas = document.getElementById("pdfCanvas");
    const context = canvas.getContext("2d");

    if (currentPDFRenderTask) {
        currentPDFRenderTask.cancel();
        currentPDFRenderTask = null;
    }

    const page = await currentPDFDocument.getPage(currentPDFPage);

    const viewport = page.getViewport({
        scale: currentPDFZoom
    });

    canvas.width = viewport.width;
    canvas.height = viewport.height;

    canvas.style.display = "block";

    currentPDFRenderTask = page.render({
        canvasContext: context,
        viewport: viewport
    });

    try {

        await currentPDFRenderTask.promise;
        currentPDFRenderTask = null;

    } catch (error) {

        if (error.name !== "RenderingCancelledException") {
            console.error("PDF rendering error:", error);
        }

        return;
    }

    document.getElementById("pdfCurrentPage").value =
        currentPDFPage;

    document.getElementById("pdfTotalPages").textContent =
        currentPDFDocument.numPages;

    document.getElementById("pdfZoomValue").textContent =
        Math.round(currentPDFZoom * 100) + "%";

    document.getElementById("pdfReaderStatus").textContent =
        "Reading page " + currentPDFPage;
        savePDFReadingProgress();

}


// Open a book in the PDF reader
window.openDigitalBook = async function(bookId) {
    try {

        createPDFReader();

        const modal = document.getElementById("pdfReaderModal");

        modal.style.display = "block";

        document.getElementById("pdfLoadingMessage").style.display =
            "block";

        document.getElementById("pdfLoadingMessage").textContent =
            "Loading your book...";

        document.getElementById("pdfCanvas").style.display = "none";

        document.getElementById("pdfReaderTitle").textContent =
            "Digital Book Reader";

        currentPDFDocument = null;
        currentPDFBookId = bookId;
        currentPDFPage = 1;
        currentPDFZoom = 1;

        // Request authorised PDF details from Flask
        const response = await fetch(
            `/api/digital-books/${bookId}`,
            {
                method: "GET",
                credentials: "same-origin"
            }
        );

        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error(data.message || "Unable to access this book.");
        }

        document.getElementById("pdfReaderTitle").textContent =
            data.title;

        // Load PDF.js
        await loadPDFLibrary();

        // Load the actual PDF document
        const loadingTask = window.pdfjsLib.getDocument({
            url: data.pdf_url
        });

        currentPDFDocument = await loadingTask.promise;
        await restorePDFReadingProgress(bookId);

        document.getElementById("pdfLoadingMessage").style.display =
            "none";

        await renderPDFPage();

    } catch (error) {

        console.error("PDF reader error:", error);

        document.getElementById("pdfLoadingMessage").style.display =
            "block";

        document.getElementById("pdfLoadingMessage").textContent =
            error.message || "Unable to open this PDF.";

        document.getElementById("pdfCanvas").style.display =
            "none";

    }

};


// Attach reader controls
function setupPDFReaderControls() {

    createPDFReader();

    document.getElementById("pdfPreviousPage")
        .addEventListener("click", async () => {

            if (!currentPDFDocument || currentPDFPage <= 1) return;

            currentPDFPage--;
            await renderPDFPage();

        });

    document.getElementById("pdfNextPage")
        .addEventListener("click", async () => {

            if (
                !currentPDFDocument ||
                currentPDFPage >= currentPDFDocument.numPages
            ) return;

            currentPDFPage++;
            await renderPDFPage();

        });

    document.getElementById("pdfZoomIn")
        .addEventListener("click", async () => {

            if (!currentPDFDocument) return;

            currentPDFZoom = Math.min(currentPDFZoom + 0.2, 3);

            await renderPDFPage();

        });

    document.getElementById("pdfZoomOut")
        .addEventListener("click", async () => {

            if (!currentPDFDocument) return;

            currentPDFZoom = Math.max(currentPDFZoom - 0.2, 0.5);

            await renderPDFPage();

        });

    document.getElementById("pdfCurrentPage")
        .addEventListener("change", async (event) => {

            if (!currentPDFDocument) return;

            const requestedPage = Number(event.target.value);

            if (
                requestedPage >= 1 &&
                requestedPage <= currentPDFDocument.numPages
            ) {

                currentPDFPage = requestedPage;
                await renderPDFPage();

            } else {

                event.target.value = currentPDFPage;

            }

        });

    document.getElementById("pdfFullscreen")
        .addEventListener("click", async () => {

            const reader = document.querySelector(
                ".pdf-reader-container"
            );

            if (!document.fullscreenElement) {

                await reader.requestFullscreen();

            } else {

                await document.exitFullscreen();

            }

        });

}


// Initialise controls when the page is ready
if (document.readyState === "loading") {

    document.addEventListener(
        "DOMContentLoaded",
        setupPDFReaderControls
    );

} else {

    setupPDFReaderControls();

}
// ==========================================
// STEP 10 - SAVE AND RESTORE READING PROGRESS
// ==========================================

async function savePDFReadingProgress() {

    if (!currentPDFDocument || !currentPDFBookId) return;

    const progressPercent = Math.round(
        (currentPDFPage / currentPDFDocument.numPages) * 100
    );

    try {

        await fetch("/api/reading-progress", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            credentials: "same-origin",
            body: JSON.stringify({
                book_id: currentPDFBookId,
                progress_percent: progressPercent
            })
        });

    } catch (error) {

        console.error("Unable to save reading progress:", error);

    }

}


async function restorePDFReadingProgress(bookId) {

    try {

        const response = await fetch(
            "/api/reading-progress",
            {
                method: "GET",
                credentials: "same-origin"
            }
        );

        const data = await response.json();

        if (!response.ok || !data.success) return;

        const activity = (data.activities || []).find(
            item => Number(item.book_id) === Number(bookId)
        );

        if (activity && currentPDFDocument) {

            const percentage = Number(activity.progress_percent) || 0;

            currentPDFPage = Math.max(
                1,
                Math.min(
                    currentPDFDocument.numPages,
                    Math.round(
                        percentage / 100 * currentPDFDocument.numPages
                    )
                )
            );

        }

    } catch (error) {

        console.error("Unable to restore reading progress:", error);

    }

}