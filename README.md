# v3.3 — Strict Groq assessment output fix

Upgrade in the SAME existing Compose project directory, retaining `.env` and the database volume. Set `TEXT_PROVIDER=groq` and `GROQ_TEXT_MODEL=openai/gpt-oss-20b`. Run `docker compose up -d --build --force-recreate`, then `docker compose exec vidyaloop python -m pytest -q` (26 tests). Optionally run `docker compose exec vidyaloop python preflight.py` once (consumes one text call). The Groq strict JSON Schema mode is documented at https://console.groq.com/docs/structured-outputs . It constrains fields, types and allowable evidence indices for question generation, grading and translation. The backend still validates counts, duplicate questions, criteria and grades. On invalid question contents, the Groq path tries one corrective request; quota errors are never retried automatically. Failed generation preserves cached lecture notes and does not publish any assignment. Leave both refresh checkboxes unchecked to reuse available source and questions. Strict structure does not guarantee semantic correctness: teacher review remains required. Live provider/Docker testing remains pending. Never use `docker compose down -v`.

# v3.2 — Groq text-provider update

For an existing installation, stop Compose, copy the updated files into the same project folder (keep .env and the Docker volume), and set TEXT_PROVIDER=groq, GROQ_TEXT_MODEL=openai/gpt-oss-20b, DAILY_GROQ_TEXT_CALLS=100 in .env. Rebuild using `docker compose up -d --build --force-recreate`. Run `docker compose exec vidyaloop python preflight.py` once and `docker compose exec vidyaloop python -m pytest -q`. Groq is free only on an eligible free-plan account, not unlimited; check https://console.groq.com/settings/limits and keep billing disabled. New video import may still require Gemini; transcript/audio mode and cached video content do not. Long prompts may exceed the Groq token-per-minute quota: use a shorter authorized lecture transcript or wait for reset. No automatic paid or cross-provider fallback. The original OpenRouter workflow below remains available by explicitly setting TEXT_PROVIDER=openrouter. Never use down -v.

# VidyaLoop — OpenRouter edition (3.1)
Team Kanyarasi · Wispr Flow Build for Bharat · Inclusive education

Watch an existing lecture, generate evidence-grounded questions, answer by speaking, and see provisional marks and classroom-level learning gaps. No local model weights, GPU, Node or Python installation required on your PC. Docker installs the dependencies and FFmpeg. Only use free-plan API accounts; no unlimited free hosted model is promised.

## Windows / Antigravity quick start
1. Extract this ZIP; open the `VidyaLoop_Cloud` folder in Antigravity. Open its PowerShell terminal. Start Docker Desktop.
2. `docker compose up --build -d` (no .env required). Open http://localhost:8000. Check the student and teacher tabs; AI status should say key not set. This is the hackathon no-secret startup check.
3. `Copy-Item .env.example .env` (do not overwrite an existing .env). Open `.env` in the editor or `notepad .env`. Fill GROQ_API_KEY, GEMINI_API_KEY (optional for audio/transcript mode), and OPENROUTER_API_KEY privately. Get a free OpenRouter key at https://openrouter.ai/settings/keys. Default Compose TEXT_PROVIDER=groq, GROQ_TEXT_MODEL=openai/gpt-oss-20b. OpenRouter remains optional. No quotes needed for ordinary keys. Keep the model IDs unchanged initially. Use free-plan accounts with billing disabled. Set TEACHER_PIN to a strong random value if you want teacher protection. Never paste real keys into chat, screenshots, commits, or the coding agent prompt.
4. `docker compose up -d --force-recreate` then `docker compose ps`. Open http://localhost:8000 again. Required key indicators should say set (this does not prove authorization).
5. `docker compose exec vidyaloop python preflight.py` checks available models with the keys and runs one actual request to the selected text provider (OpenRouter by default). Groq transcription still requires a microphone test. If the configured model is unavailable, consult the provider free-plan model dashboard, edit .env and recreate. Do not switch to paid models.
6. `docker compose exec vidyaloop python -m pytest -q` runs mocked integration tests (no actual API usage). `docker compose logs --tail=100 vidyaloop` for errors. `docker compose down` stops app; named volume preserves assignments. Do not use `down -v` unless intentionally deleting all records.

