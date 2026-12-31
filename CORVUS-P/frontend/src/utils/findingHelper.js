/**
 * Shared helper for vulnerability validation classification across CORVUS.
 *
 * Evidence-based validation (backend/core/finding_validation.py) is the
 * primary source of truth when `validation_status` is present. Legacy
 * AI-Brain/RF heuristics are only used as a fallback for older persisted
 * scans that do not have a validation_status yet.
 */

export const VALIDATION_STATUSES = ['CONFIRMED', 'LIKELY', 'INCONCLUSIVE', 'REJECTED'];

export const getValidationStatus = (f) => {
    if (!f || typeof f !== 'object') return null;
    const status = String(f.validation_status || '').toUpperCase();
    return VALIDATION_STATUSES.includes(status) ? status : null;
};

export const getValidationStatusMeta = (f) => {
    const status = getValidationStatus(f);
    switch (status) {
        case 'CONFIRMED':
            return { label: 'Confirmed', tone: 'emerald', description: 'Bukti mentah memenuhi klaim.' };
        case 'LIKELY':
            return { label: 'Likely', tone: 'amber', description: 'Bukti kuat, masih ada komponen yang belum lengkap.' };
        case 'INCONCLUSIVE':
            return { label: 'Inconclusive', tone: 'slate', description: 'Bukti belum cukup; perlu verifikasi manual.' };
        case 'REJECTED':
            return { label: 'Rejected', tone: 'red', description: 'Bukti yang ada menentang klaim.' };
        default:
            return { label: 'Unvalidated', tone: 'slate', description: 'Belum ada status validasi berbasis bukti.' };
    }
};

export const AI_VALIDATION_STATES = [
    'validated_confirmed',
    'validated_rejected',
    'manual_review_required',
    'unvalidated',
    'validation_error',
];

/**
 * Mirrors backend/core/ai_verdict.py::classify_validation_state.
 * Manual Review is NOT a validated final result, and RF/composite confidence
 * is never used as a validation state.
 */
export const getAiValidationState = (f) => {
    if (!f || typeof f !== 'object') return 'unvalidated';
    const val = f.ai_brain_validation || f.ai_validation;
    const verdict = String(f.ai_brain_verdict || '').trim().toLowerCase();
    const status = String(f.ai_brain_status || '').trim().toLowerCase();

    if (val && typeof val === 'object' && Object.keys(val).length > 0) {
        if (val.is_valid === true || verdict === 'true positive') return 'validated_confirmed';
        if (verdict.startsWith('manual') || f.ai_brain_manual_review === true) return 'manual_review_required';
        if (verdict.startsWith('false')) return 'validated_rejected';
        const reasoning = String(val.reasoning || '').trim().toLowerCase();
        if (reasoning.startsWith('manual_review_required') || reasoning.startsWith('manual review')) {
            return 'manual_review_required';
        }
        const conf = Number(val.confidence_score);
        if (!isNaN(conf) && conf < 0.70) return 'manual_review_required';
        return 'validated_rejected';
    }

    if (f.ai_brain_manual_review === true || verdict.startsWith('manual')) return 'manual_review_required';
    if (
        f.ai_brain_validation_error === true ||
        ['validation error', 'heuristic fallback', 'fallback', 'unavailable', 'error'].some(m => status.includes(m))
    ) {
        return 'validation_error';
    }
    return 'unvalidated';
};

export const getAiValidationCounts = (findings = []) => {
    const counts = {
        validated_confirmed: 0,
        validated_rejected: 0,
        manual_review_required: 0,
        unvalidated: 0,
        validation_error: 0,
        total: 0,
        validated_total: 0,
    };
    (findings || []).forEach(f => {
        const state = getAiValidationState(f);
        counts[state] = (counts[state] || 0) + 1;
        counts.total += 1;
    });
    counts.validated_total = counts.validated_confirmed + counts.validated_rejected;
    return counts;
};

export const isFindingTruePositive = (f) => {
    if (!f || typeof f !== 'object') return false;

    // 1. Evidence-based validation status takes precedence. Only CONFIRMED
    //    counts as a verified true positive; likely/inconclusive/rejected do not.
    const status = getValidationStatus(f);
    if (status) return status === 'CONFIRMED';

    // 2. Legacy fallback: only an explicit AI/validator valid verdict. RF
    //    predictions and composite confidence are advisory and never promote
    //    a finding to True Positive.
    const aiVal = f.ai_brain_validation || f.ai_validation;
    if (aiVal && typeof aiVal.is_valid === 'boolean' && aiVal.is_valid === true) return true;
    if (f.ai_brain_valid === true) return true;

    return false;
};

/**
 * False Positive must be explicit evidence-based REJECTED or an explicit AI
 * rejection. Absence of TP / Manual Review / unvalidated is NOT a False Positive.
 */
export const isFindingFalsePositive = (f) => {
    if (!f || typeof f !== 'object') return false;
    const status = getValidationStatus(f);
    if (status) return status === 'REJECTED';
    return getAiValidationState(f) === 'validated_rejected';
};

export const isFindingManualReview = (f) => getAiValidationState(f) === 'manual_review_required';

export const isFindingUnvalidated = (f) => {
    const state = getAiValidationState(f);
    return state === 'unvalidated' || state === 'validation_error';
};

export const getFindingConfidenceScore = (f) => {
    if (!f || typeof f !== 'object') return 0;
    // Evidence-based validation confidence is separate from RF/legacy confidence.
    if (getValidationStatus(f) && f.validation_confidence_pct !== undefined && f.validation_confidence_pct !== null) {
        const vc = Number(f.validation_confidence_pct);
        if (!isNaN(vc)) return Math.round(vc);
    }
    const rf = f.rf_validation;
    const aiVal = f.ai_brain_validation || f.ai_validation;
    const cs = f.confidence_score ?? rf?.confidence_pct ?? (aiVal?.confidence_score ? Math.round(aiVal.confidence_score * 100) : null);
    if (cs !== null && !isNaN(Number(cs))) {
        return Math.round(Number(cs));
    }
    return isFindingTruePositive(f) ? 85 : 25;
};
