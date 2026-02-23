from pathlib import Path

from rental_management import RentalManagementSystem


def test_add_property_tenant_and_lease(tmp_path: Path):
    db_path = tmp_path / "rental.db"
    system = RentalManagementSystem(db_path)

    property_id = system.add_property("Unit A", "123 Main St", 1500.0)
    tenant_id = system.add_tenant("Alex Doe", "alex@example.com", "555-0101")
    lease_id = system.add_lease(property_id, tenant_id, "2026-01-01", "2026-12-31", 1500.0)

    dashboard = system.get_dashboard()

    assert property_id == 1
    assert tenant_id == 1
    assert lease_id == 1
    assert dashboard["property_count"] == 1
    assert dashboard["tenant_count"] == 1
    assert dashboard["lease_count"] == 1
    assert len(dashboard["upcoming_expirations"]) == 1
    assert dashboard["upcoming_expirations"][0]["tenant_name"] == "Alex Doe"
