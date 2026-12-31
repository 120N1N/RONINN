import React, { useState, useEffect, useCallback } from 'react';
import { Database, Hash, UserCheck, AlertTriangle, Loader2, Lock } from 'lucide-react';

const API_BASE = import.meta.env.VITE_API_URL || "/api";
const GROUND_TRUTH_LABELS = ['CONFIRMED', 'REJECTED', 'LIKELY', 'INCONCLUSIVE'];

const STATUS_STYLES = {
    COMPLETE: 'bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-400 border-emerald-200 dark:border-emerald-500/40',
    PARTIAL: 'bg-amber-50 dark:bg-amber-950/40 text-amber-700 dark:text-amber-400 border-amber-200 dark:border-amber-500/40',
    NOT_CAPTURED_BY_SOURCE: 'bg-slate-100 dark:bg-slate-900/60 text-slate-600 dark:text-slate-300 border-slate-300 dark:border-slate-700',
    COLLECTION_FAILED: 'bg-red-50 dark:bg-red-950/40 text-red-700 dark:text-red-400 border-red-200 dark:border-red-500/40',
    NOT_APPLICABLE: 'bg-slate-100 dark:bg-slate-900/60 text-slate-500 border-slate-300 dark:border-slate-700',
};

const REVIEW_STYLES = {
    NO_REVIEW: 'bg-slate-100 dark:bg-slate-900/60 text-slate-600 dark:text-slate-300 border-slate-300 dark:border-slate-700',
    SINGLE_REVIEW_PENDING_SECOND_REVIEW: 'bg-amber-50 dark:bg-amber-950/40 text-amber-700 dark:text-amber-400 border-amber-200 dark:border-amber-500/40',
    TWO_REVIEWERS_AGREEMENT: 'bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-400 border-emerald-200 dark:border-emerald-500/40',
    TWO_REVIEWERS_DISAGREEMENT_PENDING_ADJUDICATION: 'bg-red-50 dark:bg-red-950/40 text-red-700 dark:text-red-400 border-red-200 dark:border-red-500/40',
    ADJUDICATED: 'bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-400 border-emerald-200 dark:border-emerald-500/40',
};

const StatusBadge = ({ status, styles = STATUS_STYLES }) => (
    <span className={`px-2 py-0.5 rounded-md text-[9px] font-black uppercase tracking-wider border ${styles[status] || styles.NOT_CAPTURED_BY_SOURCE || 'bg-slate-100 text-slate-600 border-slate-300'}`}>
        {String(status || 'UNKNOWN').replaceAll('_', ' ')}
    </span>
);

