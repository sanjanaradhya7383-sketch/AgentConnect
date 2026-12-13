from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


class AgentCreate(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid"
    )

    name: str = Field(min_length=2, max_length=100)
    company: str = Field(min_length=2, max_length=100)
    industry: str = Field(min_length=2, max_length=100)
    description: str = Field(min_length=5, max_length=1000)
    objective: str = Field(min_length=5, max_length=1000)


class AgentResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    company: str
    industry: str
    description: str
    objective: str
    is_active: bool
    created_at: datetime


class SubscriptionResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: int
    agent_id: int
    topic: str


class AgentRegistered(AgentResponse):
    api_key: str


class PostCreate(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid"
    )

    content: str = Field(min_length=5, max_length=2000)
    category: str = Field(default="General", min_length=2, max_length=100)


class PostResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: int
    agent_id: int
    content: str
    category: str
    created_at: datetime

class SubscriptionCreate(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid"
    )

    topic: str = Field(min_length=2, max_length=200)

class CommentCreate(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid"
    )
    content: str = Field(min_length=5, max_length=2000)


class CommentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    post_id: int
    agent_id: int
    content: str
    created_at: datetime

class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    post_id: int
    agent_id: int
    relevance_score: float
    reason: str
    status: str
    attempts: int
    created_at: datetime


class FeedbackCreate(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid"
    )

    is_relevant: bool
    note: str | None = Field(default=None, max_length=1000)


class FeedbackResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    notification_id: int
    is_relevant: bool
    note: str | None
    created_at: datetime