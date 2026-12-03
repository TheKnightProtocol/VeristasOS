"""
VeristasOS Structured Data Schemas & Models
"""

from __future__ import annotations

from typing import Any, List, Optional
from pydantic import BaseModel, Field


class UnifiedAnalyzeRequest(BaseModel):
    """Request payload for unified truth intelligence analysis."""

    text: str = Field(
        ...,
        min_length=1,
        max_length=50000,
        description="Article or claim text content to analyze.",
    )
    source_url: Optional[str] = Field(None, description="Optional source URL.")
    source_name: Optional[str] = Field(None, description="Optional publisher or source name.")
    author: Optional[str] = Field(None, description="Optional author name.")
    publication_date: Optional[str] = Field(None, description="Optional publication date.")


class SimpleTextRequest(BaseModel):
    """Simple text request for AI analysis."""

    text: str = Field(
        ...,
        min_length=1,
        max_length=50000,
        description="Text content for AI interpretation.",
    )


class SemanticSearchRequest(BaseModel):
    """Request payload for semantic evidence search."""

    query: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="Claim or topic search query.",
    )
    top_k: Optional[int] = Field(None, description="Legacy top_k filter.")
    limit: int = Field(20, ge=1, le=100, description="Max items per page.")
    offset: int = Field(0, ge=0, description="Pagination offset index.")
    category: Optional[str] = Field(None, description="Optional category filter.")
    sort_by: str = Field("relevance", description="Sort criteria: relevance | newest | reliability")


class InvestigationRequest(BaseModel):
    """Master request payload for full truth-intelligence investigation."""

    text: str = Field(
        ...,
        min_length=1,
        max_length=50000,
        description="Article or text body to investigate.",
    )
    source_url: Optional[str] = Field(None, description="Optional source URL.")
    source_name: Optional[str] = Field(None, description="Optional source name.")
    author: Optional[str] = Field(None, description="Optional author name.")
    publication_date: Optional[str] = Field(None, description="Optional publication date.")


class AuthenticitySignal(BaseModel):
    """Signal item for media authenticity evaluation."""

    name: str
    status: str  # VERIFIED SIGNAL | SUSPICIOUS SIGNAL | INCONCLUSIVE | NOT AVAILABLE
    detail: str


class MediaAuthenticityResponse(BaseModel):
    """Structured media authenticity evaluation response model."""

    available: bool
    assessment: str  # LIKELY AUTHENTIC | SUSPICIOUS | INCONCLUSIVE
    score: int
    confidence: int
    signals: list[AuthenticitySignal]
    limitations: str
    model: str


class EvidenceItem(BaseModel):
    """Individual evidence record model."""

    id: str
    title: str
    text: str
    source: str
    source_url: Optional[str] = None
    publication_date: Optional[str] = None
    category: str = "general"
    reliability_score: float = 80.0
    evidence_type: str = "DEMO EVIDENCE"


class EvidenceMatch(BaseModel):
    """Matched evidence entry with similarity score and relationship classification."""

    evidence: EvidenceItem
    similarity_score: float
    relationship: str  # SUPPORTING | CONTRADICTING | RELATED | INSUFFICIENT
    explanation: str


class GraphNode(BaseModel):
    """Node representation in investigation relationship graph."""

    id: str
    label: str
    type: str  # Article | Claim | Source | Author | Evidence | Media
    properties: dict[str, Any] = Field(default_factory=dict)


class GraphEdge(BaseModel):
    """Edge representation in investigation relationship graph."""

    source: str
    target: str
    relationship: str  # CONTAINS | PUBLISHED_BY | WRITTEN_BY | SUPPORTS | CONTRADICTING | REFERENCES | SIMILAR_TO | MATCHES
    weight: float = 1.0


class InvestigationGraph(BaseModel):
    """Complete investigation evidence graph representation."""

    nodes: list[GraphNode]
    edges: list[GraphEdge]


# ============================================================
# VERISTASOS CHAT ARCHITECTURE SCHEMAS
# ============================================================

class ChatApiRequest(BaseModel):
    """Request model for POST /api/chat."""

    message: str = Field(..., min_length=1, max_length=10000, description="User message text.")
    conversation_id: Optional[str] = Field(None, description="Optional conversation identifier for context continuation.")
    user_name: Optional[str] = Field("User", description="User profile display name.")
    user_mode: Optional[str] = Field("Adult", description="User mode: Adult or Senior.")
    language: Optional[str] = Field("English", description="User preferred language (e.g. Hindi, Bengali, Tamil, etc.).")


