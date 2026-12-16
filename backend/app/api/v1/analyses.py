"""Core `/v1/analyses*` endpoints with 8-layer scraping, 24h cache & atomic credits (T20)."""

from __future__ import annotations

import logging
import math
import time
import uuid
from datetime import UTC, datetime, timedelta
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query, Request, Response
from sqlalchemy import func, or_, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.analysis.pipeline import analyze_article, generate_analysis_id
from app.api.deps import Principal, require_scope
from app.billing.credits import (
    commit_credit,
    consume_api_quota,
    refund_api_quota,
    release_credit,
    reserve_credit,
)
from app.billing.rate_limit import RateLimitResult, check_and_increment_rate_limit
from app.core.errors import AppProblemException, ErrorCode
from app.db.models import Analysis, AnalysisCache, Organization, UsageLog, User
from app.db.session import get_db
from app.ml.predictor import SentimentPredictor
from app.nlp.segmenter import clean_news_boilerplate
from app.schemas.analysis import (
    AnalysisHistoryItem,
    AnalysisResponse,
    PaginatedHistoryResponse,
    TextAnalysisRequest,
    UrlAnalysisRequest,
)
from app.schemas.common import SentimentLabel
from app.scraper.extractor import MAX_WORD_COUNT, MIN_WORD_COUNT, extract_article_from_html
from app.scraper.fetcher import fetch_html
from app.scraper.language import is_indonesian
from app.scraper.validator import validate_and_normalize_url

logger = logging.getLogger("kabarindong.analyses")

CACHE_TTL_HOURS = 24
HISTORY_LIST_RATE_LIMIT = 30
ANALYSIS_DETAIL_RATE_LIMIT = 60

router = APIRouter(prefix="/v1", tags=["Analyses"])


def _get_predictor(request: Request) -> SentimentPredictor:
    predictor: SentimentPredictor | None = getattr(request.app.state, "predictor", None)
    if predictor is None:
        raise AppProblemException(
            ErrorCode.INTERNAL_ERROR,
            status_code=503,
            title="Model analisis belum siap",
            detail="Model ML belum dimuat pada server. Silakan coba beberapa saat lagi.",
        )
    return predictor


def _get_allowed_test_origins(request: Request) -> frozenset[tuple[str, int]]:
    raw = getattr(request.app.state, "allowed_test_origins", None)
    if isinstance(raw, frozenset):
        return raw
    return frozenset()


def _apply_headers(
    response: Response,
    rl: RateLimitResult,
    *,
    quota_remaining: int | None = None,
) -> None:
    for key, value in rl.to_headers().items():
        response.headers[key] = value
    if quota_remaining is not None:
        response.headers["X-Quota-Remaining"] = str(max(0, quota_remaining))


def _get_quota_remaining(db: Session, principal: Principal) -> int:
    if principal.channel == "api" and principal.org_id is not None:
        org = db.get(Organization, principal.org_id)
        if org is None:
            return 0
        return max(0, int(org.api_quota_total) - int(org.api_quota_used))
    if principal.user_id is not None:
        user = db.get(User, principal.user_id)
        if user is None:
            return 0
        return max(0, int(user.credit_balance))
    return 0


def _record_usage_log(
    db: Session,
    *,
    principal: Principal,
    endpoint: str,
    status_code: int,
    error_code: str | None,
    latency_ms: int,
) -> None:
    try:
        db.add(
            UsageLog(
                user_id=principal.user_id,
                api_key_id=principal.api_key_id,
                endpoint=endpoint,
                status_code=status_code,
                error_code=error_code,
                latency_ms=max(0, latency_ms),
            )
        )
        db.commit()
    except Exception:
        db.rollback()
        logger.warning("usage_log_insert_failed", exc_info=True)


