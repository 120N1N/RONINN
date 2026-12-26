import React, { useEffect, useMemo, useState } from 'react';
import {
    KeyRound, Server, Plus, Trash2, Pencil, Play, Loader2, CheckCircle2,
    XCircle, Eye, EyeOff, Save, Wrench, Send, RefreshCw, Globe, ShieldCheck
} from 'lucide-react';

const API_BASE = import.meta.env.VITE_API_URL || '/api';

const EMPTY_API_FORM = {
    name: '',
    url: '',
    api_key: '',
    auth_header: 'Authorization',
    auth_prefix: 'Bearer ',
    headersText: '{}',
    model: '',
    response_path: '',
    body_templateText: '',
    is_active: true,
};

const EMPTY_MCP_FORM = {
    name: 'Burp Suite MCP',
    url: 'http://127.0.0.1:9876/sse',
    headersText: '{}',
    is_active: true,
};

function authHeaders(extra = {}) {
    const token = localStorage.getItem('corvus_token');
    return { ...extra, ...(token ? { Authorization: `Bearer ${token}` } : {}) };
}

function parseJsonObject(text, label) {
    const raw = (text || '').trim();
    if (!raw) return null;
    try {
        const parsed = JSON.parse(raw);
        if (parsed === null || typeof parsed !== 'object' || Array.isArray(parsed)) {
            throw new Error(`${label} harus berupa objek JSON`);
        }
        return parsed;
    } catch (e) {
        throw new Error(`${label} tidak valid: ${e.message}`);
    }
}

function apiPayloadFromForm(form) {
    return {
        name: form.name.trim(),
        url: form.url.trim(),
        api_key: form.api_key ? form.api_key : undefined,
        auth_header: form.auth_header,
        auth_prefix: form.auth_prefix,
        headers: parseJsonObject(form.headersText, 'Headers') || {},
        model: form.model.trim() || null,
        response_path: form.response_path.trim() || null,
        body_template: parseJsonObject(form.body_templateText, 'Body Template'),
        is_active: form.is_active,
    };
}

function mcpPayloadFromForm(form) {
    return {
        name: form.name.trim(),
        url: form.url.trim(),
        headers: parseJsonObject(form.headersText, 'Headers') || {},
        is_active: form.is_active,
    };
}

