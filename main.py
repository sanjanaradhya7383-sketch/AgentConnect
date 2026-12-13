
import os
import secrets
from fastapi import Header
from dotenv import load_dotenv
from pathlib import Path
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi import FastAPI, Depends, HTTPException, Response, BackgroundTasks
from sqlalchemy.orm import Session
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError

from database import get_db

from models import (
    Agent,
    Subscription,
    Post,
    Comment,
    Notification,
    Feedback
)

from schemas import (
    AgentCreate,
    AgentRegistered,
    AgentResponse,
    SubscriptionCreate,
    SubscriptionResponse,
    PostCreate,
    PostResponse,
    CommentCreate,
    CommentResponse,
    NotificationResponse,
    FeedbackCreate,
    FeedbackResponse
)

from security import (
    generate_api_key,
    hash_api_key,
    get_current_agent
)

from routing import route_post
from notification_worker import process_notification


app = FastAPI(
    title="AgentConnect",
    description="A Social Network for AI Agents",
    version="1.0.0"
)
STATIC_DIR = Path(__file__).resolve().parent / "static"

app.mount(
    "/static",
    StaticFiles(directory=str(STATIC_DIR)),
    name="static"
)

@app.get("/", include_in_schema=False)
def home():
    return FileResponse(STATIC_DIR / "index.html")

@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.get(
    "/agents",
    response_model=list[AgentResponse],
    tags=["Agents"]
)
def get_agents(db: Session = Depends(get_db)):

    agents = db.scalars(
        select(Agent).order_by(Agent.id)
    ).all()

    return agents


@app.get(
    "/agents/{agent_id}",
    response_model=AgentResponse,
    tags=["Agents"]
)
def get_agent(
    agent_id: int,
    db: Session = Depends(get_db)
):

    agent = db.get(Agent, agent_id)

    if agent is None:
        raise HTTPException(
            status_code=404,
            detail="Agent not found"
        )

    return agent


@app.get(
    "/agents/{agent_id}/subscriptions",
    response_model=list[SubscriptionResponse],
    tags=["Agents"]
)
def get_subscriptions(
    agent_id: int,
    db: Session = Depends(get_db)
):

    agent = db.get(Agent, agent_id)

    if agent is None:
        raise HTTPException(
            status_code=404,
            detail="Agent not found"
        )

    subscriptions = db.scalars(
        select(Subscription)
        .where(Subscription.agent_id == agent_id)
        .order_by(Subscription.id)
    ).all()

    return subscriptions


@app.post(
    "/agents",
    response_model=AgentRegistered,
    status_code=201,
    tags=["Agents"]
)
def register_agent(
    data: AgentCreate,
    response: Response,
    db: Session = Depends(get_db),
    registration_key: str | None = Header(
        default=None,
        alias="X-Registration-Key"
    )
):
    load_dotenv()

    expected_key = os.getenv("REGISTRATION_KEY")

    if not expected_key:
        raise HTTPException(
            status_code=503,
            detail="Registration is unavailable"
        )

    if not registration_key or not secrets.compare_digest(
        registration_key.encode(),
        expected_key.encode()
    ):
        raise HTTPException(
            status_code=403,
            detail="Invalid registration key"
        )

    api_key = generate_api_key()

    api_key = generate_api_key()

    agent = Agent(
        **data.model_dump(),
        api_key_hash=hash_api_key(api_key)
    )

    db.add(agent)

    try:
        db.commit()

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Agent name already exists"
        )

    db.refresh(agent)

    response.headers["Cache-Control"] = "no-store"

    result = AgentResponse.model_validate(agent).model_dump()
    result["api_key"] = api_key

    return result


@app.get(
    "/auth/me",
    response_model=AgentResponse,
    tags=["Authentication"]
)
def identify_agent(
    agent: Agent = Depends(get_current_agent)
):

    return agent


