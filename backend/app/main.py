import logging
import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Optional

# Ensure backend directory is in sys.path for direct execution
backend_dir = Path(__file__).resolve().parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from app.services.env_loader import load_project_env

# Ensure .env is loaded before initializing components
load_project_env()

from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.services.text_analyzer import analyze_text
from app.services.ai_analyzer import analyze_with_ai
from app.services.claim_analyzer import extract_claims
from app.services.provenance import analyze_provenance
from app.services.risk_engine import calculate_risk
from app.services.image_analyzer import analyze_image_bytes, analyze_text_image_consistency
from app.services.verification_engine import run_dual_layer_verification
from app.services.trust_lens_engine import analyze_trust_lens
from app.services.scam_dna import generate_scam_dna
from app.services.bharat_language_engine import analyze_bharat_language
from app.services.trust_firewall import TrustFirewall
from app.services.saathi_agent import AISaathiAgent
from app.services.email_service import EmailService
from app.services.policy_engine import UserPolicyEngine
from app.services.gemini_service import gemini_service_instance
from app.services.link_service import link_service_instance
from app.services.download_service import DownloadInspectorService
from app.services.message_scanner_service import MessageScannerService
from app.models.schemas import (
    UnifiedAnalyzeRequest,
    SimpleTextRequest,
    SemanticSearchRequest,
    InvestigationRequest,
    ChatApiRequest,
    ChatApiResponse,
    ActionConfirmationRequest,
    GmailConnectRequest,
    LinkCheckRequest,
    DownloadInspectRequest,
    DeviceMessageItem,
    DeviceMessagesSyncRequest,
    DeviceEmailCheckRequest,
)
from app.services.action_router import action_router_instance
from app.services.memory_service import memory_service_instance
from app.services.laya_service import laya_service_instance
from app.services.mongodb_service import mongodb_service_instance

from app.services.semantic_search import search_engine
from app.services.investigation_engine import run_full_investigation, generate_investigation_graph



# ============================================================
# VERISTASOS APPLICATION CONFIGURATION
# ============================================================

APP_NAME = "VeristasOS"
APP_VERSION = "1.0.0"

PROJECT_ROOT = Path(__file__).resolve().parents[2]
FRONTEND_INDEX = PROJECT_ROOT / "frontend" / "index.html"

logger = logging.getLogger("veristasos.main")


# ============================================================
# LIFESPAN MANAGEMENT
# ============================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    print()
    print("=" * 60)
    print("VERISTASOS — DIGITAL TRUST & SAFETY LAYER")
    print("Your truth. Your data. Your device.")
    print("=" * 60)
    print(f"Version : {APP_VERSION}")
    print("Backend : ONLINE")

    if FRONTEND_INDEX.exists():
        print("Frontend: AVAILABLE")
    else:
        print("Frontend: NOT FOUND")

    try:
        gem_status = gemini_service_instance.get_status()
        if gem_status["configured"]:
            print(f"Gemini AI (System 2): ONLINE ({gem_status['status_label']})")
        else:
            print("Gemini AI (System 2): NOT CONFIGURED (Provide GEMINI_API_KEY_PRIMARY & SECONDARY in .env)")
    except Exception:
        print("Gemini AI (System 2): STATUS CHECK FAILED")

    try:
        laya_status = laya_service_instance.get_status()
        if laya_status["available"]:
            print(f"Laya Engine (System 1): ONLINE ({laya_status['status_label']})")
        else:
            print(f"Laya Engine (System 1): READY ({laya_status['status_label']})")
    except Exception:
        print("Laya Engine (System 1): STATUS CHECK FAILED")

    try:
        from app.ai.router import LocalAIRouter
        router = LocalAIRouter()
        if router.is_available():
            print("Local AI: CONNECTED (Qwen2.5-3B llama.cpp)")
        else:
            print("Local AI: OFFLINE (http://127.0.0.1:8080 unreachable)")
    except Exception:
        print("Local AI: OFFLINE")

    print("=" * 60)
    print()
    yield


# ============================================================
# FASTAPI APPLICATION
# ============================================================

app = FastAPI(
    title=APP_NAME,
    version=APP_VERSION,
    description=(
        "VeristasOS — AI-Powered Digital Trust & Safety Layer. "
        "Your truth. Your data. Your device."
    ),
    lifespan=lifespan,
)


# ============================================================
# CORS
# ============================================================

