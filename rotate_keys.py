from dotenv import set_key

from database import SessionLocal
from models import Agent
from security import generate_api_key, hash_api_key


AGENT_KEYS = {
    "Swiggy": "SWIGGY_API_KEY",
    "PhonePe": "PHONEPE_API_KEY",
    "HDFC Bank": "HDFC_API_KEY",
    "Flipkart": "FLIPKART_API_KEY",
    "Bajaj Auto": "BAJAJ_API_KEY",
    "Amazon": "AMAZON_API_KEY"
}


with SessionLocal() as db:

    new_keys = {}

    for agent in db.query(Agent).all():

        if agent.company not in AGENT_KEYS:
            continue

        new_key = generate_api_key()

        agent.api_key_hash = hash_api_key(new_key)

        new_keys[AGENT_KEYS[agent.company]] = new_key

    db.commit()

    for env_name, new_key in new_keys.items():
        set_key(".env", env_name, new_key)

        print(env_name, "- Updated")

    print("\nAgent API keys successfully regenerated.")