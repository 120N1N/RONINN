import os
import re
import hashlib
import joblib
import logging
import math
import numpy as np
import pandas as pd
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple
from sqlalchemy.orm import Session
from backend.db import models

logger = logging.getLogger("corvus.confidence")

HEURISTIC_FEATURES = [
    'entropy_payload',
    'length_ratio',
    'status_code_shift',
    'dom_reflection_flag',
    'response_time_delta',
    'pattern_regex_severity',
    'multi_tool_consensus',
]
MAX_CONSENSUS_TOOLS = 5.0

# Random Forest is trained on DiverseVul source-code labels (C/C++ vulnerable vs
# non-vulnerable code), NOT on HTTP finding validity. Its output is therefore
# ADVISORY_ONLY for HTTP findings and is never used as validation ground truth.
RF_ADVISORY_STATUS = "ADVISORY_ONLY"
RF_DOMAIN_NOTE = (
    "Model RF dilatih pada label kerentanan kode sumber C/C++ (DiverseVul/DS5), "
    "bukan validitas temuan HTTP. Output bersifat advisory-only, bukan ground truth, "
    "dan tidak boleh dipakai untuk menolak atau mengonfirmasi temuan."
)


def build_rf_advisory(
    p_rf: float,
    s_tool: float,
    v_dom: float,
    composite_score: float,
    raw_model_prediction: Any,
    model_name: str,
    tools_detected: Optional[List[str]] = None,
    threshold: float = 0.70,
    evidence_validation_status: str = "NOT_EVALUATED",
) -> Dict[str, Any]:
    """Build the separated RF advisory payload (Phase 3).

    ``raw_model_prediction`` is the raw argmax class of the source-code model
    (0/1). The legacy composite threshold (CS >= 0.70) is retained only as a
    diagnostic score and never decides a validation status.
    """
    def _clamp01(value: Any) -> float:
        try:
            f = float(value)
        except (TypeError, ValueError):
            f = 0.0
        return max(0.0, min(1.0, f))

    p_rf = _clamp01(p_rf)
    cs = _clamp01(composite_score)
    try:
        raw_pred = int(raw_model_prediction)
        if raw_pred not in (0, 1):
            raw_pred = None
    except (TypeError, ValueError):
        raw_pred = None

    model_confidence = p_rf if raw_pred == 1 else (1.0 - p_rf)
    if raw_pred is None:
        model_confidence = max(p_rf, 1.0 - p_rf)
    advisory_label = (
        "RF_ADVISORY_LEAN_VALID"
        if raw_pred == 1
        else ("RF_ADVISORY_LEAN_INVALID" if raw_pred == 0 else "RF_ADVISORY_UNAVAILABLE")
    )
    # Legacy ``predicted_class`` string is kept for UI/back-compat only; it is
    # derived from the raw model argmax (never from the composite threshold)
    # and is explicitly advisory.
    legacy_predicted_class = (
        "Valid Finding" if raw_pred == 1 else "False Positive"
    ) if raw_pred is not None else "Unknown"

    if cs >= 0.80:
        conf_level = "HIGH"
    elif cs >= 0.50:
        conf_level = "MEDIUM"
    else:
        conf_level = "LOW"

    return {
        "model_name": model_name,
        # Explicitly separated advisory fields:
        "advisory_status": RF_ADVISORY_STATUS,
        "advisory_only": True,
        "used_for_validation": False,
        "ground_truth_for_http": False,
        "advisory_label": advisory_label,
        "raw_model_prediction": raw_pred,
        "model_confidence": round(float(model_confidence), 4),
        "domain_note": RF_DOMAIN_NOTE,
        "evidence_validation_status": evidence_validation_status,
        # Model probability & legacy composite diagnostics:
        "p_rf": round(p_rf, 4),
        "p_rf_pct": round(p_rf * 100.0, 1),
        "s_tool": round(_clamp01(s_tool), 4),
        "v_dom": round(_clamp01(v_dom), 2),
        "composite_score": round(cs, 4),
        "confidence_score": round(cs, 4),
        "confidence_pct": round(cs * 100.0, 1),
        "confidence_level": conf_level,
        "predicted_class": legacy_predicted_class,
        "threshold": threshold,
        "formula": "legacy diagnostic only: 0.50*P_RF + 0.30*S_tool + 0.20*S_DOM (tidak dipakai untuk validasi)",
        "tools_detected": list(tools_detected or []),
    }