raw_origins = os.getenv("ALLOWED_ORIGINS", "*")
allowed_origins = [o.strip() for o in raw_origins.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins if allowed_origins else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

frontend_dir = PROJECT_ROOT / "frontend"
if frontend_dir.exists():
    app.mount("/frontend", StaticFiles(directory=frontend_dir), name="frontend")



# ============================================================
# REQUEST MODELS
# ============================================================

class UnifiedAnalyzeRequest(BaseModel):
    """Request model for unified truth & privacy analysis."""

    text: str = Field(
        ...,
        min_length=1,
        max_length=50000,
        description="Text content to analyze.",
    )
    source_url: Optional[str] = Field(None, description="Optional source URL.")
    source_name: Optional[str] = Field(None, description="Optional source name/publisher.")
    author: Optional[str] = Field(None, description="Optional author name.")
    publication_date: Optional[str] = Field(None, description="Optional publication date.")


class SimpleTextRequest(BaseModel):
    """Simple text request model for AI & verification analysis."""

    text: str = Field(
        ...,
        min_length=1,
        max_length=50000,
        description="Text content for analysis.",
    )


# ============================================================
# HELPER FOR UNIFIED ANALYSIS
# ============================================================

def run_unified_analysis(request: UnifiedAnalyzeRequest) -> dict[str, Any]:
    """Execute full VeristasOS Digital Trust & Safety analysis pipeline."""
    text = request.text.strip()
    linguistic = analyze_text(text)
    claims = extract_claims(text)

    provenance = analyze_provenance(
        source_url=request.source_url,
        source_name=request.source_name,
        author=request.author,
        publication_date=request.publication_date,
    )

    ai_result = analyze_with_ai(text, linguistic)

    risk_output = calculate_risk(
        text_analysis=linguistic,
        claims=claims,
        provenance=provenance,
        ai_analysis=ai_result,
    )

    verification = run_dual_layer_verification(
        text=text,
        source_url=request.source_url,
        source_name=request.source_name,
        author=request.author,
        publication_date=request.publication_date,
    )

    trust_lens = analyze_trust_lens(
        text=text,
        source_url=request.source_url,
        source_name=request.source_name,
    )

    return {
        "status": "success",
        "service": APP_NAME,
        "version": APP_VERSION,
        "trust_lens": trust_lens,
        "verification": verification,
        "analysis": {
            "overall_risk_score": risk_output["overall_risk_score"],
            "classification": risk_output["classification"],
            "confidence": risk_output["confidence"],
            "sensationalism_score": linguistic["sensationalism_score"],
            "linguistic_analysis": linguistic,
            "claims": claims,
            "risk_factors": risk_output["risk_factors"],
            "indicators": risk_output["indicators"],
            "ai_analysis": ai_result,
            "provenance": provenance,
            "recommendations": risk_output["recommendations"],
            "disclaimer": risk_output["disclaimer"],
        },
    }


# ============================================================
# ENDPOINTS
# ============================================================

@app.get("/", include_in_schema=False)
def root():
    """Serve the VeristasOS frontend."""
    if FRONTEND_INDEX.exists():
        return FileResponse(FRONTEND_INDEX, media_type="text/html")

    return {
        "name": APP_NAME,
        "version": APP_VERSION,
        "status": "running",
        "message": "VeristasOS backend is running.",
    }


NO_CACHE_HEADERS = {
    "Cache-Control": "no-cache, no-store, must-revalidate",
    "Pragma": "no-cache",
    "Expires": "0",
}


@app.get("/index.html", include_in_schema=False)
def serve_index_html():
    if FRONTEND_INDEX.exists():
        return FileResponse(FRONTEND_INDEX, media_type="text/html", headers=NO_CACHE_HEADERS)
    raise HTTPException(status_code=404, detail="Index HTML not found")


@app.get("/app.js", include_in_schema=False)
def serve_app_js():
    app_js_path = PROJECT_ROOT / "frontend" / "app.js"
    if app_js_path.exists():
        return FileResponse(app_js_path, media_type="application/javascript", headers=NO_CACHE_HEADERS)
    raise HTTPException(status_code=404, detail="app.js not found")


@app.get("/i18n.js", include_in_schema=False)
def serve_i18n_js():
    i18n_js_path = PROJECT_ROOT / "frontend" / "i18n.js"
    if i18n_js_path.exists():
        return FileResponse(i18n_js_path, media_type="application/javascript", headers=NO_CACHE_HEADERS)
    raise HTTPException(status_code=404, detail="i18n.js not found")


@app.get("/style.css", include_in_schema=False)
def serve_style_css():
    style_css_path = PROJECT_ROOT / "frontend" / "style.css"
    if style_css_path.exists():
        return FileResponse(style_css_path, media_type="text/css", headers=NO_CACHE_HEADERS)
    raise HTTPException(status_code=404, detail="style.css not found")


@app.get("/manifest.json", include_in_schema=False)
def serve_manifest_json():
    manifest_path = PROJECT_ROOT / "frontend" / "manifest.json"
    if manifest_path.exists():
        return FileResponse(manifest_path, media_type="application/manifest+json", headers=NO_CACHE_HEADERS)
    raise HTTPException(status_code=404, detail="manifest.json not found")


@app.api_route("/download/VeristasOS_Mobile_Guard.apk", methods=["GET", "HEAD"], include_in_schema=False)
@app.api_route("/download/apk", methods=["GET", "HEAD"], include_in_schema=False)
def download_mobile_apk():
    """Serves the compiled native Android companion APK."""
    apk_candidates = [
        PROJECT_ROOT / "frontend" / "download" / "VeristasOS_Mobile_Guard.apk",
        PROJECT_ROOT / "android" / "build_out" / "VeristasOS_Mobile_Guard.apk",
        PROJECT_ROOT / "android" / "app" / "build" / "outputs" / "apk" / "debug" / "app-debug.apk"
    ]
    for apk_path in apk_candidates:
        if apk_path.exists():
            return FileResponse(
                apk_path,
                media_type="application/vnd.android.package-archive",
                filename="VeristasOS_Mobile_Guard.apk",
                headers={
                    "Content-Disposition": "attachment; filename=VeristasOS_Mobile_Guard.apk",
                    "Content-Type": "application/vnd.android.package-archive"
                }
            )
    raise HTTPException(status_code=404, detail="APK build not found")


@app.get("/sw.js", include_in_schema=False)
def serve_sw():
    path = PROJECT_ROOT / "frontend" / "sw.js"
    if path.exists():
        return FileResponse(path, media_type="application/javascript")
    raise HTTPException(status_code=404, detail="sw.js not found")


@app.get("/icons/{filename}", include_in_schema=False)
def serve_icon(filename: str):
    icon_path = PROJECT_ROOT / "frontend" / "icons" / filename
    if icon_path.exists():
        return FileResponse(icon_path, media_type="image/png")
    raise HTTPException(status_code=404, detail="Icon not found")



@app.get("/health")
def health():
    """System health check endpoint."""
    return {
        "status": "ok",
        "service": APP_NAME,
        "version": APP_VERSION,
        "environment": os.getenv("ENVIRONMENT", "production"),
    }


@app.get("/api/version")
def api_version():
    """Return application version information."""
    return {
        "service": APP_NAME,
        "version": APP_VERSION,
        "status": "healthy",
    }


@app.get("/api")
def api_info():
    """API description and capability summary."""
    return {
        "name": APP_NAME,
        "version": APP_VERSION,
        "status": "running",
        "architecture": "VeristasOS AI-Powered Digital Trust & Safety Layer",
        "tagline": "Your truth. Your data. Your device.",
        "capabilities": [
            "Trust Lens (WHY → RISK → ACTION decision framework)",
            "Digital Trust Graph (Multi-signal node/edge graph)",
            "Scam DNA Engine (5-part attack vector fingerprinting)",
            "Bharat Language Safety Engine (Hinglish/English code-mixed intent detection)",
            "Privacy Shield (Aadhaar/PAN/UPI/OTP Scanner & Data Masking)",
            "Content Trust Engine & Sensationalism Highlighter",
            "Media Forensics & Deepfake Lens",
            "Local-First AI Architecture Integration",
        ],
        "endpoints": {
            "root": "/",
            "health": "/health",
            "api_version": "/api/version",
            "api_info": "/api",
            "api_status": "/api/status",
            "ai_status": "/api/ai/status",
            "trust_lens": "/api/trust-lens",
            "scam_dna": "/api/scam-dna",
            "bharat_safety": "/api/bharat-safety",
            "verify": "/api/verify",
            "forward_check": "/api/forward-check",
            "analyze": "/analyze",
            "api_analyze": "/api/analyze",
            "analyze_image": "/api/analyze-image",
            "deepfake_status": "/api/deepfake/status",
            "deepfake_analyze_image": "/api/deepfake/analyze-image",
            "deepfake_analyze_video": "/api/deepfake/analyze-video",
            "deepfake_demo_image": "/api/deepfake/demo/{sample_type}",
            "deepfake_demo_video": "/api/deepfake/demo-video",
            "search": "/api/search",
            "evidence": "/api/evidence",
            "docs": "/docs",
        },
    }


@app.get("/api/status")
def api_status():
    """Return backend + Gemini dual-key AI + local AI system status."""
    ai_available = False
    try:
        from app.ai.router import LocalAIRouter
        router = LocalAIRouter()
        ai_available = router.is_available()
    except Exception:
        ai_available = False

    from app.services.deepfake_detector import deepfake_detector
    gemini_status = gemini_service_instance.get_status()
    laya_status = laya_service_instance.get_status()

    return {
        "status": "healthy",
        "backend": "online",
        "architecture": "System 1 (Laya Reflex Gate) + System 2 (Gemini Dual-Key High-Reasoning)",
        "system1_laya": laya_status,
        "gemini_ai": gemini_status,
        "local_ai": {
            "available": ai_available,
            "label": "● Local model available" if ai_available else "○ Local model not configured",
            "provider": "llama.cpp" if ai_available else "Deterministic Heuristics Engine",
        },
        "media_authenticity": {
            "available": True,
            "model": "heuristic-cpu-v1",
        },
        "deepfake_detection": {
            "available": deepfake_detector.is_enabled(),
            "model": deepfake_detector.default_model,
            "neural_engine": deepfake_detector.get_status(),
        },
        "version": APP_VERSION,
    }


@app.get("/api/gemini/status")
def get_gemini_status_endpoint():
    """Diagnostic endpoint for Gemini Dual-Key Intelligence and failover state."""
    return {
        "status": "success",
        "gemini": gemini_service_instance.get_status(),
    }


@app.get("/api/system1/status")
def get_system1_status_endpoint():
    """Diagnostic endpoint for System 1 Laya Non-Autoregressive Decision Engine."""
    return {
        "status": "success",
        "system1": laya_service_instance.get_status(),
    }


@app.post("/api/system1/evaluate")
def evaluate_system1_endpoint(req: SimpleTextRequest):
    """Direct reflex evaluation through System 1 (sub-35ms typed decisions)."""
    return {
        "status": "success",
        "evaluation": laya_service_instance.evaluate_intent_and_risk(req.text),
    }


@app.post("/api/gemini/reset")
def reset_gemini_keys_endpoint():
    """Reset exhausted quota tracking on Gemini API keys."""
    gemini_service_instance.reset_quota_state()
    return {
        "status": "success",
        "message": "Gemini key quota tracking reset.",
        "gemini": gemini_service_instance.get_status(),
    }


@app.post("/api/trust-lens")
def api_trust_lens(request: UnifiedAnalyzeRequest):
    """Primary endpoint for Trust Lens analysis returning WHY → RISK → ACTION."""
    try:
        return {
            "status": "success",
            "trust_lens": analyze_trust_lens(
                text=request.text,
                source_url=request.source_url,
                source_name=request.source_name,
            ),
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Trust Lens analysis failed: {exc}")


@app.post("/api/scam-dna")
def api_scam_dna(request: SimpleTextRequest):
    """Dedicated endpoint for Scam DNA fingerprint extraction."""
    try:
        return {
            "status": "success",
            "scam_dna": generate_scam_dna(request.text),
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Scam DNA extraction failed: {exc}")


@app.post("/api/bharat-safety")
def api_bharat_safety(request: SimpleTextRequest):
    """Dedicated endpoint for Bharat Language Safety Engine (Hinglish/English)."""
    try:
        return {
            "status": "success",
            "bharat_safety": analyze_bharat_language(request.text),
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Bharat Language Safety analysis failed: {exc}")


@app.get("/api/ai/status")
def ai_status():
    """Check live status of Gemini dual-key AI and local llama.cpp server."""
    ai_available = False
    try:
        from app.ai.router import LocalAIRouter
        router = LocalAIRouter()
        ai_available = router.is_available()
    except Exception:
        ai_available = False

    gemini_status = gemini_service_instance.get_status()
    laya_status = laya_service_instance.get_status()

    return {
        "available": gemini_status["configured"] or ai_available,
        "hybrid_architecture": "System 1 (Laya 30ms Reflex) + System 2 (Gemini Reasoning)",
        "system1_laya": laya_status,
        "gemini": gemini_status,
        "provider": gemini_status["status_label"] if gemini_status["configured"] else "llama.cpp",
        "model": "Qwen2.5-3B-Instruct",
        "local_ai": {
            "available": ai_available,
            "provider": "llama.cpp",
            "model": "Qwen2.5-3B-Instruct",
            "endpoint": "http://127.0.0.1:8080",
        },
    }


@app.get("/api/media/authenticity/status")
def media_authenticity_status():
    """Return status of CPU media authenticity screening engine."""
    from app.services.media_authenticity import authenticity_analyzer
    return {
        "available": authenticity_analyzer.is_available(),
        "model": authenticity_analyzer.model_name,
        "type": "heuristic-cpu-v1",
        "description": "AI-assisted media authenticity screening (CPU-compatible). Not definitive proof of synthetic media.",
    }


@app.get("/api/media/deepfake/status")
def media_deepfake_status():
    """Return status of deepfake & manipulation detector module."""
    from app.services.deepfake_detector import deepfake_detector
    return {
        "available": deepfake_detector.is_enabled(),
        "model": deepfake_detector.default_model,
        "type": "efficientnet-b0-gradcam-forensics",
        "neural_status": deepfake_detector.get_status(),
        "description": "DeepShield EfficientNet-B0 + Grad-CAM + Forensic screening. AI-assisted estimate, not definitive proof.",
    }


ALLOWED_DEEPFAKE_VIDEO_EXTENSIONS = {".mp4", ".avi", ".mov", ".mkv", ".webm"}


@app.get("/api/deepfake/status")
def deepfake_status_endpoint():
    """Return live readiness of the DeepShield EfficientNet-B0 + Grad-CAM engine."""
    from app.services.deepfake_engine import get_deepfake_status
    return {"status": "success", **get_deepfake_status()}


@app.post("/api/deepfake/download-model")
def deepfake_download_model_endpoint(force: bool = Query(False)):
    """Download DeepShield EfficientNet-B0 weights into models/deepfake_best_model.pth."""
    from app.services.deepfake_engine import download_model_weights, get_deepfake_status
    result = download_model_weights(force=force)
    if not result.get("downloaded"):
        raise HTTPException(status_code=500, detail=result.get("error", "Model download failed"))
    return {"status": "success", "download": result, "engine": get_deepfake_status()}


@app.post("/api/deepfake/analyze-image")
async def deepfake_analyze_image_endpoint(
    file: UploadFile = File(...),
    gradcam: bool = Query(True, description="Generate Grad-CAM facial heatmap overlay"),
    alpha: float = Query(0.5, ge=0.05, le=0.95, description="Grad-CAM heatmap blend opacity"),
    crop_face: bool = Query(False, description="Crop to largest detected face before inference"),
    auto_download: bool = Query(False, description="Auto-download DeepShield weights if missing"),
):
    """Analyze an uploaded face image using DeepShield EfficientNet-B0, Grad-CAM, and 2D FFT."""
    safe_filename = Path(file.filename or "image.png").name
    ext = Path(safe_filename).suffix.lower()
    if ext and ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported image format '{ext}'. Allowed: {', '.join(sorted(ALLOWED_IMAGE_EXTENSIONS))}",
        )

    contents = await file.read()
    if not contents:
        raise HTTPException(status_code=400, detail="Empty image file submitted.")
    if len(contents) > 25 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Image size exceeds 25MB limit.")

    try:
        from app.services.deepfake_engine import analyze_deepfake_image
        result = analyze_deepfake_image(
            file_bytes=contents,
            filename=safe_filename,
            gradcam=gradcam,
            alpha=alpha,
            crop_face=crop_face,
            auto_download=auto_download,
        )
        return {"status": "success", **result}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Deepfake image analysis failed: {exc}")


@app.post("/api/deepfake/demo/{sample_type}")
def deepfake_demo_image_endpoint(
    sample_type: str,
    gradcam: bool = Query(True),
    alpha: float = Query(0.5, ge=0.05, le=0.95),
    auto_download: bool = Query(False),
):
    """Analyze a bundled DeepShield demo image ('real' or 'fake') for instant testing."""
    key = sample_type.lower().strip()
    if key not in ("real", "fake"):
        raise HTTPException(status_code=400, detail="sample_type must be 'real' or 'fake'.")

    from app.services.deepfake_engine import analyze_deepfake_image, get_demo_sample_path
    sample_path = get_demo_sample_path(key)
    if sample_path is None:
        raise HTTPException(status_code=404, detail=f"Bundled demo image '{key}_demo.png' not found.")

    result = analyze_deepfake_image(
        file_bytes=sample_path.read_bytes(),
        filename=sample_path.name,
        gradcam=gradcam,
        alpha=alpha,
        auto_download=auto_download,
    )
    return {"status": "success", "demo_sample": key, **result}


@app.post("/api/deepfake/analyze-video")
async def deepfake_analyze_video_endpoint(
    file: UploadFile = File(...),
    num_frames: int = Query(16, ge=1, le=64, description="Number of frames to sample evenly"),
    gradcam: bool = Query(True, description="Generate Grad-CAM overlays on suspicious frames"),
    alpha: float = Query(0.5, ge=0.05, le=0.95),
    auto_download: bool = Query(False),
):
    """Analyze an uploaded video across N sampled frames for deepfake manipulation."""
    safe_filename = Path(file.filename or "clip.mp4").name
    ext = Path(safe_filename).suffix.lower()
    if ext and ext not in ALLOWED_DEEPFAKE_VIDEO_EXTENSIONS:
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported video format '{ext}'. Allowed: {', '.join(sorted(ALLOWED_DEEPFAKE_VIDEO_EXTENSIONS))}",
        )

    contents = await file.read()
    if not contents:
        raise HTTPException(status_code=400, detail="Empty video file submitted.")
    if len(contents) > 100 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Video size exceeds 100MB limit.")

    try:
        from app.services.deepfake_engine import analyze_deepfake_video
        result = analyze_deepfake_video(
            video_bytes=contents,
            filename=safe_filename,
            num_frames=num_frames,
            gradcam=gradcam,
            alpha=alpha,
            auto_download=auto_download,
        )
        return {"status": "success", **result}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Deepfake video analysis failed: {exc}")


@app.post("/api/deepfake/demo-video")
def deepfake_demo_video_endpoint(
    num_frames: int = Query(8, ge=1, le=32),
    gradcam: bool = Query(True),
    alpha: float = Query(0.5, ge=0.05, le=0.95),
    auto_download: bool = Query(False),
):
    """Build and analyze a bundled 8-frame demo video clip for instant testing."""
    try:
        from app.services.deepfake_engine import analyze_deepfake_video, build_demo_video_bytes
        video_bytes = build_demo_video_bytes()
        result = analyze_deepfake_video(
            video_bytes=video_bytes,
            filename="deepshield_demo_clip.avi",
            num_frames=num_frames,
            gradcam=gradcam,
            alpha=alpha,
            auto_download=auto_download,
        )
        return {"status": "success", "demo_video": True, **result}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Demo video analysis failed: {exc}")


@app.get("/api/evidence")
def api_get_evidence():
    """Return local evidence index repository records."""
    return {
        "status": "success",
        "total_records": len(search_engine.evidence_list),
        "evidence": [item.model_dump() if hasattr(item, "model_dump") else item.dict() for item in search_engine.evidence_list],
    }


@app.get("/api/investigation/{investigation_id}/graph")
def api_investigation_graph(investigation_id: str):
    """Return evidence relationship graph nodes and edges for visual rendering."""
    sample_request = UnifiedAnalyzeRequest(
        text="Sample demonstration article for graph visualization.",
        source_name="Sample Source",
    )
    graph = generate_investigation_graph(
        investigation_id=investigation_id,
        request=sample_request,
        claims=[{"claim": "Sample factual claim for visualization", "verification_status": "CORROBORATED"}],
        evidence_matches=[],
    )
    return {
        "investigation_id": investigation_id,
        "graph": graph.model_dump() if hasattr(graph, "model_dump") else graph.dict(),
    }


@app.post("/api/verify")
def api_verify(request: UnifiedAnalyzeRequest):
    """Primary endpoint for Master Dual-Layer Verification."""
    try:
        return run_unified_analysis(request)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Verification failed: {exc}")


@app.post("/api/forward-check")
def api_forward_check(request: SimpleTextRequest):
    """Dedicated endpoint for Forward Checker mode."""
    try:
        res = run_dual_layer_verification(text=request.text)
        trust_lens = analyze_trust_lens(text=request.text)
        return {
            "status": "success",
            "mode": "Forward Checker",
            "trust_lens": trust_lens,
            "verification": res,
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Forward check failed: {exc}")


@app.post("/api/ai/analyze")
def ai_analyze(request: SimpleTextRequest):
    """Dedicated AI analysis endpoint returning structured reasoning."""
    text = request.text.strip()
    linguistic = analyze_text(text)
    ai_res = analyze_with_ai(text, linguistic)

    success = ai_res.get("available", False)
    verdict = ai_res.get("verdict", "UNAVAILABLE")
    confidence = float(ai_res.get("confidence", 0))
    risk_level = verdict.replace(" RISK", "") if "RISK" in verdict else "MEDIUM"
    reasoning = ai_res.get("summary", "AI explanation unavailable.")

    return {
        "success": success,
        "verdict": verdict,
        "confidence": confidence,
        "risk_level": risk_level,
        "reasoning": reasoning,
    }


@app.post("/analyze")
def analyze(request: UnifiedAnalyzeRequest):
    """Primary unified text analysis endpoint."""
    try:
        return run_unified_analysis(request)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {exc}")


@app.post("/api/analyze")
def api_analyze(request: UnifiedAnalyzeRequest):
    """Consistent alias endpoint for unified analysis."""
    return analyze(request)


@app.post("/api/investigate")
def api_investigate(request: InvestigationRequest):
    """Master investigation endpoint."""
    try:
        return run_full_investigation(request)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Investigation failed: {exc}")


@app.get("/api/search")
def api_search(
    q: str,
    limit: int = 20,
    offset: int = 0,
    category: Optional[str] = None,
    sort_by: str = "relevance",
):
    """Search full indexed evidence corpus with pagination."""
    if not q or not q.strip():
        return {
            "status": "success",
            "query": q,
            "results_count": 0,
            "total_matches": 0,
            "limit": limit,
            "offset": offset,
            "has_more": False,
            "results": [],
        }

    total_matches = search_engine.count_matches(q, category=category)
    matches = search_engine.search_similar_claims(
        query=q,
        top_k=None,
        limit=limit,
        offset=offset,
        category=category,
        sort_by=sort_by,
    )

    return {
        "status": "success",
        "query": q,
        "results_count": len(matches),
        "total_matches": total_matches,
        "limit": limit,
        "offset": offset,
        "has_more": (offset + limit) < total_matches,
        "results": [m.model_dump() if hasattr(m, "model_dump") else m.dict() for m in matches],
    }


@app.post("/api/semantic-search")
def api_semantic_search(request: SemanticSearchRequest):
    """Semantic evidence search endpoint."""
    try:
        total_matches = search_engine.count_matches(request.query, category=request.category)
        matches = search_engine.search_similar_claims(
            query=request.query,
            top_k=request.top_k,
            limit=request.limit,
            offset=request.offset,
            category=request.category,
            sort_by=request.sort_by,
        )
        return {
            "status": "success",
            "query": request.query,
            "results_count": len(matches),
            "total_matches": total_matches,
            "limit": request.limit,
            "offset": request.offset,
            "has_more": (request.offset + len(matches)) < total_matches,
            "results": [m.model_dump() if hasattr(m, "model_dump") else m.dict() for m in matches],
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Semantic search failed: {exc}")


ALLOWED_IMAGE_MIMES = {
    "image/jpeg", "image/jpg", "image/png", "image/webp", "image/gif", "image/bmp", "image/tiff", "application/octet-stream",
}
ALLOWED_IMAGE_EXTENSIONS = {
    ".jpeg", ".jpg", ".png", ".webp", ".gif", ".bmp", ".tiff"
}


@app.post("/api/analyze-image")
async def analyze_image(
    file: UploadFile = File(...),
    article_text: Optional[str] = Form(None),
):
    """Image media analysis endpoint with security validation and dual-layer verification."""
    try:
        safe_filename = Path(file.filename or "uploaded_image.png").name
        ext = Path(safe_filename).suffix.lower()

        if ext and ext not in ALLOWED_IMAGE_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file extension '{ext}'. Allowed extensions: {', '.join(sorted(ALLOWED_IMAGE_EXTENSIONS))}",
            )

        if file.content_type and file.content_type.lower() not in ALLOWED_IMAGE_MIMES:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported MIME type '{file.content_type}'. Upload a valid image file.",
            )

        contents = await file.read()
        if len(contents) > 20 * 1024 * 1024:
            raise HTTPException(status_code=400, detail="Image size exceeds 20MB limit.")

        if len(contents) == 0:
            raise HTTPException(status_code=400, detail="Empty image file submitted.")

        result = analyze_image_bytes(
            file_bytes=contents,
            filename=safe_filename,
            content_type=file.content_type,
            article_text=article_text,
        )

        verification = run_dual_layer_verification(
            text=article_text or result.get("ocr_text", ""),
            image_analysis=result,
        )

        trust_lens = analyze_trust_lens(
            text=article_text or result.get("ocr_text", ""),
            image_analysis=result,
        )

        return {
            "status": "success",
            "image_analysis": result,
            "verification": verification,
            "trust_lens": trust_lens,
        }

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Image analysis failed: {exc}")


# ============================================================
# AI SAATHI & TRUST FIREWALL ENDPOINTS
# ============================================================

class SaathiChatRequest(BaseModel):
    query: str
    context: Optional[str] = None
    user_mode: Optional[str] = "Adult"


class EmailActionRequest(BaseModel):
    email_id: str
    user_approved: Optional[bool] = False
    user_mode: Optional[str] = "Adult"


class TrustFirewallRequest(BaseModel):
    action_name: str
    content: str
    user_mode: Optional[str] = "Adult"


class PolicySettingsRequest(BaseModel):
    user_mode: str
    allow_medium_risk: Optional[bool] = False


saathi_agent_instance = AISaathiAgent()
email_service_instance = EmailService()
trust_firewall_instance = TrustFirewall()
download_service_instance = DownloadInspectorService()
message_scanner_instance = MessageScannerService()


@app.post("/api/saathi/chat")
def saathi_chat_endpoint(req: SaathiChatRequest):
    """Conversational AI Saathi interface for natural language query processing."""
    try:
        saathi_agent_instance.set_user_mode(req.user_mode or "Adult")
        res = saathi_agent_instance.process_chat_query(
            query=req.query,
            context_content=req.context or ""
        )
        return {"status": "success", "result": res}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"AI Saathi chat processing failed: {exc}")


@app.get("/api/saathi/brief")
def saathi_brief_endpoint(user_mode: Optional[str] = "Adult"):
    """Returns Daily Saathi Brief statistics and high/medium/low risk summaries."""
    try:
        saathi_agent_instance.set_user_mode(user_mode or "Adult")
        brief = saathi_agent_instance.get_daily_brief()
        return {"status": "success", "brief": brief}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Daily Saathi Brief fetch failed: {exc}")


@app.get("/api/email/inbox")
def get_email_inbox_endpoint(user_mode: Optional[str] = "Adult"):
    """Returns email inbox items with Trust Firewall risk decision evaluations."""
    try:
        email_service_instance.set_user_mode(user_mode or "Adult")
        inbox = email_service_instance.get_inbox()
        return {"status": "success", "count": len(inbox), "inbox": inbox}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Email inbox fetch failed: {exc}")


@app.post("/api/email/action")
def execute_email_action_endpoint(req: EmailActionRequest):
    """Executes or requests user confirmation for an email action subject to Trust Firewall gate."""
    try:
        email_service_instance.set_user_mode(req.user_mode or "Adult")
        res = email_service_instance.execute_email_action(
            email_id=req.email_id,
            user_approved=req.user_approved or False
        )
        return {"status": "success", "result": res}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Email action execution failed: {exc}")


@app.post("/api/trust/firewall")
def trust_firewall_evaluate_endpoint(req: TrustFirewallRequest):
    """Evaluates proposed AI actions against Content, Privacy, Financial, and Reliability risks."""
    try:
        trust_firewall_instance.set_user_mode(req.user_mode or "Adult")
        res = trust_firewall_instance.evaluate_proposed_action(
            action_name=req.action_name,
            content=req.content
        )
        return {"status": "success", "evaluation": res}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Trust Firewall evaluation failed: {exc}")


@app.post("/api/policy/settings")
def update_policy_settings_endpoint(req: PolicySettingsRequest):
    """Updates user policy preferences and mode (Adult vs Senior Citizen)."""
    try:
        saathi_agent_instance.set_user_mode(req.user_mode)
        email_service_instance.set_user_mode(req.user_mode)
        trust_firewall_instance.set_user_mode(req.user_mode)
        
        if req.allow_medium_risk:
            trust_firewall_instance.policy_engine.user_custom_allow_medium = True

        return {
            "status": "success",
            "message": f"User mode updated to '{req.user_mode}' successfully.",
            "mode": req.user_mode,
            "allow_medium_risk": req.allow_medium_risk
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Policy update failed: {exc}")


# ============================================================
# MASTER CHAT ARCHITECTURE ENDPOINTS
# ============================================================

@app.post("/api/chat", response_model=ChatApiResponse)
def chat_endpoint(req: ChatApiRequest):
    """Primary endpoint for AI Saathi natural conversation & Trust Firewall gating."""
    try:
        res = action_router_instance.process_chat_message(
            message=req.message,
            conversation_id=req.conversation_id,
            user_name=req.user_name or "User",
            user_mode=req.user_mode or "Adult",
            language=req.language or "English",
        )
        return ChatApiResponse(**res)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Chat processing failed: {exc}")


@app.post("/api/chat/stream")
def chat_stream_endpoint(req: ChatApiRequest):
    """Streaming SSE endpoint for progressive text generation in Chat UI."""
    try:
        return StreamingResponse(
            action_router_instance.stream_chat_message(
                message=req.message,
                conversation_id=req.conversation_id,
                user_name=req.user_name or "User",
                user_mode=req.user_mode or "Adult",
                language=req.language or "English",
            ),
            media_type="text/event-stream"
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Chat streaming failed: {exc}")



@app.get("/api/chat/history/{conversation_id}")
def get_chat_history_endpoint(conversation_id: str, limit: int = 50):
    """Fetch sliding window message history for a conversation session."""
    try:
        history = memory_service_instance.get_recent_history(conversation_id, limit=limit)
        return {
            "status": "success",
            "conversation_id": conversation_id,
            "count": len(history),
            "history": history,
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"History fetch failed: {exc}")


@app.delete("/api/chat/history/{conversation_id}")
def clear_chat_history_endpoint(conversation_id: str):
    """Clear all message turns for a conversation session."""
    try:
        success = memory_service_instance.clear_conversation(conversation_id)
        return {
            "status": "success" if success else "failed",
            "conversation_id": conversation_id,
            "message": "Conversation history cleared.",
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Clear history failed: {exc}")


@app.get("/api/chat/conversations")
def list_user_conversations_endpoint(user_name: Optional[str] = None):
    """List active user conversation sessions."""
    try:
        convs = memory_service_instance.list_conversations(user_name=user_name)
        return {
            "status": "success",
            "count": len(convs),
            "conversations": convs,
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"List conversations failed: {exc}")


@app.post("/api/chat/confirm_action")
def confirm_action_endpoint(req: ActionConfirmationRequest):
    """Execute or decline an ASK_CONFIRMATION action decision."""
    try:
        res = action_router_instance.execute_confirmed_action(
            conversation_id=req.conversation_id,
            user_approved=req.user_approved,
            action_type=req.action_type,
            action_details=req.action_details,
        )
        return {"status": "success", "result": res}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Action confirmation failed: {exc}")


@app.get("/api/db/status")
def get_database_status_endpoint():
    """Diagnostic endpoint reporting MongoDB connectivity and active storage layer."""
    return {
        "status": "success",
        "database": mongodb_service_instance.get_status(),
    }


# ============================================================
# REAL MOBILE SECURITY & DEVICE INTEGRATION ENDPOINTS
# ============================================================

# --- 1. Real Gmail IMAP Integration ---

@app.post("/api/gmail/connect")
def connect_gmail_endpoint(req: GmailConnectRequest):
    """Connects to real live Gmail inbox via IMAP using Google App Password."""
    try:
        res = email_service_instance.connect_gmail(
            email_address=req.email_address,
            app_password=req.app_password
        )
        return res
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Gmail connection failed: {exc}")


@app.post("/api/gmail/sync")
def sync_gmail_endpoint(limit: int = 20):
    """Synchronizes latest emails from connected Gmail account and runs Trust Firewall scans."""
    try:
        emails = email_service_instance.sync_gmail(limit=limit)
        return {
            "status": "success",
            "is_connected": email_service_instance.is_connected,
            "connected_email": email_service_instance.connected_email,
            "last_sync": email_service_instance.last_sync_timestamp,
            "count": len(emails),
            "inbox": emails,
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Gmail sync failed: {exc}")


@app.post("/api/gmail/disconnect")
def disconnect_gmail_endpoint():
    """Disconnects live Gmail account and returns to secure sandbox mode."""
    try:
        return email_service_instance.disconnect_gmail()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Gmail disconnect failed: {exc}")


@app.get("/api/gmail/status")
def get_gmail_status_endpoint():
    """Returns current Gmail connection status and sync metadata."""
    return {
        "status": "success",
        "is_connected": email_service_instance.is_connected,
        "connected_email": email_service_instance.connected_email,
        "last_sync": email_service_instance.last_sync_timestamp,
        "cached_count": len(email_service_instance.live_emails_cache),
    }


# --- 2. Universal Link Shield (Red / Yellow / Green Timeline) ---

@app.post("/api/device/check_link")
def check_link_endpoint(req: LinkCheckRequest):
    """Intercepts and checks a link clicked anywhere on the device (WhatsApp, Chrome, SMS)."""
    try:
        audit_entry = link_service_instance.check_and_log_link(
            url=req.url,
            source_app=req.source_app or "WhatsApp",
            user_name=req.user_name or "User"
        )
        return {"status": "success", "result": audit_entry}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Link inspection failed: {exc}")


@app.get("/api/device/link_history")
def get_link_history_endpoint(limit: int = 50, user_name: Optional[str] = None):
    """Fetches chronological audit timeline of all links clicked with Red/Yellow/Green tags and timestamps."""
    try:
        history = link_service_instance.get_link_history(limit=limit, user_name=user_name)
        return {
            "status": "success",
            "count": len(history),
            "timeline": history,
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Link history fetch failed: {exc}")


@app.delete("/api/device/link_history")
def clear_link_history_endpoint():
    """Clears link audit history."""
    try:
        success = link_service_instance.clear_link_history()
        return {"status": "success" if success else "failed", "message": "Link timeline cleared."}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Clear link history failed: {exc}")


# --- 3. Outer-Source Download Guard ---

@app.post("/api/device/inspect_download")
def inspect_download_endpoint(req: DownloadInspectRequest):
    """Intercepts file or APK download outside Play Store, evaluates risk and issues Warning vs Free to Download."""
    try:
        verdict = download_service_instance.inspect_download(
            file_name=req.file_name,
            source_url=req.source_url,
            source_type=req.source_type or "OUTER_SOURCE",
            file_size_bytes=req.file_size_bytes or 0,
            permissions_requested=req.permissions_requested or [],
            file_hash=req.file_hash
        )
        return {"status": "success", "verdict": verdict}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Download inspection failed: {exc}")


@app.get("/api/device/download_history")
def get_download_history_endpoint(limit: int = 50):
    """Returns log of all inspected outer-source downloads and sideload attempts."""
    try:
        history = download_service_instance.get_history(limit=limit)
        return {"status": "success", "count": len(history), "history": history}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Download history fetch failed: {exc}")


@app.delete("/api/device/download_history")
def clear_download_history_endpoint():
    """Clears download inspection log."""
    try:
        return download_service_instance.clear_history()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Clear download history failed: {exc}")


# --- 4. Device Message Security Scanner ---

@app.post("/api/device/sync_messages")
def sync_messages_endpoint(req: DeviceMessagesSyncRequest):
    """Batch synchronizes messages from phone and evaluates each for security threats."""
    try:
        messages_dicts = [m.model_dump() for m in req.messages]
        res = message_scanner_instance.sync_device_messages(
            messages_data=messages_dicts,
            user_name=req.user_name or "User",
            device_id=req.device_id
        )
        return res
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Device messages sync failed: {exc}")


@app.post("/api/device/analyze_message")
def analyze_single_message_endpoint(req: DeviceMessageItem):
    """Analyzes a single phone SMS or notification message."""
    try:
        analysis = message_scanner_instance.analyze_single_message(
            sender=req.sender,
            body=req.body,
            app=req.app or "SMS"
        )
        return {"status": "success", "analysis": analysis}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Message analysis failed: {exc}")


@app.get("/api/device/messages")
def get_device_messages_endpoint(status: Optional[str] = None, limit: int = 100, device_id: Optional[str] = None):
    """Returns scanned device messages, optionally filtered by status ('SECURE', 'INSECURE', 'CAUTION') and device_id."""
    try:
        messages = message_scanner_instance.get_messages(status_filter=status, limit=limit, device_id=device_id)
        return {"status": "success", "count": len(messages), "messages": messages}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Device messages fetch failed: {exc}")


@app.get("/api/device/message_stats")
def get_device_message_stats_endpoint(device_id: Optional[str] = None):
    """Returns statistics of scanned messages (Total, Secure, Insecure, Device Protection Score)."""
    try:
        return {"status": "success", "stats": message_scanner_instance.get_stats(device_id=device_id)}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Message stats fetch failed: {exc}")


@app.delete("/api/device/messages")
def clear_device_messages_endpoint(device_id: Optional[str] = None):
    """Clears scanned messages from local mobile database."""
    try:
        return message_scanner_instance.clear_messages(device_id=device_id)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Clear device messages failed: {exc}")


@app.post("/api/device/check_email")
def check_device_email_endpoint(req: DeviceEmailCheckRequest):
    """Inspects an email intercepted from device notifications for phishing, spam, and financial risks."""
    try:
        combined_text = f"Subject: {req.subject}\nFrom: {req.sender}\n{req.preview}"
        eval_res = trust_firewall_instance.evaluate_proposed_action(
            action_name="incoming_email_inspection",
            content=combined_text
        )
        laya_eval = laya_service_instance.evaluate_intent_and_risk(combined_text)
        is_scam = laya_eval.get("signals", {}).get("is_scam", False) or eval_res.get("decision") == "BLOCK"
        
        risk_level = "RED" if is_scam else ("YELLOW" if eval_res.get("decision") == "CONFIRM" else "GREEN")
        verdict = "Suspicious Email / Phishing Threat" if is_scam else "Verified Clean Email"
        
        email_record = {
            "id": f"notif_{int(datetime.utcnow().timestamp())}",
            "sender": req.sender,
            "subject": req.subject or "(No Subject)",
            "body": req.preview or "",
            "timestamp": datetime.utcnow().isoformat(),
            "risk_level": risk_level,
            "category": "PHISHING" if is_scam else "INBOX",
            "verdict": verdict,
            "source": req.source or "Gmail Notification"
        }
        email_service_instance.live_emails_cache.insert(0, email_record)
        
        return {
            "status": "success",
            "risk_level": risk_level,
            "verdict": verdict,
            "reasons": eval_res.get("reasons", ["Inspected via Trust Firewall"]),
            "email": email_record
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Email inspection failed: {exc}")



@app.get("/api/device/link_stats")
def get_device_link_stats_endpoint():
    """Returns statistics of links checked (Total, Red, Yellow, Green)."""
    try:
        return {"status": "success", "stats": link_service_instance.get_stats()}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Link stats fetch failed: {exc}")


@app.get("/api/device/download_stats")
def get_device_download_stats_endpoint():
    """Returns statistics of downloads inspected (Total, Blocked, Free to download)."""
    try:
        return {"status": "success", "stats": download_service_instance.get_stats()}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Download stats fetch failed: {exc}")


@app.get("/api/device/dashboard_summary")
def get_device_dashboard_summary():
    """Consolidated live summary for home dashboard."""
    try:
        apk_file = PROJECT_ROOT / "frontend" / "download" / "VeristasOS_Mobile_Guard.apk"
        if not apk_file.exists():
            apk_file = PROJECT_ROOT / "android" / "build_out" / "VeristasOS_Mobile_Guard.apk"
            
        apk_size = apk_file.stat().st_size if apk_file.exists() else 0

        msg_stats = message_scanner_instance.get_stats()
        link_stats = link_service_instance.get_stats()
        dl_stats = download_service_instance.get_stats()

        recent_msgs = message_scanner_instance.get_messages(limit=6)
        recent_links = link_service_instance.get_link_history(limit=6)
        recent_downloads = download_service_instance.get_history(limit=6)

        return {
            "status": "success",
            "apk": {
                "name": "VeristasOS_Mobile_Guard.apk",
                "download_url": "/download/VeristasOS_Mobile_Guard.apk",
                "size_bytes": apk_size,
                "size_formatted": f"{round(apk_size / 1024, 1)} KB" if apk_size else "25 KB",
                "version": "1.0.0",
                "signed": True,
                "available": apk_file.exists()
            },
            "stats": {
                "messages": msg_stats,
                "links": link_stats,
                "downloads": dl_stats,
                "protection_score": msg_stats.get("protection_score", 87.0)
            },
            "recent_messages": recent_msgs,
            "recent_links": recent_links,
            "recent_downloads": recent_downloads,
            "gmail_status": {
                "is_connected": email_service_instance.is_connected,
                "connected_email": email_service_instance.connected_email,
                "last_sync": email_service_instance.last_sync_timestamp,
                "cached_count": len(email_service_instance.live_emails_cache),
            }
        }
    except Exception as exc:
        logger.error("Failed to generate dashboard summary: %s", exc)
        raise HTTPException(status_code=500, detail=f"Dashboard summary failed: {exc}")