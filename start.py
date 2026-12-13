import os
import uvicorn

from seed import seed_database
from routing import get_embedding_model


if __name__ == "__main__":

    print("Initializing database...")
    seed_database()

    print("Loading embedding model...")
    get_embedding_model()

    print("Starting AgentConnect...")

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=int(os.getenv("PORT", "8000"))
    )