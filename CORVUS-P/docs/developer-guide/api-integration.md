# API Integration (Custom Endpoint + Burp Suite MCP)

Corvus tidak mengunci user ke provider LLM tertentu. Dari menu **API** di navbar
(`/api-keys`) setiap user dapat menambahkan endpoint HTTP miliknya sendiri:

- **Nama** konfigurasi
- **Endpoint URL** lengkap (mis. `https://api.openai.com/v1/chat/completions`,
  `http://localhost:11434/v1/chat/completions`, atau endpoint kustom apa pun)
- **API Key** (disimpan terenkripsi dengan Fernet di database)
- **Auth Header & Prefix** (default `Authorization` + `Bearer `)
- **Extra Headers** (JSON)
- **Model** (opsional)
- **Response Path** (opsional; default auto-detect format OpenAI/Gemini/Ollama)
- **Body Template** (opsional, placeholder `{{model}}`, `{{messages}}`, `{{prompt}}`, `{{system}}`)

Konfigurasi yang aktif otomatis dipakai untuk analisis AI di scan dan endpoint
`/api/llm/*` milik user tersebut, lalu fallback ke provider server-wide bila gagal.

## Endpoint Backend

| Method | Path | Keterangan |
|---|---|---|
| GET | `/api/api-keys` | List konfigurasi API milik user (key dimask) |
| POST | `/api/api-keys` | Tambah konfigurasi |
| PUT | `/api/api-keys/{id}` | Update konfigurasi |
| DELETE | `/api/api-keys/{id}` | Hapus konfigurasi |
| POST | `/api/api-keys/test` | Test koneksi form sebelum disimpan |
| POST | `/api/api-keys/{id}/test` | Test koneksi konfigurasi tersimpan |

## Burp Suite MCP Server

Tab **Burp MCP** di halaman yang sama menghubungkan Corvus ke
[Burp Suite MCP Server extension](https://portswigger.net/bappstore) (BApp Store).

1. Install ekstensi **MCP Server** di Burp Suite dan aktifkan (default
   `http://127.0.0.1:9876/sse`, Streamable HTTP juga didukung).
2. Tambahkan MCP server di Corvus. Jika Corvus berjalan di Docker gunakan
   `http://host.docker.internal:9876/sse`.
3. Klik **Test & Tools** untuk melihat daftar tools (proxy history, send request,
   scanner issues, dll) dan memanggilnya langsung dari UI.

| Method | Path | Keterangan |
|---|---|---|
| GET | `/api/mcp/servers` | List MCP server milik user |
| POST | `/api/mcp/servers` | Tambah MCP server |
| PUT | `/api/mcp/servers/{id}` | Update MCP server |
| DELETE | `/api/mcp/servers/{id}` | Hapus MCP server |
| POST | `/api/mcp/servers/test` | Test koneksi + `tools/list` |
| POST | `/api/mcp/servers/{id}/test` | Test koneksi tersimpan + `tools/list` |
| POST | `/api/mcp/servers/{id}/call` | Panggil tool (`{"tool": "...", "arguments": {...}}`) |

Client MCP ada di `backend/core/mcp_client.py` (JSON-RPC 2.0, tanpa SDK pihak ketiga).
