# v3.3 regression verification

Executed locally in authoring environment: 26 pytest tests passed, Python compilation passed, JavaScript syntax check passed. Added five regression tests: strict Groq payload and allowed evidence IDs, one corrective generation using cached source, bounded failure with no published assignment, no retry on quota, and grading schema field types. Provider responses mocked; live strict-mode API behavior, Docker rebuild, classroom content correctness and microphone testing are not verified here. Existing database schema unchanged. No secrets or real results bundled.

# Validation record — OpenRouter edition 3.1
Executed in the authoring environment: Python compilation, JavaScript syntax (`node --check`), 18 pytest tests passed. The original 12 tests were retained (updated to mock the selected text provider). Six additional tests cover OpenRouter free-only payload and parsing, separate local quota, caching across failed question generation and repeated imports, transcript import without Gemini, rejection of truncated output, and explicit source refresh. Actual FFmpeg conversion runs with mocked provider. All model responses in automated tests are fixtures, not actual classroom data. No real results shipped.

Not verified here: Docker build/start (Docker binary unavailable), actual OpenRouter key and free-route availability, actual Gemini video requests, real Groq transcription, microphone, language quality, live deployment, or migration of the user's actual database. The user's earlier Docker and Gemini text checks applied to the earlier release, not this build. Run preflight and the live workflow on PC. Do not rerun preflight unnecessarily because it consumes one text call.

| Check | Actual result (fill on PC) |
|---|---|
| Docker startup before .env | Pending |
| OpenRouter text preflight | Pending |
| Default video import, review | Pending |
| Authorized Whisper lecture audio route | Pending |
| English spoken answer | Pending |
| Telugu spoken answer | Pending |
| Hindi/Tamil spoken answer | Pending |
| Rubric marks vs human judgment | Pending |
| Dashboard persists after restart | Pending |
| Public repo and unlisted video | Pending |

## v3.2 Groq text provider update
21/21 pytest tests passed in the authoring environment, including new mocked Groq payload, independent text budget, and truncated-output rejection tests. Actual Groq text inference, Docker build, and browser/microphone behavior remain unverified. The user should run preflight once after configuring the existing free-plan Groq key.

### v3.4 grading patch
- 32 automated tests passed in the sandbox, including six added tests covering exact keyed criteria, mocked strict Groq response, correct score computation and idempotent resubmission, bounded repair, persisted answers after invalid output, no retry on 429, and review abstention.
- Python compilation and JavaScript syntax checks passed.
- Real provider grading and Docker execution are not verified in this environment. Test with existing saved assignment on user's PC. No actual student responses or scores are fabricated.
