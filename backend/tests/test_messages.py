"""Tests for the report message board and owner claim-confirmation."""
from tests.test_reports import create, signup


def msg(client, headers, report_id, body="Hi, I think this is mine."):
    return client.post(f"/reports/{report_id}/messages", json={"body": body}, headers=headers)


def notes(client, headers):
    return client.get("/notifications", headers=headers).json()["items"]


def test_post_and_list_messages(client):
    alice = signup(client, "alice@example.com", "Alice")
    bob = signup(client, "bob@example.com", "Bob")
    rid = create(client, alice, type="found", title="Umbrella")["id"]

    assert msg(client, bob, rid, "Is it a black umbrella?").status_code == 201
    rows = client.get(f"/reports/{rid}/messages", headers=alice).json()
    assert len(rows) == 1
    assert rows[0]["sender_name"] == "Bob" and rows[0]["is_mine"] is False
    # the board is visible to the sender too, who sees it as their own
    assert client.get(f"/reports/{rid}/messages", headers=bob).json()[0]["is_mine"] is True


def test_message_notifies_owner(client):
    alice = signup(client, "alice@example.com", "Alice")
    bob = signup(client, "bob@example.com", "Bob")
    rid = create(client, alice, type="found", title="Water bottle")["id"]
    msg(client, bob, rid)
    assert any("new message" in n["message"].lower() for n in notes(client, alice))


def test_message_requires_login(client):
    alice = signup(client, "alice@example.com", "Alice")
    rid = create(client, alice, type="found")["id"]
    assert client.post(f"/reports/{rid}/messages", json={"body": "hi"}).status_code == 401


def test_owner_confirm_deletes_report_and_notifies(client):
    alice = signup(client, "alice@example.com", "Alice")
    bob = signup(client, "bob@example.com", "Bob")
    rid = create(client, alice, type="found", title="Keys")["id"]
    bob_id = client.get("/auth/me", headers=bob).json()["id"]
    msg(client, bob, rid)

    r = client.post(f"/reports/{rid}/confirm", json={"claimant_id": bob_id}, headers=alice)
    assert r.status_code == 204, r.text
    # the report is gone
    assert client.get(f"/reports/{rid}", headers=alice).status_code == 404
    # the claimant was told, and the notice survived the deletion (report_id is null)
    confirmed = [n for n in notes(client, bob) if "confirmed your claim" in n["message"]]
    assert confirmed and confirmed[0]["report_id"] is None


def test_only_owner_can_confirm(client):
    alice = signup(client, "alice@example.com", "Alice")
    bob = signup(client, "bob@example.com", "Bob")
    rid = create(client, alice, type="found")["id"]
    assert client.post(f"/reports/{rid}/confirm", json={}, headers=bob).status_code == 403


def test_google_login_disabled_by_default(client):
    # google_client_id is empty in tests, so the endpoint is turned off.
    r = client.post("/auth/google", json={"credential": "x" * 20})
    assert r.status_code == 503
