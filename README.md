# European Feed — TikTok Carousel Generator

CLI tool for ideating and generating TikTok carousel post ideas for **European Feed** (architecture, facts, places in Europe). Outputs to terminal and Google Sheets.

## Setup

### 1. Install dependencies

```bash
cd genemax
python -m venv .venv
.venv\Scripts\activate   # Windows
# or: source .venv/bin/activate   # Mac/Linux
pip install -r requirements.txt
```

### 2. OpenAI API key

1. Get an API key from [platform.openai.com](https://platform.openai.com/api-keys)
2. Create `.env` in the project folder:

```
OPENAI_API_KEY=sk-your-key-here
```

### 3. Google Sheets (optional but recommended)

1. Go to [Google Cloud Console](https://console.cloud.google.com/) → Create project (or use existing)
2. Enable **Google Sheets API** (APIs & Services → Library → search "Sheets API")
3. Create a Service Account: IAM & Admin → Service Accounts → Create
4. Create a key (JSON) and download it
5. Save the JSON as `credentials.json` in the project folder
6. Create a Google Sheet named `European Feed - Carousel Ideas` (or set `GOOGLE_SHEET_NAME` in `.env`)
7. Share the sheet with the service account email (from the JSON file, e.g. `xxx@project.iam.gserviceaccount.com`)

### 4. Supabase – chatbot memory (optional)

1. Create a project at [app.supabase.com](https://app.supabase.com)
2. In Project Settings → API, copy **Project URL** and **service_role** key
3. Add to `.env`:
   ```
   SUPABASE_URL=https://xxx.supabase.co
   SUPABASE_SERVICE_KEY=eyJ...
   ```
4. In Supabase → SQL Editor, run `supabase_schema.sql` to create the memory tables

The chatbot will then remember past conversations and generated topics.

### 5. Run

```bash
python main.py
```

## Flow

1. **Ideate** — Chat with the AI to brainstorm topics (e.g. "hidden gems in Budapest", "weird European laws")
2. **Approve** — When ready, say `approve`, `ready`, or `let's go`
3. **Generate** — AI creates the carousel (hook, content slides, CTA) with max 7 words per slide
4. **Output** — Shown in terminal and appended to Google Sheets

## Carousel format

- **Slide 1:** Hook (max 7 words)
- **Slides 2–n-1:** Content (max 7 words each)
- **Last slide:** CTA (follow, like, save, share)

## Env variables

| Variable | Description |
|----------|-------------|
| `OPENAI_API_KEY` | Required. Your OpenAI API key |
| `OPENAI_MODEL` | Optional. Default: `gpt-4o-mini` |
| `GOOGLE_CREDENTIALS_PATH` | Optional. Path to service account JSON. Default: `credentials.json` |
| `GOOGLE_SHEET_NAME` | Optional. Sheet name. Default: `European Feed - Carousel Ideas` |
| `SUPABASE_URL` | Optional. For chatbot memory |
| `SUPABASE_SERVICE_KEY` | Optional. Service role key (Project Settings → API) |
