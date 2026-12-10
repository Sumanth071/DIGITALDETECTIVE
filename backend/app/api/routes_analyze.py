from io import BytesIO
from pathlib import Path
from typing import Optional
from uuid import UUID, uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile, status
from PIL import Image
from sqlalchemy.orm import Session

from app.api.deps import enforce_analysis_rate_limit, enforce_api_rate_limit, get_current_user
from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import compute_sha256, sanitize_text
from app.models.models import Investigation, UploadedMedia, User
from app.schemas.investigation import (
    InvestigationCreatedOut,
    InvestigationDetailOut,
    TextAnalysisRequest,
)
from app.services.orchestration import OrchestrationEngine, initial_stages


router = APIRouter(
    prefix="/api/analyze",
    tags=["Analysis"],
    dependencies=[Depends(enforce_api_rate_limit)],
)

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
FORMAT_TO_MIME = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp"}
FORMAT_TO_EXT = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp"}

VIDEO_EXT_TO_MIME = {
    ".mp4": "video/mp4",
    ".mov": "video/quicktime",
    ".webm": "video/webm",
    ".avi": "video/x-msvideo",
    ".mkv": "video/x-matroska",
}

AUDIO_EXT_TO_MIME = {
    ".wav": "audio/wav",
    ".mp3": "audio/mpeg",
    ".ogg": "audio/ogg",
    ".m4a": "audio/mp4",
    ".flac": "audio/flac",
    ".aac": "audio/aac",
}


def _validate_video_header(raw_bytes: bytes, ext: str) -> bool:
    if len(raw_bytes) < 12:
        return False
    if ext in (".mp4", ".mov"):
        return b"ftyp" in raw_bytes[:32] or b"moov" in raw_bytes[:128]
    if ext == ".avi":
        return raw_bytes[:4] == b"RIFF" and raw_bytes[8:12] == b"AVI "
    if ext in (".webm", ".mkv"):
        return raw_bytes[:4] == b"\x1a\x45\xdf\xa3"
    return False


def _validate_audio_header(raw_bytes: bytes, ext: str) -> bool:
    if len(raw_bytes) < 12:
        return False
    if ext == ".wav":
        return raw_bytes[:4] == b"RIFF" and raw_bytes[8:12] == b"WAVE"
    if ext == ".mp3":
        return raw_bytes[:3] == b"ID3" or (raw_bytes[0] == 0xFF and (raw_bytes[1] & 0xE0) == 0xE0)
    if ext == ".ogg":
        return raw_bytes[:4] == b"OggS"
    if ext == ".flac":
        return raw_bytes[:4] == b"fLaC"
    if ext == ".m4a":
        return b"ftyp" in raw_bytes[:32]
    if ext == ".aac":
        return (raw_bytes[0] == 0xFF and (raw_bytes[1] & 0xF0) == 0xF0) or b"ftyp" in raw_bytes[:32]
    return False


def _serialize_investigation(inv: Investigation) -> InvestigationDetailOut:
    return InvestigationDetailOut(
        id=inv.id,
        title=inv.title,
        content_type=inv.content_type,
        status=inv.status,
        current_stage=inv.current_stage,
        progress_percent=inv.progress_percent,
        stages_status=inv.stages_status or {},
        source_url=inv.source_url,
        submitted_context=inv.submitted_context,
        is_demo_data=inv.is_demo_data,
        error_message=inv.error_message,
        created_at=inv.created_at,
        updated_at=inv.updated_at,
        uploaded_media=inv.uploaded_media,
        image_metadata=inv.image_metadata,
        reverse_search_results=inv.reverse_search_results,
        geolocation_result=inv.geolocation_result,
        ai_detection_results=inv.ai_detection_results,
        text_analysis_result=inv.text_analysis_result,
        extracted_claims=inv.extracted_claims,
        evidence_sources=inv.evidence_sources,
        media_forensics=inv.media_forensics,
        context_consistency=inv.context_consistency,
        final_report=inv.final_report,
    )


