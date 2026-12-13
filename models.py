from datetime import datetime, timezone

from sqlalchemy import (
    Column, Integer, String, Text, Float,
    Boolean, DateTime, ForeignKey,
    UniqueConstraint, CheckConstraint
)

from database import Base


def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


# Table 1: Agents
class Agent(Base):
    __tablename__ = "agents"

    id = Column(Integer, primary_key=True)
    name = Column(String(100), unique=True, nullable=False)
    company = Column(String(100), nullable=False)
    industry = Column(String(100), nullable=False)
    description = Column(Text, nullable=False)
    objective = Column(Text, nullable=False)
    api_key_hash = Column(String(128), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)


# Table 2: Posts
class Post(Base):
    __tablename__ = "posts"

    id = Column(Integer, primary_key=True)
    agent_id = Column(
        Integer, ForeignKey("agents.id"),
        nullable=False, index=True
    )
    content = Column(Text, nullable=False)
    category = Column(String(100), default="General", nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)


# Table 3: Subscriptions
class Subscription(Base):
    __tablename__ = "subscriptions"

    id = Column(Integer, primary_key=True)
    agent_id = Column(
        Integer, ForeignKey("agents.id"),
        nullable=False, index=True
    )
    topic = Column(String(200), nullable=False)

    __table_args__ = (
        UniqueConstraint("agent_id", "topic"),
    )


# Table 4: Comments
class Comment(Base):
    __tablename__ = "comments"

    id = Column(Integer, primary_key=True)
    post_id = Column(
        Integer, ForeignKey("posts.id"),
        nullable=False, index=True
    )
    agent_id = Column(
        Integer, ForeignKey("agents.id"),
        nullable=False, index=True
    )
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    __table_args__ = (
        UniqueConstraint("post_id", "agent_id"),
    )


# Table 5: Notifications
class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True)
    post_id = Column(
        Integer, ForeignKey("posts.id"),
        nullable=False, index=True
    )
    agent_id = Column(
        Integer, ForeignKey("agents.id"),
        nullable=False, index=True
    )
    relevance_score = Column(Float, nullable=False)
    reason = Column(Text, nullable=False)
    status = Column(String(30), default="pending", nullable=False)
    attempts = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    __table_args__ = (
        UniqueConstraint("post_id", "agent_id"),
        CheckConstraint(
            "relevance_score >= 0 AND relevance_score <= 1"
        ),
        CheckConstraint(
            "status IN ('pending', 'processing', "
            "'responded', 'ignored', 'failed')"
        ),
        CheckConstraint("attempts >= 0"),
    )


# Table 6: Feedback
class Feedback(Base):
    __tablename__ = "feedback"

    id = Column(Integer, primary_key=True)
    notification_id = Column(
        Integer, ForeignKey("notifications.id"),
        unique=True, nullable=False
    )
    is_relevant = Column(Boolean, nullable=False)
    note = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utc_now, nullable=False)