const EvidenceViewer = ({ finding, scanId }) => {
    const [data, setData] = useState(null);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState('');
    const [submitting, setSubmitting] = useState(false);
    const [reviewLabel, setReviewLabel] = useState('INCONCLUSIVE');
    const [reviewNotes, setReviewNotes] = useState('');
    const [reviewMessage, setReviewMessage] = useState('');

    const findingId = finding?.id;
    const token = typeof localStorage !== 'undefined' ? localStorage.getItem('corvus_token') : null;

    const load = useCallback(async () => {
        if (!findingId || !token) return;
        setLoading(true);
        setError('');
        try {
            const url = scanId
                ? `${API_BASE}/scans/${encodeURIComponent(scanId)}/findings/${encodeURIComponent(findingId)}/evidence`
                : `${API_BASE}/findings/${encodeURIComponent(findingId)}/evidence`;
            const res = await fetch(url, { headers: { Authorization: `Bearer ${token}` } });
            if (!res.ok) {
                const body = await res.json().catch(() => ({}));
                throw new Error(body.detail || `Evidence request failed (${res.status})`);
            }
            setData(await res.json());
        } catch (err) {
            setError(err.message || 'Failed to load evidence');
        } finally {
            setLoading(false);
        }
    }, [findingId, scanId, token]);

    useEffect(() => {
        setData(null);
        setError('');
        setReviewMessage('');
        setReviewNotes('');
        load();
    }, [load]);

    const handleCollect = async () => {
        if (!scanId || !findingId || !token) return;
        setLoading(true);
        setError('');
        try {
            const res = await fetch(
                `${API_BASE}/scans/${encodeURIComponent(scanId)}/findings/${encodeURIComponent(findingId)}/evidence/collect`,
                {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
                    body: JSON.stringify({ policy: 'PASSIVE_COLLECTION' }),
                },
            );
            const body = await res.json().catch(() => ({}));
            if (!res.ok) throw new Error(body.detail || `Collection failed (${res.status})`);
            setData(body.evidence);
            setReviewMessage('Passive evidence collection completed (0 network requests).');
        } catch (err) {
            setError(err.message || 'Passive collection failed');
        } finally {
            setLoading(false);
        }
    };

    const handleReviewSubmit = async (e) => {
        e.preventDefault();
        if (!findingId || !token) return;
        setSubmitting(true);
        setReviewMessage('');
        setError('');
        try {
            const url = `${API_BASE}/findings/${encodeURIComponent(findingId)}/review${scanId ? `?scan_id=${encodeURIComponent(scanId)}` : ''}`;
            const res = await fetch(url, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
                body: JSON.stringify({ decision: reviewLabel, rationale: reviewNotes || 'No rationale provided' }),
            });
            const body = await res.json().catch(() => ({}));
            if (!res.ok) throw new Error(body.detail || `Review submission failed (${res.status})`);
            setReviewMessage('Reviewer decision recorded. A second independent reviewer is required before ground truth is established.');
            setReviewNotes('');
            await load();
        } catch (err) {
            setError(err.message || 'Review submission failed');
        } finally {
            setSubmitting(false);
        }
    };

    if (!findingId) return null;

    return (
        <div className="border-b border-slate-200 dark:border-red-900/10 pb-8 mb-8 space-y-4">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div>
                    <h4 className="text-xs font-black uppercase tracking-wider text-slate-900 dark:text-white flex items-center gap-2">
                        <Database className="w-4 h-4 text-red-500" /> Evidence Viewer
                    </h4>
                    <p className="text-[9px] text-slate-500 font-bold uppercase tracking-wider">
                        Raw evidence immutable, completeness per kategori, reviewer independen & ground truth
                    </p>
                </div>
                <div className="flex items-center gap-2">
                    {scanId && token && (
                        <button
                            type="button"
                            onClick={handleCollect}
                            disabled={loading}
                            className="px-2.5 py-1 rounded-lg text-[9px] font-black uppercase tracking-wider border bg-red-600 text-white border-red-600 hover:bg-red-700 disabled:opacity-50"
                        >
                            Passive Collect
                        </button>
                    )}
                    <button
                        type="button"
                        onClick={load}
                        disabled={loading}
                        className="px-2.5 py-1 rounded-lg text-[9px] font-black uppercase tracking-wider border bg-slate-100 dark:bg-slate-900 text-slate-700 dark:text-slate-300 border-slate-300 dark:border-slate-700 disabled:opacity-50"
                    >
                        Refresh
                    </button>
                </div>
            </div>

            {!token && (
                <div className="text-[10px] font-mono text-amber-700 dark:text-amber-400 bg-amber-50 dark:bg-amber-950/20 border border-amber-200 dark:border-amber-800/40 rounded-2xl p-3 flex items-center gap-2">
                    <Lock className="w-3.5 h-3.5" /> Login diperlukan untuk memuat evidence engine.
                </div>
            )}
            {loading && (
                <div className="text-[10px] font-mono text-slate-500 flex items-center gap-2">
                    <Loader2 className="w-3.5 h-3.5 animate-spin" /> Loading evidence...
                </div>
            )}
            {error && (
                <div className="text-[10px] font-mono text-red-700 dark:text-red-400 bg-red-50 dark:bg-red-950/20 border border-red-200 dark:border-red-900/40 rounded-2xl p-3 flex items-center gap-2">
                    <AlertTriangle className="w-3.5 h-3.5" /> {error}
                </div>
            )}
            {reviewMessage && (
                <div className="text-[10px] font-mono text-emerald-700 dark:text-emerald-400 bg-emerald-50 dark:bg-emerald-950/20 border border-emerald-200 dark:border-emerald-900/40 rounded-2xl p-3">
                    {reviewMessage}
                </div>
            )}

            {data && (
                <>
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-[11px]">
                        <div className="bg-slate-50 dark:bg-black/40 border border-slate-200 dark:border-slate-800 rounded-2xl p-4 space-y-2">
                            <div className="flex items-center justify-between">
                                <span className="text-[9px] font-black uppercase tracking-wider text-slate-500">Evidence Completeness</span>
                                <StatusBadge status={data.completeness?.status} />
                            </div>
                            <div className="font-mono text-[10px] text-slate-700 dark:text-slate-300 space-y-1">
                                <div>category: {data.completeness?.category || '-'}</div>
                                <div>score: {Math.round((data.completeness?.score || 0) * 100)}%</div>
                                <div>records: {data.record_count} (latest) / {data.all_versions_count} total versions</div>
                                <div className="text-amber-700 dark:text-amber-400">Completeness is not validity.</div>
                            </div>
                            {Array.isArray(data.completeness?.missing) && data.completeness.missing.length > 0 && (
                                <div className="text-[10px] font-mono text-amber-700 dark:text-amber-400">
                                    Missing: {data.completeness.missing.join(', ')}
                                </div>
                            )}
                        </div>

                        <div className="bg-slate-50 dark:bg-black/40 border border-slate-200 dark:border-slate-800 rounded-2xl p-4 space-y-2">
                            <div className="flex items-center justify-between">
                                <span className="text-[9px] font-black uppercase tracking-wider text-slate-500">Ground Truth / Reviewer Workflow</span>
                                <StatusBadge status={data.review?.status} styles={REVIEW_STYLES} />
                            </div>
                            <div className="font-mono text-[10px] text-slate-700 dark:text-slate-300 space-y-1">
                                <div>ground_truth_label: <span className="font-black">{data.review?.ground_truth_label || 'NOT_ESTABLISHED'}</span></div>
                                <div>reviewers: {data.review?.reviewer_count ?? 0}/2</div>
                                <div>adjudication: {data.review?.adjudication ? data.review.adjudication.final_label : 'PENDING / NONE'}</div>
                            </div>
                            {(data.review?.decisions || []).map((d) => (
                                <div key={d.id} className="text-[10px] font-mono text-slate-600 dark:text-slate-400 border-t border-slate-200 dark:border-slate-800 pt-1">
                                    {d.reviewer_role}: <span className="font-black">{d.decision}</span> — {d.rationale}
                                    {Array.isArray(d.evidence_refs) && d.evidence_refs.length > 0 && (
                                        <span> (refs: {d.evidence_refs.join(', ')})</span>
                                    )}
                                </div>
                            ))}
                        </div>
                    </div>

                    <div className="space-y-2">
                        <div className="text-[9px] font-black uppercase tracking-wider text-slate-500">Evidence Records ({data.records?.length || 0})</div>
                        {(data.records || []).map((rec) => (
                            <details key={rec.id} className="bg-slate-50 dark:bg-black/40 border border-slate-200 dark:border-slate-800 rounded-2xl p-3">
                                <summary className="cursor-pointer flex flex-wrap items-center gap-2 text-[10px] font-mono">
                                    <StatusBadge status={rec.status} />
                                    <span className="font-black text-slate-800 dark:text-slate-200">{rec.evidence_type}</span>
                                    <span className="text-slate-500">source={rec.source_tool || '-'}</span>
                                    <span className="text-slate-500">v{rec.version}</span>
                                    {rec.sha256 && (
                                        <span className="text-slate-500 inline-flex items-center gap-1"><Hash className="w-3 h-3" />{rec.sha256.slice(0, 16)}…</span>
                                    )}
                                </summary>
                                <div className="mt-3 space-y-2 text-[10px] font-mono text-slate-700 dark:text-slate-300">
                                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-x-4 gap-y-1">
                                        <span><span className="text-slate-500">sha256:</span> {rec.sha256 || 'NOT_AVAILABLE'}</span>
                                        <span><span className="text-slate-500">size:</span> {rec.raw_size ?? 'N/A'} bytes</span>
                                        <span><span className="text-slate-500">captured_at:</span> {rec.captured_at || 'NOT_AVAILABLE'}</span>
                                        <span><span className="text-slate-500">integrity:</span> {rec.integrity?.immutable ? 'IMMUTABLE' : 'UNKNOWN'}</span>
                                        <span><span className="text-slate-500">raw_access:</span> {rec.raw_access}</span>
                                        <span><span className="text-slate-500">collected_at:</span> {rec.collected_at || '-'}</span>
                                    </div>
                                    <div className="text-slate-500">provenance: {JSON.stringify(rec.provenance?.extraction || {})}</div>
                                    {rec.raw_preview_redacted ? (
                                        <pre className="bg-white dark:bg-black/60 border border-slate-200 dark:border-slate-800 rounded-xl p-3 whitespace-pre-wrap break-all max-h-72 overflow-auto">
                                            {rec.raw_preview_redacted}
                                        </pre>
                                    ) : (
                                        <div className="text-slate-500">Raw content not captured: {rec.status}</div>
                                    )}
                                </div>
                            </details>
                        ))}
                        {(data.records || []).length === 0 && (
                            <div className="text-[10px] font-mono text-slate-500 bg-slate-50 dark:bg-black/40 border border-slate-200 dark:border-slate-800 rounded-2xl p-3">
                                No evidence records collected yet. Use Passive Collect to extract existing scanner artifacts (0 network requests).
                            </div>
                        )}
                    </div>

                    {token && (
                        <form onSubmit={handleReviewSubmit} className="bg-slate-50 dark:bg-black/40 border border-slate-200 dark:border-slate-800 rounded-2xl p-4 space-y-3">
                            <div className="text-[9px] font-black uppercase tracking-wider text-slate-500 flex items-center gap-2">
                                <UserCheck className="w-3.5 h-3.5" /> Submit Independent Reviewer Decision
                            </div>
                            <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
                                <select
                                    value={reviewLabel}
                                    onChange={(e) => setReviewLabel(e.target.value)}
                                    className="bg-white dark:bg-black/60 border border-slate-300 dark:border-slate-800 rounded-xl py-2 px-3 text-[10px] font-black text-slate-900 dark:text-white"
                                >
                                    {GROUND_TRUTH_LABELS.map((label) => <option key={label} value={label}>{label}</option>)}
                                </select>
                                <input
                                    value={reviewNotes}
                                    onChange={(e) => setReviewNotes(e.target.value)}
                                    placeholder="Rationale (required)"
                                    required
                                    className="sm:col-span-2 bg-white dark:bg-black/60 border border-slate-300 dark:border-slate-800 rounded-xl py-2 px-3 text-[10px] text-slate-900 dark:text-white"
                                />
                            </div>
                            <button
                                type="submit"
                                disabled={submitting}
                                className="bg-red-600 hover:bg-red-700 text-white font-black py-2 px-4 rounded-xl uppercase tracking-widest text-[9px] disabled:opacity-50"
                            >
                                {submitting ? 'Submitting...' : 'Record Reviewer Decision'}
                            </button>
                            <div className="text-[9px] text-slate-500 font-mono">
                                Decisions are attributed to the authenticated user. A second distinct reviewer is required; RF/validator output is never accepted as a reviewer label.
                            </div>
                        </form>
                    )}
                </>
            )}
        </div>
    );
};

export default EvidenceViewer;
