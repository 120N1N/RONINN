# Use Python 3.12 as base
FROM python:3.12-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
    golang-go \
    git \
    curl \
    libpq-dev \
    gcc \
    iputils-ping \
    whois \
    libatomic1 \
    && rm -rf /var/lib/apt/lists/*

# Set Go environment
ENV GOPATH=/go
ENV PATH=$PATH:/usr/local/go/bin:$GOPATH/bin

# Install security tools (cache mounts keep rebuilds fast)
RUN --mount=type=cache,target=/root/.cache/go-build \
    --mount=type=cache,target=/go/pkg/mod \
    go install -v github.com/projectdiscovery/subfinder/v2/cmd/subfinder@latest \
    && go install -v github.com/projectdiscovery/httpx/cmd/httpx@latest \
    && go install -v github.com/projectdiscovery/nuclei/v3/cmd/nuclei@latest \
    && go install -v github.com/projectdiscovery/katana/cmd/katana@latest \
    && go install -v github.com/lc/gau/v2/cmd/gau@latest \
    && go install -v github.com/ffuf/ffuf/v2@latest \
    && go install -v github.com/hahwul/dalfox/v2@latest

# Install SQLMap: the repo ships sqlmap.py, while the orchestrator calls `sqlmap`.
RUN git clone --depth 1 https://github.com/sqlmapproject/sqlmap.git /opt/sqlmap \
    && chmod +x /opt/sqlmap/sqlmap.py \
    && ln -s /opt/sqlmap/sqlmap.py /usr/local/bin/sqlmap

# Set working directory
WORKDIR /app

# Install Python requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && playwright install --with-deps chromium

# Copy application code
COPY . .

# Wordlist for the FFuf phase (orchestrator checks wordlists/common.txt).
# Must run after COPY . . so the repo's 22-line placeholder does not overwrite SecLists.
RUN mkdir -p /app/wordlists \
    && curl -fsSL https://raw.githubusercontent.com/danielmiessler/SecLists/master/Discovery/Web-Content/common.txt \
       -o /app/wordlists/common.txt \
    && test "$(wc -l < /app/wordlists/common.txt)" -gt 1000

# Loxs: upstream coffinxp/loxs v2.1.0 has no non-interactive `-u` CLI, so the
# orchestrator's `loxs -u <url>` call is served by the non-interactive adapter.
RUN chmod +x /app/scripts/loxs_cli.py \
    && ln -s /app/scripts/loxs_cli.py /usr/local/bin/loxs

# Expose port
EXPOSE 8000

# Start command
CMD ["uvicorn", "backend.app:app", "--host", "0.0.0.0", "--port", "8000"]