## Upgrade an existing installation (keep assignments)
Stop the old app with `docker compose stop`. Extract the new ZIP to a temporary folder. Copy the new folder contents into your existing VidyaLoop_Cloud folder, keeping your private `.env` and `.git` and the original Docker project name. No `.env` or database is shipped in the ZIP. Add the following to your existing `.env` (do not duplicate variables):
```env
OPENROUTER_API_KEY=your_actual_key
TEXT_PROVIDER=groq
GROQ_TEXT_MODEL=openai/gpt-oss-20b
DAILY_GROQ_TEXT_CALLS=100
OPENROUTER_MODEL=openrouter/free
DAILY_OPENROUTER_CALLS=45
```
Rebuild with `docker compose up -d --build --force-recreate`. Existing volume/schema is preserved; new cache tables are created automatically. Never use `down -v`. Existing published video notes can be reused; notes from a failed import in the old version may not have been saved and need a new authorized transcript/audio or a new Gemini call. Avoid selecting both refresh checkboxes unless truly needed. If Gemini is exhausted, use the authorized transcript mode with the same URL; the YouTube player remains unchanged. Preflight consumes one OpenRouter call, so do not run it repeatedly.

## Real default lecture
NPTEL IIT Bombay, #27 Lecture 15A | Introduction to Machine Learning: https://www.youtube.com/watch?v=0aTqLPoInmU . VTU's Business Forecasting course listing shows a lecture of the same title at 27:07 (https://online.vtu.ac.in/v1/course-details/business-forecasting). Exact YouTube duration and embeddability were not directly verified; check the player before confirming. If blocked, use another permitted public NPTEL lecture below 30 min. No lecture content, transcript or fake scores are preloaded. Actual content is imported on demand.

## Complete workflow
Teacher workspace → Load teacher workspace (enter PIN if configured) → default title and URL prefilled → choose 5 questions → select source mode → confirm permission and duration → Import & generate assignment. Wait for the actual HTTP request to finish. Review source text, every question, rubric and cited segment; reject bad drafts by not publishing; select Generate fresh questions to regenerate without repeating source analysis, or Reprocess lecture source if source notes are wrong. Click Approve & publish. The app does not independently validate that model notes match the video or that a question's rubric is semantically grounded; human review is essential.

Three source modes:
- **Public YouTube → AI lecture notes (default):** Gemini's official YouTube URL input, currently preview. Successful notes are cached before OpenRouter question generation; retries can reuse them even after a question-generation error. Notes cover chronological intervals, not exact verbatim ASR. No video downloader or unauthorized caption scraping. API support can vary by model/account and large video input may exceed quota. Review timestamps and notes against lecture. If it fails, use either option below.
- **Authorized audio → Whisper transcript (recommended for actual speech-to-text):** Obtain a permitted lecture audio/video file from the rights holder or official course download where allowed; select the same lecture's URL, upload the file. FFmpeg extracts and chunks audio and Groq Whisper transcribes with offsets. Limit 30 minutes, 100 MB. This is the high-quality transcription route, not a claim of Wispr Flow parity.
- **Authorized transcript:** paste the actual permitted lecture transcript (100–60,000 characters). No timestamp accuracy is claimed. Use the official NPTEL course downloads if provided and permitted. No fake transcript generated from title alone.

Student workspace → choose published lecture → watch (or open on YouTube if embedded playback fails) → enter alias → select language → consent → Start assignment after watching. The app does not track or enforce full watch completion. Questions are translated once per lecture/language and cached. Record each answer, stop, check transcription, confirm & save. Re-record if wrong. Submit all answers. Marks use equal-weight rubric criteria (10 per question); a review flag withholds a score, not zero. Reopen teacher workspace → View student performance → inspect individual feedback and concept-level means → Export CSV. Each student session creates a distinct random attempt ID; resume latest attempt from the same browser. Repeat as Student B in a different language.

