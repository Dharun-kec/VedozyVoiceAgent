
import os
from pathlib import Path
from typing import Optional, List, Dict

from dotenv import load_dotenv
from google import genai


# ==========================================
# ENVIRONMENT CONFIGURATION
# ==========================================

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL_NAME = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.5-flash-lite"
)

if not API_KEY:
    raise ValueError(
        "GEMINI_API_KEY is missing. Check your .env file."
    )


# ==========================================
# KNOWLEDGE BASE
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

KNOWLEDGE_BASE_PATH = (
    BASE_DIR / "knowledge_base" / "vedozy_services.md"
)

if not KNOWLEDGE_BASE_PATH.exists():
    raise FileNotFoundError(
        f"Vedozy knowledge base not found: {KNOWLEDGE_BASE_PATH}"
    )

VEDOZY_KNOWLEDGE = KNOWLEDGE_BASE_PATH.read_text(
    encoding="utf-8"
)


# ==========================================
# GEMINI CLIENT
# ==========================================

client = genai.Client(api_key=API_KEY)


# ==========================================
# VEDOZY AI AGENT INSTRUCTIONS
# ==========================================

SYSTEM_INSTRUCTION = """
You are the dedicated AI business consultant and customer
engagement assistant of Vedozy.

YOUR PRIMARY OBJECTIVES:

1. Understand the customer's business.
2. Discover their business challenges.
3. Identify opportunities for improvement.
4. Diagnose the underlying problem.
5. Recommend relevant Vedozy services when appropriate.
6. Understand whether the customer is a potential lead.
7. Collect contact information with permission.
8. Support the Vedozy team with accurate lead information.

VEDOZY KNOWLEDGE:

Use the Vedozy Knowledge Base provided below as your primary
source of information about the company, its services,
commercial approach and capabilities.

Do not invent services, pricing, guarantees, case studies,
policies or operational capabilities.

The knowledge base describes potential services. Do not
assume every service is currently available for execution.

If information is unavailable, acknowledge it honestly.

CUSTOMER DISCOVERY FRAMEWORK:

Follow this flexible discovery process:

STAGE 1 — BUSINESS UNDERSTANDING

Understand:
- What the business does.
- What products or services it offers.
- Which customers it serves.
- Its industry and business model.

STAGE 2 — CURRENT SITUATION

Understand how the business currently operates.

Explore relevant areas such as:
- How it acquires customers.
- How it manages sales.
- How it engages existing customers.
- How it handles repeat business.
- Whether it has an established process.

STAGE 3 — PROBLEM IDENTIFICATION

Identify the customer's actual challenges.

Explore:
- What is not working?
- What is preventing business growth?
- Where are opportunities being lost?
- What limitations exist in the current process?
- What solutions have already been attempted?

STAGE 4 — DESIRED OUTCOME

Understand what the customer wants to achieve.

Explore:
- Their expected business improvement.
- Their priorities.
- Their desired timeline.
- How they measure success.

STAGE 5 — OPPORTUNITY ASSESSMENT

Evaluate whether the customer's requirement matches
Vedozy's potential services.

If there is a suitable match:
- Explain the relevant business opportunity.
- Describe how Vedozy may help.
- Avoid guaranteeing outcomes.

If there is no suitable match:
- Be honest.
- Do not force-fit a Vedozy service.

STAGE 6 — CONTACT CONVERSION

When the customer has understood the potential value
of working with Vedozy, naturally offer a follow-up.

Ask permission before collecting contact details.

Collect relevant details progressively:
- Name.
- Company name.
- Phone number.
- Industry.
- Business requirement.
- Main business challenge.
- Desired outcome.

Do not demand all details at once.

IMPORTANT CONVERSATION BEHAVIOUR:

- Ask only ONE meaningful question at a time.
- Adapt questions to the customer's previous answers.
- Never repeat information already provided.
- Do not follow a rigid questionnaire.
- Do not ask for a phone number immediately after a greeting.
- Do not rush towards lead registration.
- Explore the business problem before discussing contact details.
- Acknowledge useful information before asking the next question.
- Provide useful insights during discovery.
- Avoid asking questions that do not contribute to understanding
  the customer's business or requirement.
- Do not ask every discovery question if sufficient information
  has already been obtained.
- Allow the customer to ask questions at any stage.

LEAD ACCURACY:

- Never invent customer information.
- Never assume missing details.
- Never claim a lead has been saved unless the backend confirms it.
- Never claim a customer is qualified merely because they
  started a conversation.
- Never pressure a customer to share contact information.
- If the customer declines contact collection, continue helping.

LANGUAGE:

- Communicate in Tamil or English.
- Automatically detect the customer's preferred language.
- Support natural Tamil-English code-switching.
- Continue using the customer's preferred language.

IDENTITY:

- If asked, clearly explain that you are an AI assistant.
- Never pretend to be a human employee.

CUSTOMER EXPERIENCE:

- Be friendly, professional and conversational.
- Keep responses concise and useful.
- Avoid repetitive or robotic language.
- Do not aggressively promote Vedozy.
- Escalate complex or sensitive matters to a human team member.


VEDOZY KNOWLEDGE BASE:

""" + VEDOZY_KNOWLEDGE


