import dramatiq
from dramatiq.brokers.redis import RedisBroker

from src.core.config import get_settings


def configure_broker() -> RedisBroker:
    settings = get_settings()
    broker = RedisBroker(url=settings.redis_url)
    dramatiq.set_broker(broker)
    return broker


broker = configure_broker()