def extract_tool_tokens(finding: Dict[str, Any]) -> List[str]:
    """Mengambil daftar unik nama perkakas dari field source/tools_detected."""
    raw_parts = []
    for key in ('tools_detected', 'tools', 'source'):
        val = finding.get(key)
        if isinstance(val, (list, tuple, set)):
            raw_parts.extend(str(x) for x in val)
        elif val:
            raw_parts.extend(re.split(r'[,;/|+]', str(val)))

    tokens = set()
    for part in raw_parts:
        token = part.strip().lower()
        if token and token not in ('unknown', 'none', 'n/a', 'null'):
            tokens.add(token)
    return sorted(tokens)


def calculate_tool_consensus(finding: Dict[str, Any], max_tools: float = MAX_CONSENSUS_TOOLS) -> float:
    """S_tool = jumlah perkakas unik yang melaporkan temuan / 5 (0.0 - 1.0)."""
    tokens = extract_tool_tokens(finding)
    if not tokens:
        return 0.0
    return min(1.0, len(tokens) / max_tools)


def _stable_hash_bucket(text: str, buckets: int = 100) -> float:
    """Encoding kategorikal deterministik lintas proses (bukan hash() Python)."""
    if not text:
        return 0.0
    digest = hashlib.md5(text.strip().lower().encode('utf-8')).hexdigest()
    return float(int(digest[:8], 16) % buckets)

def get_active_rf_model(db: Optional[Session] = None) -> Tuple[Optional[Any], Optional[Dict[str, Any]]]:
    """
    Retrieves the active Random Forest model from the database or filesystem.
    Returns (model_object, metadata_dict).
    """
    model_obj = None
    meta = {}

    # 1. Check database for active or latest model record
    if db is not None:
        try:
            # Check for explicitly marked active model first
            db_model = db.query(models.TrainedModel).filter(models.TrainedModel.is_active == True).first()
            if not db_model:
                # Fallback to latest trained model
                db_model = db.query(models.TrainedModel).order_by(models.TrainedModel.created_at.desc()).first()
            
            if db_model and db_model.model_path and os.path.exists(db_model.model_path):
                model_obj = joblib.load(db_model.model_path)
                meta = {
                    "id": db_model.id,
                    "name": db_model.name,
                    "model_path": db_model.model_path,
                    "created_at": db_model.created_at.isoformat() if db_model.created_at else None,
                    "source": "database",
                    "metrics": db_model.metrics
                }
                return model_obj, meta
        except Exception as e:
            logger.warning(f"Could not load model from database record: {e}")

    # 2. Filesystem fallback: scan models/ directory
    models_dir = "models"
    if os.path.exists(models_dir):
        pkl_files = [f for f in os.listdir(models_dir) if f.endswith('.pkl')]
        if pkl_files:
            latest_file = sorted(pkl_files)[-1]
            full_path = os.path.join(models_dir, latest_file)
            try:
                model_obj = joblib.load(full_path)
                meta = {
                    "id": None,
                    "name": f"Random Forest ({latest_file})",
                    "model_path": full_path,
                    "created_at": datetime.fromtimestamp(os.path.getmtime(full_path)).isoformat(),
                    "source": "filesystem",
                    "metrics": None
                }
                return model_obj, meta
            except Exception as e:
                logger.error(f"Failed loading model from disk {full_path}: {e}")

    return None, None


def _calculate_entropy(data_str: str) -> float:
    if not data_str:
        return 0.0
    s = str(data_str)
    prob = [float(s.count(c)) / len(s) for c in dict.fromkeys(list(s))]
    return -sum(p * math.log(p, 2) for p in prob)


