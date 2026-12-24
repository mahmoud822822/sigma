# Sigma AI OS BUILD234

Owner: 🧠 Mahmoud Emad

## What is real now
- Truth gate and health status from existing Sigma data files.
- Golden picks only inside a real 48-hour window.
- ABSTAIN badge for weak suggestions under 60%.
- Walk-forward model lab from historical CSV when columns are understood.
- Value/Edge/CLV only from real `data/odds.csv`; template is headers only.
- Agent council status in `data/agents.json`.
- Mobile Sigma assistant with local answers, voice input, and external AI gateway fallback.

## External AI activation
Deploy the Edge Function, then add provider secrets in Supabase Dashboard or CLI.
Never paste keys in chat, frontend, repo, or logs.

Supported secret names:
META_MODEL_API_KEY, GEMINI_API_KEY, GROQ_API_KEY,
CLOUDFLARE_ACCOUNT_ID, CLOUDFLARE_API_TOKEN, OPENROUTER_API_KEY,
OPENAI_API_KEY, ANTHROPIC_API_KEY, MISTRAL_API_KEY, COHERE_API_KEY,
TOGETHER_API_KEY, HUGGINGFACE_API_KEY, AI_PROVIDER_ORDER.

Deploy:
supabase functions deploy ai-chat --no-verify-jwt

The gateway tries providers in AI_PROVIDER_ORDER and falls back automatically.
If no provider key exists, the local Sigma brain still answers from real program data.