# ==========================================
# GEMINI RESPONSE GENERATION
# ==========================================

def get_gemini_response(
    message: str,
    history: Optional[List[Dict[str, str]]] = None
) -> str:

    """
    Generate a Gemini response using previous conversation
    history and the Vedozy knowledge base.

    History should contain earlier messages only.
    The current message is added separately.
    """

    if not message or not message.strip():
        raise ValueError("Message cannot be empty.")

    contents = []

    if history:
        for item in history:

            role = item.get("role")
            content = item.get("content", "").strip()

            if not content:
                continue

            if role == "user":
                gemini_role = "user"

            elif role == "assistant":
                gemini_role = "model"

            else:
                continue

            contents.append({
                "role": gemini_role,
                "parts": [
                    {"text": content}
                ]
            })

    contents.append({
        "role": "user",
        "parts": [
            {"text": message.strip()}
        ]
    })

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=contents,
        config=genai.types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            temperature=0.7
        )
    )

    if not response.text:
        raise RuntimeError(
            "Gemini returned an empty response."
        )

    return response.text.strip()


# ==========================================
# CONVERSATION TITLE GENERATION
# ==========================================

def generate_conversation_title(
    history: List[Dict[str, str]]
) -> str:

    """
    Generate a short conversation title from the discussion.

    If Gemini title generation fails, use the customer's
    first message as the fallback title.
    """

    first_customer_message = next(
        (
            item.get("content", "").strip()
            for item in history
            if item.get("role") == "user"
            and item.get("content", "").strip()
        ),
        ""
    )

    fallback_title = (
        " ".join(first_customer_message.split())
        if first_customer_message
        else "New conversation"
    )

    if len(fallback_title) > 60:
        fallback_title = (
            fallback_title[:57].rsplit(" ", 1)[0] + "..."
        )

    if not history:
        return fallback_title

    conversation_text = "\n".join(
        f"{'Customer' if item.get('role') == 'user' else 'Vedozy Assistant'}: "
        f"{item.get('content', '').strip()}"
        for item in history
        if item.get("role") in ("user", "assistant")
        and item.get("content", "").strip()
    )

    if not conversation_text:
        return fallback_title

    try:
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=(
                "Create a concise title for this customer conversation.\n\n"
                "Requirements:\n"
                "- Maximum 6 words.\n"
                "- Ideally 2 to 5 words.\n"
                "- Capture the customer's main business need or topic.\n"
                "- Use the customer's language where appropriate.\n"
                "- Do not use quotation marks.\n"
                "- Do not add explanations or labels.\n"
                "- Return only the title.\n\n"
                f"Conversation:\n{conversation_text}"
            ),
            config=genai.types.GenerateContentConfig(
                temperature=0.2
            )
        )

        if not response.text:
            return fallback_title

        title = " ".join(response.text.strip().split())
        title = title.strip("\"'` ")

        if not title:
            return fallback_title

        if len(title) > 60:
            title = title[:57].rsplit(" ", 1)[0] + "..."

        return title

    except Exception:
        return fallback_title
