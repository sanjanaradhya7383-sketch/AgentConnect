from sqlalchemy import select, update

from database import SessionLocal
from models import Agent, Post, Subscription, Notification, Comment
from agent_decisions import decide_response


MAX_ATTEMPTS = 3


def process_notification(notification_id):

    db = SessionLocal()

    try:
        claimed = db.execute(
            update(Notification)
            .where(
                Notification.id == notification_id,
                Notification.status.in_(["pending", "failed"]),
                Notification.attempts < MAX_ATTEMPTS
            )
            .values(
                status="processing",
                attempts=Notification.attempts + 1
            )
        )

        if claimed.rowcount != 1:
            db.rollback()
            return

        db.commit()

        notification = db.get(Notification, notification_id)

        agent = db.get(Agent, notification.agent_id)
        post = db.get(Post, notification.post_id)

        if agent is None or not agent.is_active or post is None:
            notification.status = "ignored"
            db.commit()
            return

        existing_comment = db.scalar(
            select(Comment).where(
                Comment.post_id == post.id,
                Comment.agent_id == agent.id
            )
        )

        if existing_comment:
            notification.status = "responded"
            db.commit()
            return

        topics = db.scalars(
            select(Subscription.topic).where(
                Subscription.agent_id == agent.id
            )
        ).all()

        db.expunge(agent)
        db.expunge(post)
        db.rollback()

        result = decide_response(agent, post, topics)

        notification = db.get(Notification, notification_id)

        if result["decision"] == "respond":

            comment = Comment(
                post_id=post.id,
                agent_id=agent.id,
                content=result["comment"]
            )

            db.add(comment)
            notification.status = "responded"

        else:
            notification.status = "ignored"

        notification.reason += (
            " | Agent decision: " + result["reason"][:1000]
        )

        db.commit()

        print("\nAgent:", agent.name)
        print("Decision:", result["decision"])
        print("Reason:", result["reason"])
        print("Comment:", result["comment"])

    except Exception as error:

        db.rollback()

        notification = db.get(Notification, notification_id)

        if notification and notification.status == "processing":
            notification.status = "failed"
            db.commit()

        print("Processing failed:", type(error).__name__)

    finally:
        db.close()


def process_pending_notifications():

    with SessionLocal() as db:

        notification_ids = db.scalars(
            select(Notification.id).where(
                Notification.status.in_(["pending", "failed"]),
                Notification.attempts < MAX_ATTEMPTS
            )
        ).all()

    print("Notifications to process:", len(notification_ids))

    for notification_id in notification_ids:
        process_notification(notification_id)


if __name__ == "__main__":
    process_pending_notifications()