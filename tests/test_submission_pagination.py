from datetime import date

import pytest
from databases import Database
from sqlalchemy import create_engine

from src.core.routers import html, quote, quotes_api


@pytest.fixture
def queue(client, monkeypatch, tmp_path):
    # Run the queue queries against an isolated table, leaving the live queue alone.
    url = f"sqlite:///{tmp_path / 'queue.db'}"
    engine = create_engine(url)
    table = quote.quotes_staging
    table.create(engine)
    with engine.begin() as connection:
        connection.execute(table.insert(), [
            dict(id=i, quote=f'Entry {i}', author='Test', category='Example',
                 added_by='Reviewer', added_to_quotes=int(i == 2), date_created=date(2025, 1, 1))
            for i in range(1, 55)
        ])
    monkeypatch.setattr(quote, 'database', Database(url))
    for router in (html, quotes_api):
        monkeypatch.setitem(client.app.dependency_overrides, router.auth_handler.auth_wrapper,
                            lambda: 'reviewer@example.com')
    yield engine
    engine.dispose()


def test_submission_pages_survive_reviews(client, queue):
    api = '/api/v1/quote/submissions/'
    first = client.get('/submissions').text
    assert 'Submissions: 53' in first
    assert '/submissions?after_id=51' in first
    assert 'before_id=' not in first
    assert [row['id'] for row in client.post(api).json()] == [1, *range(3, 52)]

    # Reviewing rows on the first page also removes the cursor row.
    table = quote.quotes_staging
    with queue.begin() as connection:
        connection.execute(table.update().where(table.c.id.in_([1, 51])).values(added_to_quotes=1))

    second = client.get('/submissions?after_id=51').text
    assert 'Submissions: 51' in second
    assert '/submissions?before_id=52' in second
    assert 'after_id=' not in second
    assert [row['id'] for row in client.post(api + '?after_id=51').json()] == [52, 53, 54]
    assert [row['id'] for row in client.post(api + '?before_id=52').json()] == list(range(3, 51))


def test_submission_cursor_validation(client, queue):
    assert client.get('/submissions?after_id=0').status_code == 422
    assert client.get('/submissions?before_id=2147483648').status_code == 422
    assert client.post('/api/v1/quote/submissions/?after_id=1&before_id=3').status_code == 422
    assert 'href="/submissions">First page' in client.get('/submissions?after_id=54').text


def test_previous_page_uses_closest_pending_rows(client, queue):
    page = client.get('/submissions?before_id=54').text
    assert '/submissions?before_id=4' in page
    assert '/submissions?after_id=53' in page
    rows = client.post('/api/v1/quote/submissions/?before_id=54').json()
    assert [row['id'] for row in rows] == list(range(4, 54))