def _find_same_account_cache(
    db: Session,
    *,
    principal: Principal,
    url_hash: str,
    model_version: str,
    cutoff: datetime,
) -> Analysis | None:
    owner_filter = (
        Analysis.org_id == principal.org_id
        if principal.channel == "api"
        else Analysis.user_id == principal.user_id
    )
    stmt = (
        select(Analysis)
        .where(
            owner_filter,
            Analysis.url_hash == url_hash,
            Analysis.model_version == model_version,
            Analysis.created_at >= cutoff,
        )
        .order_by(Analysis.created_at.desc())
        .limit(1)
    )
    return db.execute(stmt).scalar_one_or_none()


def _find_cross_account_cache(
    db: Session,
    *,
    url_hash: str,
    model_version: str,
    now: datetime,
) -> AnalysisCache | None:
    stmt = (
        select(AnalysisCache)
        .where(
            AnalysisCache.url_hash == url_hash,
            AnalysisCache.model_version == model_version,
            AnalysisCache.expires_at > now,
        )
        .limit(1)
    )
    return db.execute(stmt).scalar_one_or_none()


def _upsert_analysis_cache(
    db: Session,
    *,
    url_hash: str,
    canonical_url: str,
    model_version: str,
    result_snapshot: dict[str, Any],
    expires_at: datetime,
) -> None:
    stmt = (
        pg_insert(AnalysisCache)
        .values(
            url_hash=url_hash,
            canonical_url=canonical_url,
            model_version=model_version,
            result_snapshot=result_snapshot,
            expires_at=expires_at,
        )
        .on_conflict_do_update(
            index_elements=[AnalysisCache.url_hash],
            set_={
                "canonical_url": canonical_url,
                "model_version": model_version,
                "result_snapshot": result_snapshot,
                "expires_at": expires_at,
                "created_at": datetime.now(UTC),
            },
        )
    )
    db.execute(stmt)


def _save_analysis_row(
    db: Session,
    *,
    principal: Principal,
    analysis: AnalysisResponse,
    canonical_url: str | None,
    url_hash: str | None,
) -> None:
    row = Analysis(
        id=analysis.id,
        user_id=principal.user_id if principal.channel == "web" else None,
        org_id=principal.org_id if principal.channel == "api" else None,
        api_key_id=principal.api_key_id,
        channel=principal.channel,
        input_type=analysis.article.input_type,
        canonical_url=canonical_url,
        url_hash=url_hash,
        portal=analysis.article.portal,
        title=analysis.article.title,
        label=analysis.sentiment.label,
        confidence=analysis.sentiment.confidence,
        net_tone=analysis.sentiment.net_tone,
        intensity=analysis.sentiment.intensity,
        is_mixed=analysis.sentiment.mixed,
        low_confidence=analysis.sentiment.low_confidence,
        result=analysis.model_dump(mode="json"),
        schema_version=analysis.schema_version,
        model_version=analysis.model_version,
        processing_ms=analysis.processing_time_ms,
        created_at=analysis.created_at,
    )
    db.add(row)


def _clone_cached_snapshot(
    snapshot: dict[str, Any],
    *,
    new_id: str,
    created_at: datetime,
    elapsed_ms: int,
) -> AnalysisResponse:
    cloned = dict(snapshot)
    cloned["id"] = new_id
    cloned["cached"] = True
    cloned["created_at"] = created_at
    cloned["processing_time_ms"] = max(0, elapsed_ms)
    return AnalysisResponse.model_validate(cloned)


def _hold_credit_or_quota(db: Session, principal: Principal) -> tuple[uuid.UUID | None, int]:
    """Atomically reserve 1 Web credit or consume 1 B2B API quota unit."""
    if principal.channel == "api":
        if principal.org_id is None:
            raise AppProblemException(ErrorCode.FORBIDDEN)
        remaining = consume_api_quota(db, org_id=principal.org_id)
        return None, remaining

    if principal.user_id is None:
        raise AppProblemException(ErrorCode.UNAUTHORIZED)
    res = reserve_credit(db, user_id=principal.user_id)
    return res.reservation_id, res.remaining_balance


def _release_credit_or_quota(
    db: Session,
    principal: Principal,
    reservation_id: uuid.UUID | None,
) -> None:
    """Safely refund reserved credit or consumed API quota upon failure or cache reuse."""
    try:
        db.rollback()
        if principal.channel == "api" and principal.org_id is not None:
            refund_api_quota(db, org_id=principal.org_id)
        elif reservation_id is not None:
            release_credit(db, reservation_id=reservation_id)
    except Exception:
        db.rollback()
        logger.exception("credit_or_quota_release_failed")