@router.post(
    "/image",
    response_model=InvestigationCreatedOut,
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(enforce_analysis_rate_limit)],
)
async def analyze_image(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    title: Optional[str] = Form(default=None),
    source_url: Optional[str] = Form(default=None),
    context: Optional[str] = Form(default=None),
    use_demo_fallback: Optional[bool] = Form(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    orig_name = Path(file.filename or "upload.jpg").name
    ext = Path(orig_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file type. Allowed formats: JPG, JPEG, PNG, WEBP.",
        )

    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty.")
    if len(raw_bytes) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File size exceeds maximum limit of {settings.MAX_UPLOAD_SIZE_MB} MB.",
        )

    try:
        with Image.open(BytesIO(raw_bytes)) as img:
            img_format = (img.format or "").upper()
            img.verify()
        if img_format not in ALLOWED_FORMATS:
            raise ValueError(f"Invalid image format: {img_format}")
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is not a valid JPG, PNG, or WEBP image.",
        )

    clean_source_url = sanitize_text(source_url, 1024) or None
    if clean_source_url and not (clean_source_url.startswith("http://") or clean_source_url.startswith("https://")):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Optional source URL must start with http:// or https://.",
        )

    upload_dir = Path(settings.UPLOAD_DIR)
    upload_dir.mkdir(parents=True, exist_ok=True)
    stored_filename = f"{uuid4()}{FORMAT_TO_EXT[img_format]}"
    stored_path = (upload_dir / stored_filename).resolve()
    stored_path.write_bytes(raw_bytes)

    inv_title = sanitize_text(title, 200) or f"Image Verification: {orig_name[:120]}"
    inv = Investigation(
        user_id=current_user.id,
        title=inv_title,
        content_type="image",
        status="processing",
        current_stage="upload",
        progress_percent=10,
        stages_status=initial_stages("image"),
        source_url=clean_source_url,
        submitted_context=sanitize_text(context, 4000) or None,
    )
    db.add(inv)
    db.flush()

    media = UploadedMedia(
        investigation_id=inv.id,
        original_filename=sanitize_text(orig_name, 255),
        stored_filename=stored_filename,
        file_path=str(stored_path),
        mime_type=FORMAT_TO_MIME[img_format],
        file_size_bytes=len(raw_bytes),
        sha256_hash=compute_sha256(raw_bytes),
    )
    db.add(media)
    db.commit()
    db.refresh(inv)

    demo_mode = (
        use_demo_fallback
        if use_demo_fallback is not None
        else bool(current_user.preferred_demo_mode and settings.DEMO_MODE)
    )
    engine = OrchestrationEngine()
    background_tasks.add_task(engine.run_image_pipeline, inv.id, demo_mode)

    return InvestigationCreatedOut(
        investigation_id=inv.id,
        status=inv.status,
        current_stage=inv.current_stage,
        message="Image uploaded and verification pipeline started.",
    )


