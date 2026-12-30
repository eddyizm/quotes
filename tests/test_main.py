# api tests on live db.
def test_daily_quote_get(client):
    response = client.get("/api/v1/daily/")
    assert response.status_code == 405


def test_daily_quote_put(client):
    response = client.put("/api/v1/daily/")
    assert response.status_code == 405


def test_random_quote(client):
    response = client.post("/api/v1/random/")
    assert response.status_code == 200
    assert len(response.json().get('quote')) > 0


def test_daily_quote(client):
    response = client.post("/api/v1/daily/")
    assert response.status_code == 200
    assert len(response.json().get('quote')) > 0


def test_quote_by_id(client):
    response = client.post("/api/v1/quote/817")
    assert response.status_code == 200
    assert len(response.json().get('quote')) > 0


def test_bad_id_quote(client):
    response = client.post("/api/v1/quote/999999")
    assert response.status_code == 404
    assert response.json().get('detail') == 'Quote not found'


# unknown paths must answer 404 directly, not 307 -> /404 -> 200
def test_missing_path(client):
    response = client.get("/definitely-not-a-real-path", follow_redirects=False)
    assert response.status_code == 404
    assert response.headers.get("location") is None
    assert response.headers["cache-control"] == "public, max-age=600"


def test_probe_paths(client):
    for path in ("/.env", "/info.php.bak", "/docker-compose.yaml", "/wp-login.php"):
        response = client.get(path, follow_redirects=False)
        assert response.status_code == 404, path
        assert response.headers.get("location") is None, path


def test_404_page(client):
    response = client.get("/404")
    assert response.status_code == 404
    # The site navigation already has links to home and random.
    content = response.text.partition("<main")[2].partition("</main>")[0]
    assert "Page not found" in content
    assert 'href="/"' in content
    assert 'href="/random"' in content
    assert 'href="/about#contact"' in content