def _escape_like(term: str) -> str:
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


@router.post("/analyses", response_model=AnalysisResponse, operation_id="createUrlAnalysis")
def create_url_analysis(
    payload: UrlAnalysisRequest,
    request: Request,
    response: Response,
    principal: Annotated[Principal, Depends(require_scope("analyses:write"))],
    db: Annotated[Session, Depends(get_db)],
) -> AnalysisResponse:
    """Validate URL (8 layers), extract Indonesian news article, and return K1-K8 analysis."""
    t0 = time.perf_counter()
    predictor = _get_predictor(request)
    allowed_test_origins = _get_allowed_test_origins(request)
    allow_non_standard = bool(allowed_test_origins)

    rl = check_and_increment_rate_limit(
        db,
        bucket_key=principal.rate_limit_bucket_key,
        limit=principal.rate_limit_per_min,
    )

    # L1-L4 validation before touching any credits (guarantees credit_charged=false)
    try:
        validated = validate_and_normalize_url(
            payload.url,
            allow_non_standard_ports=allow_non_standard,
        )
    except AppProblemException as exc:
        _record_usage_log(
            db,
            principal=principal,
            endpoint="/v1/analyses",
            status_code=exc.status_code,
            error_code=exc.code.value,
            latency_ms=int((time.perf_counter() - t0) * 1000),
        )
        raise

    now = datetime.now(UTC)
    cutoff = now - timedelta(hours=CACHE_TTL_HOURS)

    # 1. Same-account 24h cache hit -> 0 credit charged
    same_hit = _find_same_account_cache(
        db,
        principal=principal,
        url_hash=validated.url_hash,
        model_version=predictor.model_version,
        cutoff=cutoff,
    )
    if same_hit is not None:
        cached_resp = AnalysisResponse.model_validate(same_hit.result).model_copy(
            update={"cached": True}
        )
        quota_rem = _get_quota_remaining(db, principal)
        _apply_headers(response, rl, quota_remaining=quota_rem)
        _record_usage_log(
            db,
            principal=principal,
            endpoint="/v1/analyses",
            status_code=200,
            error_code=None,
            latency_ms=int((time.perf_counter() - t0) * 1000),
        )
        return cached_resp

    # 2. Cross-account 24h cache hit -> 1 credit charged, skip scraping & ML
    cross_hit = _find_cross_account_cache(
        db,
        url_hash=validated.url_hash,
        model_version=predictor.model_version,
        now=now,
    )
    if cross_hit is not None:
        reservation_id, quota_rem = _hold_credit_or_quota(db, principal)
        try:
            elapsed_ms = int((time.perf_counter() - t0) * 1000)
            cloned = _clone_cached_snapshot(
                cross_hit.result_snapshot,
                new_id=generate_analysis_id(),
                created_at=now,
                elapsed_ms=elapsed_ms,
            )
            _save_analysis_row(
                db,
                principal=principal,
                analysis=cloned,
                canonical_url=cross_hit.canonical_url,
                url_hash=cross_hit.url_hash,
            )
            db.commit()
            if reservation_id is not None:
                commit_credit(db, reservation_id=reservation_id, analysis_id=cloned.id)

            _apply_headers(response, rl, quota_remaining=quota_rem)
            _record_usage_log(
                db,
                principal=principal,
                endpoint="/v1/analyses",
                status_code=200,
                error_code=None,
                latency_ms=int((time.perf_counter() - t0) * 1000),
            )
            return cloned
        except Exception as exc:
            _release_credit_or_quota(db, principal, reservation_id)
            err_code = exc.code.value if isinstance(exc, AppProblemException) else "INTERNAL_ERROR"
            status_code = exc.status_code if isinstance(exc, AppProblemException) else 500
            _record_usage_log(
                db,
                principal=principal,
                endpoint="/v1/analyses",
                status_code=status_code,
                error_code=err_code,
                latency_ms=int((time.perf_counter() - t0) * 1000),
            )
            raise

    # 3. Full scraping & analysis pipeline under atomic credit/quota hold
    reservation_id, quota_rem = _hold_credit_or_quota(db, principal)
    try:
        fetched = fetch_html(payload.url, allowed_test_origins=allowed_test_origins)
        extracted = extract_article_from_html(
            fetched.html,
            fetched.final_url,
            allow_non_standard_ports=allow_non_standard,
        )

        # Re-check same-account 24h cache on resolved canonical URL hash (0 credit)
        if extracted.url_hash != validated.url_hash:
            canonical_same = _find_same_account_cache(
                db,
                principal=principal,
                url_hash=extracted.url_hash,
                model_version=predictor.model_version,
                cutoff=cutoff,
            )
            if canonical_same is not None:
                _release_credit_or_quota(db, principal, reservation_id)
                cached_resp = AnalysisResponse.model_validate(canonical_same.result).model_copy(
                    update={"cached": True}
                )
                refreshed_quota = _get_quota_remaining(db, principal)
                _apply_headers(response, rl, quota_remaining=refreshed_quota)
                _record_usage_log(
                    db,
                    principal=principal,
                    endpoint="/v1/analyses",
                    status_code=200,
                    error_code=None,
                    latency_ms=int((time.perf_counter() - t0) * 1000),
                )
                return cached_resp

            canonical_cross = _find_cross_account_cache(
                db,
                url_hash=extracted.url_hash,
                model_version=predictor.model_version,
                now=now,
            )
            if canonical_cross is not None:
                elapsed_ms = int((time.perf_counter() - t0) * 1000)
                cloned = _clone_cached_snapshot(
                    canonical_cross.result_snapshot,
                    new_id=generate_analysis_id(),
                    created_at=now,
                    elapsed_ms=elapsed_ms,
                )
                _save_analysis_row(
                    db,
                    principal=principal,
                    analysis=cloned,
                    canonical_url=extracted.canonical_url,
                    url_hash=extracted.url_hash,
                )
                db.commit()
                if reservation_id is not None:
                    commit_credit(db, reservation_id=reservation_id, analysis_id=cloned.id)
                _apply_headers(response, rl, quota_remaining=quota_rem)
                _record_usage_log(
                    db,
                    principal=principal,
                    endpoint="/v1/analyses",
                    status_code=200,
                    error_code=None,
                    latency_ms=int((time.perf_counter() - t0) * 1000),
                )
                return cloned

        result = analyze_article(
            title=extracted.title,
            content=extracted.content,
            predictor=predictor,
            input_type="url",
            url=extracted.canonical_url,
            portal=extracted.portal,
            published_at=extracted.published_at,
        )
        total_ms = max(result.processing_time_ms, int((time.perf_counter() - t0) * 1000))
        result = result.model_copy(update={"processing_time_ms": total_ms})

        _save_analysis_row(
            db,
            principal=principal,
            analysis=result,
            canonical_url=extracted.canonical_url,
            url_hash=extracted.url_hash,
        )
        expires_at = datetime.now(UTC) + timedelta(hours=CACHE_TTL_HOURS)
        snapshot = result.model_dump(mode="json")
        _upsert_analysis_cache(
            db,
            url_hash=extracted.url_hash,
            canonical_url=extracted.canonical_url,
            model_version=predictor.model_version,
            result_snapshot=snapshot,
            expires_at=expires_at,
        )
        if validated.url_hash != extracted.url_hash:
            _upsert_analysis_cache(
                db,
                url_hash=validated.url_hash,
                canonical_url=extracted.canonical_url,
                model_version=predictor.model_version,
                result_snapshot=snapshot,
                expires_at=expires_at,
            )
        db.commit()

        if reservation_id is not None:
            commit_credit(db, reservation_id=reservation_id, analysis_id=result.id)

        _apply_headers(response, rl, quota_remaining=quota_rem)
        _record_usage_log(
            db,
            principal=principal,
            endpoint="/v1/analyses",
            status_code=200,
            error_code=None,
            latency_ms=int((time.perf_counter() - t0) * 1000),
        )
        return result
    except Exception as exc:
        _release_credit_or_quota(db, principal, reservation_id)
        err_code = exc.code.value if isinstance(exc, AppProblemException) else "INTERNAL_ERROR"
        status_code = exc.status_code if isinstance(exc, AppProblemException) else 500
        _record_usage_log(
            db,
            principal=principal,
            endpoint="/v1/analyses",
            status_code=status_code,
            error_code=err_code,
            latency_ms=int((time.perf_counter() - t0) * 1000),
        )
        raise


