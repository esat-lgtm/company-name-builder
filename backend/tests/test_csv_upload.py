"""Integration checks for FastAPI's multipart CSV import."""


def test_csv_import_with_utf8_bom(client, admin_headers):
    csv = "\ufeffcompany_name,domain_name,price\r\nSkúška,skuska.sk,250\r\n"
    response = client.post(
        "/api/admin/packages/import-csv",
        headers=admin_headers,
        files={"file": ("sample.csv", csv.encode("utf-8"), "text/csv")},
    )
    assert response.status_code == 200
    assert response.json()["errors"] == []
    assert len(response.json()["created"]) == 1


def test_csv_import_missing_columns(client, admin_headers):
    response = client.post(
        "/api/admin/packages/import-csv",
        headers=admin_headers,
        files={"file": ("sample.csv", b"price\r\n100\r\n", "text/csv")},
    )
    assert response.status_code == 400
    assert "company_name" in response.json()["detail"]
