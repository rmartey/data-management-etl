# Mini-Lab: ELT Quality Pipeline Diagram

This diagram visualizes the flow of data from the raw CSV files through the staging area, into the quality check layer, and finally into the curated and reject tables within the PostgreSQL database.

```mermaid
flowchart TD
    %% Source Files
    subgraph Source ["Source Data (Local Files)"]
        CSV1[students.csv]
        CSV2[enrollments_large_sample.csv]
    end

    %% Pandas Extraction
    subgraph Extract ["Extract & Load (Python/Pandas)"]
        Pandas1((pandas.read_csv))
        Pandas2((pandas.read_csv))
    end

    %% Staging Tables (PostgreSQL)
    subgraph Staging ["Staging Area (PostgreSQL)"]
        STG1[(stg_students)]
        STG2[(stg_enrollments)]
    end

    %% Transformation & Data Quality Rules
    subgraph Quality ["Transform & Data Quality Rules (SQL)"]
        Rule1{"Rule 1: student_id exists\nin stg_students"}
        Rule2{"Rule 2: final_score\nbetween 0 and 100"}
        Rule3{"Rule 3: status is\nValid (Registered/Completed/Dropped)"}
        Rule4{"Rule 4: grade\nis Valid (A, B+, etc.)"}
        Rule5{"Rule 5: Uniqueness\n(No Duplicate IDs)"}
        Transform1["Transform: Compute/Fix Grade\nbased on final_score"]
    end

    %% Target Tables
    subgraph Target ["Target Tables"]
        Curated[(curated_enrollments)]
        Reject[(reject_enrollments)]
    end

    %% Edges
    CSV1 --> Pandas1
    CSV2 --> Pandas2

    Pandas1 --> STG1
    Pandas2 --> STG2

    STG2 --> Rule1
    STG1 -. Foreign Key Ref .-> Rule1
    Rule1 --> Rule2
    Rule2 --> Rule3
    Rule3 --> Rule4
    Rule4 --> Rule5
    Rule5 --> Transform1

    Transform1 -- Passes All Rules --> Curated
    Rule1 -- Fails --> Reject
    Rule2 -- Fails --> Reject
    Rule3 -- Fails --> Reject
    Rule4 -- Fails --> Reject
    Rule5 -- Fails --> Reject
```