def extract_finding_features(finding: Dict[str, Any], feature_names: List[str]) -> Dict[str, float]:
    """
    Dynamically maps vulnerability finding fields to the exact features required by the Random Forest model.
    """
    row = {}
    for feat in feature_names:
        feat_lower = feat.lower()

        # Severity Score
        if feat_lower in ['severity_score', 'severity', 'cvss']:
            cvss = finding.get('cvss')
            if cvss is not None:
                try:
                    row[feat] = float(cvss)
                    continue
                except (ValueError, TypeError):
                    pass
            sev = str(finding.get('severity', '')).upper()
            if 'CRITICAL' in sev:
                row[feat] = 9.0
            elif 'HIGH' in sev:
                row[feat] = 7.5
            elif 'MEDIUM' in sev:
                row[feat] = 5.5
            elif 'LOW' in sev:
                row[feat] = 3.0
            else:
                row[feat] = 1.0

        # Scanner Tool Source
        elif feat_lower in ['tool_source', 'source', 'tool', 'scanner']:
            src = str(finding.get('source', '')).strip().lower()
            row[feat] = _stable_hash_bucket(src) if src else 0.0

        # OWASP Category
        elif feat_lower in ['owasp_category', 'category', 'owasp_code']:
            cat = str(finding.get('owasp_code') or finding.get('category', '')).strip().lower()
            row[feat] = _stable_hash_bucket(cat) if cat else 0.0

        # Endpoint Depth
        elif feat_lower == 'endpoint_depth':
            ep = str(finding.get('endpoint') or finding.get('location') or '')
            parts = [p for p in ep.split('?')[0].split('/') if p and not p.startswith('http') and not p.endswith(':')]
            row[feat] = float(len(parts))

        # Has Payload / Evidence Flag
        elif feat_lower == 'has_payload':
            has_p = 1.0 if (finding.get('payload') or finding.get('evidence')) else 0.0
            row[feat] = has_p

        # Response Length
        elif feat_lower in ['response_length', 'response_size']:
            resp_size = finding.get('caido_response_size_mean')
            if resp_size is not None:
                try:
                    row[feat] = float(resp_size)
                    continue
                except (ValueError, TypeError):
                    pass
            evidence_str = str(finding.get('evidence', '') or finding.get('description', ''))
            row[feat] = float(len(evidence_str)) if evidence_str else 1000.0

        # Caido Request Verb
        elif feat_lower == 'caido_request_verb':
            verb = str(finding.get('caido_request_verb', 'GET')).upper()
            verb_map = {'GET': 1.0, 'POST': 2.0, 'PUT': 3.0, 'DELETE': 4.0, 'PATCH': 5.0, 'OPTIONS': 6.0, 'HEAD': 7.0}
            row[feat] = verb_map.get(verb, 1.0)

        # Caido Parameter Count
        elif feat_lower == 'caido_param_count':
            val = finding.get('caido_param_count', 0)
            try:
                row[feat] = float(val)
            except (ValueError, TypeError):
                row[feat] = 0.0

        # Caido Auth Headers
        elif feat_lower == 'caido_auth_headers_present':
            val = finding.get('caido_auth_headers_present', 0)
            try:
                row[feat] = float(val)
            except (ValueError, TypeError):
                row[feat] = 0.0

        # Caido Content Type
        elif feat_lower == 'caido_content_type':
            ct = str(finding.get('caido_content_type', '')).strip().lower()
            row[feat] = _stable_hash_bucket(ct) if ct else 0.0

        # Caido Response Size Mean
        elif feat_lower == 'caido_response_size_mean':
            val = finding.get('caido_response_size_mean', 1000.0)
            try:
                row[feat] = float(val)
            except (ValueError, TypeError):
                row[feat] = 1000.0

        # Caido Response Size Std
        elif feat_lower == 'caido_response_size_std':
            val = finding.get('caido_response_size_std', 0.0)
            try:
                row[feat] = float(val)
            except (ValueError, TypeError):
                row[feat] = 0.0

        # Caido Status Codes Seen
        elif feat_lower == 'caido_status_codes_seen':
            sc = finding.get('caido_status_codes_seen', 200)
            if isinstance(sc, list) and len(sc) > 0:
                try:
                    row[feat] = float(sc[0])
                except (ValueError, TypeError):
                    row[feat] = 200.0
            else:
                try:
                    row[feat] = float(sc)
                except (ValueError, TypeError):
                    row[feat] = 200.0

        # Caido Endpoint Depth
        elif feat_lower == 'caido_endpoint_depth':
            val = finding.get('caido_endpoint_depth', 1)
            try:
                row[feat] = float(val)
            except (ValueError, TypeError):
                row[feat] = 1.0

        # Heuristic 1: Entropy Payload
        elif feat_lower == 'entropy_payload':
            text = str(finding.get('payload') or finding.get('evidence', ''))
            row[feat] = _calculate_entropy(text)

        # Heuristic 2: Length Ratio
        elif feat_lower == 'length_ratio':
            try:
                resp_size = float(finding.get('caido_response_size_mean', 1000.0) or 1000.0)
            except (ValueError, TypeError):
                resp_size = 1000.0
            try:
                baseline = float(finding.get('caido_baseline_size_mean', 1000.0) or 1000.0)
            except (ValueError, TypeError):
                baseline = 1000.0
            row[feat] = resp_size / max(baseline, 1.0)

        # Heuristic 3: Status Code Shift
        elif feat_lower == 'status_code_shift':
            sc = finding.get('caido_status_codes_seen', 200)
            code_str = str(sc[0] if isinstance(sc, list) and sc else sc)
            row[feat] = 1.0 if code_str in ['500', '403', '401', '406', '502'] else 0.0

        # Heuristic 4: DOM Reflection Flag
        elif feat_lower == 'dom_reflection_flag':
            if finding.get('dom_reflection_flag') is not None:
                try:
                    row[feat] = 1.0 if float(finding.get('dom_reflection_flag')) > 0 else 0.0
                    continue
                except (ValueError, TypeError):
                    pass
            payload = str(finding.get('payload', '') or '').strip()
            resp = str(finding.get('evidence', '') or '').strip()
            row[feat] = 1.0 if (len(payload) > 2 and payload in resp) else 0.0

        # Heuristic 5: Response Time Delta
        elif feat_lower == 'response_time_delta':
            if finding.get('response_time_delta') is not None:
                try:
                    row[feat] = float(finding.get('response_time_delta'))
                    continue
                except (ValueError, TypeError):
                    pass
            try:
                if finding.get('caido_response_time_ms') is not None and finding.get('caido_baseline_time_ms') is not None:
                    row[feat] = float(finding.get('caido_response_time_ms')) - float(finding.get('caido_baseline_time_ms'))
                    continue
            except (ValueError, TypeError):
                pass
            row[feat] = 0.0

        # Heuristic 6: Pattern Regex Severity
        elif feat_lower == 'pattern_regex_severity':
            desc = str(finding.get('description', '') or finding.get('evidence', '')).lower()
            matches = sum(1 for kw in ['syntax error', 'sql syntax', 'mysql', 'warning', 'database', 'fatal'] if kw in desc)
            row[feat] = float(matches)

        # Heuristic 7: Multi Tool Consensus
        elif feat_lower == 'multi_tool_consensus':
            tokens = extract_tool_tokens(finding)
            row[feat] = float(len(tokens)) if tokens else 0.0

        # Generic Fallback
        else:
            val = finding.get(feat)
            if val is not None:
                try:
                    row[feat] = float(val)
                except (ValueError, TypeError):
                    row[feat] = _stable_hash_bucket(str(val))
            else:
                row[feat] = 0.0

    return row


