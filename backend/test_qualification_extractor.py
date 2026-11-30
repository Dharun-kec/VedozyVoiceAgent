
from backend.qualification_extractor import extract_qualification


test_history = [
    {
        "role": "user",
        "content": "Hi, I run a manufacturing business and need help getting more customers."
    },
    {
        "role": "assistant",
        "content": "What products do you manufacture?"
    },
    {
        "role": "user",
        "content": "We manufacture precision metal components, brackets, shafts and fabricated parts. Our target customers are OEM manufacturers."
    },
    {
        "role": "assistant",
        "content": "How do you currently acquire customers?"
    },
    {
        "role": "user",
        "content": "Mostly referrals and our existing network. We also use IndiaMART, but follow-ups are poor and responses are delayed."
    },
    {
        "role": "assistant",
        "content": "What would you like to achieve?"
    },
    {
        "role": "user",
        "content": "We want 20-30 relevant OEM buyers every month and want to respond to incoming enquiries within a few hours. My name is Arun and our company is ABC Manufacturing."
    }
]


print("\nExtracting customer qualification information...\n")

result = extract_qualification(test_history)

for field, value in result.items():
    print(f"{field}: {value}")

print("\nExtraction completed successfully!")
