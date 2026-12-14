"""La API sirve la interfaz web y sus recursos estáticos."""


def test_index_sirve_la_ui(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert "RecetIA" in resp.text
    assert 'id="chat-form"' in resp.text


def test_recursos_estaticos(client):
    assert client.get("/static/app.js").status_code == 200
    assert "text/css" in client.get("/static/styles.css").headers["content-type"]
