# ETL Pipeline

This project contains an ETL pipeline that reads student and enrollment data from CSV files and loads them into a PostgreSQL database running in a Docker container.

## Requirements

To run this project, you will need:
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) or Docker Engine and Docker Compose installed.
- Python 3.8+ installed on your local machine.

## Getting Started

### 1. Start the PostgreSQL Database

We use Docker Compose to spin up the database. Run the following command in the project root:

```bash
docker-compose up -d
```

This will start a PostgreSQL container (`etl_postgres`) in the background, listening on port `5432`.
- **Username**: `omnispend`
- **Password**: `password`
- **Database Name**: `etl_db`

### 2. Install Python Dependencies

It's recommended to use a virtual environment. Install the required Python packages using:

```bash
pip install -r requirements.txt
```

This will install `pandas`, `sqlalchemy`, and `psycopg2-binary`.

### 3. Run the ETL Pipeline

Ensure your CSV files (`students.csv` and `enrollments_large_sample.csv`) are in the `data` directory.

Run the ETL script:

```bash
python etl.py
```

The script will:
- Connect to the local PostgreSQL database.
- Read `data/students.csv` and create/populate the `students` table.
- Read `data/enrollments_large_sample.csv` and create/populate the `enrollments` table.

## Shutting Down

To stop and remove the database container, run:

```bash
docker-compose down
```
(Note: Using `docker-compose down -v` will also delete the database volume and your data will be lost).
