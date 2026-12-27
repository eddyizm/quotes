'''Shared code'''
from cachetools import TTLCache
from datetime import datetime

from fastapi import Depends, HTTPException
from sqlalchemy import select, exc, func
from src.core.models.quote_models import Quote, Quote_Staging
from src.core.schema.sql_views import RANDOM_QUOTE
from src.core.schema.dal import quotes, quote_history, quotes_staging, database, connect_to_db
import logging

logger = logging.getLogger('uvicorn.error')
cache = TTLCache(maxsize=50, ttl=300)


async def daily_quote(db=Depends(connect_to_db)) -> Quote:
    ''' Get daily quote '''
    daily_quote_cache_key = str(datetime.now().date())
    result = cache.get(daily_quote_cache_key)
    if result is not None:
        logger.info(f'Found daily quote key in cache: {daily_quote_cache_key}')
    else:
        query = select(
            quotes, quote_history.c.date_sent).join(
            quote_history, quotes.c.id == quote_history.c.quote_id_fk
        ).order_by(quote_history.c.date_sent.desc())
        result = await database.fetch_one(query)
        cache[daily_quote_cache_key] = result
    return result


async def get_random_quote(db=Depends(connect_to_db)):
    logger.info('calling db for random quote')
    return await database.fetch_one(RANDOM_QUOTE)


async def get_quote_submissions(db=Depends(connect_to_db), *, after_id=None, before_id=None):
    # Reviewed submissions leave the queue, so page by ID to avoid skipping rows.
    if after_id is not None and before_id is not None:
        raise HTTPException(status_code=422, detail='Choose one of after_id or before_id')
    submission_id = quotes_staging.c.id
    query = quotes_staging.select().where(quotes_staging.c.added_to_quotes == 0)
    if before_id is not None:
        query = query.where(submission_id < before_id)
    elif after_id is not None:
        query = query.where(submission_id > after_id)
    order = submission_id.desc() if before_id is not None else submission_id
    rows = await database.fetch_all(query.order_by(order).limit(50))
    return rows[::-1] if before_id is not None else rows


async def get_submission_bounds():
    submission_id = quotes_staging.c.id
    query = select(
        func.count().label('total'),
        func.min(submission_id).label('first_id'),
        func.max(submission_id).label('last_id')
    ).where(quotes_staging.c.added_to_quotes == 0)
    return await database.fetch_one(query)


async def submit_new_quote(new_quote: Quote_Staging, db=Depends(connect_to_db)):
    try:
        query = quotes_staging.insert().values(
            quote=new_quote.quote,
            author=new_quote.author,
            category=new_quote.category,
            added_by=new_quote.added_by
        )
        return await database.execute(query)
    except Exception as ex:
        logger.exception(f'exceptiion detail: object \n{new_quote}\n{ex}')


async def update_submitted_quote(quote_id, response, db=Depends(connect_to_db)):
    """ Set added to quote field to new quote id, flagging as updated """
    update_stmt = quotes_staging.update().\
        where(quotes_staging.c.id == quote_id).\
        values(added_to_quotes=response)
    return await database.execute(update_stmt)


async def insert_new_quote(new_quote, db=Depends(connect_to_db)):
    """given new quote, insert to quotes table"""
    logger.info('Inserting new quote')
    insert_query = quotes.insert().values(
        quote=new_quote.quote,
        author=new_quote.author,
        category=new_quote.category,
        date_added=datetime.now().date()
    )
    response = await database.execute(insert_query)
    logger.info(f'new quote id: {response}')
    return response


async def get_quote_by_id(quote_id, db=Depends(connect_to_db)) -> Quote:
    """ Get quote from id, eg permalink direct"""
    try:
        result = cache.get(quote_id)
        if result is not None:
            logger.info(f'Found quote id in key cache: {quote_id}')
        else:
            logger.info(f'accessing permalink for {quote_id}')
            query = quotes.select().where(quotes.c.id == quote_id)
            result = await database.fetch_one(query)
            cache[quote_id] = result
        return result
    except exc.NoResultFound as ex:
        logger.exception(f'error: {ex}')
        raise ex


async def get_submitted_quote_by_id(quote_id, db=Depends(connect_to_db)) -> Quote:
    """ Get submitted quote from staging table that has not yet been approved"""
    try:
        query = quotes_staging.select().where(quotes_staging.c.added_to_quotes == 0).\
            where(quotes_staging.c.id == quote_id)
        return await database.fetch_one(query)
    except exc.NoResultFound as ex:
        raise ex


async def approve_new_quote(quote_id: int, db=Depends(connect_to_db)):
    """
        approve submitted quote
        TODO will need to add a fuzzy duplicate check
    """
    new_quote = await get_submitted_quote_by_id(quote_id)
    response = await insert_new_quote(new_quote)
    if response:
        return await update_submitted_quote(quote_id, response)


async def approve_all_new_quotes(db=Depends(connect_to_db)):
    """Approve every quote that is still in the staging queue."""
    query = quotes_staging.select().where(quotes_staging.c.added_to_quotes == 0)
    submissions = await database.fetch_all(query)
    approved_count = 0
    for submission in submissions:
        if await approve_new_quote(submission.id):
            approved_count += 1
    return approved_count


async def reject_new_quote(quote_id: int, db=Depends(connect_to_db)):
    """
        reject submitted quote
        TODO will need to add a fuzzy duplicate check
    """
    # response = await insert_new_quote(new_quote)
    update_stmt = quotes_staging.update().\
        where(quotes_staging.c.id == quote_id).\
        values(added_to_quotes=1)
    logger.info(f'rejecting quote fk: {quote_id}')
    return await database.execute(update_stmt)
