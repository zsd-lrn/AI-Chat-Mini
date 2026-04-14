# Model Management Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a frontend model management page with full CRUD and connection testing, backed by SQLite, replacing static config.yaml model definitions.

**Architecture:** New `models` table in SQLite stores all model configs. Backend provides CRUD + test endpoints via FastAPI. Frontend adds a `ModelManager.vue` page accessible from Sidebar bottom, with `ModelFormModal.vue` for add/edit. On first startup, existing config.yaml models are migrated to DB as seed data.

**Tech Stack:** Python/FastAPI/aiosqlite (backend), Vue 3/TypeScript/Pinia/TailwindCSS (frontend)

---

### Task 1: Add models table to database schema

**Files:**
- Modify: `backend/db/init.sql`

- [ ] **Step 1: Add models table DDL to init.sql**

Append the following to `backend/db/init.sql` after the existing `idx_messages_session_id` index:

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

- [ ] **Step 2: Verify by checking the file**

Run: `cat backend/db/init.sql`
Expected: File contains all 3 tables (sessions, messages, models) and the index.

- [ ] **Step 3: Commit**

```bash
git add backend/db/init.sql
git commit -m "feat: add models table to database schema"
```

---

### Task 2: Create model service (backend CRUD + test)

**Files:**
- Create: `backend/services/model.py`

- [ ] **Step 1: Create the model service file**

Create `backend/services/model.py` with the following content:

```python
import uuid
from db.database import db_session
from openai import AsyncOpenAI


def _mask_api_key(key: str) -> str:
    if len(key) <= 6:
        return "***"
    return key[:3] + "***" + key[-3:]


async def list_models() -> list[dict]:
    async with db_session() as db:
        cursor = await db.execute("SELECT * FROM models ORDER BY created_at ASC")
        rows = await cursor.fetchall()
        result = []
        for row in rows:
            d = dict(row)
            d["api_key_masked"] = _mask_api_key(d.pop("api_key"))
            result.append(d)
        return result


async def get_model(model_id: str) -> dict | None:
    async with db_session() as db:
        cursor = await db.execute("SELECT * FROM models WHERE id = ?", (model_id,))
        row = await cursor.fetchone()
        return dict(row) if row else None


async def get_model_by_model_id(model_id: str) -> dict | None:
    async with db_session() as db:
        cursor = await db.execute("SELECT * FROM models WHERE model_id = ?", (model_id,))
        row = await cursor.fetchone()
        return dict(row) if row else None


async def create_model(name: str, model_id: str, base_url: str, api_key: str) -> dict:
    async with db_session() as db:
        row_id = str(uuid.uuid4())
        await db.execute(
            "INSERT INTO models (id, name, model_id, base_url, api_key) VALUES (?, ?, ?, ?, ?)",
            (row_id, name, model_id, base_url, api_key),
        )
        await db.commit()
        return {"id": row_id, "name": name, "model_id": model_id, "base_url": base_url, "api_key_masked": _mask_api_key(api_key)}


async def update_model(row_id: str, name: str | None = None, model_id: str | None = None,
                       base_url: str | None = None, api_key: str | None = None) -> dict | None:
    async with db_session() as db:
        fields, values = [], []
        if name is not None:
            fields.append("name = ?")
            values.append(name)
        if model_id is not None:
            fields.append("model_id = ?")
            values.append(model_id)
        if base_url is not None:
            fields.append("base_url = ?")
            values.append(base_url)
        if api_key is not None:
            fields.append("api_key = ?")
            values.append(api_key)
        if not fields:
            return await get_model(row_id)
        values.append(row_id)
        await db.execute(f"UPDATE models SET {', '.join(fields)} WHERE id = ?", values)
        await db.commit()
    model = await get_model(row_id)
    if model:
        model["api_key_masked"] = _mask_api_key(model.pop("api_key"))
    return model


async def delete_model(row_id: str) -> bool:
    async with db_session() as db:
        cursor = await db.execute("DELETE FROM models WHERE id = ?", (row_id,))
        await db.commit()
        return cursor.rowcount > 0


async def test_connection(model_id: str, base_url: str, api_key: str) -> dict:
    try:
        client = AsyncOpenAI(base_url=base_url, api_key=api_key)
        await client.chat.completions.create(
            model=model_id,
            messages=[{"role": "user", "content": "hi"}],
            max_tokens=1,
        )
        return {"success": True}
    except Exception as e:
        return {"success": False, "error": str(e)}


async def seed_from_config(models_config: list[dict]):
    """Migrate models from config.yaml to DB if models table is empty."""
    async with db_session() as db:
        cursor = await db.execute("SELECT COUNT(*) FROM models")
        count = (await cursor.fetchone())[0]
        if count > 0:
            return
        for m in models_config:
            row_id = str(uuid.uuid4())
            await db.execute(
                "INSERT INTO models (id, name, model_id, base_url, api_key) VALUES (?, ?, ?, ?, ?)",
                (row_id, m["name"], m["id"], m["base_url"], m.get("api_key", "")),
            )
        await db.commit()
```

