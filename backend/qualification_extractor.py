
import json
import logging
from typing import Any

from google import genai
from backend.gemini_agent import client, MODEL_NAME


logger = logging.getLogger(__name__)


EXTRACTION_INSTRUCTION = """
You are a structured customer information extraction assistant
for Vedozy.

Your task is to build a COMPLETE and UPDATED customer profile
using all the customer messages provided below.

Return ONLY valid JSON.

Use these exact fields:

{
    "name": "",
    "phone": "",
    "company": "",
    "industry": "",
    "products": "",
    "target_customers": "",
    "current_acquisition_methods": "",
    "business_challenges": "",
    "desired_outcomes": "",
    "recommended_services": ""
}

IMPORTANT RULES:

1. Use ONLY the information explicitly provided in customer messages.
2. Never invent, assume or infer missing customer information.
3. All messages belong to the same customer and conversation.
4. Read EVERY customer message before extracting information.
5. Combine relevant information from earlier and later messages.
6. Do not ignore new information just because an earlier message
   already provided information for that field.
7. For current_acquisition_methods, include every distinct
   acquisition and communication method explicitly mentioned.
8. For business_challenges, combine all explicitly stated
   business problems without losing earlier information.
9. For desired_outcomes, combine all explicitly stated targets,
   improvements, timelines and measurable expectations.
10. Preserve numerical targets, timelines and measurements exactly.
11. If new information expands an earlier answer, retain both.
12. If the customer explicitly corrects or replaces earlier
    information, use the corrected information.
13. Do not treat questions or statements from Vedozy's AI
    assistant as customer-confirmed facts.
14. If information is unavailable, return an empty string.
15. Return every field, even when empty.
16. Do not include explanations outside the JSON.
17. Recommend services only when the customer's requirements
    clearly match Vedozy's service knowledge.
18. Never interpret a request for information as consent
    to be contacted.

The latest customer messages may add information without
replacing previously supplied information. Preserve all
relevant facts unless the customer explicitly corrects them.
"""


FIELDS = [
    "name",
    "phone",
    "company",
    "industry",
    "products",
    "target_customers",
    "current_acquisition_methods",
    "business_challenges",
    "desired_outcomes",
    "recommended_services"
]


def extract_qualification(
    history: list[dict[str, str]]
) -> dict[str, str]:

    if not history:
        return {field: "" for field in FIELDS}

    # Use customer messages only.
    customer_messages = [
        item.get("content", "").strip()
        for item in history
        if str(item.get("role", "")).lower() == "user"
        and isinstance(item.get("content"), str)
        and item.get("content", "").strip()
    ]

    if not customer_messages:
        return {field: "" for field in FIELDS}

    conversation_text = "\n".join(
        f"Customer message {index + 1}: {message}"
        for index, message in enumerate(customer_messages)
    )

    prompt = f"""
{EXTRACTION_INSTRUCTION}

CUSTOMER MESSAGES:

{conversation_text}

Extract the complete consolidated customer profile now.
"""

    logger.info(
        "Extracting qualification from %s customer messages.",
        len(customer_messages)
    )

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt,
        config=genai.types.GenerateContentConfig(
            temperature=0,
            response_mime_type="application/json"
        )
    )

    if not response.text:
        raise RuntimeError(
            "Gemini returned an empty extraction response."
        )

    try:
        extracted: Any = json.loads(response.text)

    except json.JSONDecodeError as exc:
        logger.exception(
            "Invalid JSON from qualification extractor."
        )
        raise ValueError(
            "Could not parse qualification extraction response."
        ) from exc

    if not isinstance(extracted, dict):
        raise ValueError(
            "Qualification extraction must return a JSON object."
        )

    result = {}

    for field in FIELDS:

        value = extracted.get(field, "")

        if value is None:
            value = ""

        if not isinstance(value, str):
            raise ValueError(
                f"Invalid extracted value for field: {field}"
            )

        result[field] = value.strip()

    logger.info(
        "Qualification extraction completed successfully."
    )

    return result
