
import logging

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from backend.gemini_agent import (
    get_gemini_response,
    generate_conversation_title
)
from backend.conversation import conversation_manager
from backend.database.leads_sheets_adapter import GoogleSheetsLeadStore
from backend.qualification_manager import qualification_manager
from backend.consent_manager import ConsentManager


# ==========================================
# LOGGING CONFIGURATION
# ==========================================

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ==========================================
# FASTAPI APPLICATION
# ==========================================

app = FastAPI(
    title="Vedozy Voice Agent",
    description="AI-powered customer engagement and business qualification platform",
    version="1.6.0"
)


# ==========================================
# CORS CONFIGURATION
# ==========================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
        "https://vedozy.com"
        "https://www.vedozy.com"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==========================================
# DATABASE STORES
# ==========================================

lead_store = GoogleSheetsLeadStore()

consent_manager = ConsentManager(
    qualification_manager.store
)


# ==========================================
# REQUEST MODELS
# ==========================================

class ChatStartRequest(BaseModel):
    phone: str = Field(
        min_length=10,
        max_length=10,
        pattern=r"^[6-9]\d{9}$"
    )

    message: str = Field(
        min_length=1,
        max_length=10000
    )

    phone_consent: bool = False
    whatsapp_consent: bool = False


class ChatRequest(BaseModel):
    message: str = Field(
        min_length=1,
        max_length=10000
    )

    conversation_id: str | None = None


class ChatResponse(BaseModel):
    conversation_id: str
    title: str
    user_message: str
    agent_response: str
    status: str


class LeadCreateRequest(BaseModel):
    name: str = Field(
        min_length=1,
        max_length=200
    )

    phone: str = Field(
        default="",
        max_length=30
    )

    company: str = Field(
        default="",
        max_length=200
    )

    industry: str = Field(
        default="",
        max_length=100
    )

    lead_source: str = Field(
        default="",
        max_length=100
    )

    status: str = Field(
        default="New",
        max_length=50
    )

    notes: str = Field(
        default="",
        max_length=2000
    )

    conversation_id: str = Field(
        default="",
        max_length=100
    )


class LeadUpdateRequest(BaseModel):
    name: str | None = Field(
        default=None,
        max_length=200
    )

    phone: str | None = Field(
        default=None,
        max_length=30
    )

    company: str | None = Field(
        default=None,
        max_length=200
    )

    industry: str | None = Field(
        default=None,
        max_length=100
    )

    lead_source: str | None = Field(
        default=None,
        max_length=100
    )

    status: str | None = Field(
        default=None,
        max_length=50
    )

    notes: str | None = Field(
        default=None,
        max_length=2000
    )


# ==========================================
# CONVERSATION TITLE MANAGEMENT
# ==========================================

def get_fallback_conversation_title(history):

    first_customer_message = next(
        (
            item.get("content", "").strip()
            for item in history
            if item.get("role") == "user"
            and item.get("content", "").strip()
        ),
        ""
    )

    if not first_customer_message:
        return "New conversation"

    title = " ".join(
        first_customer_message.split()
    )

    if len(title) > 60:
        title = title[:57].rsplit(" ", 1)[0] + "..."

    return title


def create_conversation_title(
    conversation_id: str,
    history: list[dict]
) -> str:

    fallback_title = get_fallback_conversation_title(history)

    try:

        title = generate_conversation_title(history)

        if not title or not title.strip():
            title = fallback_title

        title = " ".join(title.strip().split())

        conversation_manager.store.update_conversation_title(
            conversation_id,
            title
        )

        logger.info(
            "Conversation title generated and saved: %s",
            conversation_id
        )

        return title

    except Exception:

        logger.exception(
            "Conversation title generation or saving failed: %s",
            conversation_id
        )

        try:

            conversation_manager.store.update_conversation_title(
                conversation_id,
                fallback_title
            )

            logger.info(
                "Fallback conversation title saved: %s",
                conversation_id
            )

        except Exception:

            logger.exception(
                "Unable to save fallback conversation title: %s",
                conversation_id
            )

        return fallback_title


def get_conversation_title(conversation_id: str) -> str:

    conversation = conversation_manager.get_conversation(
        conversation_id
    )

    if conversation:

        saved_title = str(
            conversation.get("title") or ""
        ).strip()

        if saved_title:
            return saved_title

        history = conversation.get("messages", [])

        return get_fallback_conversation_title(history)

    return "New conversation"


# ==========================================
# AUTOMATIC LEAD CREATION
# ==========================================

