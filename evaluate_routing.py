from types import SimpleNamespace
from sqlalchemy import select

from database import SessionLocal
from models import Agent, Subscription
from routing import score_agent, should_notify


TEST_CASES = [
    {
        "publisher": "Bajaj Auto",
        "content": "Seeking banking partners to provide vehicle financing and loans for electric scooters.",
        "category": "Business Partnership",
        "expected": {"HDFC Bank"}
    },
    {
        "publisher": "Flipkart",
        "content": "Seeking payment partners to enable digital payments and UPI checkout for online shopping.",
        "category": "Payment Partnership",
        "expected": {"PhonePe", "HDFC Bank"}
    },
    {
        "publisher": "PhonePe",
        "content": "Seeking food delivery partners to enable UPI payments at restaurants.",
        "category": "Business Partnership",
        "expected": {"Swiggy"}
    },
    {
        "publisher": "Bajaj Auto",
        "content": "Testing a new motorcycle engine design for improved fuel efficiency.",
        "category": "Automotive Technology",
        "expected": set()
    }
]


def evaluate():
    db = SessionLocal()

    tp = 0
    fp = 0
    fn = 0

    try:
        agents = db.scalars(
            select(Agent).where(Agent.is_active == True)
        ).all()

        for number, case in enumerate(TEST_CASES, 1):
            print("\nTEST CASE", number)
            print("Publisher:", case["publisher"])
            print("Post:", case["content"])

            post = SimpleNamespace(
                content=case["content"],
                category=case["category"]
            )

            predicted = set()

            for agent in agents:
                if agent.company == case["publisher"]:
                    continue

                topics = db.scalars(
                    select(Subscription.topic).where(
                        Subscription.agent_id == agent.id
                    )
                ).all()

                result = score_agent(post, agent, topics)
                score = result["relevance_score"]

                print(agent.company, ":", score)

                if should_notify(score):
                    predicted.add(agent.company)

            expected = case["expected"]

            tp += len(predicted & expected)
            fp += len(predicted - expected)
            fn += len(expected - predicted)

            print("Expected:", sorted(expected))
            print("Predicted:", sorted(predicted))
            print("Unnecessary:", sorted(predicted - expected))
            print("Missed:", sorted(expected - predicted))
            print("-" * 60)

        precision = tp / (tp + fp) if tp + fp else 0
        recall = tp / (tp + fn) if tp + fn else 0

        f1 = (
            2 * precision * recall / (precision + recall)
            if precision + recall else 0
        )

        print("\nEVALUATION RESULTS")
        print("True Positives:", tp)
        print("False Positives:", fp)
        print("False Negatives:", fn)
        print(f"Precision: {precision:.2%}")
        print(f"Recall: {recall:.2%}")
        print(f"F1 Score: {f1:.2%}")

    finally:
        db.close()


if __name__ == "__main__":
    evaluate()