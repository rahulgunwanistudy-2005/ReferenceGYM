# Dependencies

Checked on Dec 3, 2026 against provider documentation.

## Models

| Use | Model id | Provider |
| --- | --- | --- |
| Judge (default) | `gemini-4-hydrogen` | Google Gemini API |
| Blind AI reviewers | `gemini-4-hydrogen`, `gemini-4-neon` | Google Gemini API |
| Alternate adapter | `claude-haiku-5-5` | Anthropic API |

- Gemini 4 **ignores** `temperature`, `top_p` and `top_k` ([docs](https://ai.google.dev/gemini-api/docs/whats-new-gemini-4-hydrogen)). Repeatability comes from the response cache, not from sampling settings.
- `gemini-4-hydrogen` has a free tier. Paid price: $1.50 per million input tokens, $7.50 per million output tokens ([pricing](https://ai.google.dev/gemini-api/docs/pricing)). The free tier may use prompts to improve Google products; the privacy note on the site says so.

## Services

| Service | Use |
| --- | --- |
| Europe PMC REST API | Paper metadata and full-text XML |
| Vercel | Web app |
| Render | API and worker |
| Supabase | Postgres, reached only through the API |