def create_lead_if_qualified(conversation_id: str):

    qualification = qualification_manager.get_qualification(
        conversation_id
    )

    if not qualification:

        logger.info(
            "No qualification record found: %s",
            conversation_id
        )

        return None

    name = str(
        qualification.get("name") or ""
    ).strip()

    company = str(
        qualification.get("company") or ""
    ).strip()

    industry = str(
        qualification.get("industry") or ""
    ).strip()

    phone = str(
        qualification.get("phone") or ""
    ).strip()

    business_challenges = str(
        qualification.get("business_challenges") or ""
    ).strip()

    if not name or not company or not business_challenges:

        logger.info(
            "Lead criteria not yet met: %s",
            conversation_id
        )

        return None

    existing_lead = lead_store.get_lead_by_conversation_id(
        conversation_id
    )

    if existing_lead:

        logger.info(
            "Lead already exists for conversation: %s",
            conversation_id
        )

        return existing_lead

    notes_parts = [
        f"Business challenge/requirement: {business_challenges}"
    ]

    optional_fields = {
        "Products or services": qualification.get("products"),
        "Target customers": qualification.get("target_customers"),
        "Current acquisition methods": qualification.get(
            "current_acquisition_methods"
        ),
        "Desired outcomes": qualification.get("desired_outcomes"),
        "Recommended services": qualification.get(
            "recommended_services"
        ),
    }

    for label, value in optional_fields.items():

        if value and str(value).strip():

            notes_parts.append(
                f"{label}: {str(value).strip()}"
            )

    lead = lead_store.create_lead(
        name=name,
        phone=phone,
        company=company,
        industry=industry,
        lead_source="Website Chat",
        status="Qualified",
        notes="\n".join(notes_parts),
        conversation_id=conversation_id
    )

    logger.info(
        "Qualified lead created for conversation: %s",
        conversation_id
    )

    return lead


# ==========================================
# HOME ENDPOINT
# ==========================================

@app.get("/")
def home():

    return {
        "status": "running",
        "message": "Vedozy AI backend is online"
    }


# ==========================================
# HEALTH ENDPOINT
# ==========================================

@app.get("/health")
def health():

    return {
        "status": "healthy"
    }


# ==========================================
# CONVERSATION MANAGEMENT
# ==========================================

@app.post("/conversations")
def create_conversation():

    conversation_id = conversation_manager.create_conversation()

    return {
        "conversation_id": conversation_id,
        "title": "New conversation",
        "status": "created"
    }


@app.get("/conversations/{conversation_id}")
def get_conversation(conversation_id: str):

    try:

        conversation = conversation_manager.get_conversation(
            conversation_id
        )

        if conversation is None:

            raise HTTPException(
                status_code=404,
                detail="Conversation not found."
            )

        if not conversation.get("title"):

            conversation["title"] = get_fallback_conversation_title(
                conversation.get("messages", [])
            )

        return conversation

    except HTTPException:
        raise

    except ValueError:

        raise HTTPException(
            status_code=404,
            detail="Conversation not found."
        )


@app.delete("/conversations/{conversation_id}")
def delete_conversation(conversation_id: str):

    deleted = conversation_manager.delete_conversation(
        conversation_id
    )

    if not deleted:

        raise HTTPException(
            status_code=404,
            detail="Conversation not found."
        )

    return {
        "status": "deleted"
    }


# ==========================================
# CUSTOMER CONVERSATION LOOKUP
# ==========================================

@app.get("/customers/{phone}/conversations")
def get_customer_conversations(phone: str):

    try:

        normalized_phone = conversation_manager.store.normalize_phone(
            phone
        )

        if len(normalized_phone) != 10:

            raise HTTPException(
                status_code=400,
                detail="Please provide a valid 10-digit mobile number."
            )

        conversations = conversation_manager.get_conversations_by_phone(
            normalized_phone
        )

        return {
            "status": "success",
            "phone": normalized_phone,
            "total": len(conversations),
            "conversations": conversations
        }

    except HTTPException:
        raise

    except Exception:

        logger.exception(
            "Customer conversation lookup failed"
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve customer conversations."
        )


# ==========================================
# CHAT ENDPOINT
# ==========================================

@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):

    try:

        # 1. GET OR CREATE CONVERSATION

        conversation_id = request.conversation_id

        if conversation_id:

            if not conversation_manager.conversation_exists(
                conversation_id
            ):

                raise HTTPException(
                    status_code=404,
                    detail="Conversation not found. Create a new conversation first."
                )

        else:

            conversation_id = conversation_manager.create_conversation()

        # 2. RETRIEVE PREVIOUS HISTORY

        history = conversation_manager.get_history(
            conversation_id
        )

        is_first_exchange = len(history) == 0

        # 3. PROCESS CUSTOMER CONSENT

        try:

            consent_history = history + [
                {
                    "role": "user",
                    "content": request.message
                }
            ]

            consent_manager.process_consent(
                conversation_id,
                consent_history
            )

            logger.info(
                "Consent processing completed: %s",
                conversation_id
            )

        except Exception:

            logger.exception(
                "Consent processing failed: %s",
                conversation_id
            )

        # 4. GENERATE GEMINI RESPONSE

        agent_response = get_gemini_response(
            request.message,
            history
        )

        # 5. SAVE CUSTOMER MESSAGE

        conversation_manager.add_message(
            conversation_id,
            "user",
            request.message
        )

        # 6. SAVE ASSISTANT RESPONSE

        conversation_manager.add_message(
            conversation_id,
            "assistant",
            agent_response
        )

        # 7. GENERATE AND SAVE CONVERSATION TITLE

        if is_first_exchange:

            updated_history = conversation_manager.get_history(
                conversation_id
            )

            create_conversation_title(
                conversation_id,
                updated_history
            )

        # 8. GET CONVERSATION TITLE

        title = get_conversation_title(
            conversation_id
        )

        # 9. SYNCHRONISE QUALIFICATION

        try:

            updated_history = conversation_manager.get_history(
                conversation_id
            )

            qualification_manager.sync_qualification(
                conversation_id,
                updated_history
            )

            logger.info(
                "Qualification synchronised: %s",
                conversation_id
            )

        except Exception:

            logger.exception(
                "Qualification synchronisation failed: %s",
                conversation_id
            )

        # 10. AUTOMATIC LEAD CREATION

        try:

            lead = create_lead_if_qualified(
                conversation_id
            )

            if lead:

                logger.info(
                    "Lead available for conversation: %s",
                    conversation_id
                )

        except Exception:

            logger.exception(
                "Automatic lead creation failed: %s",
                conversation_id
            )

        # 11. RETURN RESPONSE

        return ChatResponse(
            conversation_id=conversation_id,
            title=title,
            user_message=request.message,
            agent_response=agent_response,
            status="success"
        )

    except HTTPException:
        raise

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:

        logger.exception(
            "Chat processing failed"
        )

        raise HTTPException(
            status_code=502,
            detail="Unable to process your message. Please try again."
        )


