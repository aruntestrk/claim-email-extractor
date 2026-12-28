-- One row per AI call. Run once, in the Neon SQL Editor.
-- No email text, policy numbers or keys are stored.
CREATE TABLE IF NOT EXISTS ai_calls (
    id            bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    created_at    timestamptz   NOT NULL DEFAULT now(),
    request_id    uuid          NOT NULL,  -- the same for a call and its retry
    source        text          NOT NULL CHECK (source IN ('api', 'eval', 'cli')),
    model         text          NOT NULL,
    attempt       smallint      NOT NULL,
    input_tokens  integer       NOT NULL,  -- includes the cached ones
    cached_tokens integer       NOT NULL,
    output_tokens integer       NOT NULL,
    cost_usd      numeric(12,8) NOT NULL   -- exact, unlike a float
);

-- Totals are always for a period, so find rows by date quickly.
CREATE INDEX IF NOT EXISTS ai_calls_created_at ON ai_calls (created_at);
