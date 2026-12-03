from celery import shared_task

from .prices import refresh_all, refresh_stock


@shared_task(ignore_result=True)
def refresh_prices():
    refresh_all()


@shared_task(ignore_result=True)
def refresh_one_stock(code):
    refresh_stock(code)
