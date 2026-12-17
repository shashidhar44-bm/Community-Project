-- ============================================================================
-- CraftConnect – Recommended Row Level Security (RLS) Policies for Supabase
-- ============================================================================
-- IMPORTANT:
-- Review these policies before running them in the Supabase SQL Editor.
-- Once RLS is enabled on public tables, add your SUPABASE_SERVICE_ROLE_KEY
-- to `.env` so the Flask server can perform privileged operations (like
-- customer registration, order placement, and admin management).
-- ============================================================================

-- 1. Enable RLS on all public tables
ALTER TABLE public.users ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.categories ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.products ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.addresses ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.orders ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.order_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.wishlist ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.reviews ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.contact_messages ENABLE ROW LEVEL SECURITY;

-- 2. Public read policies for storefront catalog tables
CREATE POLICY "Public can read categories"
    ON public.categories FOR SELECT
    TO anon, authenticated
    USING (true);

CREATE POLICY "Public can read products"
    ON public.products FOR SELECT
    TO anon, authenticated
    USING (true);

CREATE POLICY "Public can read reviews"
    ON public.reviews FOR SELECT
    TO anon, authenticated
    USING (true);

CREATE POLICY "Public can read approved artisans"
    ON public.users FOR SELECT
    TO anon, authenticated
    USING (role = 'artisan' AND approval_status = 'approved' AND is_active = 1);

-- 3. Contact Us submissions (anyone can submit; only service_role/admin reads)
CREATE POLICY "Anyone can submit contact inquiry"
    ON public.contact_messages FOR INSERT
    TO anon, authenticated
    WITH CHECK (true);

-- 4. Storage bucket policy for craft-assets
CREATE POLICY "Public read craft-assets"
    ON storage.objects FOR SELECT
    TO anon, authenticated
    USING (bucket_id = 'craft-assets');
