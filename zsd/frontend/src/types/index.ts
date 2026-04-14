export interface Session {
  id: string
  title: string
  model: string
  temperature: number
  created_at: string
  updated_at: string
  messages?: Message[]
}

export interface Message {
  id: string
  session_id: string
  role: 'user' | 'assistant'
  content: string
  token_count: number
  created_at: string
}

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

export interface StreamEvent {
  type: 'chunk' | 'done' | 'error' | 'stopped' | 'title_update'
  content?: string
  token_count?: number
  title?: string
}