- [ ] **Step 2: Verify syntax**

Run: `cd backend && python -c "import ast; ast.parse(open('services/model.py').read()); print('OK')"`
Expected: `OK`

- [ ] **Step 3: Commit**

```bash
git add backend/services/model.py
git commit -m "feat: add model service with CRUD and connection test"
```

---

### Task 3: Rewrite models router with CRUD + test endpoints

**Files:**
- Modify: `backend/routers/models.py`

- [ ] **Step 1: Rewrite the models router**

Replace the entire content of `backend/routers/models.py` with:

```python
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from services import model as model_service

router = APIRouter(prefix="/api/models", tags=["models"])


class ModelCreate(BaseModel):
    name: str
    model_id: str
    base_url: str
    api_key: str


class ModelUpdate(BaseModel):
    name: str | None = None
    model_id: str | None = None
    base_url: str | None = None
    api_key: str | None = None


class ModelTest(BaseModel):
    model_id: str
    base_url: str
    api_key: str


@router.get("")
async def list_models():
    return await model_service.list_models()


@router.post("")
async def create_model(req: ModelCreate):
    return await model_service.create_model(req.name, req.model_id, req.base_url, req.api_key)


@router.put("/{row_id}")
async def update_model(row_id: str, req: ModelUpdate):
    result = await model_service.update_model(row_id, req.name, req.model_id, req.base_url, req.api_key)
    if not result:
        raise HTTPException(status_code=404, detail="Model not found")
    return result


@router.delete("/{row_id}")
async def delete_model(row_id: str):
    deleted = await model_service.delete_model(row_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Model not found")
    return {"ok": True}


@router.post("/test")
async def test_model(req: ModelTest):
    return await model_service.test_connection(req.model_id, req.base_url, req.api_key)
```

- [ ] **Step 2: Verify syntax**

Run: `cd backend && python -c "import ast; ast.parse(open('routers/models.py').read()); print('OK')"`
Expected: `OK`

- [ ] **Step 3: Commit**

```bash
git add backend/routers/models.py
git commit -m "feat: rewrite models router with CRUD and test endpoints"
```

---

### Task 4: Update config.py and llm.py to read models from DB

**Files:**
- Modify: `backend/config.py`
- Modify: `backend/services/llm.py`
- Modify: `backend/main.py`

- [ ] **Step 1: Simplify config.py — remove model-reading functions, keep config loading**

Replace the entire content of `backend/config.py` with:

```python
import os
import yaml

_config = None


def load_config() -> dict:
    global _config
    if _config is not None:
        return _config
    config_path = os.path.join(os.path.dirname(__file__), "config.yaml")
    with open(config_path) as f:
        _config = yaml.safe_load(f)
    # Apply env var overrides for any models still in config (used for seed migration)
    for model in _config.get("models", []):
        env_key = f"{model['id'].upper().replace('-', '_')}_API_KEY"
        env_val = os.environ.get(env_key)
        if env_val:
            model["api_key"] = env_val
    return _config


def get_defaults() -> dict:
    return load_config().get("defaults", {})
```