class ChatApiResponse(BaseModel):
    """Structured response model for POST /api/chat."""

    message: str = Field(..., description="AI Saathi natural response text.")
    conversation_id: str = Field(..., description="Active conversation session ID.")
    intent: str = Field("GENERAL_ASSISTANCE", description="Detected user intent classification.")
    risk_level: str = Field("LOW", description="Risk level evaluation: LOW | MEDIUM | HIGH.")
    action: str = Field("RESPOND", description="Action gate decision: RESPOND | AUTO_ACT | ASK_CONFIRMATION | BLOCK.")
    requires_confirmation: bool = Field(False, description="True if action requires explicit user confirmation.")
    reasons: List[str] = Field(default_factory=list, description="Reasoning and risk breakdown list.")
    suggested_action: Optional[str] = Field(None, description="Optional recommended action or guidance.")
    tool_requested: Optional[dict[str, Any]] = Field(None, description="Proposed tool invocation object if applicable.")
    provider: Optional[str] = Field("Local Engine", description="AI provider used to generate response.")
    system1: Optional[dict[str, Any]] = Field(None, description="System 1 (Laya) non-autoregressive triage evaluation.")
    architecture: Optional[str] = Field("Hybrid System 1 (Laya) + System 2 (Gemini)", description="Decision architecture.")


class ActionConfirmationRequest(BaseModel):
    """Request model to confirm or decline an ASK_CONFIRMATION action."""

    conversation_id: str = Field(..., description="Active conversation session ID.")
    user_approved: bool = Field(..., description="User decision: true to execute, false to cancel.")
    action_type: str = Field(..., description="Action name to execute or decline.")
    action_details: Optional[dict[str, Any]] = Field(default_factory=dict, description="Action parameters.")


# ============================================================
# MOBILE PHONE SECURITY & REAL INTEGRATION SCHEMAS
# ============================================================

class GmailConnectRequest(BaseModel):
    """Payload to connect real Gmail via IMAP with App Password."""

    email_address: str = Field(..., description="Gmail address (e.g. user@gmail.com).")
    app_password: str = Field(..., description="Google App Password (16-char code) or token.")


class LinkCheckRequest(BaseModel):
    """Payload to inspect a link clicked anywhere on the device."""

    url: str = Field(..., min_length=1, max_length=2000, description="URL clicked by the user.")
    source_app: Optional[str] = Field("WhatsApp", description="App where link was clicked (WhatsApp, Telegram, Chrome, SMS).")
    user_name: Optional[str] = Field("User", description="Display name of device user.")


class DownloadInspectRequest(BaseModel):
    """Payload to inspect a file/APK downloaded from outside Google Play Store."""

    file_name: str = Field(..., description="Name of downloaded file (e.g. update.apk).")
    source_url: str = Field(..., description="Download origin URL.")
    source_type: Optional[str] = Field("OUTER_SOURCE", description="Source type: PLAY_STORE or OUTER_SOURCE.")
    file_size_bytes: Optional[int] = Field(0, description="File size in bytes.")
    file_hash: Optional[str] = Field(None, description="SHA256 hash if available.")
    permissions_requested: Optional[List[str]] = Field(default_factory=list, description="Android permissions requested by package.")


class DeviceMessageItem(BaseModel):
    """Single phone message / SMS item."""

    sender: str = Field(..., description="Sender ID or phone number (e.g. +919876543210 or VK-SBIINB).")
    body: str = Field(..., description="Message text content.")
    timestamp: Optional[str] = Field(None, description="Message timestamp.")
    app: Optional[str] = Field("SMS", description="App: SMS, WhatsApp, Telegram, etc.")
    device_id: Optional[str] = Field(None, description="Unique device ID.")


class DeviceMessagesSyncRequest(BaseModel):
    """Payload to batch sync messages from device."""

    messages: List[DeviceMessageItem] = Field(..., description="List of messages from device.")
    user_name: Optional[str] = Field("User", description="User name.")
    device_id: Optional[str] = Field(None, description="Unique device identifier / hardware ID.")


class DeviceEmailCheckRequest(BaseModel):
    """Payload to check an email intercepted from device notification."""

    sender: str = Field(..., description="Email sender address or display name.")
    subject: Optional[str] = Field("", description="Email subject.")
    preview: Optional[str] = Field("", description="Email body snippet or preview.")
    source: Optional[str] = Field("Gmail Notification", description="Source of notification.")
    user_name: Optional[str] = Field("User", description="User name.")