@router.post("/analyses/text", response_model=AnalysisResponse, operation_id="createTextAnalysis")
def create_text_analysis(
    payload: TextAnalysisRequest,
    request: Request,
    response: Response,
    principal: Annotated[Principal, Depends(require_scope("analyses:write"))],
    db: Annotated[Session, Depends(get_db)],
) -> AnalysisResponse:
    """Analyze Indonesian news sentiment from manually pasted title & content (100-10,000 words)."""
    t0 = time.perf_counter()
    predictor = _get_predictor(request)
    allowed_test_origins = _get_allowed_test_origins(request)

    rl = check_and_increment_rate_limit(
        db,
        bucket_key=principal.rate_limit_bucket_key,
        limit=principal.rate_limit_per_min,
    )

    # Validate word count (100-10,000) & language before holding credits
    try:
        clean_title = " ".join(payload.title.split())
        if len(clean_title) < 5:
            raise AppProblemException(
                ErrorCode.VALIDATION_ERROR,
                detail="Judul artikel minimal 5 karakter.",
            )

        clean_body = clean_news_boilerplate(payload.content)
        word_count = len(clean_body.split())
        if word_count < MIN_WORD_COUNT:
            raise AppProblemException(
                ErrorCode.CONTENT_TOO_SHORT,
                detail=(
                    f"Isi artikel terlalu pendek ({word_count} kata). "
                    f"Minimal {MIN_WORD_COUNT} kata diperlukan."
                ),
            )
        if word_count > MAX_WORD_COUNT:
            raise AppProblemException(
                ErrorCode.VALIDATION_ERROR,
                detail=(
                    f"Isi artikel melebihi batas maksimum {MAX_WORD_COUNT:,} kata "
                    f"(ditemukan {word_count:,} kata)."
                ),
            )

        if not is_indonesian(clean_body):
            raise AppProblemException(ErrorCode.NOT_INDONESIAN)

        clean_source_url: str | None = None
        if payload.source_url and payload.source_url.strip():
            validated_src = validate_and_normalize_url(
                payload.source_url,
                allow_non_standard_ports=bool(allowed_test_origins),
            )
            clean_source_url = validated_src.normalized_url

        clean_portal = payload.portal.strip() if payload.portal and payload.portal.strip() else None
    except AppProblemException as exc:
        _record_usage_log(
            db,
            principal=principal,
            endpoint="/v1/analyses/text",
            status_code=exc.status_code,
            error_code=exc.code.value,
            latency_ms=int((time.perf_counter() - t0) * 1000),
        )
        raise

    reservation_id, quota_rem = _hold_credit_or_quota(db, principal)
    try:
        result = analyze_article(
            title=clean_title,
            content=clean_body,
            predictor=predictor,
            input_type="text",
            url=clean_source_url,
            portal=clean_portal,
            published_at=None,
        )
        total_ms = max(result.processing_time_ms, int((time.perf_counter() - t0) * 1000))
        result = result.model_copy(update={"processing_time_ms": total_ms})

        _save_analysis_row(
            db,
            principal=principal,
            analysis=result,
            canonical_url=clean_source_url,
            url_hash=None,
        )
        db.commit()

        if reservation_id is not None:
            commit_credit(db, reservation_id=reservation_id, analysis_id=result.id)

        _apply_headers(response, rl, quota_remaining=quota_rem)
        _record_usage_log(
            db,
            principal=principal,
            endpoint="/v1/analyses/text",
            status_code=200,
            error_code=None,
            latency_ms=int((time.perf_counter() - t0) * 1000),
        )
        return result
    except Exception as exc:
        _release_credit_or_quota(db, principal, reservation_id)
        err_code = exc.code.value if isinstance(exc, AppProblemException) else "INTERNAL_ERROR"
        status_code = exc.status_code if isinstance(exc, AppProblemException) else 500
        _record_usage_log(
            db,
            principal=principal,
            endpoint="/v1/analyses/text",
            status_code=status_code,
            error_code=err_code,
            latency_ms=int((time.perf_counter() - t0) * 1000),
        )
        raise


