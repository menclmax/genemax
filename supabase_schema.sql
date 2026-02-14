-- Run this in your Supabase SQL Editor to create the memory tables.
-- Project: https://app.supabase.com → Your project → SQL Editor

-- Conversations: one per ideation session
CREATE TABLE IF NOT EXISTS conversations (
  id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
  created_at TIMESTAMPTZ DEFAULT now()
);

-- Messages: each exchange in a conversation
CREATE TABLE IF NOT EXISTS messages (
  id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
  conversation_id UUID REFERENCES conversations(id) ON DELETE CASCADE,
  role TEXT NOT NULL,
  content TEXT NOT NULL,
  created_at TIMESTAMPTZ DEFAULT now()
);

-- Memory facts: distilled learnings (past topics, preferences)
CREATE TABLE IF NOT EXISTS memory_facts (
  id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
  content TEXT NOT NULL,
  created_at TIMESTAMPTZ DEFAULT now()
);

-- Optional: index for faster lookups
CREATE INDEX IF NOT EXISTS idx_messages_conversation ON messages(conversation_id);
CREATE INDEX IF NOT EXISTS idx_memory_facts_created ON memory_facts(created_at DESC);

-- Enable RLS if you want (for multi-user later). For CLI with service key, RLS can stay disabled.
-- ALTER TABLE conversations ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE messages ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE memory_facts ENABLE ROW LEVEL SECURITY;
