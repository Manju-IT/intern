"""Classification API endpoints."""

import logging
import threading
from typing import Optional
from collections import defaultdict
from datetime import datetime

# pyrefly: ignore [missing-import]
from fastapi import APIRouter, Depends, HTTPException, Query

# pyrefly: ignore [missing-import]
from sqlalchemy.orm import Session
# pyrefly: ignore [missing-import]
from sqlalchemy import func

from db.database import get_db, SessionLocal
from models.call_transcript import CallTranscript
from models.call_classification import CallClassification
from repositories.transcript_repository import TranscriptRepository
from repositories.classification_repository import ClassificationRepository
from schemas.classification import (
    ClassificationRequest,
    ClassificationResponse,
    StoredClassificationResponse,
)
from services.classifier.classifier import ClassifierService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/classify", tags=["classification"])

# Global classification progress state
classification_lock = threading.Lock()
is_classifying = False


def run_classification_in_background():
    global is_classifying
    with classification_lock:
        if is_classifying:
            return
        is_classifying = True

    try:
        db = SessionLocal()
        transcript_repo = TranscriptRepository(db)
        classification_repo = ClassificationRepository(db)

        while True:
            # Fetch batch of 50 unclassified records
            batch = transcript_repo.get_unclassified(batch_size=50)
            if not batch:
                break

            records = []
            for row in batch:
                source_id = row.id
                transcript_data = row.transcript
                call_id = (
                    str(row.call_record_id)
                    if row.call_record_id
                    else ClassifierService.extract_call_id(transcript_data, source_id)
                )

                result = classifier_service.classify(transcript_data)

                records.append(
                    {
                        "source_id": source_id,
                        "call_id": call_id,
                        "clinic_name": result.clinic_name,
                        "primary_intent": result.primary_intent,
                        "secondary_intent": result.secondary_intent,
                        "outcome": result.outcome,
                        "raw_label": result.raw_label,
                        "transcript": transcript_data,
                        "created_at": row.created_at,
                    }
                )

            classification_repo.save_batch(records)
            logger.info(
                "Background batch classification completed for %d records.",
                len(records),
            )
    except Exception as e:
        logger.error("Background classification error: %s", str(e))
    finally:
        with classification_lock:
            is_classifying = False

# Singleton service instances
classifier_service = ClassifierService()


@router.post(
    "",
    response_model=ClassificationResponse,
    summary="Classify a transcript",
    description="Classify a transcript provided in the request body without storing.",
)
async def classify_transcript(
    request: ClassificationRequest,
) -> ClassificationResponse:
    """Classify a transcript directly from the request body.

    Args:
        request: Classification request containing transcript data.

    Returns:
        ClassificationResponse with detected intents and outcome.
    """
    try:
        result = classifier_service.classify(request.transcript)
        return ClassificationResponse(
            clinic_name=result.clinic_name,
            primary_intent=result.primary_intent,
            secondary_intent=result.secondary_intent,
            outcome=result.outcome,
            raw_label=result.raw_label,
        )
    except Exception as e:
        logger.error("Classification failed: %s", str(e))
        raise HTTPException(
            status_code=500,
            detail=f"Classification failed: {str(e)}",
        )


@router.post(
    "/batch",
    response_model=dict,
    summary="Batch classify all transcripts",
    description="Classify all unclassified transcripts and store results.",
)
async def classify_all(
    db: Session = Depends(get_db),
    batch_size: int = 500,
) -> dict:
    """Batch classify all transcripts.

    Args:
        db: Database session dependency.
        batch_size: Number of records per batch.

    Returns:
        Summary dictionary with total classified count.
    """
    transcript_repo = TranscriptRepository(db)
    classification_repo = ClassificationRepository(db)

    total = 0
    try:
        for batch in transcript_repo.get_all_batched(batch_size):
            records = []
            for row in batch:
                source_id = row.id
                transcript_data = row.transcript
                call_id = (
                    str(row.call_record_id)
                    if row.call_record_id
                    else ClassifierService.extract_call_id(transcript_data, source_id)
                )

                result = classifier_service.classify(transcript_data)

                records.append(
                    {
                        "source_id": source_id,
                        "call_id": call_id,
                        "clinic_name": result.clinic_name,
                        "primary_intent": result.primary_intent,
                        "secondary_intent": result.secondary_intent,
                        "outcome": result.outcome,
                        "raw_label": result.raw_label,
                        "transcript": transcript_data,
                        "created_at": row.created_at,
                    }
                )

                total += 1

            classification_repo.save_batch(records)
            logger.info("Processed batch of %d records.", len(records))

    except Exception as e:
        logger.error("Batch classification failed: %s", str(e))
        raise HTTPException(
            status_code=500,
            detail=f"Batch classification failed: {str(e)}",
        )

    return {"message": "Classification completed.", "total_classified": total}


