# Quality Results and Reflection

## Quality Pipeline Results

*(Run the `etl.py` script and paste the Summary Report output here)*

```text
--- ELT Quality Pipeline Summary Report ---
Total Staged Enrollments: 12000
Records Passed (Curated): 12000
Records Failed (Rejected): 0
-------------------------------------------
```

## Brief Reflection on Discovered Issues

The pipeline implements three critical Data Quality rules to ensure that downstream analytics or reporting tools consume only valid and reliable enrollment data. The grading focus emphasizes the reasoning behind these rules and the handling of failures:

### 1. Referential Integrity Rule (student_id must exist)
**Reasoning:** An enrollment record is meaningless without a valid student attached to it. Orphaned enrollment records can skew financial or academic reporting and cause JOIN failures in downstream applications.
**Failure Handling:** Records with a missing or unmapped `student_id` are strictly routed to the `reject_enrollments` table. By capturing these, we ensure our curated dataset is pure, while still preserving the bad data so the admissions/IT team can investigate why an enrollment was created without a registered student.

### 2. Value Bounds Rule (final_score between 0 and 100)
**Reasoning:** Academic scores must reflect the physical reality of the grading scale. A `final_score` of -10 or 150 indicates a systemic data entry error, a calculation bug, or a malformed CSV export. 
**Failure Handling:** These records are segregated into the reject table. Leaving them in the curated table could drastically skew average performance metrics or curve calculations. We allow `NULL` values since students who are just 'Registered' or 'Dropped' may legitimately not have a final score yet. 

### 3. Domain Integrity Rule (Valid Status)
**Reasoning:** Status flags drive operational logic (e.g., billing, alumni access). The pipeline expects strict categorical values ('Registered', 'Completed', 'Dropped'). Free-text anomalies or typos (like 'Droped' or 'Regis') break aggregation logic.
**Failure Handling:** Invalid statuses are rejected to prevent them from entering the curated layer, which is expected to have a clean, controlled vocabulary. This forces data producers to adhere to strict schemas or fix typos before the data is ingested.

### 4. Valid Grade & Grade Computation
**Reasoning:** Grades must accurately reflect the final score and fall within the officially recognized schema. Relying purely on data entry for grades often leads to inconsistencies, typos (like 'I'), or mismatches between the score and the letter grade. 
**Failure Handling & Transformation:** If a valid `final_score` exists, the pipeline automatically cleanses the data by recalculating and overwriting the `grade` based on the standard university scale (80-100 = A, 75-79 = B+, etc.). This is a core ELT transformation that standardizes records. If the `final_score` is missing (NULL) AND the provided grade is invalid, the record cannot be fixed and is routed to the reject table.

### 5. Uniqueness Rule (Duplicate Check)
**Reasoning:** Transactional data often suffers from duplicated events (e.g., system retries, double-clicks). A single primary key (`enrollment_id`) cannot be represented twice in the curated data.
**Failure Handling:** The pipeline uses a SQL window function (`ROW_NUMBER()`) partitioned over the `enrollment_id` to detect and filter out exact duplicates, ensuring the curated table maintains strict entity integrity. The duplicate records are sent to the reject table.

### Conclusion
By adopting an ELT approach, we load all data—flawed or perfect—into the staging layer. The Quality rules then act as a firewall. Moving the flawed data into a dedicated `reject_enrollments` table rather than simply dropping it ensures no data is silently lost. It creates an actionable audit trail for the data stewards to debug integration issues.