@router.get("/image/{investigation_id}", response_model=InvestigationDetailOut)
def get_image_analysis(
    investigation_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    inv = (
        db.query(Investigation)
        .filter(
            Investigation.id == investigation_id,
            Investigation.user_id == current_user.id,
            Investigation.content_type == "image",
        )
        .first()
    )
    if not inv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Image investigation not found.")
    return _serialize_investigation(inv)


@router.post(
    "/video",
    response_model=InvestigationCreatedOut,
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(enforce_analysis_rate_limit)],
)
async def analyze_video(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    title: Optional[str] = Form(default=None),
    source_url: Optional[str] = Form(default=None),
    context: Optional[str] = Form(default=None),
    use_demo_fallback: Optional[bool] = Form(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    orig_name = Path(file.filename or "upload.mp4").name
    ext = Path(orig_name).suffix.lower()
    if ext not in VIDEO_EXT_TO_MIME:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported video format. Allowed formats: MP4, MOV, WEBM, AVI, MKV.",
        )

    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded video file is empty.")
    if len(raw_bytes) > settings.max_media_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Video file exceeds maximum limit of {settings.MAX_MEDIA_UPLOAD_SIZE_MB} MB.",
        )

    if not _validate_video_header(raw_bytes, ext):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file header does not match a valid MP4, MOV, WEBM, AVI, or MKV video.",
        )

    clean_source_url = sanitize_text(source_url, 1024) or None
    if clean_source_url and not (clean_source_url.startswith("http://") or clean_source_url.startswith("https://")):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Optional source URL must start with http:// or https://.",
        )

    upload_dir = Path(settings.UPLOAD_DIR)
    upload_dir.mkdir(parents=True, exist_ok=True)
    stored_filename = f"{uuid4()}{ext}"
    stored_path = (upload_dir / stored_filename).resolve()
    stored_path.write_bytes(raw_bytes)

    inv_title = sanitize_text(title, 200) or f"Video Verification: {orig_name[:120]}"
    inv = Investigation(
        user_id=current_user.id,
        title=inv_title,
        content_type="video",
        status="processing",
        current_stage="upload",
        progress_percent=10,
        stages_status=initial_stages("video"),
        source_url=clean_source_url,
        submitted_context=sanitize_text(context, 4000) or None,
    )
    db.add(inv)
    db.flush()

    media = UploadedMedia(
        investigation_id=inv.id,
        original_filename=sanitize_text(orig_name, 255),
        stored_filename=stored_filename,
        file_path=str(stored_path),
        mime_type=VIDEO_EXT_TO_MIME[ext],
        file_size_bytes=len(raw_bytes),
        sha256_hash=compute_sha256(raw_bytes),
    )
    db.add(media)
    db.commit()
    db.refresh(inv)

    demo_mode = (
        use_demo_fallback
        if use_demo_fallback is not None
        else bool(current_user.preferred_demo_mode and settings.DEMO_MODE)
    )
    engine = OrchestrationEngine()
    background_tasks.add_task(engine.run_video_pipeline, inv.id, demo_mode)

    return InvestigationCreatedOut(
        investigation_id=inv.id,
        status=inv.status,
        current_stage=inv.current_stage,
        message="Video uploaded and forensic verification pipeline started.",
    )


@router.get("/video/{investigation_id}", response_model=InvestigationDetailOut)
def get_video_analysis(
    investigation_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    inv = (
        db.query(Investigation)
        .filter(
            Investigation.id == investigation_id,
            Investigation.user_id == current_user.id,
            Investigation.content_type == "video",
        )
        .first()
    )
    if not inv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Video investigation not found.")
    return _serialize_investigation(inv)


@router.post(
    "/audio",
    response_model=InvestigationCreatedOut,
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(enforce_analysis_rate_limit)],
)
async def analyze_audio(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    title: Optional[str] = Form(default=None),
    source_url: Optional[str] = Form(default=None),
    context: Optional[str] = Form(default=None),
    use_demo_fallback: Optional[bool] = Form(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    orig_name = Path(file.filename or "upload.wav").name
    ext = Path(orig_name).suffix.lower()
    if ext not in AUDIO_EXT_TO_MIME:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported audio format. Allowed formats: WAV, MP3, OGG, M4A, FLAC, AAC.",
        )

    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded audio file is empty.")
    if len(raw_bytes) > settings.max_media_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Audio file exceeds maximum limit of {settings.MAX_MEDIA_UPLOAD_SIZE_MB} MB.",
        )

    if not _validate_audio_header(raw_bytes, ext):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file header does not match a valid WAV, MP3, OGG, M4A, FLAC, or AAC audio file.",
        )

    clean_source_url = sanitize_text(source_url, 1024) or None
    if clean_source_url and not (clean_source_url.startswith("http://") or clean_source_url.startswith("https://")):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Optional source URL must start with http:// or https://.",
        )

    upload_dir = Path(settings.UPLOAD_DIR)
    upload_dir.mkdir(parents=True, exist_ok=True)
    stored_filename = f"{uuid4()}{ext}"
    stored_path = (upload_dir / stored_filename).resolve()
    stored_path.write_bytes(raw_bytes)

    inv_title = sanitize_text(title, 200) or f"Audio Verification: {orig_name[:120]}"
    inv = Investigation(
        user_id=current_user.id,
        title=inv_title,
        content_type="audio",
        status="processing",
        current_stage="upload",
        progress_percent=10,
        stages_status=initial_stages("audio"),
        source_url=clean_source_url,
        submitted_context=sanitize_text(context, 4000) or None,
    )
    db.add(inv)
    db.flush()

    media = UploadedMedia(
        investigation_id=inv.id,
        original_filename=sanitize_text(orig_name, 255),
        stored_filename=stored_filename,
        file_path=str(stored_path),
        mime_type=AUDIO_EXT_TO_MIME[ext],
        file_size_bytes=len(raw_bytes),
        sha256_hash=compute_sha256(raw_bytes),
    )
    db.add(media)
    db.commit()
    db.refresh(inv)

    demo_mode = (
        use_demo_fallback
        if use_demo_fallback is not None
        else bool(current_user.preferred_demo_mode and settings.DEMO_MODE)
    )
    engine = OrchestrationEngine()
    background_tasks.add_task(engine.run_audio_pipeline, inv.id, demo_mode)

    return InvestigationCreatedOut(
        investigation_id=inv.id,
        status=inv.status,
        current_stage=inv.current_stage,
        message="Audio uploaded and voice-deepfake verification pipeline started.",
    )


