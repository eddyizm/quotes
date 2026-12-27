import pytest
from databases import Database
from sqlalchemy import create_engine

from src.core.routers import quote


@pytest.fixture(autouse=True)
def sample_quotes(tmp_path, monkeypatch):
    # Keep these categories independent of the contents of the live database.
    url = f"sqlite:///{(tmp_path / 'quotes.db').as_posix()}"
    engine = create_engine(url)
    with engine.begin() as conn:
        quote.quotes.create(conn)
        conn.execute(quote.quotes.insert(), [
            dict(quote='First quote', author='A', category='art'),
            dict(quote='Second quote', author='B', category="writer's choice"),
        ])
    engine.dispose()
    monkeypatch.setattr(quote, 'database', Database(url))


def test_random_api_filters_by_category(client):
    response = client.post('/api/v1/random/', params={'category': "writer's choice"})
    assert response.status_code == 200
    assert response.json()['quote'] == 'Second quote'
    assert response.json()['category'] == "writer's choice"


def test_random_page_filters_by_category(client):
    response = client.get('/random', params={'category': 'art'})
    assert response.status_code == 200
    assert 'First quote' in response.text


def test_unknown_category_returns_not_found(client):
    response = client.post('/api/v1/random/', params={'category': 'missing'})
    assert response.status_code == 404
    assert response.json() == {'detail': 'Quote not found'}
    assert client.get('/random?category=missing').status_code == 404
