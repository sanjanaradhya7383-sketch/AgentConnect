import evaluate_routing as evaluation


evaluation.TEST_CASES = [
    {
        "publisher": "Swiggy",
        "content": "Customers receive a 10% discount on restaurant orders this weekend.",
        "category": "Promotional Offer",
        "expected": {"PhonePe", "HDFC Bank"}
    },
    {
        "publisher": "Amazon",
        "content": "We need a payment processor to support UPI checkout and digital payments.",
        "category": "Payment Partnership",
        "expected": {"PhonePe", "HDFC Bank"}
    },
    {
        "publisher": "HDFC Bank",
        "content": "Seeking motorcycle dealerships to offer vehicle financing for electric scooters.",
        "category": "Automotive Partnership",
        "expected": {"Bajaj Auto"}
    },
    {
        "publisher": "Amazon",
        "content": "We are updating our internal office seating arrangements.",
        "category": "Internal Operations",
        "expected": set()
    }
]


if __name__ == "__main__":
    evaluation.evaluate()