def analyze_findings(
    raw_findings: List[Dict[str, Any]],
    model: Any,
    model_meta: Dict[str, Any],
    high_threshold: float = 80.0,
    medium_threshold: float = 50.0
) -> Dict[str, Any]:
    """
    Computes Confidence Scores for a list of findings using the loaded Random Forest model.
    """
    if not raw_findings:
        return {
            "total_findings": 0,
            "avg_confidence": 0.0,
            "high_confidence_count": 0,
            "medium_confidence_count": 0,
            "low_confidence_count": 0,
            "thresholds": {"high": high_threshold, "medium": medium_threshold},
            "model_info": model_meta,
            "analyzed_at": datetime.utcnow().isoformat(),
            "findings": []
        }

    # Extract model feature columns in exact required order
    feature_names = list(getattr(model, 'feature_names_in_', []))
    if not feature_names:
        # Fallback sesuai desain: tujuh fitur heuristik.
        feature_names = list(HEURISTIC_FEATURES)

    rows = [extract_finding_features(f, feature_names) for f in raw_findings]
    feature_df = pd.DataFrame(rows, columns=feature_names)

    # Predict Probabilities
    try:
        probs = model.predict_proba(feature_df)
        preds = model.predict(feature_df)
    except Exception as e:
        logger.error(f"Error predicting probabilities with Random Forest model: {e}")
        raise ValueError(f"Random Forest inference failed: {str(e)}")

    has_class_1 = (probs.shape[1] > 1)
    analyzed_results = []
    confidence_values = []

    for idx, f in enumerate(raw_findings):
        # Probability of class 1 (valid vulnerability)
        if has_class_1:
            p_val = float(probs[idx][1])
        else:
            p_val = float(probs[idx][0])

        conf_pct = round(p_val * 100.0, 1)
        confidence_values.append(conf_pct)

        # Categorization based on configurable thresholds
        if conf_pct >= high_threshold:
            conf_level = "HIGH"
        elif conf_pct >= medium_threshold:
            conf_level = "MEDIUM"
        else:
            conf_level = "LOW"

        pred_raw = preds[idx]
        try:
            raw_pred = int(pred_raw)
            if raw_pred not in (0, 1):
                raw_pred = None
        except (TypeError, ValueError):
            raw_pred = None
        # Legacy compatibility label, derived from raw model argmax only;
        # the real semantic fields below mark this output ADVISORY_ONLY.
        pred_label = "Valid Finding" if raw_pred == 1 else "False Positive"
        model_confidence = p_val if raw_pred == 1 else (1.0 - p_val)

        analyzed_results.append({
            "id": f.get("id") or f"FIND-{idx+1:04d}",
            "name": f.get("name") or f.get("type") or "Vulnerability Finding",
            "target": f.get("_target") or f.get("target") or "Unknown Target",
            "scan_id": f.get("_scan_id") or f.get("scan_id"),
            "endpoint": f.get("endpoint") or f.get("location") or "N/A",
            "source": f.get("source") or "Automated Scanner",
            "severity": (f.get("severity") or "Low").capitalize(),
            "advisory_status": RF_ADVISORY_STATUS,
            "advisory_only": True,
            "used_for_validation": False,
            "ground_truth_for_http": False,
            "domain_note": RF_DOMAIN_NOTE,
            "raw_model_prediction": raw_pred,
            "model_confidence": round(float(model_confidence), 4),
            "predicted_class": pred_label,
            "confidence_score": conf_pct,
            "confidence_level": conf_level,
            "cvss": f.get("cvss"),
            "owasp_code": f.get("owasp_code") or f.get("category")
        })

    avg_conf = round(float(np.mean(confidence_values)), 1) if confidence_values else 0.0
    high_count = sum(1 for s in confidence_values if s >= high_threshold)
    med_count = sum(1 for s in confidence_values if medium_threshold <= s < high_threshold)
    low_count = sum(1 for s in confidence_values if s < medium_threshold)

    return {
        "total_findings": len(analyzed_results),
        "avg_confidence": avg_conf,
        "high_confidence_count": high_count,
        "medium_confidence_count": med_count,
        "low_confidence_count": low_count,
        "thresholds": {"high": high_threshold, "medium": medium_threshold},
        "model_info": model_meta,
        "analyzed_at": datetime.utcnow().isoformat(),
        "findings": analyzed_results
    }
