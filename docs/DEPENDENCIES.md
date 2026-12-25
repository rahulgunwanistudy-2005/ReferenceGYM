# Dependencies

Checked on Dec 3, 2026 against provider documentation; re-checked Dec 10.

## Models

| Use | Model id | Provider |
| --- | --- | --- |
| Judge on the live site (only key set) | `openai/gpt-oss-120b` | Groq |
| Judge, supported in the default chain | `gemini-4-hydrogen` | Google Gemini API |
| Judge, supported in the default chain | `google/gemma-4-31b-it:free` | OpenRouter |
| Blind AI reviewers | Any of the above | |
| Optional | Any model on Mistral, a local Ollama, any OpenAI-compatible URL, or `claude-opus-5-5` (paid) | |

Free tiers, as reported on Oct 22, 2026 and re-checked Dec 11 (limits change; the providers' own pages are authoritative):

| Provider | Free allowance | Card |
| --- | --- | --- |
| Google Gemini API | Daily quotas per model, shown in AI Studio | No |
| Groq | `openai/gpt-oss-120b`: 30 requests a minute, 1,000 a day, 8,000 tokens a minute, 200,000 a day | No |
| OpenRouter `:free` models | 20 requests a minute, 50 a day (1,000 a day after a one-off $10 credit purchase). The list of free models rotates | No |
| Mistral | Free experiment tier with rate limits | No |
| Ollama | Runs on your own machine, no limits | – |

Groq's 8,000 tokens a minute is enough for the judge (one flaw and a short review came to about 700 tokens in a spot check) but not for a blind AI review of a whole paper; use Gemini or OpenRouter for `make baseline`.

- Gemini 4 **ignores** `temperature`, `top_p` and `top_k` ([docs](https://ai.google.dev/gemini-api/docs/whats-new-gemini-4-hydrogen)). Repeatability comes from the response cache, not from sampling settings.
- `gemini-4-hydrogen` has a free tier. Paid price: $1.50 per million input tokens, $7.50 per million output tokens ([pricing](https://ai.google.dev/gemini-api/docs/pricing)). The free tier may use prompts to improve Google products; the limits page says so.
- The API makes at most `LLM_DAILY_CALLS` (default 1,500) uncached model calls a day. Past that, close calls go to “Needs a human look” instead of the judge.

## Services

| Service | Use |
| --- | --- |
| Europe PMC REST API | Finding CC BY articles |
| NCBI E-utilities | Full-text JATS XML |
| Vercel | Web app |
| Render | API, worker and Postgres |

## Libraries

Runtime Python dependencies are in `services/api/pyproject.toml` and locked in `uv.lock`; scikit-learn is a development dependency only, used to train the matcher, whose weights ship as JSON and run on NumPy. The site's are in `apps/web/package.json`. Both trees pass `pip-audit` and `pnpm audit` in CI.