- [ ] **Step 2: Update llm.py to read model config from DB service**

In `backend/services/llm.py`, change the import at line 4:

Old:
```python
from config import get_model_by_id
```

New:
```python
from services.model import get_model_by_model_id
```

Then update `stream_chat()` at line 34:

Old:
```python
    model_config = get_model_by_id(model_id)
```

New:
```python
    model_config = await get_model_by_model_id(model_id)
```

And update `generate_title()` at line 74:

Old:
```python
    model_config = get_model_by_id(model_id)
```

New:
```python
    model_config = await get_model_by_model_id(model_id)
```

- [ ] **Step 3: Add seed migration to main.py lifespan**

In `backend/main.py`, update the lifespan function to seed models from config.yaml on first startup:

Old:
```python
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from db.database import init_db, close_db
from routers import sessions, chat, models


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield
    await close_db()
```

New:
```python
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from db.database import init_db, close_db
from routers import sessions, chat, models
from config import load_config
from services.model import seed_from_config


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    config = load_config()
    await seed_from_config(config.get("models", []))
    yield
    await close_db()
```

- [ ] **Step 4: Verify syntax of all three files**

Run: `cd backend && python -c "import ast; [ast.parse(open(f).read()) for f in ['config.py', 'services/llm.py', 'main.py']]; print('OK')"`
Expected: `OK`

- [ ] **Step 5: Commit**

```bash
git add backend/config.py backend/services/llm.py backend/main.py
git commit -m "feat: switch model resolution from config.yaml to database"
```

---

### Task 5: Update frontend types and API client

**Files:**
- Modify: `frontend/src/types/index.ts`
- Modify: `frontend/src/utils/api.ts`

- [ ] **Step 1: Update TypeScript types**

In `frontend/src/types/index.ts`, replace the `ModelInfo` interface and add new types:

Old:
```typescript
export interface ModelInfo {
  id: string
  name: string
}
```

New:
```typescript
export interface ModelInfo {
  id: string
  name: string
  model_id: string
  base_url: string
  api_key_masked: string
  created_at: string
}

export interface ModelCreateInput {
  name: string
  model_id: string
  base_url: string
  api_key: string
}

export interface ModelTestInput {
  model_id: string
  base_url: string
  api_key: string
}

export interface ModelTestResult {
  success: boolean
  error?: string
}
```

- [ ] **Step 2: Add model CRUD + test methods to api.ts**

In `frontend/src/utils/api.ts`, update the import line:

Old:
```typescript
import type { Session, ModelInfo } from '../types'
```

New:
```typescript
import type { Session, ModelInfo, ModelCreateInput, ModelTestInput, ModelTestResult } from '../types'
```

Then add the following methods to the `api` object (after the existing `stopGeneration` entry):

```typescript
  createModel: (data: ModelCreateInput) =>
    request<ModelInfo>('/models', { method: 'POST', body: JSON.stringify(data) }),
  updateModel: (id: string, data: Partial<ModelCreateInput>) =>
    request<ModelInfo>(`/models/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  deleteModel: (id: string) =>
    request<{ ok: boolean }>(`/models/${id}`, { method: 'DELETE' }),
  testModel: (data: ModelTestInput) =>
    request<ModelTestResult>('/models/test', { method: 'POST', body: JSON.stringify(data) }),
```

- [ ] **Step 3: Commit**

```bash
git add frontend/src/types/index.ts frontend/src/utils/api.ts
git commit -m "feat: add model management types and API methods"
```

---

### Task 6: Add model management actions to Pinia store

**Files:**
- Modify: `frontend/src/stores/chat.ts`

- [ ] **Step 1: Add model CRUD + test actions**

In `frontend/src/stores/chat.ts`, add these imports to the existing import from `'../types'`:

Old:
```typescript
import type { Session, Message, ModelInfo, StreamEvent } from '../types'
```

New:
```typescript
import type { Session, Message, ModelInfo, StreamEvent, ModelCreateInput, ModelTestInput, ModelTestResult } from '../types'
```

Then add the following functions inside the `defineStore` callback, before the `return` statement (before line 178):

```typescript
  async function createModel(data: ModelCreateInput) {
    const model = await api.createModel(data)
    models.value.push(model)
    return model
  }

  async function updateModel(id: string, data: Partial<ModelCreateInput>) {
    const updated = await api.updateModel(id, data)
    const idx = models.value.findIndex(m => m.id === id)
    if (idx !== -1) models.value[idx] = updated
    return updated
  }

  async function deleteModel(id: string) {
    await api.deleteModel(id)
    models.value = models.value.filter(m => m.id !== id)
  }

  async function testModel(data: ModelTestInput): Promise<ModelTestResult> {
    return await api.testModel(data)
  }
