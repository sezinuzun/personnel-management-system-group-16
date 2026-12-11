# Deployment handoff

Deployment has not been performed or verified. The team member responsible should use the existing approved Linux VM and follow the team's access procedure. Do not expose PostgreSQL to the Internet.

1. Install Docker Engine and the Compose plugin on the VM. After the team publishes the reviewed repository, obtain it by the team's approved method and open its root directory.
2. Before the first startup, set unique strong `DEMO_DB_PASSWORD` and `FLASK_SECRET_KEY` environment variables using the server's secret management. The defaults in Compose and the sample account passwords are for a local demo only. Never commit real values. Replace or disable the seeded demo accounts and passwords before exposing the application to other users.
3. Run `docker compose up -d --build`. The web service listens only on `127.0.0.1:5000`; PostgreSQL has no published host port. Keep the database volume and arrange backups. Initialization scripts run only on a new volume. Changing the password variable later does not change the password already stored in an initialized database; coordinate credential rotation without resetting the volume.
4. Configure an existing reverse proxy on the VM to forward HTTP traffic to `127.0.0.1:5000` and terminate HTTPS with a valid certificate. Before public use, set `SESSION_COOKIE_SECURE=true` in the root `.env` and recreate the web container; verify that login and logout work over HTTPS. Configure firewall/security-list rules for only the required web ports; keep port 5432 private. Do not enable Flask's development/debug server.
5. Verify locally on the VM, then verify access using the approved public IP and separately the final domain after DNS and TLS are configured. Check both roles, access restrictions and application logs without revealing credentials. Record the actual URL and deployment status for the team.

The local Compose setup is a demonstration configuration, not a complete production security configuration. The app has `HttpOnly` and `SameSite=Lax` session cookies; the proxy, TLS, secure cookie setting, production secrets and demo-account rotation must be completed and tested before public deployment.