export default function ApiKeys() {
    const [tab, setTab] = useState('api');
    const [showKey, setShowKey] = useState(false);
    const [error, setError] = useState('');
    const [success, setSuccess] = useState('');

    // ---- Custom API state ----
    const [apiList, setApiList] = useState([]);
    const [apiForm, setApiForm] = useState(EMPTY_API_FORM);
    const [editingApiId, setEditingApiId] = useState(null);
    const [apiSaving, setApiSaving] = useState(false);
    const [apiTesting, setApiTesting] = useState(false);
    const [apiTestResult, setApiTestResult] = useState(null);
    const [apiBusyId, setApiBusyId] = useState(null);

    // ---- MCP state ----
    const [mcpList, setMcpList] = useState([]);
    const [mcpForm, setMcpForm] = useState(EMPTY_MCP_FORM);
    const [editingMcpId, setEditingMcpId] = useState(null);
    const [mcpSaving, setMcpSaving] = useState(false);
    const [mcpTesting, setMcpTesting] = useState(false);
    const [mcpTestResult, setMcpTestResult] = useState(null);
    const [mcpBusyId, setMcpBusyId] = useState(null);
    const [activeMcpId, setActiveMcpId] = useState(null);
    const [tools, setTools] = useState([]);
    const [toolName, setToolName] = useState('');
    const [toolArgs, setToolArgs] = useState('{}');
    const [toolCalling, setToolCalling] = useState(false);
    const [toolResult, setToolResult] = useState(null);

    const flash = (msg, isError = false) => {
        if (isError) {
            setError(msg);
            setSuccess('');
        } else {
            setSuccess(msg);
            setError('');
        }
        setTimeout(() => {
            setError('');
            setSuccess('');
        }, 6000);
    };

    const loadApis = async () => {
        try {
            const res = await fetch(`${API_BASE}/api-keys`, { headers: authHeaders() });
            if (res.ok) setApiList(await res.json());
        } catch (e) { /* ignore */ }
    };

    const loadMcps = async () => {
        try {
            const res = await fetch(`${API_BASE}/mcp/servers`, { headers: authHeaders() });
            if (res.ok) setMcpList(await res.json());
        } catch (e) { /* ignore */ }
    };

    useEffect(() => {
        loadApis();
        loadMcps();
    }, []);

    // ---------------- Custom API handlers ----------------
    const resetApiForm = () => {
        setApiForm(EMPTY_API_FORM);
        setEditingApiId(null);
        setApiTestResult(null);
        setShowKey(false);
    };

    const editApi = (cfg) => {
        setEditingApiId(cfg.id);
        setApiForm({
            name: cfg.name || '',
            url: cfg.url || '',
            api_key: '',
            auth_header: cfg.auth_header || 'Authorization',
            auth_prefix: cfg.auth_prefix ?? 'Bearer ',
            headersText: JSON.stringify(cfg.headers || {}, null, 2),
            model: cfg.model || '',
            response_path: cfg.response_path || '',
            body_templateText: cfg.body_template ? JSON.stringify(cfg.body_template, null, 2) : '',
            is_active: !!cfg.is_active,
        });
        setApiTestResult(null);
        window.scrollTo({ top: 0, behavior: 'smooth' });
    };

    const saveApi = async (e) => {
        e.preventDefault();
        setApiSaving(true);
        setApiTestResult(null);
        try {
            const payload = apiPayloadFromForm(apiForm);
            if (editingApiId && !payload.api_key) delete payload.api_key;
            const url = editingApiId ? `${API_BASE}/api-keys/${editingApiId}` : `${API_BASE}/api-keys`;
            const res = await fetch(url, {
                method: editingApiId ? 'PUT' : 'POST',
                headers: authHeaders({ 'Content-Type': 'application/json' }),
                body: JSON.stringify(payload),
            });
            const data = await res.json().catch(() => ({}));
            if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
            flash(editingApiId ? 'API configuration updated.' : 'API configuration added.');
            resetApiForm();
            loadApis();
        } catch (err) {
            flash(err.message || 'Failed to save API configuration.', true);
        } finally {
            setApiSaving(false);
        }
    };

    const testApiForm = async () => {
        setApiTesting(true);
        setApiTestResult(null);
        try {
            const payload = apiPayloadFromForm(apiForm);
            if (!payload.api_key) delete payload.api_key;
            if (!payload.name) payload.name = 'test';
            const url = editingApiId ? `${API_BASE}/api-keys/${editingApiId}/test` : `${API_BASE}/api-keys/test`;
            let res;
            if (editingApiId && !apiForm.api_key) {
                res = await fetch(url, { method: 'POST', headers: authHeaders() });
            } else if (editingApiId) {
                // Unsaved edits: test the form values directly
                res = await fetch(`${API_BASE}/api-keys/test`, {
                    method: 'POST',
                    headers: authHeaders({ 'Content-Type': 'application/json' }),
                    body: JSON.stringify(payload),
                });
            } else {
                res = await fetch(url, {
                    method: 'POST',
                    headers: authHeaders({ 'Content-Type': 'application/json' }),
                    body: JSON.stringify(payload),
                });
            }
            const data = await res.json().catch(() => ({}));
            if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
            setApiTestResult(data);
        } catch (err) {
            setApiTestResult({ ok: false, error: err.message || 'Test failed' });
        } finally {
            setApiTesting(false);
        }
    };

    const testSavedApi = async (id) => {
        setApiBusyId(id);
        try {
            const res = await fetch(`${API_BASE}/api-keys/${id}/test`, { method: 'POST', headers: authHeaders() });
            const data = await res.json().catch(() => ({}));
            if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
            if (data.ok) flash(`Connection OK (${data.latency_ms ?? '?'} ms): ${(data.reply || '').slice(0, 80)}`);
            else flash(data.error || 'Connection failed', true);
        } catch (err) {
            flash(err.message || 'Test failed', true);
        } finally {
            setApiBusyId(null);
        }
    };

    const deleteApi = async (id) => {
        if (!window.confirm('Delete this API configuration?')) return;
        try {
            const res = await fetch(`${API_BASE}/api-keys/${id}`, { method: 'DELETE', headers: authHeaders() });
            if (!res.ok) throw new Error(`HTTP ${res.status}`);
            if (editingApiId === id) resetApiForm();
            flash('API configuration deleted.');
            loadApis();
        } catch (err) {
            flash(err.message, true);
        }
    };

    const toggleApiActive = async (cfg) => {
        try {
            const res = await fetch(`${API_BASE}/api-keys/${cfg.id}`, {
                method: 'PUT',
                headers: authHeaders({ 'Content-Type': 'application/json' }),
                body: JSON.stringify({
                    name: cfg.name,
                    url: cfg.url,
                    auth_header: cfg.auth_header,
                    auth_prefix: cfg.auth_prefix,
                    headers: cfg.headers || {},
                    model: cfg.model,
                    body_template: cfg.body_template,
                    response_path: cfg.response_path,
                    is_active: !cfg.is_active,
                }),
            });
            if (!res.ok) throw new Error(`HTTP ${res.status}`);
            loadApis();
        } catch (err) {
            flash(err.message, true);
        }
    };

    // ---------------- MCP handlers ----------------
    const resetMcpForm = () => {
        setMcpForm(EMPTY_MCP_FORM);
        setEditingMcpId(null);
        setMcpTestResult(null);
    };

    const editMcp = (srv) => {
        setEditingMcpId(srv.id);
        setMcpForm({
            name: srv.name || '',
            url: srv.url || '',
            headersText: JSON.stringify(srv.headers || {}, null, 2),
            is_active: !!srv.is_active,
        });
        setMcpTestResult(null);
        window.scrollTo({ top: 0, behavior: 'smooth' });
    };

    const saveMcp = async (e) => {
        e.preventDefault();
        setMcpSaving(true);
        try {
            const payload = mcpPayloadFromForm(mcpForm);
            const url = editingMcpId ? `${API_BASE}/mcp/servers/${editingMcpId}` : `${API_BASE}/mcp/servers`;
            const res = await fetch(url, {
                method: editingMcpId ? 'PUT' : 'POST',
                headers: authHeaders({ 'Content-Type': 'application/json' }),
                body: JSON.stringify(payload),
            });
            const data = await res.json().catch(() => ({}));
            if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
            flash(editingMcpId ? 'MCP server updated.' : 'MCP server added.');
            resetMcpForm();
            loadMcps();
        } catch (err) {
            flash(err.message || 'Failed to save MCP server.', true);
        } finally {
            setMcpSaving(false);
        }
    };

    const testMcpForm = async () => {
        setMcpTesting(true);
        setMcpTestResult(null);
        try {
            const payload = mcpPayloadFromForm(mcpForm);
            if (!payload.name) payload.name = 'Burp Suite MCP';
            const url = editingMcpId ? `${API_BASE}/mcp/servers/${editingMcpId}/test` : `${API_BASE}/mcp/servers/test`;
            const res = await fetch(url, {
                method: 'POST',
                headers: authHeaders({ 'Content-Type': 'application/json' }),
                body: JSON.stringify(payload),
            });
            const data = await res.json().catch(() => ({}));
            if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
            setMcpTestResult(data);
            if (data.ok && editingMcpId) {
                setActiveMcpId(editingMcpId);
                setTools(data.tools || []);
            }
        } catch (err) {
            setMcpTestResult({ ok: false, error: err.message || 'Connection failed', tools: [] });
        } finally {
            setMcpTesting(false);
        }
    };

    const probeSavedMcp = async (id) => {
        setMcpBusyId(id);
        setToolResult(null);
        try {
            const res = await fetch(`${API_BASE}/mcp/servers/${id}/test`, { method: 'POST', headers: authHeaders() });
            const data = await res.json().catch(() => ({}));
            if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
            setActiveMcpId(id);
            setTools(data.tools || []);
            if (data.ok) {
                const names = (data.tools || []).map(t => t.name).join(', ');
                flash(`MCP connected via ${data.transport}. ${data.tools?.length || 0} tool(s): ${names.slice(0, 160)}`);
            } else {
                flash(data.error || 'MCP connection failed', true);
            }
        } catch (err) {
            flash(err.message || 'MCP test failed', true);
        } finally {
            setMcpBusyId(null);
        }
    };

    const deleteMcp = async (id) => {
        if (!window.confirm('Delete this MCP server?')) return;
        try {
            const res = await fetch(`${API_BASE}/mcp/servers/${id}`, { method: 'DELETE', headers: authHeaders() });
            if (!res.ok) throw new Error(`HTTP ${res.status}`);
            if (editingMcpId === id) resetMcpForm();
            if (activeMcpId === id) {
                setActiveMcpId(null);
                setTools([]);
            }
            flash('MCP server deleted.');
            loadMcps();
        } catch (err) {
            flash(err.message, true);
        }
    };

    const callTool = async () => {
        if (!activeMcpId || !toolName.trim()) return;
        setToolCalling(true);
        setToolResult(null);
        try {
            let args = {};
            try {
                args = JSON.parse(toolArgs || '{}');
            } catch (e) {
                throw new Error('Arguments harus JSON valid');
            }
            const res = await fetch(`${API_BASE}/mcp/servers/${activeMcpId}/call`, {
                method: 'POST',
                headers: authHeaders({ 'Content-Type': 'application/json' }),
                body: JSON.stringify({ tool: toolName.trim(), arguments: args }),
            });
            const data = await res.json().catch(() => ({}));
            if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
            setToolResult(data);
        } catch (err) {
            setToolResult({ ok: false, text: err.message || 'Call failed' });
        } finally {
            setToolCalling(false);
        }
    };

    const selectedTool = useMemo(() => tools.find(t => t.name === toolName), [tools, toolName]);

    const inputCls = 'w-full bg-black/40 border border-slate-800 rounded-xl p-3 text-xs text-slate-100 outline-none focus:border-red-600 transition-colors placeholder:text-slate-600';
    const labelCls = 'text-[10px] font-black text-slate-500 uppercase tracking-widest';
    const btnPrimary = 'bg-red-600 text-white font-black py-3 px-6 rounded-xl hover:bg-white hover:text-red-900 transition-all uppercase tracking-widest text-[10px] disabled:opacity-50 flex items-center gap-2';
    const btnGhost = 'bg-black/40 border border-slate-800 text-slate-300 font-black py-3 px-5 rounded-xl hover:border-red-600 hover:text-red-400 transition-all uppercase tracking-widest text-[10px] disabled:opacity-50 flex items-center gap-2';

    return (
        <div className="max-w-6xl mx-auto py-8 md:py-12 animate-in fade-in duration-500">
            <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 mb-8">
                <div>
                    <h2 className="text-2xl md:text-3xl font-black text-white italic uppercase tracking-tighter flex items-center gap-3">
                        <KeyRound className="w-7 h-7 text-red-500" /> API &amp; MCP Integrations
                    </h2>
                    <p className="text-[11px] text-slate-500 font-bold mt-2">
                        Tambahkan endpoint API milikmu sendiri (URL, header, API key) dan hubungkan MCP server seperti Burp Suite.
                    </p>
                </div>
                <div className="flex gap-2">
                    <button
                        type="button"
                        onClick={() => setTab('api')}
                        className={`px-4 py-2 rounded-xl text-[10px] font-black uppercase tracking-widest border transition-all flex items-center gap-2 ${tab === 'api' ? 'bg-red-600 text-white border-red-600' : 'bg-black/40 text-slate-400 border-slate-800 hover:text-red-400'}`}
                    >
                        <Globe className="w-3.5 h-3.5" /> Custom API
                    </button>
                    <button
                        type="button"
                        onClick={() => setTab('mcp')}
                        className={`px-4 py-2 rounded-xl text-[10px] font-black uppercase tracking-widest border transition-all flex items-center gap-2 ${tab === 'mcp' ? 'bg-red-600 text-white border-red-600' : 'bg-black/40 text-slate-400 border-slate-800 hover:text-red-400'}`}
                    >
                        <Server className="w-3.5 h-3.5" /> Burp MCP
                    </button>
                </div>
            </div>

            {error && (
                <div className="bg-red-600/10 border border-red-600/30 p-4 rounded-2xl text-red-400 font-bold text-xs mb-6 flex items-start gap-2">
                    <XCircle className="w-4 h-4 shrink-0 mt-0.5" /> <span className="break-words">{error}</span>
                </div>
            )}
            {success && (
                <div className="bg-green-600/10 border border-green-600/30 p-4 rounded-2xl text-green-400 font-bold text-xs mb-6 flex items-start gap-2">
                    <CheckCircle2 className="w-4 h-4 shrink-0 mt-0.5" /> <span className="break-words">{success}</span>
                </div>
            )}

            {tab === 'api' && (
                <div className="grid grid-cols-1 lg:grid-cols-5 gap-8">
                    {/* Form */}
                    <form onSubmit={saveApi} className="lg:col-span-3 bg-[#1c1c1e] border border-slate-800/60 rounded-3xl p-6 md:p-8 shadow-xl space-y-5">
                        <h3 className="text-sm font-black text-white italic uppercase tracking-widest border-b border-slate-800 pb-4 flex items-center gap-2">
                            {editingApiId ? <Pencil className="w-4 h-4 text-red-500" /> : <Plus className="w-4 h-4 text-red-500" />}
                            {editingApiId ? `Edit API #${editingApiId}` : 'Tambah API Baru'}
                        </h3>

                        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                            <div className="space-y-1.5">
                                <label className={labelCls}>Nama Konfigurasi</label>
                                <input className={inputCls} placeholder="My LLM / Local Ollama" value={apiForm.name} onChange={(e) => setApiForm({ ...apiForm, name: e.target.value })} required />
                            </div>
                            <div className="space-y-1.5">
                                <label className={labelCls}>Model (opsional)</label>
                                <input className={inputCls} placeholder="gpt-4o-mini / llama3 / qwen2.5" value={apiForm.model} onChange={(e) => setApiForm({ ...apiForm, model: e.target.value })} />
                            </div>
                        </div>

                        <div className="space-y-1.5">
                            <label className={labelCls}>Endpoint URL (full URL)</label>
                            <input className={inputCls} placeholder="https://api.openai.com/v1/chat/completions" value={apiForm.url} onChange={(e) => setApiForm({ ...apiForm, url: e.target.value })} required />
                            <p className="text-[10px] text-slate-500">Contoh: OpenAI/OpenRouter/Groq/DeepSeek/Ollama/LM Studio/endpoint kustom apa pun yang menerima JSON.</p>
                        </div>

                        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                            <div className="space-y-1.5">
                                <label className={labelCls}>API Key {editingApiId && <span className="text-slate-600 normal-case">(kosongkan jika tidak diubah)</span>}</label>
                                <div className="relative">
                                    <input
                                        type={showKey ? 'text' : 'password'}
                                        className={`${inputCls} pr-11`}
                                        placeholder={editingApiId ? '•••••••• (unchanged)' : 'sk-...'}
                                        value={apiForm.api_key}
                                        onChange={(e) => setApiForm({ ...apiForm, api_key: e.target.value })}
                                        autoComplete="off"
                                    />
                                    <button type="button" onClick={() => setShowKey(!showKey)} className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-500 hover:text-white">
                                        {showKey ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                                    </button>
                                </div>
                            </div>
                            <div className="grid grid-cols-2 gap-3">
                                <div className="space-y-1.5">
                                    <label className={labelCls}>Auth Header</label>
                                    <input className={inputCls} placeholder="Authorization" value={apiForm.auth_header} onChange={(e) => setApiForm({ ...apiForm, auth_header: e.target.value })} />
                                </div>
                                <div className="space-y-1.5">
                                    <label className={labelCls}>Auth Prefix</label>
                                    <input className={inputCls} placeholder="Bearer " value={apiForm.auth_prefix} onChange={(e) => setApiForm({ ...apiForm, auth_prefix: e.target.value })} />
                                </div>
                            </div>
                        </div>

                        <div className="space-y-1.5">
                            <label className={labelCls}>Extra Headers (JSON, opsional)</label>
                            <textarea
                                rows={3}
                                className={`${inputCls} font-mono`}
                                placeholder='{"X-Custom-Header": "value"}'
                                value={apiForm.headersText}
                                onChange={(e) => setApiForm({ ...apiForm, headersText: e.target.value })}
                            />
                        </div>

                        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                            <div className="space-y-1.5">
                                <label className={labelCls}>Response Path (opsional)</label>
                                <input className={inputCls} placeholder="choices.0.message.content" value={apiForm.response_path} onChange={(e) => setApiForm({ ...apiForm, response_path: e.target.value })} />
                                <p className="text-[10px] text-slate-500">Kosongkan untuk auto-detect format umum (OpenAI, Gemini, Ollama, dll).</p>
                            </div>
                            <div className="space-y-1.5">
                                <label className={labelCls}>Status</label>
                                <label className="flex items-center gap-3 bg-black/40 border border-slate-800 rounded-xl p-3 text-xs text-slate-300 cursor-pointer">
                                    <input type="checkbox" checked={apiForm.is_active} onChange={(e) => setApiForm({ ...apiForm, is_active: e.target.checked })} className="accent-red-600 w-4 h-4" />
                                    Aktif — pakai API ini untuk analisis AI (menggantikan provider bawaan server)
                                </label>
                            </div>
                        </div>

                        <details className="bg-black/30 border border-slate-800 rounded-xl p-3">
                            <summary className="text-[10px] font-black text-slate-400 uppercase tracking-widest cursor-pointer">Advanced: Body Template (opsional)</summary>
                            <div className="mt-3 space-y-1.5">
                                <textarea
                                    rows={6}
                                    className={`${inputCls} font-mono`}
                                    placeholder={'{\n  "model": "{{model}}",\n  "messages": "{{messages}}"\n}'}
                                    value={apiForm.body_templateText}
                                    onChange={(e) => setApiForm({ ...apiForm, body_templateText: e.target.value })}
                                />
                                <p className="text-[10px] text-slate-500">
                                    Placeholder: <code>{'{{messages}}'}</code> (array chat), <code>{'{{model}}'}</code>, <code>{'{{prompt}}'}</code> (pesan user terakhir), <code>{'{{system}}'}</code>.
                                    Default: <code>{'{"model":"{{model}}","messages":"{{messages}}"}'}</code>.
                                </p>
                            </div>
                        </details>

                        <div className="flex flex-wrap gap-3 pt-2">
                            <button type="submit" disabled={apiSaving} className={btnPrimary}>
                                {apiSaving ? <Loader2 className="w-4 h-4 animate-spin" /> : <Save className="w-4 h-4" />}
                                {editingApiId ? 'Update' : 'Simpan'}
                            </button>
                            <button type="button" onClick={testApiForm} disabled={apiTesting || !apiForm.url} className={btnGhost}>
                                {apiTesting ? <Loader2 className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />} Test Koneksi
                            </button>
                            {editingApiId && (
                                <button type="button" onClick={resetApiForm} className={btnGhost}>Batal Edit</button>
                            )}
                        </div>

                        {apiTestResult && (
                            <div className={`rounded-2xl p-4 border text-xs font-mono whitespace-pre-wrap break-words ${apiTestResult.ok ? 'bg-green-600/10 border-green-600/30 text-green-300' : 'bg-red-600/10 border-red-600/30 text-red-300'}`}>
                                <div className="font-black uppercase tracking-widest text-[10px] mb-2 flex items-center gap-2">
                                    {apiTestResult.ok ? <CheckCircle2 className="w-4 h-4" /> : <XCircle className="w-4 h-4" />}
                                    {apiTestResult.ok ? `OK${apiTestResult.latency_ms ? ` • ${apiTestResult.latency_ms} ms` : ''}${apiTestResult.status_code ? ` • HTTP ${apiTestResult.status_code}` : ''}` : 'GAGAL'}
                                </div>
                                {apiTestResult.ok ? (apiTestResult.reply || '(empty response)') : (apiTestResult.error || 'Unknown error')}
                            </div>
                        )}
                    </form>

                    {/* List */}
                    <div className="lg:col-span-2 space-y-4">
                        <div className="flex items-center justify-between">
                            <h3 className="text-sm font-black text-white italic uppercase tracking-widest">API Tersimpan ({apiList.length})</h3>
                            <button type="button" onClick={loadApis} className="text-slate-500 hover:text-red-400 p-2" title="Refresh"><RefreshCw className="w-4 h-4" /></button>
                        </div>
                        {apiList.length === 0 && (
                            <div className="bg-[#1c1c1e] border border-dashed border-slate-800 rounded-3xl p-6 text-xs text-slate-500">
                                Belum ada API. Tambahkan endpoint pertamamu di form sebelah.
                            </div>
                        )}
                        {apiList.map((cfg) => (
                            <div key={cfg.id} className="bg-[#1c1c1e] border border-slate-800/60 rounded-2xl p-4 space-y-3">
                                <div className="flex items-start justify-between gap-2">
                                    <div className="min-w-0">
                                        <div className="flex items-center gap-2">
                                            <span className="text-xs font-black text-white uppercase truncate">{cfg.name}</span>
                                            <span className={`text-[9px] font-black px-2 py-0.5 rounded-full uppercase tracking-widest ${cfg.is_active ? 'bg-green-600/20 text-green-400' : 'bg-slate-700/40 text-slate-400'}`}>
                                                {cfg.is_active ? 'Active' : 'Inactive'}
                                            </span>
                                        </div>
                                        <p className="text-[10px] text-slate-500 break-all mt-1">{cfg.url}</p>
                                        {cfg.model && <p className="text-[10px] text-slate-500">Model: {cfg.model}</p>}
                                        {cfg.masked_key && <p className="text-[10px] text-slate-500 font-mono">Key: {cfg.masked_key}</p>}
                                    </div>
                                </div>
                                <div className="flex flex-wrap gap-2">
                                    <button type="button" onClick={() => testSavedApi(cfg.id)} disabled={apiBusyId === cfg.id} className="text-[9px] font-black uppercase tracking-widest px-3 py-1.5 rounded-lg bg-black/40 border border-slate-800 text-slate-300 hover:border-red-600 hover:text-red-400 flex items-center gap-1">
                                        {apiBusyId === cfg.id ? <Loader2 className="w-3 h-3 animate-spin" /> : <Play className="w-3 h-3" />} Test
                                    </button>
                                    <button type="button" onClick={() => editApi(cfg)} className="text-[9px] font-black uppercase tracking-widest px-3 py-1.5 rounded-lg bg-black/40 border border-slate-800 text-slate-300 hover:border-red-600 hover:text-red-400 flex items-center gap-1">
                                        <Pencil className="w-3 h-3" /> Edit
                                    </button>
                                    <button type="button" onClick={() => toggleApiActive(cfg)} className="text-[9px] font-black uppercase tracking-widest px-3 py-1.5 rounded-lg bg-black/40 border border-slate-800 text-slate-300 hover:border-red-600 hover:text-red-400">
                                        {cfg.is_active ? 'Nonaktifkan' : 'Aktifkan'}
                                    </button>
                                    <button type="button" onClick={() => deleteApi(cfg.id)} className="text-[9px] font-black uppercase tracking-widest px-3 py-1.5 rounded-lg bg-black/40 border border-slate-800 text-slate-400 hover:border-red-600 hover:text-red-400 flex items-center gap-1">
                                        <Trash2 className="w-3 h-3" /> Hapus
                                    </button>
                                </div>
                            </div>
                        ))}
                    </div>
                </div>
            )}

            {tab === 'mcp' && (
                <div className="space-y-8">
                    <div className="bg-[#1c1c1e] border border-slate-800/60 rounded-3xl p-5 text-xs text-slate-400 flex items-start gap-3">
                        <ShieldCheck className="w-5 h-5 text-red-500 shrink-0 mt-0.5" />
                        <div className="space-y-1">
                            <p className="font-black text-white uppercase tracking-widest text-[10px]">Cara menghubungkan Burp Suite</p>
                            <p>1. Buka Burp Suite → tab <b>Extensions</b> → <b>BApp Store</b> → cari <b>MCP Server</b> → Install.</p>
                            <p>2. Jalankan MCP server di Burp, lalu akses langsung lewat HTTP di <code>http://127.0.0.1:9876/sse</code> (Streamable HTTP juga didukung).</p>
                            <p>3. Masukkan URL tersebut di form ini (atau sesuaikan host/port MCP server-mu), lalu klik <b>Test Koneksi</b> untuk melihat daftar tools (proxy history, send request, scanner issues, dll) dan panggil tool dari panel di bawah.</p>
                        </div>
                    </div>

                    <div className="grid grid-cols-1 lg:grid-cols-5 gap-8">
                        <form onSubmit={saveMcp} className="lg:col-span-3 bg-[#1c1c1e] border border-slate-800/60 rounded-3xl p-6 md:p-8 shadow-xl space-y-5">
                            <h3 className="text-sm font-black text-white italic uppercase tracking-widest border-b border-slate-800 pb-4 flex items-center gap-2">
                                {editingMcpId ? <Pencil className="w-4 h-4 text-red-500" /> : <Server className="w-4 h-4 text-red-500" />}
                                {editingMcpId ? `Edit MCP Server #${editingMcpId}` : 'Tambah MCP Server'}
                            </h3>
                            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                                <div className="space-y-1.5">
                                    <label className={labelCls}>Nama</label>
                                    <input className={inputCls} value={mcpForm.name} onChange={(e) => setMcpForm({ ...mcpForm, name: e.target.value })} required />
                                </div>
                                <div className="space-y-1.5">
                                    <label className={labelCls}>MCP Server URL</label>
                                    <input className={inputCls} placeholder="http://127.0.0.1:9876/sse" value={mcpForm.url} onChange={(e) => setMcpForm({ ...mcpForm, url: e.target.value })} required />
                                </div>
                            </div>
                            <div className="space-y-1.5">
                                <label className={labelCls}>Headers (JSON, opsional)</label>
                                <textarea rows={3} className={`${inputCls} font-mono`} placeholder='{"Authorization": "Bearer ..."}' value={mcpForm.headersText} onChange={(e) => setMcpForm({ ...mcpForm, headersText: e.target.value })} />
                            </div>
                            <div className="flex flex-wrap gap-3">
                                <button type="submit" disabled={mcpSaving} className={btnPrimary}>
                                    {mcpSaving ? <Loader2 className="w-4 h-4 animate-spin" /> : <Save className="w-4 h-4" />}
                                    {editingMcpId ? 'Update' : 'Simpan'}
                                </button>
                                <button type="button" onClick={testMcpForm} disabled={mcpTesting || !mcpForm.url} className={btnGhost}>
                                    {mcpTesting ? <Loader2 className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />} Test Koneksi
                                </button>
                                {editingMcpId && <button type="button" onClick={resetMcpForm} className={btnGhost}>Batal Edit</button>}
                            </div>
                            {mcpTestResult && (
                                <div className={`rounded-2xl p-4 border text-xs ${mcpTestResult.ok ? 'bg-green-600/10 border-green-600/30 text-green-300' : 'bg-red-600/10 border-red-600/30 text-red-300'}`}>
                                    <div className="font-black uppercase tracking-widest text-[10px] mb-2 flex items-center gap-2">
                                        {mcpTestResult.ok ? <CheckCircle2 className="w-4 h-4" /> : <XCircle className="w-4 h-4" />}
                                        {mcpTestResult.ok ? `Terhubung (${mcpTestResult.transport}) • ${mcpTestResult.tools?.length || 0} tools` : 'Gagal Terhubung'}
                                    </div>
                                    {!mcpTestResult.ok && <p className="font-mono break-words">{mcpTestResult.error}</p>}
                                    {mcpTestResult.ok && (
                                        <div className="flex flex-wrap gap-1.5 mt-2">
                                            {(mcpTestResult.tools || []).map(t => (
                                                <span key={t.name} className="px-2 py-1 rounded-lg bg-black/40 border border-green-800/40 font-mono text-[10px] text-green-300">{t.name}</span>
                                            ))}
                                        </div>
                                    )}
                                </div>
                            )}
                        </form>

                        <div className="lg:col-span-2 space-y-4">
                            <div className="flex items-center justify-between">
                                <h3 className="text-sm font-black text-white italic uppercase tracking-widest">MCP Tersimpan ({mcpList.length})</h3>
                                <button type="button" onClick={loadMcps} className="text-slate-500 hover:text-red-400 p-2" title="Refresh"><RefreshCw className="w-4 h-4" /></button>
                            </div>
                            {mcpList.length === 0 && (
                                <div className="bg-[#1c1c1e] border border-dashed border-slate-800 rounded-3xl p-6 text-xs text-slate-500">
                                    Belum ada MCP server. Tambahkan Burp Suite MCP Server di form.
                                </div>
                            )}
                            {mcpList.map((srv) => (
                                <div key={srv.id} className={`bg-[#1c1c1e] border rounded-2xl p-4 space-y-3 ${activeMcpId === srv.id ? 'border-red-600/50' : 'border-slate-800/60'}`}>
                                    <div>
                                        <div className="flex items-center gap-2">
                                            <span className="text-xs font-black text-white uppercase truncate">{srv.name}</span>
                                            <span className={`text-[9px] font-black px-2 py-0.5 rounded-full uppercase tracking-widest ${srv.is_active ? 'bg-green-600/20 text-green-400' : 'bg-slate-700/40 text-slate-400'}`}>
                                                {srv.is_active ? 'Active' : 'Inactive'}
                                            </span>
                                        </div>
                                        <p className="text-[10px] text-slate-500 break-all mt-1">{srv.url}</p>
                                    </div>
                                    <div className="flex flex-wrap gap-2">
                                        <button type="button" onClick={() => probeSavedMcp(srv.id)} disabled={mcpBusyId === srv.id} className="text-[9px] font-black uppercase tracking-widest px-3 py-1.5 rounded-lg bg-black/40 border border-slate-800 text-slate-300 hover:border-red-600 hover:text-red-400 flex items-center gap-1">
                                            {mcpBusyId === srv.id ? <Loader2 className="w-3 h-3 animate-spin" /> : <Play className="w-3 h-3" />} Test &amp; Tools
                                        </button>
                                        <button type="button" onClick={() => editMcp(srv)} className="text-[9px] font-black uppercase tracking-widest px-3 py-1.5 rounded-lg bg-black/40 border border-slate-800 text-slate-300 hover:border-red-600 hover:text-red-400 flex items-center gap-1">
                                            <Pencil className="w-3 h-3" /> Edit
                                        </button>
                                        <button type="button" onClick={() => deleteMcp(srv.id)} className="text-[9px] font-black uppercase tracking-widest px-3 py-1.5 rounded-lg bg-black/40 border border-slate-800 text-slate-400 hover:border-red-600 hover:text-red-400 flex items-center gap-1">
                                            <Trash2 className="w-3 h-3" /> Hapus
                                        </button>
                                    </div>
                                </div>
                            ))}
                        </div>
                    </div>

                    {/* Tool explorer */}
                    {activeMcpId && (
                        <div className="bg-[#1c1c1e] border border-slate-800/60 rounded-3xl p-6 md:p-8 space-y-5">
                            <h3 className="text-sm font-black text-white italic uppercase tracking-widest border-b border-slate-800 pb-4 flex items-center gap-2">
                                <Wrench className="w-4 h-4 text-red-500" /> MCP Tools ({tools.length})
                            </h3>
                            {tools.length === 0 && <p className="text-xs text-slate-500">Tidak ada tools terdeteksi.</p>}
                            {tools.length > 0 && (
                                <>
                                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                                        <div className="space-y-1.5">
                                            <label className={labelCls}>Pilih Tool</label>
                                            <select className={inputCls} value={toolName} onChange={(e) => setToolName(e.target.value)}>
                                                <option value="">-- pilih tool --</option>
                                                {tools.map(t => <option key={t.name} value={t.name}>{t.name}</option>)}
                                            </select>
                                        </div>
                                        <div className="space-y-1.5">
                                            <label className={labelCls}>Arguments (JSON)</label>
                                            <textarea rows={3} className={`${inputCls} font-mono`} value={toolArgs} onChange={(e) => setToolArgs(e.target.value)} placeholder='{}' />
                                        </div>
                                    </div>
                                    {selectedTool && (
                                        <div className="bg-black/30 border border-slate-800 rounded-xl p-4 text-xs text-slate-400 space-y-1">
                                            <p className="text-slate-300">{selectedTool.description || 'No description'}</p>
                                            <pre className="text-[10px] font-mono text-slate-500 overflow-x-auto">{JSON.stringify(selectedTool.inputSchema || {}, null, 2)}</pre>
                                        </div>
                                    )}
                                    <button type="button" onClick={callTool} disabled={toolCalling || !toolName} className={btnPrimary}>
                                        {toolCalling ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />} Panggil Tool
                                    </button>
                                    {toolResult && (
                                        <div className={`rounded-2xl p-4 border text-xs font-mono whitespace-pre-wrap break-words max-h-[420px] overflow-auto ${toolResult.ok ? 'bg-green-600/10 border-green-600/30 text-green-200' : 'bg-red-600/10 border-red-600/30 text-red-300'}`}>
                                            {toolResult.text || JSON.stringify(toolResult.raw || toolResult, null, 2)}
                                        </div>
                                    )}
                                </>
                            )}
                        </div>
                    )}
                </div>
            )}
        </div>
    );
}