# ==========================================
# START CHAT
# SAVE PRE-CHAT INFORMATION
# AND PROCESS FIRST MESSAGE
# ==========================================

@app.post("/chat/start")
def start_chat(request: ChatStartRequest):

    try:

        # 1. CREATE CONVERSATION AND SAVE CUSTOMER PHONE

        conversation_id = conversation_manager.create_conversation(
            customer_phone=request.phone
        )

        # 2. CREATE QUALIFICATION RECORD

        qualification_store = qualification_manager.store

        existing = qualification_store.get_qualification(
            conversation_id
        )

        if existing is None:

            qualification_store.create_qualification(
                conversation_id
            )

        # 3. SAVE MOBILE NUMBER AND CONSENT PREFERENCES

        qualification_store.update_qualification(
            conversation_id,
            {
                "phone": request.phone,
                "phone_consent": (
                    "Granted"
                    if request.phone_consent
                    else "Pending"
                ),
                "whatsapp_consent": (
                    "Granted"
                    if request.whatsapp_consent
                    else "Pending"
                ),
            }
        )

        # 4. PROCESS THE CUSTOMER'S FIRST MESSAGE

        chat_response = chat(
            ChatRequest(
                message=request.message,
                conversation_id=conversation_id
            )
        )

        logger.info(
            "Chat started successfully: %s",
            conversation_id
        )

        # 5. RETURN INITIAL AGENT RESPONSE

        return {
            "status": "success",
            "conversation_id": conversation_id,
            "title": chat_response.title,
            "user_message": chat_response.user_message,
            "agent_response": chat_response.agent_response,
            "message": "Chat session started successfully"
        }

    except HTTPException:
        raise

    except Exception:

        logger.exception(
            "Unable to start chat"
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to start chat. Please try again."
        )


# ==========================================
# LEAD MANAGEMENT
# ==========================================

@app.post("/leads")
def create_lead(request: LeadCreateRequest):

    try:

        lead = lead_store.create_lead(
            name=request.name,
            phone=request.phone,
            company=request.company,
            industry=request.industry,
            lead_source=request.lead_source,
            status=request.status,
            notes=request.notes,
            conversation_id=request.conversation_id
        )

        return {
            "status": "success",
            "message": "Lead created successfully",
            "lead": lead
        }

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:

        logger.exception(
            "Lead creation failed"
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to create lead."
        )


@app.get("/leads")
def list_leads():

    try:

        leads = lead_store.list_leads()

        return {
            "status": "success",
            "total": len(leads),
            "leads": leads
        }

    except Exception:

        logger.exception(
            "Lead listing failed"
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve leads."
        )


@app.get("/leads/{lead_id}")
def get_lead(lead_id: str):

    try:

        lead = lead_store.get_lead(lead_id)

        if lead is None:

            raise HTTPException(
                status_code=404,
                detail="Lead not found."
            )

        return {
            "status": "success",
            "lead": lead
        }

    except HTTPException:
        raise

    except Exception:

        logger.exception(
            "Lead retrieval failed"
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve lead."
        )


@app.patch("/leads/{lead_id}")
def update_lead(
    lead_id: str,
    request: LeadUpdateRequest
):

    try:

        updates = request.model_dump(
            exclude_unset=True
        )

        if not updates:

            raise HTTPException(
                status_code=400,
                detail="No updates provided."
            )

        if any(value is None for value in updates.values()):

            raise HTTPException(
                status_code=400,
                detail="Lead fields cannot be updated to null."
            )

        updated = lead_store.update_lead(
            lead_id,
            updates
        )

        if not updated:

            raise HTTPException(
                status_code=404,
                detail="Lead not found."
            )

        return {
            "status": "success",
            "message": "Lead updated successfully",
            "lead_id": lead_id,
            "updated_fields": list(updates.keys())
        }

    except HTTPException:
        raise

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:

        logger.exception(
            "Lead update failed"
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to update lead."
        )
