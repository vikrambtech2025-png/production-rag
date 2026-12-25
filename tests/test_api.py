from fastapi.testclient import TestClient

import main


def test_inngest_endpoint_registers_both_workflows():
    response = TestClient(main.app).get("/api/inngest")

    assert response.status_code == 200
    body = response.json()
    assert body["function_count"] == 2
    assert body["mode"] == "dev"
