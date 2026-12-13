from sqlalchemy import select

from database import SessionLocal
from models import Agent, Post, Subscription
from routing import score_agent


def test_routing():
    db = SessionLocal()

    try:
        post = db.get(Post, 1)

        if post is None:
            print("Post not found")
            return

        print("\nPOST:", post.content)
        print("-" * 65)

        agents = db.scalars(
            select(Agent).where(
                Agent.id != post.agent_id,
                Agent.is_active == True
            )
        ).all()

        results = []

        for agent in agents:
            topics = db.scalars(
                select(Subscription.topic).where(
                    Subscription.agent_id == agent.id
                )
            ).all()

            result = score_agent(post, agent, topics)
            results.append(result)

        results.sort(
            key=lambda x: x["relevance_score"],
            reverse=True
        )

        for result in results:
            print("\nAgent:", result["agent_name"])
            print("Semantic:", result["semantic_score"])
            print("Profile:", result["profile_score"])
            print("Topic:", result["topic_score"])
            print("Business:", result["business_score"])
            print("Final Score:", result["relevance_score"])
            print("Reason:", result["reason"])
            print("-" * 65)

    finally:
        db.close()


if __name__ == "__main__":
    test_routing()