```

Then add these to the return statement:

Old:
```typescript
  return {
    sessions, currentSessionId, messages, models, isStreaming, streamingContent, theme,
    currentSession,
    toggleTheme, initTheme, loadModels, loadSessions, createSession, selectSession,
    deleteSession, updateSession, sendMessage, regenerate, stopGeneration, exportSession,
  }
```

New:
```typescript
  return {
    sessions, currentSessionId, messages, models, isStreaming, streamingContent, theme,
    currentSession,
    toggleTheme, initTheme, loadModels, loadSessions, createSession, selectSession,
    deleteSession, updateSession, sendMessage, regenerate, stopGeneration, exportSession,
    createModel, updateModel, deleteModel, testModel,
  }
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/stores/chat.ts
git commit -m "feat: add model CRUD and test actions to Pinia store"
```

---

### Task 7: Create ModelFormModal component

**Files:**
- Create: `frontend/src/components/ModelFormModal.vue`

- [ ] **Step 1: Create the modal component**

Create `frontend/src/components/ModelFormModal.vue`:

```vue
<script setup lang="ts">
import { ref, watch } from 'vue'
import type { ModelInfo } from '../types'

const props = defineProps<{
  visible: boolean
  editModel: ModelInfo | null
}>()
const emit = defineEmits<{
  (e: 'close'): void
  (e: 'submit', data: { name: string; model_id: string; base_url: string; api_key: string }): void
}>()

const name = ref('')
const modelId = ref('')
const baseUrl = ref('')
const apiKey = ref('')
const showKey = ref(false)

watch(() => props.visible, (v) => {
  if (v && props.editModel) {
    name.value = props.editModel.name
    modelId.value = props.editModel.model_id
    baseUrl.value = props.editModel.base_url
    apiKey.value = ''
  } else if (v) {
    name.value = ''
    modelId.value = ''
    baseUrl.value = ''
    apiKey.value = ''
  }
  showKey.value = false
})

function handleSubmit() {
  if (!name.value || !modelId.value || !baseUrl.value || (!apiKey.value && !props.editModel)) return
  const data: any = { name: name.value, model_id: modelId.value, base_url: baseUrl.value }
  if (apiKey.value) data.api_key = apiKey.value
  emit('submit', data)
}
</script>

