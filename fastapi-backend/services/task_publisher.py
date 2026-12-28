"""
任务发布服务
负责将 AI 任务和聊天持久化事件投递到 RabbitMQ。
"""

import json
import logging
import pika
from fastapi.encoders import jsonable_encoder
from typing import Any, Dict
from fastapi import HTTPException
from pymysql.connections import Connection

from config import settings
from constants import StoryStatus
import rabbitmq_client
from repositories import story_repository

logger = logging.getLogger(__name__)


def publish_story_task(task_message: Dict[str, Any]) -> None:
    """发布 AI 故事任务到交换机 aisay.ai.exchange，路由键 ai.story.request。

    Args:
        task_message: 任务消息体，需包含 taskType、storyId、userId 等字段。
    """
    body = json.dumps(jsonable_encoder(task_message), ensure_ascii=False)
    properties = pika.BasicProperties(
        delivery_mode=2,
        content_type="application/json",
    )
    rabbitmq_client.publish_message(
        routing_key=settings.RABBITMQ_ROUTING_KEY_STORY_REQUEST,
        message_body=body,
        properties=properties,
    )
    logger.info(
        f"已发布故事任务: taskType={task_message.get('taskType')}, "
        f"storyId={task_message.get('storyId')}"
    )


def submit_story_task(
    conn: Connection, task_message: Dict[str, Any], running_status: str
) -> None:
    story_id = task_message["storyId"]
    story_repository.update_story_status(conn, story_id, running_status)
    try:
        publish_story_task(task_message)
    except pika.exceptions.AMQPError as exc:
        logger.error("故事任务投递失败，storyId=%s: %s", story_id, exc)
        story_repository.update_story_status(
            conn, story_id, StoryStatus.FAILED, expected_status=running_status
        )
        raise HTTPException(status_code=503, detail="任务队列暂时不可用，请稍后重试") from exc


def publish_chat_persist(event_type: str, data: Dict[str, Any]) -> None:
    """发布聊天持久化事件到队列 aisay.chat.persist。

    Args:
        event_type: 事件类型，如 SESSION_UPSERT、MESSAGE_INSERT。
        data: 事件数据。
    """
    body = json.dumps(
        {"eventType": event_type, "data": jsonable_encoder(data)}, ensure_ascii=False
    )
    properties = pika.BasicProperties(
        delivery_mode=2,
        content_type="application/json",
    )
    rabbitmq_client.publish_message(
        routing_key=settings.RABBITMQ_ROUTING_KEY_CHAT_PERSIST,
        message_body=body,
        properties=properties,
    )
    logger.info(f"已发布聊天持久化事件: eventType={event_type}")
