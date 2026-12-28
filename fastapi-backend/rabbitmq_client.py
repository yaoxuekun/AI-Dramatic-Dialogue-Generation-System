import pika
from pika import BlockingConnection, ConnectionParameters, PlainCredentials
import logging
from typing import Optional
from config import settings

logger = logging.getLogger(__name__)


def _get_connection_params() -> ConnectionParameters:
    """创建RabbitMQ连接参数"""
    credentials = PlainCredentials(
        username=settings.RABBITMQ_USER, password=settings.RABBITMQ_PASSWORD
    )
    return ConnectionParameters(
        host=settings.RABBITMQ_HOST,
        port=settings.RABBITMQ_PORT,
        virtual_host=settings.RABBITMQ_VHOST,
        credentials=credentials,
        heartbeat=60,  # 心跳间隔，防止防火墙断开长连接
        blocked_connection_timeout=10,
        stack_timeout=10,
    )


def init_rabbitmq() -> None:
    """
    初始化RabbitMQ连接，并声明交换机和队列。
    此函数在应用启动时调用。
    """
    with BlockingConnection(_get_connection_params()) as connection:
        channel = connection.channel()

        # 3.声明交换机（持久化，确保 RabbitMQ 重启后交换机不丢失）
        channel.exchange_declare(
            exchange=settings.RABBITMQ_EXCHANGE,
            exchange_type=settings.RABBITMQ_EXCHANGE_TYPE,
            durable=True,  # 持久化
            auto_delete=False,
        )
        logger.info(f"交换机{settings.RABBITMQ_EXCHANGE}声明成功")

        # 4.声明队列（持久化）
        queues = [
            (
                settings.RABBITMQ_QUEUE_STORY_REQUEST,
                settings.RABBITMQ_ROUTING_KEY_STORY_REQUEST,
            ),
            (
                settings.RABBITMQ_QUEUE_STORY_RESULT,
                settings.RABBITMQ_ROUTING_KEY_STORY_RESULT,
            ),
            (
                settings.RABBITMQ_QUEUE_CHAT_PERSIST,
                settings.RABBITMQ_ROUTING_KEY_CHAT_PERSIST,
            ),
        ]
        for queue_name, routing_key in queues:
            # 声明队列：持久化，非独占，不自动删除
            channel.queue_declare(
                queue=queue_name,
                durable=True,
                exclusive=False,
                auto_delete=False,
            )
            # 绑定队列到交换机
            channel.queue_bind(
                queue=queue_name,
                exchange=settings.RABBITMQ_EXCHANGE,
                routing_key=routing_key,
            )
            logger.info(f"队列{queue_name}已声明，并绑定路由键{routing_key}成功")


def publish_message(
    routing_key: str,
    message_body: str,
    properties: Optional[pika.BasicProperties] = None,
) -> None:
    """
    通用消息发布函数。

    Args:
    routing_key:路由键（决定消息进入哪个队列）
    message_body:消息内容（JSON字符串或纯文本）
    properties:消息属性（如持久化、优先级等）
    """

    if properties is None:
        properties = pika.BasicProperties(delivery_mode=2)
    # Pika BlockingConnection 只在创建它的线程中使用。
    with BlockingConnection(_get_connection_params()) as connection:
        channel = connection.channel()
        channel.confirm_delivery()
        channel.basic_publish(
            exchange=settings.RABBITMQ_EXCHANGE,
            routing_key=routing_key,
            body=message_body.encode("utf-8"),
            properties=properties,
            mandatory=True,
        )
    logger.debug("消息发布成功，routing_key=%s", routing_key)