<template>
  <Transition name="fade">
    <div v-if="visible" class="fixed inset-0 z-50 flex items-center justify-center" @click.self="emit('close')">
      <div class="absolute inset-0 bg-black/40" />
      <div
        class="relative w-[420px] max-w-[90vw] rounded-xl shadow-2xl p-6 border"
        style="background-color: var(--color-bg); border-color: var(--color-border);"
      >
        <h3 class="text-lg font-semibold mb-5" style="color: var(--color-text);">
          {{ editModel ? 'Edit Model' : 'Add Model' }}
        </h3>

        <div class="space-y-4">
          <div>
            <label class="text-xs font-medium mb-1 block" style="color: var(--color-text-secondary);">Display Name</label>
            <input v-model="name" placeholder="e.g. DeepSeek Chat"
              class="w-full rounded-lg px-3 py-2.5 text-sm border outline-none"
              style="background-color: var(--color-input-bg); border-color: var(--color-border); color: var(--color-text);" />
          </div>

          <div>
            <label class="text-xs font-medium mb-1 block" style="color: var(--color-text-secondary);">Model ID</label>
            <input v-model="modelId" placeholder="e.g. deepseek-chat"
              class="w-full rounded-lg px-3 py-2.5 text-sm border outline-none"
              style="background-color: var(--color-input-bg); border-color: var(--color-border); color: var(--color-text);" />
          </div>

          <div>
            <label class="text-xs font-medium mb-1 block" style="color: var(--color-text-secondary);">Base URL</label>
            <input v-model="baseUrl" placeholder="e.g. https://api.deepseek.com/v1"
              class="w-full rounded-lg px-3 py-2.5 text-sm border outline-none"
              style="background-color: var(--color-input-bg); border-color: var(--color-border); color: var(--color-text);" />
          </div>

          <div>
            <label class="text-xs font-medium mb-1 block" style="color: var(--color-text-secondary);">
              API Key {{ editModel ? '(leave empty to keep current)' : '' }}
            </label>
            <div class="relative">
              <input v-model="apiKey" :type="showKey ? 'text' : 'password'" placeholder="sk-..."
                class="w-full rounded-lg px-3 py-2.5 pr-10 text-sm border outline-none"
                style="background-color: var(--color-input-bg); border-color: var(--color-border); color: var(--color-text);" />
              <button @click="showKey = !showKey" type="button"
                class="absolute right-2 top-1/2 -translate-y-1/2 text-sm cursor-pointer"
                style="color: var(--color-text-secondary);">
                {{ showKey ? '🙈' : '👁' }}
              </button>
            </div>
          </div>
        </div>

        <div class="flex gap-3 mt-6">
          <button @click="emit('close')"
            class="flex-1 py-2.5 rounded-lg text-sm border transition-all duration-200 cursor-pointer"
            style="border-color: var(--color-border); color: var(--color-text);">
            Cancel
          </button>
          <button @click="handleSubmit"
            class="flex-1 py-2.5 rounded-lg text-white text-sm font-medium gradient-brand hover:opacity-90 active:scale-[0.98] transition-all duration-200 cursor-pointer">
            {{ editModel ? 'Save' : 'Add' }}
          </button>
        </div>
      </div>
    </div>
  </Transition>
</template>

<style scoped>
.fade-enter-active, .fade-leave-active { transition: opacity 0.2s ease; }
.fade-enter-from, .fade-leave-to { opacity: 0; }
</style>
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/components/ModelFormModal.vue
git commit -m "feat: add ModelFormModal component for add/edit model"
```

---

### Task 8: Create ModelManager page component

**Files:**
- Create: `frontend/src/components/ModelManager.vue`

- [ ] **Step 1: Create the model manager page**

Create `frontend/src/components/ModelManager.vue`:

```vue
<script setup lang="ts">
import { ref } from 'vue'
import { useChatStore } from '../stores/chat'
import ModelFormModal from './ModelFormModal.vue'
import type { ModelInfo } from '../types'

const store = useChatStore()
const emit = defineEmits<{ (e: 'back'): void }>()

const showForm = ref(false)
const editingModel = ref<ModelInfo | null>(null)
const testingId = ref<string | null>(null)
const testResults = ref<Record<string, { success: boolean; error?: string }>>({})
const deleteConfirmId = ref<string | null>(null)

function handleAdd() {
  editingModel.value = null
  showForm.value = true
}

function handleEdit(model: ModelInfo) {
  editingModel.value = model
  showForm.value = true
}

async function handleSubmit(data: { name: string; model_id: string; base_url: string; api_key?: string }) {
  if (editingModel.value) {
    await store.updateModel(editingModel.value.id, data)
  } else {
    await store.createModel(data as { name: string; model_id: string; base_url: string; api_key: string })
  }
  showForm.value = false
}

async function handleDelete(id: string) {
  await store.deleteModel(id)
  deleteConfirmId.value = null
}

async function handleTest(model: ModelInfo) {
  testingId.value = model.id
  testResults.value[model.id] = { success: false }
  const result = await store.testModel({
    model_id: model.model_id,
    base_url: model.base_url,
    api_key: '',
  })
  testResults.value[model.id] = result
  testingId.value = null
}
</script>

