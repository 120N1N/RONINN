import React from 'react';
import { Brain, CheckCircle2, AlertTriangle, ShieldCheck, Activity } from 'lucide-react';
import {
  isFindingTruePositive,
  isFindingFalsePositive,
  isFindingManualReview,
  isFindingUnvalidated,
  getAiValidationCounts,
} from '../utils/findingHelper';

const AIBrainSummary = ({ findings = [], activeFilter = 'all', onSelectFilter }) => {
  const list = Array.isArray(findings) ? findings : [];
  const counts = getAiValidationCounts(list);

  const confirmedCount = list.filter(isFindingTruePositive).length;
  const rejectedCount = list.filter(isFindingFalsePositive).length;
  const manualReviewCount = list.filter(isFindingManualReview).length;
  const unvalidatedCount = list.filter(isFindingUnvalidated).length;
  const pendingFinalCount = counts.validated_total === 0 ? counts.total : Math.max(0, counts.total - counts.validated_total);

  const cardClass = (filter, activeClass, idleClass) => `p-3 rounded-2xl border transition-all ${onSelectFilter ? 'cursor-pointer' : ''} ${
    activeFilter === filter ? activeClass : idleClass
  }`;

  return (
    <div className="corvus-card p-6 sm:p-8 rounded-3xl md:rounded-[40px] shadow-2xl relative overflow-hidden group border border-slate-200 dark:border-red-900/30">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 mb-6">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-2xl bg-red-600/10 border border-red-500/30 flex items-center justify-center text-red-500 shadow-lg shadow-red-950/30">
            <Brain className="w-5 h-5 text-red-500 animate-pulse" />
          </div>
          <div>
            <h3 className="text-lg sm:text-xl font-black italic tracking-tight flex items-center gap-2" style={{ color: 'var(--text-primary)' }}>
              AI-BRAIN SECURITY ANALYST
            </h3>
            <p className="text-[10px] text-slate-500 font-bold uppercase tracking-wider">
              Triage berbantuan AI - bukan ground truth manual
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2 text-[10px] font-bold text-slate-600 dark:text-slate-400 bg-slate-100 dark:bg-black/60 px-3 py-1.5 rounded-xl border border-slate-200 dark:border-red-900/30">
          <Activity className="w-3.5 h-3.5 text-red-500" />
          <span>{counts.validated_total} hasil AI final</span>
        </div>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
        <div
          onClick={() => onSelectFilter && onSelectFilter('all')}
          className={cardClass(
            'all',
            'bg-slate-100 dark:bg-slate-900/80 border-slate-400 dark:border-slate-600 shadow-lg',
            'bg-slate-50/80 dark:bg-black/40 border-slate-200 dark:border-slate-900 hover:border-slate-300 dark:hover:border-slate-800'
          )}
        >
          <div className="text-[9px] font-black uppercase tracking-widest text-slate-500">Total Temuan</div>
          <div className="text-2xl font-black tracking-tight" style={{ color: 'var(--text-primary)' }}>{list.length}</div>
          <div className="text-[8px] text-slate-500 font-bold mt-1">
            {confirmedCount} terkonfirmasi - {rejectedCount} ditolak AI
          </div>
        </div>

        <div
          onClick={() => onSelectFilter && onSelectFilter('tp')}
          className={cardClass(
            'tp',
            'bg-emerald-50 dark:bg-emerald-950/40 border-emerald-500 shadow-lg',
            'bg-slate-50/80 dark:bg-black/40 border-slate-200 dark:border-slate-900 hover:border-emerald-500/50'
          )}
        >
          <div className="text-[9px] font-black uppercase tracking-widest text-emerald-600 dark:text-emerald-400">Terkonfirmasi</div>
          <div className="text-2xl font-black text-emerald-600 dark:text-emerald-400 tracking-tight">{confirmedCount}</div>
          <div className="text-[8px] text-emerald-600/80 dark:text-emerald-500/70 font-bold mt-1">
            CONFIRMED / explicit valid
          </div>
        </div>

        <div
          onClick={() => onSelectFilter && onSelectFilter('fp')}
          className={cardClass(
            'fp',
            'bg-red-50 dark:bg-red-950/40 border-red-500 shadow-lg',
            'bg-slate-50/80 dark:bg-black/40 border-slate-200 dark:border-slate-900 hover:border-red-500/50'
          )}
        >
          <div className="text-[9px] font-black uppercase tracking-widest text-red-600 dark:text-red-400">Ditolak AI</div>
          <div className="text-2xl font-black text-red-600 dark:text-red-400 tracking-tight">{rejectedCount}</div>
          <div className="text-[8px] text-red-600/80 dark:text-red-500/70 font-bold mt-1">
            explicit rejected (bukan non-TP)
          </div>
        </div>

        <div
          onClick={() => onSelectFilter && onSelectFilter('review')}
          className={cardClass(
            'review',
            'bg-amber-50 dark:bg-amber-950/40 border-amber-500 shadow-lg',
            'bg-slate-50/80 dark:bg-black/40 border-slate-200 dark:border-slate-900 hover:border-amber-500/50'
          )}
        >
          <div className="text-[9px] font-black uppercase tracking-widest text-amber-600 dark:text-amber-400">Manual Review</div>
          <div className="text-2xl font-black text-amber-600 dark:text-amber-400 tracking-tight">{manualReviewCount}</div>
          <div className="text-[8px] text-amber-600/80 dark:text-amber-500/70 font-bold mt-1">
            antrean - belum tervalidasi
          </div>
        </div>

        <div
          onClick={() => onSelectFilter && onSelectFilter('unvalidated')}
          className={cardClass(
            'unvalidated',
            'bg-slate-100 dark:bg-slate-900/80 border-slate-400 dark:border-slate-600 shadow-lg',
            'bg-slate-50/80 dark:bg-black/40 border-slate-200 dark:border-slate-900 hover:border-slate-400 dark:hover:border-slate-700'
          )}
        >
          <div className="text-[9px] font-black uppercase tracking-widest text-slate-600 dark:text-slate-400">Belum Final</div>
          <div className="text-2xl font-black tracking-tight" style={{ color: 'var(--text-primary)' }}>{unvalidatedCount}</div>
          <div className="text-[8px] text-slate-500 font-bold mt-1">
            {counts.unvalidated} unvalidated - {counts.validation_error} error
          </div>
        </div>
      </div>

      <div className="mt-4 text-[9px] text-slate-500 dark:text-slate-400 font-semibold">
        {pendingFinalCount} temuan belum memiliki hasil validasi AI final. RF prediction bersifat advisory dan tidak dihitung sebagai validasi.
      </div>
    </div>
  );
};

export default React.memo(AIBrainSummary);
