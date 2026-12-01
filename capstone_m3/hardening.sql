-- ============================================================================
-- Layihə: Onlayn Açıq-Artırma Sistemi (Commerce Capstone)
-- Tədqiqat Mövzusu: PostgreSQL Hardening və Principle of Least Privilege
-- Müəlliflər: Əli Əliyev & Kərim Həsənov
-- Fənn: Verilənlər Bazasının İdarəetmə Sistemləri (VBİS)
-- Baza Sxemi: commerce_db (PostgreSQL 18 — real cədvəl və sütun adları ilə)
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. Tətbiq üçün Məhdud Səlahiyyətli İstifadəçi (Role) Yaradılması
-- Məqsəd: Superuser (postgres) ilə tətbiqin birbaşa qoşulmasının qarşısını almaq!
-- ----------------------------------------------------------------------------
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'auction_app_user') THEN
        CREATE ROLE auction_app_user WITH LOGIN PASSWORD 'SecureAppPass2026!';
    END IF;
END
$$;

-- ----------------------------------------------------------------------------
-- 2. İctimai Sxemdən Təhlükəli Standart İcazələrin Ləğvi (REVOKE)
-- ----------------------------------------------------------------------------
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
REVOKE ALL ON DATABASE commerce_db FROM PUBLIC;

-- Yalnız tətbiq istifadəçisinə bazaya qoşulmaq və sxemdən istifadə icazəsi verilir
GRANT CONNECT ON DATABASE commerce_db TO auction_app_user;
GRANT USAGE ON SCHEMA public TO auction_app_user;

-- ----------------------------------------------------------------------------
-- 3. Cədvəllər Üzrə İcazələrin Məhdudlaşdırılması (DML icazəsi, DDL qadağası)
-- Tətbiq istifadəçisinə YALNIZ SELECT, INSERT, UPDATE verilir. DROP/TRUNCATE QADAĞANDIR!
-- ----------------------------------------------------------------------------
GRANT SELECT, INSERT, UPDATE ON 
    auctions_listing, 
    auctions_bid, 
    auctions_autobid,
    auctions_auctionresult,
    auctions_comment, 
    auctions_watchlist, 
    auctions_wallettransaction, 
    auctions_notification,
    auctions_productimage,
    auctions_follow,
    auctions_report
TO auction_app_user;

-- DELETE icazəsi yalnız istifadəçinin izləmə siyahısı və abunəlikləri üçün verilir
GRANT DELETE ON auctions_watchlist, auctions_follow TO auction_app_user;

-- İstifadəçi cədvəlində Sütun Səviyyəli İcazə (Column-Level Grant):
-- 'password' və 'raw_password' sütunlarını kütləvi oxumadan qorumaq üçün:
GRANT SELECT (id, username, email, first_name, last_name, deposit_balance, role, status, reputation_score, phone, is_active, date_joined),
      UPDATE (first_name, last_name, deposit_balance, reputation_score, phone, city, address)
      ON auctions_user TO auction_app_user;

-- Auto-increment ID-lərin (Sequence) işləməsi üçün:
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO auction_app_user;

-- ----------------------------------------------------------------------------
-- 4. PostgreSQL Sistem Kataloqunun (pg_catalog) Qorunması
-- SQL Injection hücumlarında 'UNION SELECT ... FROM pg_shadow' sızmasını bloklamaq
-- ----------------------------------------------------------------------------
REVOKE SELECT ON pg_catalog.pg_shadow FROM PUBLIC;
REVOKE SELECT ON pg_catalog.pg_authid FROM PUBLIC;

-- ----------------------------------------------------------------------------
-- 5. Row-Level Security (RLS) Tətbiqi - Sətir Səviyyəli İzolyasiya
-- İstifadəçilər yalnız özlərinə aid pul kisəsi tranzaksiyalarını və gizli avto-təklifləri görə bilsin!
-- ----------------------------------------------------------------------------
ALTER TABLE auctions_wallettransaction ENABLE ROW LEVEL SECURITY;
ALTER TABLE auctions_autobid ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS user_own_transactions_policy ON auctions_wallettransaction;
CREATE POLICY user_own_transactions_policy ON auctions_wallettransaction
    FOR ALL
    USING (user_id = NULLIF(current_setting('app.current_user_id', true), '')::bigint);

DROP POLICY IF EXISTS user_own_autobids_policy ON auctions_autobid;
CREATE POLICY user_own_autobids_policy ON auctions_autobid
    FOR ALL
    USING (user_id = NULLIF(current_setting('app.current_user_id', true), '')::bigint);

-- RLS-dən yan keçilməməsi üçün tətbiq istifadəçisinə BYPASSRLS hüququ VERİLMİR!
ALTER ROLE auction_app_user NOBYPASSRLS;

-- ----------------------------------------------------------------------------
-- 6. Təhlükəsiz View (Görünüş) Yaradılması
-- İctimaiyyətə yalnız aktiv məhsulları göstərən, satıcıların telefon/FIN məlumatlarını gizlədən View
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW public_active_listings_view AS
SELECT 
    l.id,
    l.title,
    l.description,
    l.category,
    l.starting_bid,
    l.min_increment,
    l.deposit_percentage,
    l.end_time,
    u.username AS seller_username,
    u.reputation_score AS seller_reputation
FROM auctions_listing l
JOIN auctions_user u ON l.creator_id = u.id
WHERE l.is_active = TRUE;

GRANT SELECT ON public_active_listings_view TO auction_app_user;
