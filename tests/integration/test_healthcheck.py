from django.urls import reverse


def test_healthcheck_returns_platform_status(client):
    response = client.get(reverse("platform:healthcheck"))

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["app"] == "platform"
