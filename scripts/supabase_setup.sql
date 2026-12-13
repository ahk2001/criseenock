-- ============================================================================
-- CASAMENTO CRIS & ENOCK 2027 — CONFIGURAÇÃO OFICIAL DO SUPABASE (MURAL DE FOTOS)
-- ============================================================================
-- Como usar:
-- 1. Acesse seu projeto no Supabase (https://supabase.com/dashboard)
-- 2. Vá em "SQL Editor" -> "New query"
-- 3. Cole este script inteiro e clique em "Run"
-- 4. Depois vá em "Project Settings" -> "API" e copie:
--    - Project URL (ex: https://xxxxxx.supabase.co)
--    - anon public key (ex: eyJhbGciOi...)
-- 5. Cole essas duas chaves no index.html em SUPABASE_URL e SUPABASE_ANON_KEY.
-- ============================================================================

-- 1. Tabela de metadados das fotos enviadas pelos convidados
CREATE TABLE IF NOT EXISTS public.fotos_casamento (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  storage_path TEXT NOT NULL,
  public_url TEXT NOT NULL,
  caption TEXT DEFAULT 'Foto enviada pelos convidados',
  size_bytes INTEGER,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Índice para listagem instantânea das mais recentes
CREATE INDEX IF NOT EXISTS idx_fotos_casamento_created_at
  ON public.fotos_casamento (created_at DESC);

-- Ativa Row Level Security (RLS)
ALTER TABLE public.fotos_casamento ENABLE ROW LEVEL SECURITY;

-- Qualquer convidado pode VISUALIZAR a lista de fotos na Galeria 3D
DROP POLICY IF EXISTS "Leitura publica das fotos do casamento" ON public.fotos_casamento;
CREATE POLICY "Leitura publica das fotos do casamento"
  ON public.fotos_casamento
  FOR SELECT
  TO anon, authenticated
  USING (true);

-- Qualquer convidado pode ENVIAR fotos (sem permissão de editar ou apagar fotos de outros!)
DROP POLICY IF EXISTS "Envio publico de fotos do casamento" ON public.fotos_casamento;
CREATE POLICY "Envio publico de fotos do casamento"
  ON public.fotos_casamento
  FOR INSERT
  TO anon, authenticated
  WITH CHECK (
    public_url LIKE 'https://%'
    AND (size_bytes IS NULL OR size_bytes <= 524288)
    -- Opcional: descomente a linha abaixo se quiser travar também no servidor até 09/01/2027 00:00 (Brasília)
    -- AND now() >= '2027-01-09 00:00:00-03'::timestamptz
  );

-- 2. Bucket público de armazenamento de fotos (máx. 512 KB por arquivo, APENAS imagens — sem vídeos/GIFs!)
INSERT INTO storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
VALUES (
  'fotos-casamento',
  'fotos-casamento',
  true,
  524288, -- 512 KB (as fotos já saem do site em WebP ~60-160 KB)
  ARRAY['image/webp', 'image/jpeg', 'image/png']
)
ON CONFLICT (id) DO UPDATE SET
  public = EXCLUDED.public,
  file_size_limit = EXCLUDED.file_size_limit,
  allowed_mime_types = EXCLUDED.allowed_mime_types;

-- Política de Storage: leitura pública pela CDN
DROP POLICY IF EXISTS "CDN leitura publica fotos-casamento" ON storage.objects;
CREATE POLICY "CDN leitura publica fotos-casamento"
  ON storage.objects
  FOR SELECT
  TO anon, authenticated
  USING (bucket_id = 'fotos-casamento');

-- Política de Storage: upload público apenas de arquivos .webp/.jpg/.png dentro do bucket fotos-casamento
DROP POLICY IF EXISTS "Upload publico fotos-casamento" ON storage.objects;
CREATE POLICY "Upload publico fotos-casamento"
  ON storage.objects
  FOR INSERT
  TO anon, authenticated
  WITH CHECK (
    bucket_id = 'fotos-casamento'
    AND (
      lower(storage.extension(name)) IN ('webp', 'jpg', 'jpeg', 'png')
    )
  );