@router.get("/audio/{investigation_id}", response_model=InvestigationDetailOut)
def get_audio_analysis(
    investigation_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    inv = (
        db.query(Investigation)
        .filter(
            Investigation.id == investigation_id,
            Investigation.user_id == current_user.id,
            Investigation.content_type == "audio",
        )
        .first()
    )
    if not inv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Audio investigation not found.")
    return _serialize_investigation(inv)


@router.post(
    "/text",
    response_model=InvestigationCreatedOut,
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(enforce_analysis_rate_limit)],
)
async def analyze_text(
    payload: TextAnalysisRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    clean_text = sanitize_text(payload.text, 20000)
    clean_url = payload.article_url

    if not clean_text and not clean_url:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please provide text content or a valid article URL to analyze.",
        )

    default_title = (
        f"Text Investigation: {clean_text[:70]}..."
        if clean_text and len(clean_text) > 70
        else (f"Text Investigation: {clean_text}" if clean_text else f"Article Verification: {clean_url}")
    )
    inv = Investigation(
        user_id=current_user.id,
        title=sanitize_text(payload.title, 200) or default_title[:200],
        content_type="text",
        status="processing",
        current_stage="intake",
        progress_percent=10,
        stages_status=initial_stages("text"),
        source_url=clean_url,
        submitted_context=sanitize_text(payload.context, 4000) or None,
    )
    db.add(inv)
    db.commit()
    db.refresh(inv)

    demo_mode = (
        payload.use_demo_fallback
        if payload.use_demo_fallback is not None
        else bool(current_user.preferred_demo_mode and settings.DEMO_MODE)
    )
    engine = OrchestrationEngine()
    background_tasks.add_task(
        engine.run_text_pipeline,
        inv.id,
        clean_text or None,
        clean_url,
        demo_mode,
    )

    return InvestigationCreatedOut(
        investigation_id=inv.id,
        status=inv.status,
        current_stage=inv.current_stage,
        message="Text verification pipeline started.",
    )


@router.get("/text/{investigation_id}", response_model=InvestigationDetailOut)
def get_text_analysis(
    investigation_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    inv = (
        db.query(Investigation)
        .filter(
            Investigation.id == investigation_id,
            Investigation.user_id == current_user.id,
            Investigation.content_type == "text",
        )
        .first()
    )
    if not inv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Text investigation not found.")
    return _serialize_investigation(inv)
