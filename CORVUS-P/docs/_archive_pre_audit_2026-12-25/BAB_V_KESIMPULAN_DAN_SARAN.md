# BAB V: KESIMPULAN DAN SARAN

## 5.1. Kesimpulan
Berdasarkan seluruh tahapan perancangan, implementasi, pengujian eksperimental, dan analisis komparatif yang telah diuraikan pada Bab IV, dapat ditarik beberapa kesimpulan utama yang secara langsung menjawab ketiga rumusan masalah penelitian ini:

1. **Rancang Bangun dan Integrasi Platform Orkestrasi (Rumusan Masalah 1)**:  
   Platform **Corvus** berhasil dirancang dan diimplementasikan secara utuh menggunakan arsitektur *containerized microservices* berbasis Docker di atas lingkungan Windows Subsystem for Linux 2 (WSL 2). Seluruh modul inti yang mencakup antarmuka web (React 18), antarmuka pemrograman aplikasi (FastAPI), basis data (PostgreSQL 15), sistem antrean dan komputasi asinkronus (Redis dan Celery Worker), pemantau antrean (Flower), serta rute eksposur jaringan (Cloudflare Tunnel) berstatus aktif (*Up/Healthy*). Sistem terbukti stabil mengorkestrasikan lima perkakas *Dynamic Application Security Testing* (DAST)—yaitu Nuclei, Dalfox, Loxs, FFuf, dan SQLMap—secara simultan pada alokasi sumber daya 8 vCPU dan 4 GB RAM tanpa mengalami kendala kehabisan memori (*Out-of-Memory*).

2. **Reduksi Tingkat False Positive (Rumusan Masalah 2)**:  
   Penerapan model klasifikasi *Machine Learning* Random Forest (Model Usulan DS-05) yang dipadukan dengan 7 fitur heuristik HTTP runtime terbukti sangat efektif dalam mengatasi kelemahan alarm palsu pemindai konvensional. Sistem Corvus berhasil menekan proporsi *False Positive Ratio* laporan dari **62,00% pada pendekatan pemindai mentah menjadi 10,26% pada platform Corvus** (mencapai reduksi relatif alarm palsu sebesar **83,45%**), serta menekan *False Positive Rate* (FPR) operasional hingga **6,45%**. Capaian ini secara signifikan melampaui target ambang batas toleransi keberhasilan penelitian yang ditetapkan di bawah 30%.

3. **Keunggulan Metrik Klasifikasi dan Efisiensi Operasional (Rumusan Masalah 3)**:  
   Sistem Corvus menunjukkan keunggulan performa yang superior dibandingkan pendekatan pemindai konvensional di seluruh metrik evaluasi klasifikasi pada 100 sampel target empiris:
   - **Akurasi** melonjak tajam dari 38,00% menjadi **93,00%** (+55,00%).
   - **Presisi** meningkat drastis dari 38,00% menjadi **89,74%** (+51,74%).
   - **Recall** terjaga stabil pada **92,11%** (dengan *trade-off* terkendali dari 100% pada pemindai mentah).
   - **F1-Score** mencapai nilai harmonis sebesar **90,91%** (dibandingkan 55,07% pada pemindai mentah).  
   Dari aspek efisiensi waktu, penambahan tahapan ekstraksi fitur dan inferensi model Random Forest hanya menimbulkan *computational overhead* sebesar **0,8 detik** (0,23% dari durasi pemindaian otomatis). Eliminasi 61 temuan alarm palsu terbukti **menghemat 61,00% waktu verifikasi manual analis** (dari 145,00 menit menjadi 56,55 menit) serta menghasilkan penghematan durasi operasional audit total sebesar **58,66%**.

---

## 5.2. Saran
Untuk menyempurnakan performa platform Corvus dan memperluas cakupan kapabilitasnya pada penelitian maupun implementasi industri di masa mendatang, diajukan beberapa saran konstruktif sebagai berikut:

1. **Pengembangan Client-side Taint Analysis Dinamis pada Peramban**:  
   Guna menuntaskan keterbatasan sistem terhadap kasus *False Negative* pada jenis kerentanan *Client-Side Blind DOM-based XSS* yang dieksekusi secara asinkronus tanpa refleksi HTTP mentah, disarankan melengkapi modul Playwright dengan *Dynamic Taint Analysis* dan inspeksi *Abstract Syntax Tree* (AST) JavaScript untuk melacak aliran data dari *source* menuju *sink* secara langsung di memori peramban.

2. **Peningkatan Variasi Dataset Telemetri dan Penanganan Respons Galat Kustom (Soft-404)**:  
   Untuk mengeliminasi kasus *False Positive* pada rute galat *custom 404* yang mengembalikan kode status `HTTP 200 OK`, disarankan mengimplementasikan modul kalibrasi dasar (*soft-404 baseline calibration*) sebelum proses *fuzzing* direktori dijalankan, serta memperkaya dataset pelatihan dengan variasi templat respons kesalahan dari berbagai kerangka kerja web (seperti Laravel, Next.js, dan Django).

3. **Eksplorasi Model Hibrida dengan Small Language Model (SLM) On-Premise**:  
   Pengembangan lanjutan dapat mengombinasikan kecepatan inferensi Random Forest dengan penalaran kontekstual *Small Language Model* (SLM) yang di-*host* secara lokal (misalnya Qwen-2.5-Coder 7B atau Llama-3.2 terkuantisasi via Ollama/vLLM) guna memangkas latensi panggilan API eksternal dan menjaga kerahasiaan data target pengujian.

4. **Implementasi Terdistribusi pada Alur DevSecOps Enterprise**:  
   Disarankan untuk menguji skalabilitas platform Corvus pada pengujian multi-domain skala besar dengan arsitektur *Kubernetes-based worker pools*, serta mengintegrasikannya secara langsung sebagai *Automated Quality Gate* pada *pipeline Continuous Integration / Continuous Deployment* (CI/CD) industri.
