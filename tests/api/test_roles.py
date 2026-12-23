"""API tests for role checks."""


def test_auditor_cannot_ingest(client, auditor_token):
    response = client.post(
        "/api/rag/ingest",
        headers={"Authorization": f"Bearer {auditor_token}"},
        data={"contract_id": "1"},
        files={"files": ("note.txt", b"hello", "text/plain")},
    )
    assert response.status_code == 403


def test_analyst_can_list_variances(client, analyst_token):
    response = client.get(
        "/api/variances",
        headers={"Authorization": f"Bearer {analyst_token}"},
    )
    assert response.status_code == 200