## Free plan and data safeguards
- `whisper-large-v3` via Groq: published free plan 20 requests/minute, 2,000/day, 7,200 audio seconds/hour and 28,800/day. Account-specific limits take precedence: https://console.groq.com/docs/rate-limits . Audio is normalized to 16kHz mono and split into <=5 min WAV requests, below the published free 25 MB upload limit (https://console.groq.com/docs/speech-to-text).
- `gemini-3.1-flash-lite`: official pricing lists free input and output for eligible free tier: https://ai.google.dev/gemini-api/docs/pricing . Actual quotas: https://ai.google.dev/gemini-api/docs/rate-limits and https://aistudio.google.com/usage . No web search grounding or premium fallback. Public YouTube input documentation: https://ai.google.dev/gemini-api/docs/video-understanding#youtube .
- OpenRouter uses `openrouter/free` by default, or an explicit `vendor/model:free` model. The code rejects paid model IDs and caps prompt/completion prices at zero. JSON-object mode and response validation are required; free routing availability and output quality can vary. Free-model limits currently 50 requests/day and 20/minute for accounts without paid credits, subject to provider constraints: https://openrouter.ai/collections/free-models . No paid fallback or automatic quota retries. Keep billing disabled and do not purchase credits for the demo.
- Local safeguards: 20 Gemini calls/day, 45 OpenRouter calls/day and 3,600 audio seconds/day per app database (UTC reset). These are separate conservative caps, not provider entitlements. New YouTube lecture: one Gemini media request + one OpenRouter question request. Authorized transcript: zero Gemini calls + one OpenRouter request. Authorized audio: Groq transcription + one OpenRouter request. Cached source + same question count: zero AI calls for import by default. Translation is cached per assignment/language; grading uses one text request per completed assignment. Failed calls count toward local caps. If quota fails, do not repeatedly retry or increase limits beyond your free account. Explicit TEXT_PROVIDER=gemini is supported if you intentionally want the old text route; no automatic fallback.
- English, Hindi, Telugu, Tamil and others are selectable; actual accuracy is unverified. Use Auto / mixed for code-mixing. Some languages are best-effort only. No claim of support or quality for all 22 scheduled languages. If speech is wrong, re-record; if grading is uncertain, ask teacher to review.
- For consented adult demo participants only; pseudonyms, no real student names or sensitive data. Raw audio exists only temporarily in server memory/temp directory, but is sent to Groq. The selected text provider (OpenRouter by default, routed to a third-party model provider; Gemini if explicitly configured) sees transcripts. Free-tier data may be retained or used according to provider policies; review these policies before use. See provider privacy terms. SQLite stores transcripts and results; no encryption or production authentication. Teacher PIN optional for private localhost. Do not expose this app to untrusted users. Use an isolated browser profile for demo attempts. No high-stakes grades.

## Publishing and deployment
Mandatory public GitHub code and ≤3-minute public/unlisted YouTube video; optional live link. Local Docker is the supported deployment. Default compose binds localhost only for privacy and quota protection. Public cloud deployment is not verified and free hosting may sleep; skip optional live link if not secure/reliable. For any public release, add authenticated teacher/student sessions, rate limits, abuse protection, HTTPS, separate demo-only API projects, and deletion/retention controls; never expose production secrets or real student data. The demo may use a private local instance with real interactions recorded in the walkthrough. No remote deployment has been performed.

GitHub: create an empty public repo in your GitHub account. In Antigravity terminal:
```
git init
git add .
git status --short
git check-ignore .env
git commit -m "VidyaLoop Round 2 voice-first prototype"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git
git push -u origin main
```
Verify .env is ignored and no keys are in staged changes before pushing. If git unavailable, install free Git or upload only clean source files via GitHub UI. Do not upload database or tests' generated artifacts. Keep repo public through evaluation (and through Round 3 if shortlisted). Video public/unlisted ≤3 minutes. Pitch PDF ≤30 pages/10 MB, text extractable: problem, solution, market, dependencies/cost/availability, go-to-market. See PITCH_CONTENT.md; add actual demo outcomes only after live validation. One team submission before Nov 30 11:59 PM IST. Verified submission locked; review links and deck before submitting.

### v3.4 grading reliability patch

For Groq, grading now uses a strict object with fixed question keys (`q_1`, etc.) and fixed criterion keys (`c_1`, etc.), rather than variable-length arrays. The server converts validated booleans back to the original score format. One corrective request is permitted for invalid grading content; quota errors are not retried. No invalid or missing criterion is silently counted as correct or incorrect. Gemini and OpenRouter retain their previous grading format.

Upgrade in the **same existing project folder**, keeping `.env` and the database volume. Stop the service, overwrite the supplied source files, then run `docker compose up -d --build --force-recreate`. Do not use `down -v`. Refresh the same browser at `http://localhost:8000`, select Student workspace, and click **Resume last assignment** (use the existing attempt, do not start a new one). Confirm previously saved answers and submit again. The saved database is not migrated or deleted by this patch. If a different folder/project or browser profile is used, the original database/attempt reference may not be available. Failed grading does not delete saved answers. Do not re-import the lecture to fix grading.