<template>
  <div class="flex-1 flex flex-col min-h-0 overflow-y-auto">
    <div class="max-w-3xl w-full mx-auto px-6 py-8">
      <div class="flex items-center justify-between mb-6">
        <div class="flex items-center gap-3">
          <button @click="emit('back')"
            class="text-sm px-2 py-1 rounded-lg transition-colors duration-200 cursor-pointer"
            style="color: var(--color-text-secondary);">
            ← Back
          </button>
          <h2 class="text-xl font-semibold" style="color: var(--color-text);">Model Management</h2>
        </div>
        <button @click="handleAdd"
          class="px-4 py-2 rounded-lg text-white text-sm font-medium gradient-brand hover:opacity-90 active:scale-[0.98] transition-all duration-200 cursor-pointer">
          + Add Model
        </button>
      </div>

      <div v-if="store.models.length === 0" class="text-center py-16">
        <div class="text-4xl mb-4">🤖</div>
        <p class="text-sm mb-4" style="color: var(--color-text-secondary);">No models configured yet</p>
        <button @click="handleAdd"
          class="px-4 py-2 rounded-lg text-white text-sm font-medium gradient-brand hover:opacity-90 cursor-pointer">
          Add Your First Model
        </button>
      </div>

      <div v-else class="space-y-3">
        <div v-for="model in store.models" :key="model.id"
          class="rounded-xl border p-4 transition-all duration-200"
          style="border-color: var(--color-border); background-color: var(--color-bg-secondary);">

          <div class="flex items-start justify-between mb-3">
            <div>
              <h3 class="font-medium text-base" style="color: var(--color-text);">{{ model.name }}</h3>
              <p class="text-xs mt-0.5" style="color: var(--color-text-secondary);">{{ model.model_id }}</p>
            </div>
            <div class="flex gap-2">
              <button @click="handleTest(model)"
                :disabled="testingId === model.id"
                class="text-xs px-3 py-1.5 rounded-lg border transition-all duration-200 cursor-pointer disabled:opacity-50"
                style="border-color: var(--color-border); color: var(--color-text-secondary);">
                {{ testingId === model.id ? 'Testing...' : 'Test' }}
              </button>
              <button @click="handleEdit(model)"
                class="text-xs px-3 py-1.5 rounded-lg border transition-all duration-200 cursor-pointer"
                style="border-color: var(--color-border); color: var(--color-text-secondary);">
                Edit
              </button>
              <button v-if="deleteConfirmId !== model.id"
                @click="deleteConfirmId = model.id"
                class="text-xs px-3 py-1.5 rounded-lg border transition-all duration-200 cursor-pointer"
                style="border-color: var(--color-border); color: var(--color-text-secondary);">
                Delete
              </button>
              <button v-else
                @click="handleDelete(model.id)"
                class="text-xs px-3 py-1.5 rounded-lg border border-red-400 text-red-400 transition-all duration-200 cursor-pointer">
                Confirm?
              </button>
            </div>
          </div>

          <div class="flex flex-wrap gap-x-6 gap-y-1 text-xs" style="color: var(--color-text-secondary);">
            <span>URL: {{ model.base_url }}</span>
            <span>Key: {{ model.api_key_masked }}</span>
          </div>

          <div v-if="testResults[model.id]" class="mt-2 text-xs">
            <span v-if="testResults[model.id].success" class="text-green-400">✓ Connection successful</span>
            <span v-else class="text-red-400">✗ {{ testResults[model.id].error || 'Connection failed' }}</span>
          </div>
        </div>
      </div>
    </div>

    <ModelFormModal
      :visible="showForm"
      :edit-model="editingModel"
      @close="showForm = false"
      @submit="handleSubmit"
    />
  </div>
