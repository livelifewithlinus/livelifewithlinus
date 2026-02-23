# Rental Management System

A lightweight rental management system built with Python and SQLite.

## Features

- Manage properties
- Manage tenants
- Create leases
- View dashboard counts and upcoming lease expirations

## Usage

```bash
python app.py --db rental_management.db add-property "Unit A" "123 Main St" 1500
python app.py --db rental_management.db add-tenant "Alex Doe" "alex@example.com" "555-0101"
python app.py --db rental_management.db add-lease 1 1 2026-01-01 2026-12-31 1500
python app.py --db rental_management.db dashboard
```

## Test

```bash
pytest -q
```