@router.post(
    "/{source_id}",
    response_model=StoredClassificationResponse,
    summary="Classify and store a transcript by ID",
    description="Fetch a transcript by source ID, classify it, and store the result.",
)
async def classify_by_id(
    source_id: int,
    db: Session = Depends(get_db),
) -> StoredClassificationResponse:
    """Fetch, classify, and store a transcript by its source ID.

    Args:
        source_id: The transcript's primary key.
        db: Database session dependency.

    Returns:
        StoredClassificationResponse with the saved classification.

    Raises:
        HTTPException: If transcript not found or classification fails.
    """
    transcript_repo = TranscriptRepository(db)
    classification_repo = ClassificationRepository(db)

    transcript = transcript_repo.get_by_id(source_id)
    if not transcript:
        raise HTTPException(
            status_code=404,
            detail=f"Transcript with ID {source_id} not found.",
        )

    try:
        transcript_data = transcript.transcript
        call_id = (
            str(transcript.call_record_id)
            if transcript.call_record_id
            else ClassifierService.extract_call_id(transcript_data, source_id)
        )

        result = classifier_service.classify(transcript_data)

        saved = classification_repo.save(
            source_id=source_id,
            call_id=call_id,
            clinic_name=result.clinic_name,
            primary_intent=result.primary_intent,
            secondary_intent=result.secondary_intent,
            outcome=result.outcome,
            raw_label=result.raw_label,
            transcript=transcript_data,
            created_at=transcript.created_at,
        )

        return StoredClassificationResponse(
            id=saved.id,
            source_id=saved.source_id,
            call_id=saved.call_id,
            clinic_name=saved.clinic_name,
            primary_intent=saved.primary_intent,
            secondary_intent=saved.secondary_intent,
            outcome=saved.outcome,
            raw_label=saved.raw_label,
            classified_at=saved.classified_at,
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Classification failed for source_id %s: %s", source_id, str(e))
        raise HTTPException(
            status_code=500,
            detail=f"Classification failed: {str(e)}",
        )





@router.get(
    "/status",
    summary="Get classification progress status",
)
async def get_classification_status(
    db: Session = Depends(get_db),
):
    total_transcripts = db.query(CallTranscript).count()
    total_classified = db.query(CallClassification).count()
    return {
        "total_transcripts": total_transcripts,
        "total_classified": total_classified,
        "is_classifying": is_classifying,
    }


@router.get(
    "/dashboard",
    summary="Get classification dashboard statistics",
)
async def get_dashboard_stats(
    start_date: Optional[str] = Query(None, description="Filter start date (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="Filter end date (YYYY-MM-DD)"),
    db: Session = Depends(get_db),
):
    total_transcripts = db.query(CallTranscript).count()
    total_classified = db.query(CallClassification).count()

    # Trigger background classification if there are unclassified records and it's not already running
    global is_classifying
    if total_classified < total_transcripts and not is_classifying:
        thread = threading.Thread(target=run_classification_in_background)
        thread.daemon = True
        thread.start()

    # Query all classification records
    query = db.query(CallClassification)
    if start_date:
        try:
            start = datetime.strptime(start_date, "%Y-%m-%d")
            query = query.filter(CallClassification.created_at >= start)
        except ValueError:
            pass
    if end_date:
        try:
            end = datetime.strptime(end_date, "%Y-%m-%d")
            query = query.filter(CallClassification.created_at <= end)
        except ValueError:
            pass

    records = query.all()

    if not records:
        return {
            "total_calls": 0,
            "clinics_count": 0,
            "unclassified_count": 0,
            "unclassified_pct": 0,
            "peak_month_label": "",
            "peak_month_value": 0,
            "intent_distribution": [],
            "monthly_volume": [],
            "min_date": None,
            "max_date": None,
            "is_classifying": is_classifying,
            "total_transcripts": total_transcripts,
            "total_classified": total_classified,
        }

    total_calls = len(records)
    clinics_count = len(set(r.clinic_name for r in records if r.clinic_name))

    unclassified_calls = sum(1 for r in records if r.primary_intent in ["No User Request", "Unclassified Request"])
    unclassified_pct = (
        round((unclassified_calls / total_calls) * 100, 1) if total_calls > 0 else 0
    )

    month_totals = defaultdict(int)
    for r in records:
        if r.created_at:
            month_str = r.created_at.strftime("%b-%y")
            month_totals[month_str] += 1

    peak_month_label = ""
    peak_month_value = 0
    if month_totals:
        peak_month = max(month_totals, key=month_totals.get)
        peak_month_value = month_totals[peak_month]
        try:
            peak_month_label = datetime.strptime(peak_month, "%b-%y").strftime("%b %Y")
        except ValueError:
            peak_month_label = peak_month

    intent_counts = defaultdict(int)
    for r in records:
        if r.primary_intent:
            intent_counts[r.primary_intent] += 1
    intent_distribution = [{"name": k, "value": v} for k, v in intent_counts.items()]

    month_agg = defaultdict(int)
    month_date_map = {}
    for r in records:
        if r.created_at:
            month_str = r.created_at.strftime("%b-%y")
            month_agg[month_str] += 1
            first_day = r.created_at.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            month_date_map[month_str] = first_day

    monthly_volume = sorted(
        [{"month": m, "volume": v} for m, v in month_agg.items()],
        key=lambda x: month_date_map.get(x["month"], datetime.now()),
    )

    valid_dates = [r.created_at for r in records if r.created_at]
    min_date_res = min(valid_dates) if valid_dates else None
    max_date_res = max(valid_dates) if valid_dates else None

    return {
        "total_calls": total_calls,
        "clinics_count": clinics_count,
        "unclassified_count": unclassified_calls,
        "unclassified_pct": unclassified_pct,
        "peak_month_label": peak_month_label,
        "peak_month_value": peak_month_value,
        "intent_distribution": intent_distribution,
        "monthly_volume": monthly_volume,
        "min_date": min_date_res.isoformat() if min_date_res else None,
        "max_date": max_date_res.isoformat() if max_date_res else None,
        "is_classifying": is_classifying,
        "total_transcripts": total_transcripts,
        "total_classified": total_classified,
    }


@router.get("/monthly-intents")
def get_monthly_intents(
    month: str = Query(..., description="Month string e.g. 'Jun-26'"),
    db: Session = Depends(get_db),
):
    try:
        dt = datetime.strptime(month, "%b-%y")
        start_date = dt.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        if dt.month == 12:
            end_date = dt.replace(year=dt.year + 1, month=1, day=1)
        else:
            end_date = dt.replace(month=dt.month + 1, day=1)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid month format: {str(e)}")

    results = (
        db.query(CallClassification.primary_intent, func.count(CallClassification.id).label("total"))
        .filter(CallClassification.created_at >= start_date)
        .filter(CallClassification.created_at < end_date)
        .group_by(CallClassification.primary_intent)
        .all()
    )

    target_intents = [
        "Cancel Appointment",
        "Front Desk Request",
        "Medication Refill Request",
        "Reschedule Appointment",
        "Schedule Appointment",
    ]

    chart_data = []
    found_intents = {r[0]: r[1] for r in results}

    for intent in target_intents:
        val = found_intents.get(intent, 0)
        chart_data.append({"intent_name": intent, "total": val})

    total_month_calls = sum(found_intents.values())
    target_sum = sum(item["total"] for item in chart_data)
    other_sum = max(0, total_month_calls - target_sum)

    if other_sum > 0:
        chart_data.append({"intent_name": "Other Intents", "total": other_sum})

    return chart_data


@router.delete("/clear")
def clear_table(db: Session = Depends(get_db)):
    db.query(CallClassification).delete()
    db.commit()
    return {"status": "cleared"}


@router.get(
    "/recent",
    summary="Get recent classification records",
)
async def get_recent_classifications(
    limit: int = Query(10, description="Number of records to return"),
    db: Session = Depends(get_db),
):
    results = (
        db.query(CallClassification)
        .order_by(CallClassification.classified_at.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "id": r.id,
            "source_id": r.source_id,
            "call_id": r.call_id,
            "clinic_name": r.clinic_name,
            "primary_intent": r.primary_intent,
            "secondary_intent": r.secondary_intent,
            "outcome": r.outcome,
            "raw_label": r.raw_label,
            "transcript": r.transcript,
            "classified_at": r.classified_at.isoformat() if r.classified_at else None,
        }
        for r in results
    ]


@router.get(
    "/{source_id}",
    response_model=Optional[StoredClassificationResponse],
    summary="Get stored classification",
    description="Retrieve a previously stored classification by source ID.",
)
async def get_classification(
    source_id: int,
    db: Session = Depends(get_db),
) -> Optional[StoredClassificationResponse]:
    """Retrieve a stored classification by source ID.

    Args:
        source_id: The source transcript ID.
        db: Database session dependency.

    Returns:
        StoredClassificationResponse if found, None otherwise.
    """
    classification_repo = ClassificationRepository(db)

    result = classification_repo.find_by_source(source_id)
    if not result:
        return None

    return StoredClassificationResponse(
        id=result.id,
        source_id=result.source_id,
        call_id=result.call_id,
        clinic_name=result.clinic_name,
        primary_intent=result.primary_intent,
        secondary_intent=result.secondary_intent,
        outcome=result.outcome,
        raw_label=result.raw_label,
        classified_at=result.classified_at,
    )
