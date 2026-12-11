# Personnel Management Information System — Group 16

## Local demo

Install and start Docker Desktop. From the repository root run `docker compose up`, then open http://localhost:5000. Compose builds the web image if needed. The first startup initializes a separate PostgreSQL volume with `schema.sql` and `data.sql`. The database is not published to the host. Existing database volumes are not modified. Do not use `docker compose down -v` if the data should be retained.

Demo accounts from the sample data (not production credentials):

| Role | Username | Password |
| --- | --- | --- |
| ADMIN | can | TestCan123! |
| USER | ahmet | TestAhmet123! |
| USER | ayse | TestAyse123! |

The default Compose credentials and secret are for the isolated local demonstration only. For deployment, set unique `DEMO_DB_PASSWORD` and `FLASK_SECRET_KEY` in the deployment environment, use HTTPS and secure cookies, and do not expose PostgreSQL. Do not commit secrets. The cloud VM, DNS and TLS setup are handled separately by the team.

The Python/Flask application uses PostgreSQL 17, Jinja templates and parameterized SQL. ADMIN manages records; USER can see their own profile, attendance, leave, payroll and performance records and can create, edit or cancel their own pending leave requests. Department and position information is visible to both roles. Deleting an employee with related records is blocked. Employee numbers such as `EMP-001` are display representations of existing IDs. Salary amounts have no currency specified by the database; the app does not assume one.

Attendance, leave and performance lists support inclusive date ranges, and payroll can be filtered by pay period. Relevant table headings support sorting. Pending and approved leave requests for the same employee cannot overlap, including on their start and end dates; rejected requests do not block a new request.

For a separate local test instance use a distinct project name and web port, for example `WEB_PORT=5001 docker compose -p pmis-test up --build`. This creates a separate volume. Stop with `docker compose -p pmis-test stop`; do not delete volumes containing data.

Schema initialization runs only when the volume is first created. Changing seed files does not overwrite existing data.

For the teammate's future server handoff and production prerequisites, see `DEPLOYMENT.md`.
