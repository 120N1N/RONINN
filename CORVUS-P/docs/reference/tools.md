# Tools Reference

Corvus mengorkestrasi beberapa tool eksternal. Pastikan tool tersedia di `PATH`
atau di folder `backend/utils/` (lihat `backend/config.py`).

| Tool | Fungsi | Catatan |
|---|---|---|
| Nmap | Port & service discovery | Wajib untuk tahap recon |
| Nuclei | Template-based vulnerability scanning | Update template secara berkala |
| Subfinder | Subdomain enumeration | — |
| HTTPX | Probing host hidup & teknologi | — |
| Katana | Web crawling | — |
| Caido CLI | Traffic profiling untuk fitur RF | Tanpa Caido, profiler memakai heuristik dan menandai `source="heuristic"` (tidak ada data acak) |
| Playwright | Rendering halaman dinamis | — |

## Tool AI (LLM)

- User dapat mengonfigurasi endpoint HTTP sendiri dari menu **API**.
- Bila tidak ada, server memakai fallback `RIVER_API_KEY`, `GEMINI_API_KEY`, `OPENROUTER_API_KEY`.
- Skor evaluasi hanya berasal dari benchmark nyata; tidak ada simulasi acak.

## MCP Tools (Burp Suite)

MCP server yang terhubung (mis. Burp Suite MCP Server extension) menyediakan tools
seperti `proxy_history`, `send_request`, `scanner_issues`, dll. Daftar tool diambil
dinamis melalui `tools/list` dan dapat dipanggil dari halaman **API & MCP**.
