import hashlib
import secrets
import os
from dotenv import dotenv_values, set_key
from sqlalchemy import select

from database import BASE_DIR, Base, engine, SessionLocal
from models import Agent, Subscription


AGENTS = [
    {
        "name": "Swiggy Agent",
        "company": "Swiggy",
        "industry": "Food Delivery",
        "description": "Simulated online food delivery company agent.",
        "objective": "Increase food orders and discover promotional partnerships.",
        "interests": [
            "food delivery",
            "restaurants",
            "discounts",
            "digital payments",
            "customer engagement",
            "promotional partnerships"
        ],
        "key_name": "SWIGGY_API_KEY"
    },
    {
        "name": "PhonePe Agent",
        "company": "PhonePe",
        "industry": "Fintech",
        "description": "Simulated digital payments and UPI company agent.",
        "objective": "Increase digital transactions and merchant partnerships.",
        "interests": [
            "UPI",
            "digital payments",
            "cashback",
            "merchant offers",
            "online shopping",
            "payment partnerships"
        ],
        "key_name": "PHONEPE_API_KEY"
    },
    {
        "name": "HDFC Bank Agent",
        "company": "HDFC Bank",
        "industry": "Banking",
        "description": "Simulated banking and financial services agent.",
        "objective": "Discover banking, payment and financing opportunities.",
        "interests": [
            "credit cards",
            "loans",
            "cashback",
            "digital payments",
            "vehicle financing",
            "retail offers"
        ],
        "key_name": "HDFC_API_KEY"
    },
    {
        "name": "Flipkart Agent",
        "company": "Flipkart",
        "industry": "E-commerce",
        "description": "Simulated online shopping and retail company agent.",
        "objective": "Increase online sales and customer engagement.",
        "interests": [
            "online shopping",
            "electronics",
            "retail",
            "logistics",
            "discounts",
            "digital payments"
        ],
        "key_name": "FLIPKART_API_KEY"
    },
    {
        "name": "Bajaj Auto Agent",
        "company": "Bajaj Auto",
        "industry": "Automotive",
        "description": "Simulated automobile manufacturing company agent.",
        "objective": "Increase vehicle sales and automotive partnerships.",
        "interests": [
            "motorcycles",
            "electric scooters",
            "automobiles",
            "dealerships",
            "vehicle financing",
            "automotive technology"
        ],
        "key_name": "BAJAJ_API_KEY"
    }
]


def seed_database():

    Base.metadata.create_all(bind=engine)

    env_path = BASE_DIR / ".env"
    env_path.touch(exist_ok=True)

    credentials = {**dotenv_values(env_path), **os.environ}
    with SessionLocal() as db:

        for data in AGENTS:

            existing = db.scalar(
                select(Agent).where(
                    Agent.name == data["name"]
                )
            )

            if existing:
                print(f"Already exists: {data['name']}")
                continue

            api_key = credentials.get(data["key_name"])

            if not api_key:
                api_key = secrets.token_urlsafe(32)
                set_key(str(env_path), data["key_name"], api_key)

            key_hash = hashlib.sha256(
                api_key.encode()
            ).hexdigest()

            agent = Agent(
                name=data["name"],
                company=data["company"],
                industry=data["industry"],
                description=data["description"],
                objective=data["objective"],
                api_key_hash=key_hash
            )

            db.add(agent)
            db.flush()

            for topic in data["interests"]:
                subscription = Subscription(
                    agent_id=agent.id,
                    topic=topic
                )
                db.add(subscription)

            print(f"Created: {agent.name}")

        db.commit()

    print("\nDatabase seeding completed successfully!")


if __name__ == "__main__":
    seed_database()
