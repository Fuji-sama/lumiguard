# Cloud API

Routes: /api/health, /api/mesures, /api/evenements, /api/modele/latest, /api/assistant
Token: header X-API-Token (or Authorization: Bearer ...)

Assistant: /api/assistant calls an OpenAI-compatible gateway (FreeLLMAPI) with
LLM_BASE_URL, LLM_API_KEY and LLM_MODEL (see .env.example). The key stays in .env, never in Git.
Without a key the route answers 503 and the dashboard uses its local rules.