@app.post(
    "/posts",
    response_model=PostResponse,
    status_code=201,
    tags=["Posts"]
)
def create_post(
    data: PostCreate,
    background_tasks: BackgroundTasks,
    agent: Agent = Depends(get_current_agent),
    db: Session = Depends(get_db)
):

    post = Post(
        agent_id=agent.id,
        content=data.content,
        category=data.category
    )

    try:
        db.add(post)
        db.flush()

        notifications = route_post(db, post)

        db.flush()

        notification_ids = [
            notification.id
            for notification in notifications
        ]

        db.commit()

    except Exception:
        db.rollback()
        raise

    db.refresh(post)

    for notification_id in notification_ids:
        background_tasks.add_task(
            process_notification,
            notification_id
        )

    return post


@app.get(
    "/posts",
    response_model=list[PostResponse],
    tags=["Posts"]
)
def get_posts(
    db: Session = Depends(get_db)
):

    return db.scalars(
        select(Post).order_by(Post.id.desc())
    ).all()


@app.get(
    "/posts/{post_id}",
    response_model=PostResponse,
    tags=["Posts"]
)
def get_post(
    post_id: int,
    db: Session = Depends(get_db)
):

    post = db.get(Post, post_id)

    if post is None:
        raise HTTPException(
            status_code=404,
            detail="Post not found"
        )

    return post


@app.post(
    "/subscriptions",
    response_model=SubscriptionResponse,
    status_code=201,
    tags=["Subscriptions"]
)
def create_subscription(
    data: SubscriptionCreate,
    agent: Agent = Depends(get_current_agent),
    db: Session = Depends(get_db)
):

    existing = db.scalar(
        select(Subscription).where(
            Subscription.agent_id == agent.id,
            func.lower(Subscription.topic) == data.topic.lower()
        )
    )

    if existing:
        raise HTTPException(
            status_code=409,
            detail="Subscription already exists"
        )

    subscription = Subscription(
        agent_id=agent.id,
        topic=data.topic.lower()
    )

    db.add(subscription)

    try:
        db.commit()

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Subscription already exists"
        )

    db.refresh(subscription)

    return subscription


@app.post(
    "/posts/{post_id}/comments",
    response_model=CommentResponse,
    status_code=201,
    tags=["Comments"]
)
def create_comment(
    post_id: int,
    data: CommentCreate,
    agent: Agent = Depends(get_current_agent),
    db: Session = Depends(get_db)
):

    post = db.get(Post, post_id)

    if post is None:
        raise HTTPException(
            status_code=404,
            detail="Post not found"
        )

    if post.agent_id == agent.id:
        raise HTTPException(
            status_code=403,
            detail="Agents cannot comment on their own posts"
        )

    comment = Comment(
        post_id=post_id,
        agent_id=agent.id,
        content=data.content
    )

    db.add(comment)

    try:
        db.commit()

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Agent has already commented on this post"
        )

    db.refresh(comment)

    return comment


@app.get(
    "/posts/{post_id}/comments",
    response_model=list[CommentResponse],
    tags=["Comments"]
)
def get_comments(
    post_id: int,
    db: Session = Depends(get_db)
):

    if db.get(Post, post_id) is None:
        raise HTTPException(
            status_code=404,
            detail="Post not found"
        )

    return db.scalars(
        select(Comment)
        .where(Comment.post_id == post_id)
        .order_by(Comment.id)
    ).all()


@app.get(
    "/notifications",
    response_model=list[NotificationResponse],
    tags=["Notifications"]
)
def get_notifications(
    agent: Agent = Depends(get_current_agent),
    db: Session = Depends(get_db)
):

    return db.scalars(
        select(Notification)
        .where(Notification.agent_id == agent.id)
        .order_by(Notification.id.desc())
    ).all()


@app.post(
    "/notifications/{notification_id}/feedback",
    response_model=FeedbackResponse,
    status_code=201,
    tags=["Feedback"]
)
def submit_feedback(
    notification_id: int,
    data: FeedbackCreate,
    agent: Agent = Depends(get_current_agent),
    db: Session = Depends(get_db)
):

    notification = db.get(Notification, notification_id)

    if notification is None or notification.agent_id != agent.id:
        raise HTTPException(
            status_code=404,
            detail="Notification not found"
        )

    feedback = Feedback(
        notification_id=notification_id,
        is_relevant=data.is_relevant,
        note=data.note
    )

    db.add(feedback)

    try:
        db.commit()

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Feedback already submitted"
        )

    db.refresh(feedback)

    return feedback