</template>
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/components/ModelManager.vue
git commit -m "feat: add ModelManager page component"
```

---

### Task 9: Wire up Sidebar entry and App.vue view switching

**Files:**
- Modify: `frontend/src/components/Sidebar.vue`
- Modify: `frontend/src/App.vue`

- [ ] **Step 1: Add model management button to Sidebar bottom**

In `frontend/src/components/Sidebar.vue`, add a new emit and a bottom button.

Add `'modelManage'` to the emits:

Old:
```typescript
const emit = defineEmits<{ (e: 'close'): void }>()
```

New:
```typescript
const emit = defineEmits<{ (e: 'close'): void; (e: 'modelManage'): void }>()
```

Then in the template, add a bottom section after the session list `div` (after `</div>` of `class="flex-1 overflow-y-auto px-3 py-1"`) and before the closing `</div>` of the root element:

```html
    <div class="px-3 py-3 border-t" style="border-color: var(--color-border);">
      <button
        @click="emit('modelManage'); emit('close')"
        class="w-full flex items-center gap-2 px-3 py-2.5 rounded-lg text-sm transition-all duration-200 cursor-pointer"
        style="color: var(--color-text-secondary);"
        onmouseover="this.style.backgroundColor='var(--color-bg-secondary)'"
        onmouseout="this.style.backgroundColor='transparent'"
      >
        ⚙ Model Management
      </button>
    </div>
```

- [ ] **Step 2: Update App.vue to support view switching**

In `frontend/src/App.vue`:

Add the import for ModelManager and the view state:

Old:
```typescript
import { onMounted, ref } from 'vue'
import { useChatStore } from './stores/chat'
import Sidebar from './components/Sidebar.vue'
import ChatWindow from './components/ChatWindow.vue'
import InputBar from './components/InputBar.vue'
import SettingsPanel from './components/SettingsPanel.vue'
import ThemeToggle from './components/ThemeToggle.vue'

const store = useChatStore()
const sidebarOpen = ref(false)
const settingsOpen = ref(false)
```

New:
```typescript
import { onMounted, ref } from 'vue'
import { useChatStore } from './stores/chat'
import Sidebar from './components/Sidebar.vue'
import ChatWindow from './components/ChatWindow.vue'
import InputBar from './components/InputBar.vue'
import SettingsPanel from './components/SettingsPanel.vue'
import ThemeToggle from './components/ThemeToggle.vue'
import ModelManager from './components/ModelManager.vue'

const store = useChatStore()
const sidebarOpen = ref(false)
const settingsOpen = ref(false)
const currentView = ref<'chat' | 'models'>('chat')
```

Update the desktop Sidebar to pass the event:

Old:
```html
      <Sidebar class="w-full" />
```

New:
```html
      <Sidebar class="w-full" @model-manage="currentView = 'models'" />
```

Update the mobile Sidebar:

Old:
```html
          <Sidebar @close="sidebarOpen = false" />
```

New:
```html
          <Sidebar @close="sidebarOpen = false" @model-manage="currentView = 'models'" />
```

Replace the main content area (ChatWindow + InputBar) with conditional rendering:

Old:
```html
      <ChatWindow />
      <InputBar />
```

New:
```html
      <template v-if="currentView === 'chat'">
        <ChatWindow />
        <InputBar />
      </template>
      <ModelManager v-else @back="currentView = 'chat'" />
```

- [ ] **Step 3: Commit**

```bash
git add frontend/src/components/Sidebar.vue frontend/src/App.vue
git commit -m "feat: wire up model management entry in sidebar and view switching"
```

---

### Task 10: Fix model selection compatibility in SettingsPanel

**Files:**
- Modify: `frontend/src/components/SettingsPanel.vue`

The `SettingsPanel` currently uses `m.id` as the model selector value, but the backend now returns `model_id` (the actual model identifier like "deepseek-chat") as a separate field from `id` (the database UUID). The session's `model` field stores the model identifier (e.g. "deepseek-chat"), so the select should use `model_id` for the value.

- [ ] **Step 1: Update model select to use model_id**

In `frontend/src/components/SettingsPanel.vue`, update the select option:

Old:
```html
          <option v-for="m in store.models" :key="m.id" :value="m.id">{{ m.name }}</option>
