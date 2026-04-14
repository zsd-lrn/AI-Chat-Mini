# Frontend Model Management Feature

## Summary

Add a dedicated model management page to the frontend, allowing users to add, edit, delete, and test AI model configurations through the UI instead of manually editing `config.yaml`.

## Architecture

### Storage

- Models stored in SQLite `models` table, replacing `config.yaml` model definitions
- `config.yaml` retains only `defaults` and `server` sections
- On first startup, if `models` table is empty and `config.yaml` has model entries, migrate them as seed data

### Database Schema

```sql
CREATE TABLE IF NOT EXISTS models (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    model_id TEXT NOT NULL,
    base_url TEXT NOT NULL,
    api_key TEXT NOT NULL,
    created_at TEXT DEFAULT (datetime('now'))
);
```

## Backend Changes

### New/Modified API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/models` | List all models (hide api_key, return masked version) |
| POST | `/api/models` | Create a new model config |
| PUT | `/api/models/{id}` | Update a model config |
| DELETE | `/api/models/{id}` | Delete a model config |
| POST | `/api/models/test` | Test connection (send a minimal request to verify base_url + api_key + model_id) |

### API Details

**GET /api/models response:**
```json
[
  {
    "id": "uuid",
    "name": "DeepSeek Chat",
    "model_id": "deepseek-chat",
    "base_url": "https://api.deepseek.com/v1",
    "api_key_masked": "sk-***abc",
    "created_at": "2026-04-14T00:00:00"
  }
]
```

**POST /api/models request:**
```json
{
  "name": "DeepSeek Chat",
  "model_id": "deepseek-chat",
  "base_url": "https://api.deepseek.com/v1",
  "api_key": "sk-actual-key"
}
```

**POST /api/models/test request:**
```json
{
  "model_id": "deepseek-chat",
  "base_url": "https://api.deepseek.com/v1",
  "api_key": "sk-actual-key"
}
```

**POST /api/models/test response:**
```json
{ "success": true }
```
or
```json
{ "success": false, "error": "Authentication failed" }
```

### Modified Files

- `backend/db/init.sql` — add `models` table
- `backend/routers/models.py` — rewrite: CRUD endpoints + test endpoint, read from DB instead of config
- `backend/services/model.py` — new: model CRUD operations + connection test logic
- `backend/config.py` — `get_models()` reads from DB; `get_model_by_id()` reads from DB
- `backend/main.py` — seed migration logic in lifespan (migrate config.yaml models to DB on first run)
- `backend/services/llm.py` — `_get_client()` reads model config from DB via `get_model_by_id()`

### Connection Test Implementation

Send a minimal chat completion request with `max_tokens=1`:
```python
response = await client.chat.completions.create(
    model=model_id,
    messages=[{"role": "user", "content": "hi"}],
    max_tokens=1,
)
```
Return success/failure based on whether the call completes without error.

## Frontend Changes

### New Components

**`ModelManager.vue`** — main model management page:
- Header with title and "Add Model" button
- Model list displayed as cards
- Each card shows: name, model_id, base_url, masked api_key
- Each card has: Edit, Delete, Test Connection action buttons
- Test Connection shows loading spinner, then success (green) or failure (red) with error message
- Delete requires confirmation

**`ModelFormModal.vue`** — add/edit form modal:
- Fields: name (display name), model_id (actual model identifier), base_url, api_key
- api_key input type password with toggle visibility
- Validate all fields required before submit
- Used for both create and edit (edit pre-fills existing values)

### Modified Components

**`Sidebar.vue`:**
- Add "Model Management" button at the bottom (gear/settings icon)
- Click emits event to switch main view

**`App.vue`:**
- Add `currentView` state: `'chat' | 'models'`
- Main area conditionally renders ChatWindow or ModelManager based on currentView
- Pass view switching functions to Sidebar and ModelManager

**`SettingsPanel.vue`:**
- No structural changes needed; `store.models` data source unchanged, just backed by DB now

### Modified Store/API

**`types/index.ts`:**
- Update `ModelInfo` to include `base_url`, `api_key_masked`, `created_at`
- Add `ModelCreateInput` and `ModelUpdateInput` types

**`utils/api.ts`:**
- Add: `createModel()`, `updateModel()`, `deleteModel()`, `testModel()`

**`stores/chat.ts`:**
- Add: `createModel()`, `updateModel()`, `deleteModel()`, `testModel()` actions

## Data Flow

```
Add model:    Form submit → POST /api/models → insert SQLite → refresh store.models
Edit model:   Form submit → PUT /api/models/{id} → update SQLite → refresh store.models
Delete model: Confirm → DELETE /api/models/{id} → delete SQLite → refresh store.models
Test model:   Click test → POST /api/models/test → backend calls LLM API → return result
Chat:         SettingsPanel selects model → store.models (now from DB) → send to /api/chat/stream
```

## Out of Scope

- Auto-fetching model lists from providers
- Model sorting/grouping
- API key encryption at rest
- Multi-user / auth
