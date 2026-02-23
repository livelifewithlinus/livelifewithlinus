from __future__ import annotations

import sqlite3
from datetime import date
from pathlib import Path
from typing import Any


class RentalManagementSystem:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self._initialize_database()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _initialize_database(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS properties (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    address TEXT NOT NULL,
                    monthly_rent REAL NOT NULL
                );

                CREATE TABLE IF NOT EXISTS tenants (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    full_name TEXT NOT NULL,
                    email TEXT NOT NULL,
                    phone TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS leases (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    property_id INTEGER NOT NULL,
                    tenant_id INTEGER NOT NULL,
                    start_date TEXT NOT NULL,
                    end_date TEXT NOT NULL,
                    monthly_rent REAL NOT NULL,
                    FOREIGN KEY (property_id) REFERENCES properties (id),
                    FOREIGN KEY (tenant_id) REFERENCES tenants (id)
                );
                """
            )

    def add_property(self, name: str, address: str, monthly_rent: float) -> int:
        with self._connect() as conn:
            cursor = conn.execute(
                "INSERT INTO properties (name, address, monthly_rent) VALUES (?, ?, ?)",
                (name, address, monthly_rent),
            )
            return int(cursor.lastrowid)

    def add_tenant(self, full_name: str, email: str, phone: str) -> int:
        with self._connect() as conn:
            cursor = conn.execute(
                "INSERT INTO tenants (full_name, email, phone) VALUES (?, ?, ?)",
                (full_name, email, phone),
            )
            return int(cursor.lastrowid)

    def add_lease(
        self,
        property_id: int,
        tenant_id: int,
        start_date: str,
        end_date: str,
        monthly_rent: float,
    ) -> int:
        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO leases (property_id, tenant_id, start_date, end_date, monthly_rent)
                VALUES (?, ?, ?, ?, ?)
                """,
                (property_id, tenant_id, start_date, end_date, monthly_rent),
            )
            return int(cursor.lastrowid)

    def get_dashboard(self) -> dict[str, Any]:
        with self._connect() as conn:
            property_count = conn.execute("SELECT COUNT(*) FROM properties").fetchone()[0]
            tenant_count = conn.execute("SELECT COUNT(*) FROM tenants").fetchone()[0]
            lease_count = conn.execute("SELECT COUNT(*) FROM leases").fetchone()[0]
            upcoming_expirations = conn.execute(
                """
                SELECT leases.id, properties.name AS property_name, tenants.full_name AS tenant_name,
                       leases.end_date
                FROM leases
                JOIN properties ON leases.property_id = properties.id
                JOIN tenants ON leases.tenant_id = tenants.id
                WHERE leases.end_date >= ?
                ORDER BY leases.end_date ASC
                LIMIT 10
                """,
                (date.today().isoformat(),),
            ).fetchall()

            return {
                "property_count": property_count,
                "tenant_count": tenant_count,
                "lease_count": lease_count,
                "upcoming_expirations": [dict(row) for row in upcoming_expirations],
            }
