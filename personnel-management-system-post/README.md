# Personnel Information Management System — Database Starter

This starter mirrors the CMPE341 `docker-compose.yml` + `schema.sql` + `data.sql` workflow, but uses **your personnel ER diagram**, not the old logistics tables.

## Contents
- `docker-compose.yml`: PostgreSQL 17 container (host port 5434 by default)
- `schema.sql`: all **8 tables**, PK/FK and other constraints
- `data.sql`: empty template; you will enter your own records
- `.env`: local password and host port (do **not** push to GitHub)
- `.env.example`: template safe to push to GitHub
- `.gitignore`: excludes `.env`

## Start (Docker Desktop installed and running)
1. Extract the ZIP, open Terminal inside this folder.
2. Run `docker compose up -d`.
3. Run `docker compose ps` to see whether `personnel_management_postgres` is healthy.

## DBeaver connection
- Driver: PostgreSQL
- Host: `localhost`
- Port: `5434` (or the `PG_PORT` value in `.env`)
- Database: `personnel_db`
- Username: `personnel_user`
- Password: see **DB_PASSWORD** in your own `.env`

Press **Test Connection**, then **Finish**. Open SQL Editor and run:

```sql
SELECT current_database(), current_user;
SELECT table_name FROM information_schema.tables
WHERE table_schema = 'public' ORDER BY table_name;
```

Expected: `personnel_db`, `personnel_user`, and 8 tables.

## Adding your own data
Edit `data.sql` with `INSERT INTO` statements; the order is given in its comments. For an **already-running database**, new changes to `data.sql` are **not** automatically applied — open `data.sql` in DBeaver and execute the INSERTs manually. Save the code back into the file for reproducibility.

If you reset using `docker compose down -v`, **all records in this project database will be erased** and the init scripts will run again next time. Do not use `-v` unless you want a complete reset.

## If 5434 is already used
Edit only `PG_PORT=5434` in `.env` to an unused host port, e.g. `5435`, then update DBeaver's Port as well. The container internally still uses 5432.

## Important about the project rubric
This starter config runs the **database only**, as requested for the current stage. Before final submission you must add the web application to Docker Compose so `docker compose up` starts both services, plus authentication/authorization, CRUD and cloud deployment. Do not publish your PostgreSQL port, your `.env`, real employee personal information, or password hashes.

## Foreign key design notes
- Department manager, leave approver and performance reviewer all reference `employees.employee_id`.
- One account per employee via `user_accounts.employee_id UNIQUE`.
- `payroll.net_salary` is calculated automatically, so **do not** insert a value into it.
- In `attendance`, the time check assumes check-in and check-out occur on the same day; adjust it for overnight shifts.
