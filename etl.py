import pandas as pd
from sqlalchemy import create_engine, text

# Database connection parameters
DB_USER = "omnispend"
DB_PASSWORD = "password"
DB_HOST = "localhost"
DB_PORT = "5432"
DB_NAME = "etl_db"

def create_db_if_not_exists():
    # Connect to the default 'postgres' database to check/create the target database
    default_engine = create_engine(f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/postgres")
    try:
        with default_engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
            exists = conn.execute(text(f"SELECT 1 FROM pg_database WHERE datname = '{DB_NAME}'")).scalar()
            if not exists:
                print(f"Database '{DB_NAME}' does not exist. Creating...")
                conn.execute(text(f"CREATE DATABASE {DB_NAME}"))
                print(f"Database '{DB_NAME}' created successfully.")
            else:
                print(f"Database '{DB_NAME}' already exists.")
    except Exception as e:
        print(f"Could not check or create database (it might already exist, or 'postgres' db is inaccessible): {e}")

def main():
    create_db_if_not_exists()

    # Create database engine
    engine = create_engine(f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}")

    print("Starting ETL process...")

    # Load into staging
    try:
        print("Loading students.csv to stg_students...")
        df_students = pd.read_csv("data/students.csv")
        df_students.to_sql("stg_students", engine, if_exists="replace", index=False)
        print(f"Successfully loaded {len(df_students)} rows into stg_students.")

        print("Loading enrollments_large_sample.csv to stg_enrollments...")
        df_enrollments = pd.read_csv("data/enrollments_large_sample.csv")
        df_enrollments.to_sql("stg_enrollments", engine, if_exists="replace", index=False)
        print(f"Successfully loaded {len(df_enrollments)} rows into stg_enrollments.")
    except Exception as e:
        print(f"Error loading to staging tables: {e}")
        return

    print("Running Data Quality Checks and building curated/reject tables...")

    with engine.connect() as conn:
        # Create Reject table
        conn.execute(text("""
        DROP TABLE IF EXISTS reject_enrollments;
        CREATE TABLE reject_enrollments AS
        SELECT *, 'Failed Quality Checks'::varchar AS reject_reason
        FROM stg_enrollments
        WHERE 1=0;
        """))

        # Create Curated table
        conn.execute(text("""
        DROP TABLE IF EXISTS curated_enrollments;
        CREATE TABLE curated_enrollments AS
        SELECT *
        FROM stg_enrollments
        WHERE 1=0;
        """))

        # Execute Quality Checks and insert into curated / reject
        # Insert rejected rows
        conn.execute(text("""
        WITH ranked AS (
            SELECT *, ROW_NUMBER() OVER(PARTITION BY enrollment_id ORDER BY enrollment_id) as rn
            FROM stg_enrollments
        )
        INSERT INTO reject_enrollments
        SELECT 
            e.enrollment_id, e.student_id, e.course_id, e.semester, e.enrollment_date, e.status, e.grade, e.attendance_rate, e.assessment_score, e.final_score,
            TRIM(
                CASE WHEN s.student_id IS NULL THEN 'Rule 1 Failed: Unknown student_id. ' ELSE '' END ||
                CASE WHEN e.final_score IS NOT NULL AND (e.final_score < 0 OR e.final_score > 100) THEN 'Rule 2 Failed: final_score bounds (0-100). ' ELSE '' END ||
                CASE WHEN e.status IS NULL OR e.status NOT IN ('Registered', 'Completed', 'Dropped') THEN 'Rule 3 Failed: Invalid status. ' ELSE '' END ||
                CASE WHEN e.final_score IS NULL AND e.grade IS NOT NULL AND e.grade NOT IN ('A', 'B+', 'B', 'C+', 'C', 'D+', 'D', 'E', 'F') THEN 'Rule 4 Failed: Invalid Grade (cannot be derived). ' ELSE '' END ||
                CASE WHEN e.rn > 1 THEN 'Rule 5 Failed: Duplicate Enrollment. ' ELSE '' END
            ) AS reject_reason
        FROM ranked e
        LEFT JOIN stg_students s ON e.student_id = s.student_id
        WHERE 
            s.student_id IS NULL 
            OR (e.final_score IS NOT NULL AND (e.final_score < 0 OR e.final_score > 100))
            OR (e.status IS NULL OR e.status NOT IN ('Registered', 'Completed', 'Dropped'))
            OR (e.final_score IS NULL AND e.grade IS NOT NULL AND e.grade NOT IN ('A', 'B+', 'B', 'C+', 'C', 'D+', 'D', 'E', 'F'))
            OR e.rn > 1;
        """))

        # Insert passed rows
        conn.execute(text("""
        WITH ranked AS (
            SELECT *, ROW_NUMBER() OVER(PARTITION BY enrollment_id ORDER BY enrollment_id) as rn
            FROM stg_enrollments
        )
        INSERT INTO curated_enrollments
        SELECT 
            e.enrollment_id, e.student_id, e.course_id, e.semester, e.enrollment_date, e.status,
            CASE 
                WHEN e.final_score >= 80 THEN 'A'
                WHEN e.final_score >= 75 THEN 'B+'
                WHEN e.final_score >= 70 THEN 'B'
                WHEN e.final_score >= 65 THEN 'C+'
                WHEN e.final_score >= 60 THEN 'C'
                WHEN e.final_score >= 55 THEN 'D+'
                WHEN e.final_score >= 50 THEN 'D'
                WHEN e.final_score >= 45 THEN 'E'
                WHEN e.final_score >= 0 THEN 'F'
                ELSE e.grade 
            END AS grade,
            e.attendance_rate, e.assessment_score, e.final_score
        FROM ranked e
        LEFT JOIN stg_students s ON e.student_id = s.student_id
        WHERE 
            s.student_id IS NOT NULL 
            AND (e.final_score IS NULL OR (e.final_score >= 0 AND e.final_score <= 100))
            AND e.status IN ('Registered', 'Completed', 'Dropped')
            AND (e.final_score IS NOT NULL OR e.grade IS NULL OR e.grade IN ('A', 'B+', 'B', 'C+', 'C', 'D+', 'D', 'E', 'F'))
            AND e.rn = 1;
        """))
        
        conn.commit()

        # Summary Report
        total = conn.execute(text("SELECT count(*) FROM stg_enrollments;")).scalar()
        rejected = conn.execute(text("SELECT count(*) FROM reject_enrollments;")).scalar()
        curated = conn.execute(text("SELECT count(*) FROM curated_enrollments;")).scalar()

        print("\n--- ELT Quality Pipeline Summary Report ---")
        print(f"Total Staged Enrollments: {total}")
        print(f"Records Passed (Curated): {curated}")
        print(f"Records Failed (Rejected): {rejected}")
        print("-------------------------------------------\n")

    print("ETL process completed.")

if __name__ == "__main__":
    main()
