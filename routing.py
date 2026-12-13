from pathlib import Path
from functools import lru_cache
import re
import numpy as np
from fastembed import TextEmbedding
from sqlalchemy import select
from models import Agent, Subscription, Notification


CACHE_DIR = Path(__file__).resolve().parent / ".cache"

MODEL_NAME = "BAAI/bge-small-en-v1.5"

RELEVANCE_THRESHOLD = 0.55


@lru_cache(maxsize=1)
def get_embedding_model():
    return TextEmbedding(
        model_name=MODEL_NAME,
        cache_dir=str(CACHE_DIR)
    )


@lru_cache(maxsize=1024)
def generate_embedding(text: str):
    model = get_embedding_model()

    return next(iter(model.embed([text])))


def semantic_similarity(text1: str, text2: str):
    vector1 = generate_embedding(text1)
    vector2 = generate_embedding(text2)

    denominator = (
        np.linalg.norm(vector1) *
        np.linalg.norm(vector2)
    )

    if denominator == 0:
        return 0.0

    similarity = np.dot(vector1, vector2) / denominator

    return float(np.clip(similarity, 0, 1))


def normalize_text(text):
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))


def topic_match(text, topics):
    normalized = " " + normalize_text(text) + " "

    matched = [
        topic for topic in topics
        if " " + normalize_text(topic) + " " in normalized
    ]

    return (1.0 if matched else 0.0), matched


def business_compatibility(text, agent, topics):
    words = set(normalize_text(text).split())

    promotional_words = {
        "discount", "discounts", "offer", "offers",
        "promotion", "promotional", "cashback", "off"
    }

    financial_industries = {
        "fintech", "banking", "financial services",
        "payments"
    }

    payment_interests = {
        "digital payments", "upi", "cashback",
        "credit cards", "merchant offers",
        "payment partnerships"
    }

    interests = {normalize_text(t) for t in topics}

    if (
        words.intersection(promotional_words)
        and agent.industry.lower() in financial_industries
        and interests.intersection(payment_interests)
    ):
        return 1.0, "Potential payment or cashback partnership"

    return 0.0, "No explicit business partnership match"


def score_agent(post, agent, topics):
    text = f"{post.content} {post.category}"

    profile = (
        f"{agent.industry}. "
        f"{agent.description}. "
        f"{agent.objective}"
    )

    semantic_score = max(
        (semantic_similarity(text, topic) for topic in topics),
        default=0.0
    )

    profile_score = semantic_similarity(text, profile)

    topic_score, matched_topics = topic_match(text, topics)

    business_score, business_reason = business_compatibility(
        text, agent, topics
    )

    final_score = (
        0.50 * semantic_score +
        0.20 * profile_score +
        0.10 * topic_score +
        0.20 * business_score
    )

    request_pattern = (
        r"\b(?:seeking|looking for|inviting|requesting|"
        r"need|require|searching for)\s+"
        r"(?:(?:a|an|new|potential|reliable)\s+)*"
    )

    intent_rules = [
        (
            r"(?:(?:digital|online|upi)\s+)?"
            r"payments?\s+(?:partners?|providers?|processors?)\b",
            {"fintech", "banking", "financial services", "payments"},
            "Payment service partner"
        ),
        (
            r"(?:(?:motorcycle|automotive|vehicle|car|scooter|"
            r"electric scooter)\s+)?dealerships?\b",
            {"automotive", "automobile", "vehicle manufacturing"},
            "Automotive dealership partner"
        )
    ]

    for pattern, industries, intent in intent_rules:

        if re.search(
            request_pattern + pattern,
            normalize_text(post.content)
        ):
            if agent.industry.lower().strip() not in industries:
                final_score *= 0.50
                business_reason = (
                    f"Reduced relevance: publisher requires {intent}"
                )

            break

    return {
        "agent_id": agent.id,
        "agent_name": agent.name,
        "semantic_score": round(semantic_score, 4),
        "profile_score": round(profile_score, 4),
        "topic_score": topic_score,
        "business_score": business_score,
        "relevance_score": round(final_score, 4),
        "matched_topics": matched_topics,
        "reason": business_reason
    }


def should_notify(score):
    return score >= RELEVANCE_THRESHOLD

def route_post(db, post):

    agents = db.scalars(
        select(Agent).where(
            Agent.id != post.agent_id,
            Agent.is_active == True
        )
    ).all()

    existing = set(
        db.scalars(
            select(Notification.agent_id).where(
                Notification.post_id == post.id
            )
        ).all()
    )

    notifications = []

    for agent in agents:

        if agent.id in existing:
            continue

        topics = db.scalars(
            select(Subscription.topic).where(
                Subscription.agent_id == agent.id
            )
        ).all()

        result = score_agent(post, agent, topics)

        if should_notify(result["relevance_score"]):

            notification = Notification(
                post_id=post.id,
                agent_id=agent.id,
                relevance_score=result["relevance_score"],
                reason=result["reason"],
                status="pending",
                attempts=0
            )

            db.add(notification)
            notifications.append(notification)

    return notifications