```

New:
```html
          <option v-for="m in store.models" :key="m.id" :value="m.model_id">{{ m.name }}</option>
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/components/SettingsPanel.vue
git commit -m "fix: use model_id for model selection in SettingsPanel"
```

---

### Task 11: Fix ModelManager test to pass api_key from backend

The `handleTest` in `ModelManager.vue` currently passes an empty `api_key`. For testing, the backend needs the real key. We need a dedicated backend endpoint that tests by model DB id (so the backend looks up the key itself).

**Files:**
- Modify: `backend/routers/models.py`
- Modify: `backend/services/model.py`
- Modify: `frontend/src/components/ModelManager.vue`
- Modify: `frontend/src/utils/api.ts`
- Modify: `frontend/src/stores/chat.ts`

- [ ] **Step 1: Add test-by-id endpoint to backend**

In `backend/services/model.py`, add a new function after `test_connection`:

```python
async def test_connection_by_id(row_id: str) -> dict:
    model = await get_model(row_id)
    if not model:
        return {"success": False, "error": "Model not found"}
    return await test_connection(model["model_id"], model["base_url"], model["api_key"])
```

In `backend/routers/models.py`, add a new endpoint after the existing `/test` endpoint:

```python
@router.post("/{row_id}/test")
async def test_model_by_id(row_id: str):
    return await model_service.test_connection_by_id(row_id)
```

- [ ] **Step 2: Add testModelById to frontend API and store**

In `frontend/src/utils/api.ts`, add to the `api` object:

```typescript
  testModelById: (id: string) =>
    request<ModelTestResult>(`/models/${id}/test`, { method: 'POST' }),
```

In `frontend/src/stores/chat.ts`, add a new action (next to the existing `testModel`):

```typescript
  async function testModelById(id: string): Promise<ModelTestResult> {
    return await api.testModelById(id)
  }
```

Add `testModelById` to the return statement (after `testModel`).

- [ ] **Step 3: Update ModelManager to use testModelById**

In `frontend/src/components/ModelManager.vue`, replace the `handleTest` function:

Old:
```typescript
async function handleTest(model: ModelInfo) {
  testingId.value = model.id
  testResults.value[model.id] = { success: false }
  const result = await store.testModel({
    model_id: model.model_id,
    base_url: model.base_url,
    api_key: '',
  })
  testResults.value[model.id] = result
  testingId.value = null
}
```

New:
```typescript
async function handleTest(model: ModelInfo) {
  testingId.value = model.id
  delete testResults.value[model.id]
  const result = await store.testModelById(model.id)
  testResults.value[model.id] = result
  testingId.value = null
}
```

- [ ] **Step 4: Commit**

```bash
git add backend/routers/models.py backend/services/model.py frontend/src/utils/api.ts frontend/src/stores/chat.ts frontend/src/components/ModelManager.vue
git commit -m "feat: add test-by-id endpoint so frontend tests models without exposing api_key"
```

---

### Task 12: Build and smoke test

- [ ] **Step 1: Verify frontend builds**

Run: `cd frontend && npm run build`
Expected: Build succeeds with no errors.

- [ ] **Step 2: Verify Docker builds**

Run: `cd /home/zsd/zsd && docker-compose build`
Expected: Both backend and frontend build successfully.

- [ ] **Step 3: Start services and verify**

Run: `docker-compose up -d`

Verify backend is running: `curl http://localhost/api/models`
Expected: Returns JSON array (may contain seed models from config.yaml).

Verify frontend loads: Open `http://localhost` in browser.
Expected: App loads. Sidebar has "Model Management" button at bottom.

- [ ] **Step 4: Test model management flow in browser**

1. Click "Model Management" in sidebar → model management page appears
2. Click "Add Model" → form modal opens
3. Fill in model details and submit → model card appears
4. Click "Test" on a model card → shows success/failure
5. Click "Edit" → form opens with pre-filled values
6. Click "Delete" → shows confirmation, confirm → model removed
7. Click "← Back" → returns to chat view
8. Open Settings → model dropdown shows DB models

- [ ] **Step 5: Commit any fixes if needed, then final commit**

```bash
git add -A
git commit -m "feat: complete model management feature"
```
