import React from 'react';
import { Brain, ShieldCheck, AlertTriangle, ArrowRight, Activity, Search } from 'lucide-react';
import { getValidationStatus, getValidationStatusMeta } from '../utils/findingHelper';

const EVIDENCE_STYLES = {
  CONFIRMED: 'bg-emerald-50 dark:bg-emerald-950/50 text-emerald-700 dark:text-emerald-400 border-emerald-200 dark:border-emerald-500/40',
  LIKELY: 'bg-amber-50 dark:bg-amber-950/50 text-amber-700 dark:text-amber-400 border-amber-200 dark:border-amber-500/40',
  INCONCLUSIVE: 'bg-slate-100 dark:bg-slate-900/60 text-slate-700 dark:text-slate-300 border-slate-300 dark:border-slate-700',
  REJECTED: 'bg-red-50 dark:bg-red-950/50 text-red-700 dark:text-red-400 border-red-200 dark:border-red-500/40',
};

const AIBrainValidationCard = ({ finding }) => {
  const validation = finding?.ai_brain_validation || finding?.ai_validation;
  const caidoFromFinding = (finding?.caido_request_verb || finding?.caido_content_type) ? {
    request_verb: finding.caido_request_verb || 'GET',
    param_count: finding.caido_param_count ?? 0,
    auth_headers_present: finding.caido_auth_headers_present ?? 0,
    content_type: finding.caido_content_type || 'other',
    provenance: finding.evidence_provenance || 'UNKNOWN',
    is_placeholder: finding.caido_evidence_is_placeholder === true,
  } : null;
  const caido = finding?.caido_profile || caidoFromFinding;
  const evidenceStatus = getValidationStatus(finding);
  const evidenceMeta = getValidationStatusMeta(finding);
  const aiValidationError = finding?.ai_brain_validation_error === true
    || /validation error|invalid_json|schema_error|llm_unavailable|unavailable/i.test(String(finding?.ai_brain_status || ''));

  if (!validation && !finding?.ai_brain_status && !evidenceStatus) return null;

  // Never default a missing AI verdict to valid / True Positive.
  const isValid = validation?.is_valid ?? finding?.ai_brain_valid ?? null;
  const confidence = validation?.confidence_score ?? finding?.ai_brain_confidence ?? (evidenceStatus ? (finding?.validation_confidence_pct ?? 0) / 100 : 0);
  const reasoning = validation?.reasoning || finding?.ai_brain_reasoning;
  const recommendation = validation?.recommendation;
  const suggestedSeverity = finding?.ai_suggested_severity || validation?.adjusted_severity;
  const rfAdvisory = finding?.rf_advisory;
  const missingEvidence = Array.isArray(finding?.missing_evidence) ? finding.missing_evidence : [];

  return (
    <div className="bg-white dark:bg-[#0c0808] border border-slate-200 dark:border-red-900/30 rounded-3xl p-6 sm:p-8 space-y-6 shadow-sm animate-in fade-in duration-300">
      {evidenceStatus && (
        <div className="space-y-3 border-b border-slate-200 dark:border-red-900/20 pb-5">
          <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-3">
            <div className="flex items-center gap-3">
              <div className="w-9 h-9 rounded-2xl bg-slate-500/10 border border-slate-400/30 flex items-center justify-center text-slate-600 dark:text-slate-300">
                <Search className="w-5 h-5" />
              </div>
              <div>
                <h4 className="text-sm font-black text-slate-900 dark:text-white uppercase italic tracking-wider">
                  Evidence-Based Validation
                </h4>
                <p className="text-[9px] text-slate-500 font-bold uppercase tracking-widest">
                  Status terpisah dari severity dan skor RF
                </p>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <span className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-xl text-[10px] font-black uppercase tracking-wider border ${EVIDENCE_STYLES[evidenceStatus] || EVIDENCE_STYLES.INCONCLUSIVE}`}>
                {evidenceStatus === 'CONFIRMED' ? <ShieldCheck className="w-3.5 h-3.5" /> : evidenceStatus === 'REJECTED' ? <AlertTriangle className="w-3.5 h-3.5" /> : <Search className="w-3.5 h-3.5" />}
                {evidenceMeta.label}
              </span>
              <span className="text-[10px] font-mono font-bold text-slate-600 dark:text-slate-300 bg-slate-100 dark:bg-black/40 border border-slate-200 dark:border-slate-800 px-2.5 py-1 rounded-xl">
                {finding?.validation_confidence_pct ?? 0}% Evidence Conf
              </span>
            </div>
          </div>
          {finding?.validation_reason && (
            <div className="text-xs text-slate-800 dark:text-slate-300 leading-relaxed bg-slate-50 dark:bg-black/40 p-4 rounded-2xl border border-slate-200 dark:border-slate-900">
              {finding.validation_reason}
            </div>
          )}
          {missingEvidence.length > 0 && (
            <div className="text-[11px] text-slate-600 dark:text-slate-400">
              <span className="font-black uppercase tracking-wider text-[9px] mr-2">Bukti yang belum ada:</span>
              <span className="font-mono">{missingEvidence.join(', ')}</span>
            </div>
          )}
          {finding?.scope_warning && (
            <div className="text-[11px] text-amber-700 dark:text-amber-400 font-semibold">
              ⚠ {finding.scope_warning}
            </div>
          )}
        </div>
      )}

      {!validation && !finding?.ai_brain_status && evidenceStatus && (
        <div className="pt-1 text-[9px] text-slate-500 italic font-bold flex items-center gap-1.5">
          <span>ℹ️</span> Belum ada verdict LLM untuk temuan ini. Status di atas berasal dari engine validasi berbasis bukti (deterministik, tanpa jaringan).
        </div>
      )}

      {(validation || finding?.ai_brain_status) && (
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-3 border-b border-slate-200 dark:border-red-900/20 pb-5">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-2xl bg-red-500/10 border border-red-500/30 flex items-center justify-center text-red-500 shadow-md">
            <Brain className="w-5 h-5 text-red-500" />
          </div>
          <div>
            <h4 className="text-sm font-black text-slate-900 dark:text-white uppercase italic tracking-wider flex items-center gap-2">
              AI-Brain Security Verification
            </h4>
            <p className="text-[9px] text-slate-500 font-bold uppercase tracking-widest">
              Automated Triage & Validation Verdict (advisory)
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          {isValid === true ? (
            <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-xl text-[10px] font-black uppercase tracking-wider bg-emerald-50 dark:bg-emerald-950/50 text-emerald-700 dark:text-emerald-400 border border-emerald-200 dark:border-emerald-500/40">
              <ShieldCheck className="w-3.5 h-3.5 text-emerald-600 dark:text-emerald-400" /> AI: Valid
            </span>
          ) : isValid === false ? (
            <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-xl text-[10px] font-black uppercase tracking-wider bg-red-50 dark:bg-red-950/50 text-red-700 dark:text-red-400 border border-red-200 dark:border-red-500/40">
              <AlertTriangle className="w-3.5 h-3.5 text-red-600 dark:text-red-400" /> AI: Not Valid
            </span>
          ) : aiValidationError ? (
            <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-xl text-[10px] font-black uppercase tracking-wider bg-amber-50 dark:bg-amber-950/40 text-amber-700 dark:text-amber-400 border border-amber-200 dark:border-amber-500/40">
              <AlertTriangle className="w-3.5 h-3.5" /> AI: Validation Error
            </span>
          ) : (
            <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-xl text-[10px] font-black uppercase tracking-wider bg-slate-100 dark:bg-slate-900/60 text-slate-700 dark:text-slate-300 border border-slate-300 dark:border-slate-700">
              <Search className="w-3.5 h-3.5" /> AI: Manual Review
            </span>
          )}
          <span className="text-[10px] font-mono font-bold text-red-600 dark:text-red-400 bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-900/50 px-2.5 py-1 rounded-xl">
            {(confidence * 100).toFixed(0)}% Conf
          </span>
        </div>
      </div>
      )}

      {suggestedSeverity && (
        <div className="flex items-center gap-3 p-3.5 rounded-2xl bg-slate-50 dark:bg-black/40 border border-slate-200 dark:border-slate-900 text-xs font-bold">
          <span className="text-[9px] font-black uppercase tracking-wider text-slate-500">Saran Severity AI (tidak menimpa):</span>
          <span className="text-orange-600 dark:text-orange-400 uppercase font-black">{finding.severity}</span>
          <ArrowRight className="w-3 h-3 text-slate-400 dark:text-slate-600" />
          <span className="text-red-600 dark:text-red-500 uppercase font-black">{suggestedSeverity}</span>
        </div>
      )}

      {rfAdvisory?.present && (
        <div className="text-[10px] text-slate-500 dark:text-slate-400 bg-slate-50 dark:bg-black/40 border border-slate-200 dark:border-slate-900 rounded-2xl p-3 font-semibold">
          RF advisory-only ({rfAdvisory.advisory_status || 'ADVISORY_ONLY'}): {rfAdvisory.advisory_label || rfAdvisory.predicted_class || '-'}
          {' '}· raw pred {rfAdvisory.raw_model_prediction ?? 'N/A'}
          {' '}· model confidence {rfAdvisory.model_confidence !== undefined && rfAdvisory.model_confidence !== null ? `${Math.round(Number(rfAdvisory.model_confidence) * 100)}%` : '-'}
          {' '}· {rfAdvisory.domain_note || 'Bukan ground truth HTTP.'}
        </div>
      )}

      {caido && (
        <div className={`p-4 rounded-2xl border space-y-3 ${caido.is_placeholder || String(caido.provenance || '').includes('HEURISTIC') || String(caido.provenance || '').includes('PLACEHOLDER') ? 'bg-amber-50 dark:bg-amber-950/10 border-amber-200 dark:border-amber-800/30' : 'bg-cyan-50 dark:bg-cyan-950/10 border-cyan-200 dark:border-cyan-800/30'}`}>
          <div className="flex items-center gap-2 text-[10px] font-black uppercase tracking-wider text-slate-700 dark:text-slate-300">
            <Activity className="w-3.5 h-3.5" /> Konteks Traffic Runtime (Caido CLI Profiler) · {caido.provenance || 'UNKNOWN'}
            {caido.is_placeholder && <span className="text-amber-700 dark:text-amber-400">(PLACEHOLDER — bukan telemetry aktual)</span>}
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-[10px] font-mono">
            <div className="bg-white dark:bg-black/40 p-2 rounded-xl border border-cyan-200 dark:border-cyan-950/40">
              <span className="text-slate-500 block text-[8px] uppercase font-sans">Method</span>
              <span className="text-slate-800 dark:text-white font-bold">{caido.request_verb || "GET"}</span>
            </div>
            <div className="bg-white dark:bg-black/40 p-2 rounded-xl border border-cyan-200 dark:border-cyan-950/40">
              <span className="text-slate-500 block text-[8px] uppercase font-sans">Param Count</span>
              <span className="text-slate-800 dark:text-white font-bold">{caido.param_count ?? 0}</span>
            </div>
            <div className="bg-white dark:bg-black/40 p-2 rounded-xl border border-cyan-200 dark:border-cyan-950/40">
              <span className="text-slate-500 block text-[8px] uppercase font-sans">Auth Headers</span>
              <span className="text-slate-800 dark:text-white font-bold">{caido.auth_headers_present ? "Ada" : "Nihil"}</span>
            </div>
            <div className="bg-white dark:bg-black/40 p-2 rounded-xl border border-cyan-200 dark:border-cyan-950/40">
              <span className="text-slate-500 block text-[8px] uppercase font-sans">Content-Type</span>
              <span className="text-slate-800 dark:text-white font-bold truncate block">{caido.content_type || "other"}</span>
            </div>
          </div>
        </div>
      )}

      {reasoning && (
        <div className="space-y-2">
          <h5 className="text-[10px] font-black uppercase tracking-wider text-slate-500 dark:text-slate-400">
            Penalaran AI (Reasoning)
          </h5>
          <div className="text-xs text-slate-800 dark:text-slate-300 font-medium leading-relaxed italic bg-slate-50 dark:bg-black/40 p-4 rounded-2xl border border-slate-200 dark:border-slate-900 whitespace-pre-wrap">
            {reasoning}
          </div>
        </div>
      )}

      {recommendation && (
        <div className="space-y-2">
          <h5 className="text-[10px] font-black uppercase tracking-wider text-slate-500 dark:text-slate-400">
            Rekomendasi Remediasi Tambahan
          </h5>
          <div className="bg-slate-50 dark:bg-black/60 p-4 rounded-2xl border border-slate-200 dark:border-slate-900 font-mono text-xs text-slate-800 dark:text-slate-300 whitespace-pre-wrap">
            {recommendation}
          </div>
        </div>
      )}

      <div className="pt-2 text-[9px] text-amber-600 dark:text-amber-500/80 italic font-bold flex items-center gap-1.5">
        <span>⚠️</span> Verdict AI dan skor RF bersifat advisory. Status evidence-based dan keputusan akhir tetap pada analis manusia.
      </div>
    </div>
  );
};

export default AIBrainValidationCard;