@router.get("/analyses", response_model=PaginatedHistoryResponse, operation_id="listAnalyses")
def list_analyses(
    response: Response,
    principal: Annotated[Principal, Depends(require_scope("analyses:read"))],
    db: Annotated[Session, Depends(get_db)],
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    label: Annotated[SentimentLabel | None, Query()] = None,
    q: Annotated[str | None, Query(max_length=120)] = None,
) -> PaginatedHistoryResponse:
    """Return paginated analysis history owned by the authenticated user or organization."""
    rl = check_and_increment_rate_limit(
        db,
        bucket_key=f"list:{principal.rate_limit_bucket_key}",
        limit=max(HISTORY_LIST_RATE_LIMIT, principal.rate_limit_per_min),
    )

    owner_filter = (
        Analysis.org_id == principal.org_id
        if principal.channel == "api"
        else Analysis.user_id == principal.user_id
    )
    filters: list[Any] = [owner_filter]

    if label is not None:
        filters.append(Analysis.label == label)

    search_term = q.strip() if q else ""
    if search_term:
        pattern = f"%{_escape_like(search_term)}%"
        filters.append(
            or_(
                Analysis.title.ilike(pattern, escape="\\"),
                Analysis.portal.ilike(pattern, escape="\\"),
            )
        )

    total_items = int(
        db.execute(select(func.count()).select_from(Analysis).where(*filters)).scalar_one()
    )
    total_pages = math.ceil(total_items / page_size) if total_items > 0 else 0

    rows = (
        db.execute(
            select(Analysis)
            .where(*filters)
            .order_by(Analysis.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        .scalars()
        .all()
    )

    items = [
        AnalysisHistoryItem(
            id=row.id,
            input_type="url" if row.input_type == "url" else "text",
            portal=row.portal,
            title=row.title,
            label=(
                "positive"
                if row.label == "positive"
                else "negative"
                if row.label == "negative"
                else "neutral"
            ),
            confidence=float(row.confidence),
            mixed=bool(row.is_mixed),
            low_confidence=bool(row.low_confidence),
            created_at=row.created_at,
        )
        for row in rows
    ]

    _apply_headers(response, rl)
    return PaginatedHistoryResponse(
        items=items,
        page=page,
        page_size=page_size,
        total_items=total_items,
        total_pages=total_pages,
    )


@router.get("/analyses/{id}", response_model=AnalysisResponse, operation_id="getAnalysisDetail")
def get_analysis_detail(
    id: str,
    response: Response,
    principal: Annotated[Principal, Depends(require_scope("analyses:read"))],
    db: Annotated[Session, Depends(get_db)],
) -> AnalysisResponse:
    """Fetch full stored K1-K8 analysis detail with anti-IDOR ownership isolation (0 credits)."""
    rl = check_and_increment_rate_limit(
        db,
        bucket_key=f"detail:{principal.rate_limit_bucket_key}",
        limit=max(ANALYSIS_DETAIL_RATE_LIMIT, principal.rate_limit_per_min),
    )

    owner_filter = (
        Analysis.org_id == principal.org_id
        if principal.channel == "api"
        else Analysis.user_id == principal.user_id
    )
    row = db.execute(select(Analysis).where(Analysis.id == id, owner_filter)).scalar_one_or_none()
    if row is None:
        raise AppProblemException(ErrorCode.NOT_FOUND)

    _apply_headers(response, rl)
    return AnalysisResponse.model_validate(row.result)
