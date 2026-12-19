

https://github.com/user-attachments/assets/a7de6108-138e-44f2-baca-271ff45f5340

# Student Feedback System

A multi-branch, role-isolated web-based **Student Course & Faculty Feedback System** built using **Python (Flask)**, **SQLite**, and clean **HTML5 / CSS3**.

## Supported Departments & Programs

- **Engineering Branches (Years 1–4):** Architecture (`AR`), Civil Engineering (`Civil`), Computer Engineering (`Comps`), Electronics & Telecommunication (`Extc`), and Mechanical Engineering (`Mech`)
- **Management Programs (Years 1–2):** Master of Management Studies (`MMS`) and Master of Business Administration (`MBA`)

## Key Features

- **Branch & Year Section Isolation:** Roll numbers are scoped per `(roll_no, branch, academic_year)` so students across different departments can share roll numbers without conflict, and every student sees only their own branch/year subjects.
- **Department-Restricted Faculty Portal:** Teachers select their assigned branch at login (`@staff_required`) and can only view and manage forms, pending student lists, and feedback logs for their own branch section.
- **Principal & Administrative Office Controls:** Only Principal/Admin accounts can switch across all branch section tabs in the header and unlock Section 5 (`@principal_required`) to provision new branch faculty login IDs.
- **Independent Short & Long Evaluation Forms + Custom Form Builder:** Quick (Short) and Detailed (Long) forms are tracked independently per `(student, form, subject)`, alongside pending-feedback ASAP notices.

## Local Setup & Run

```bash
git clone https://github.com/Mxyur05/Student-Feedback-System.git
cd Student-Feedback-System
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
Student Portal: http://127.0.0.1:5000

Faculty / Principal Portal: http://127.0.0.1:5000/admin/login

Principal Login: principal / principal123 (Unlock ID: PRIN-2025-101, Name: Principal)

Sample Comps Faculty Login: prof.comps / comps123 (Department: Comps)
