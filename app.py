from __future__ import annotations

import argparse
from pathlib import Path

from rental_management import RentalManagementSystem


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Rental Management System")
    parser.add_argument("--db", default="rental_management.db", help="SQLite database path")
    subparsers = parser.add_subparsers(dest="command", required=True)

    property_parser = subparsers.add_parser("add-property", help="Add a property")
    property_parser.add_argument("name")
    property_parser.add_argument("address")
    property_parser.add_argument("monthly_rent", type=float)

    tenant_parser = subparsers.add_parser("add-tenant", help="Add a tenant")
    tenant_parser.add_argument("full_name")
    tenant_parser.add_argument("email")
    tenant_parser.add_argument("phone")

    lease_parser = subparsers.add_parser("add-lease", help="Create a lease")
    lease_parser.add_argument("property_id", type=int)
    lease_parser.add_argument("tenant_id", type=int)
    lease_parser.add_argument("start_date")
    lease_parser.add_argument("end_date")
    lease_parser.add_argument("monthly_rent", type=float)

    subparsers.add_parser("dashboard", help="Show dashboard stats")

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    system = RentalManagementSystem(Path(args.db))

    if args.command == "add-property":
        property_id = system.add_property(args.name, args.address, args.monthly_rent)
        print(f"Added property #{property_id}")
    elif args.command == "add-tenant":
        tenant_id = system.add_tenant(args.full_name, args.email, args.phone)
        print(f"Added tenant #{tenant_id}")
    elif args.command == "add-lease":
        lease_id = system.add_lease(
            args.property_id,
            args.tenant_id,
            args.start_date,
            args.end_date,
            args.monthly_rent,
        )
        print(f"Created lease #{lease_id}")
    elif args.command == "dashboard":
        dashboard = system.get_dashboard()
        print("Rental Management Dashboard")
        print(f"Properties: {dashboard['property_count']}")
        print(f"Tenants: {dashboard['tenant_count']}")
        print(f"Leases: {dashboard['lease_count']}")
        print("Upcoming Expirations:")
        for lease in dashboard["upcoming_expirations"]:
            print(
                f"  Lease #{lease['id']}: {lease['property_name']} | {lease['tenant_name']} | ends {lease['end_date']}"
            )


if __name__ == "__main__":
    main()
