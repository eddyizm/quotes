from unittest.mock import AsyncMock
from types import SimpleNamespace

import pytest

from src.bin import scraper
from src.core.routers import quote, quotes_api


@pytest.mark.asyncio
async def test_approve_submission_returns_empty_response(monkeypatch):
    approve = AsyncMock(return_value=15)
    monkeypatch.setattr(quotes_api, 'approve_new_quote', approve)

    response = await quotes_api.approve_submission(3, email='reviewer@example.com')

    assert response.status_code == 200
    assert response.body == b''
    approve.assert_awaited_once_with(3)


@pytest.mark.asyncio
async def test_approve_all_processes_every_pending_submission(monkeypatch):
    fetch_all = AsyncMock(return_value=[
        SimpleNamespace(id=2),
        SimpleNamespace(id=7),
        SimpleNamespace(id=8),
    ])
    approve = AsyncMock(return_value=1)
    monkeypatch.setattr(quote.database, 'fetch_all', fetch_all)
    monkeypatch.setattr(quote, 'approve_new_quote', approve)

    approved_count = await quote.approve_all_new_quotes()

    assert approved_count == 3
    assert [call.args[0] for call in approve.await_args_list] == [2, 7, 8]


@pytest.mark.asyncio
async def test_approve_all_endpoint_redirects_htmx_to_refreshed_queue(monkeypatch):
    paths = [route.path for route in quotes_api.router.routes]
    assert paths.index('/api/v1/quote/submissions/approve-all') < paths.index(
        '/api/v1/quote/submissions/{id}'
    )

    approve_all = AsyncMock(return_value=3)
    monkeypatch.setattr(quotes_api, 'approve_all_new_quotes', approve_all)

    response = await quotes_api.approve_all_submissions(email='reviewer@example.com')

    assert response.status_code == 200
    assert response.headers['HX-Redirect'] == '/submissions'
    approve_all.assert_awaited_once_with()


@pytest.mark.asyncio
async def test_scraper_auto_approves_submitted_quotes_by_default(monkeypatch):
    submit = AsyncMock(return_value=24)
    approve = AsyncMock(return_value=1)
    monkeypatch.setattr(scraper, 'submit_new_quote', submit)
    monkeypatch.setattr(scraper, 'approve_new_quote', approve)

    await scraper.submit_quotes([object()])

    assert scraper.AUTO_APPROVE_QUOTES is True
    submit.assert_awaited_once()
    approve.assert_awaited_once_with(24)
