# Dependencies

Checked on Dec 3, 2026 against provider documentation; re-checked Dec 10.

## Models

| Use | Model id | Provider |
| --- | --- | --- |
| Judge (default) | `gemini-4-hydrogen` | Google Gemini API |
| Blind AI reviewers | `gemini-4-hydrogen`, `gemini-4-neon` | Google Gemini API |
| Alternate adapter | `claude-opus-5-5` | Anthropic API |

- Gemini 4 **ignores** `temperature`, `top_p` and `top_k` ([docs](https://ai.google.dev/gemini-api/docs/whats-new-gemini-4-hydrogen)). Repeatability comes from the response cache, not from sampling settings.
- `gemini-4-hydrogen` has a free tier. Paid price: $1.50 per million input tokens, $7.50 per million output tokens ([pricing](https://ai.google.dev/gemini-api/docs/pricing)). The free tier may use prompts to improve Google products; the limits page says so.
- The API makes at most `LLM_DAILY_CALLS` (default 1,500) uncached model calls a day. Past that, close calls go to “Needs a human look” instead of the judge.

## Services

| Service | Use |
| --- | --- |
| Europe PMC REST API | Finding CC BY articles |
| NCBI E-utilities | Full-text JATS XML |
| Vercel | Web app |
| Render | API and worker |
| Supabase | Postgres, reached only through the API |

## Libraries

Runtime Python dependencies are in `services/api/pyproject.toml` and locked in `uv.lock`; scikit-learn is a development dependency only, used to train the matcher, whose weights ship as JSON and run on NumPy. The site's are in `apps/web/package.json`. Both trees pass `pip-audit` and `pnpm audit` in CI.
