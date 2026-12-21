# POGZ Car Rental — Cloudflare migration

This branch contains a Cloudflare Workers version of the Flask app. The original `main` branch is unchanged.

## Cloudflare configuration

- Worker entry point: `worker.js`
- D1 binding variable: `DB`
- Bind the existing D1 database: `pogz-car-rental-db`
- Add `ADMIN_PASSWORD` as a Worker secret. Use the owner password you want; do not put it in this file or GitHub.
- No build command or package install is required.

## Important before deploying

The Worker expects the existing D1 tables and columns:

- `cars(id, name, category, price, photo, photo_type)`
- `bookings(ref, car, start_date, end_date, customer, contact, total, status)`
- `sessions(token, expires)`

It does not create, drop, or alter tables. Keep the existing D1 database selected. Test booking, owner login, approve/reject, vehicle editing, and photo uploads before switching any live traffic.

## Routes

- `/` fleet
- `/book/:carId` booking request
- `/admin` owner login and dashboard
- `/health` health check
