# Source-to-Target Mapping

This document provides the mapping between the raw CSV source data and the final target database tables (`curated_enrollments` and `reject_enrollments`) via the staging tables.

### Source Files
1. `data/students.csv` -> `stg_students`
2. `data/enrollments_large_sample.csv` -> `stg_enrollments`

---

## 1. Staging Mapping (stg_students)

| Source: `data/students.csv` | Target: `stg_students` | Data Type (Inferred) | Description |
| :--- | :--- | :--- | :--- |
| `student_id` | `student_id` | Text | Primary key for student |
| `first_name` | `first_name` | Text | First name of the student |
| `last_name` | `last_name` | Text | Last name of the student |
| `email` | `email` | Text | Student email address |
| `gender` | `gender` | Text | Student gender |
| `programme_id` | `programme_id` | Text | ID of the programme |
| `admission_year` | `admission_year` | Integer | Year of admission |
| `region` | `region` | Text | Region |
| `study_mode` | `study_mode` | Text | Study mode (Full-time, Evening, etc) |
| `status` | `status` | Text | Student status |

---

## 2. Source-to-Target Mapping (Enrollments)

This mapping shows how data moves from the source CSV, through the staging table, and into either the `curated_enrollments` or `reject_enrollments` table based on the Data Quality Rules.

| Source: `data/enrollments...csv` | Staging: `stg_enrollments` | Curated: `curated_enrollments` | Reject: `reject_enrollments` | Transformation / Quality Rule Applied |
| :--- | :--- | :--- | :--- | :--- |
| `enrollment_id` | `enrollment_id` | `enrollment_id` | `enrollment_id` | **Rule 5:** Must be unique within the dataset. Duplicates are rejected. |
| `student_id` | `student_id` | `student_id` | `student_id` | **Rule 1:** Must exist in `stg_students`. If missing, record is rejected. |
| `course_id` | `course_id` | `course_id` | `course_id` | Direct mapping. |
| `semester` | `semester` | `semester` | `semester` | Direct mapping. |
| `enrollment_date` | `enrollment_date` | `enrollment_date` | `enrollment_date` | Direct mapping. |
| `status` | `status` | `status` | `status` | **Rule 3:** Must be 'Registered', 'Completed', or 'Dropped'. If not, rejected. |
| `grade` | `grade` | `grade` | `grade` | **Rule 4 & Transform:** If `final_score` is present, `grade` is recomputed based on scale (80-100=A, 75-79=B+, etc). If `final_score` is NULL, `grade` must be valid or NULL. Otherwise rejected. |
| `attendance_rate` | `attendance_rate` | `attendance_rate` | `attendance_rate` | Direct mapping. |
| `assessment_score` | `assessment_score` | `assessment_score` | `assessment_score` | Direct mapping. |
| `final_score` | `final_score` | `final_score` | `final_score` | **Rule 2:** Must be between 0 and 100 (inclusive) or NULL. If not, rejected. |
| *N/A* | *N/A* | *N/A* | `reject_reason` | **Added in Transform:** Appends text explaining which Rule(s) failed. |
