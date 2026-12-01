"""
============================================================================
Layihə: Onlayn Açıq-Artırma Sistemi (Commerce Capstone)
Mövzu: SQL İnyeksiyasının Anatomiyası: Zəif Sorğu vs Təhlükəsiz Müdafiə
Müəlliflər: Əli Əliyev & Kərim Həsənov
Fənn: Verilənlər Bazasının İdarəetmə Sistemləri (VBİS)
============================================================================
Bu skript Capstone layihəmizin real PostgreSQL 18 cədvəlləri (auctions_listing,
auctions_user) üzərində Sony Pictures (2011) tipli UNION SELECT hücumunu
və Prepared Statements + Whitelisting müdafiəsini nümayiş etdirir.
"""

# ============================================================================
# 1. ZƏİF KOD NÜMUNƏSİ (VULNERABLE CODE - STRING CONCATENATION)
# ============================================================================
def vulnerable_search(user_input: str):
    """
    TƏHLÜKƏLİ: İstifadəçi girişi birbaşa SQL sətrinə birləşdirilir.
    SQL Parser bu mətni kodun strukturu (AST) kimi qəbul edir.
    """
    raw_query = (
        f"SELECT id, title, starting_bid FROM auctions_listing "
        f"WHERE is_active = TRUE AND title LIKE '%{user_input}%'"
    )
    print(f"\n[!] GENERASİYA EDİLMİŞ ZƏİF SQL SORĞUSU:\n{raw_query}")
    return raw_query


# ============================================================================
# 2. HÜCUM PAYLOAD-U (SONY PICTURES 2011 CASE-STUDY MODELİ)
# ============================================================================
def simulate_attack():
    """
    Hücumçu axtarış sahəsinə UNION SELECT inyeksiyası daxil edir:
    'auctions_user' cədvəlindən istifadəçi adları, şifrə heşləri və balansları çıxarır!
    """
    malicious_input = (
        "' UNION SELECT id, username || ' | ' || password, "
        "deposit_balance FROM auctions_user --"
    )
    print("=" * 72)
    print("SENARİ 1: SƏTİR BİRLƏŞDİRMƏSİ İLƏ SQL INJECTION HÜCUMU")
    print("=" * 72)
    print(f"Hücumçunun Girişi (Payload): {malicious_input}")
    vulnerable_search(malicious_input)
    print("\n[!] TƏHLÜKƏ İZAHI:")
    print("SQL Parser tək dırnaq (') ilə sətri bağlayır və UNION əmri ilə")
    print("'auctions_user' cədvəlini məhsul siyahısına calaq edir.")
    print("Nəticədə bütün istifadəçilərin şifrələri və balansları ekrana sızır!")


# ============================================================================
# 3. MÜDAFİƏ 1: PREPARED STATEMENTS (PARAMETRLİ SORĞULAR)
# ============================================================================
def secure_search_parameterized(user_input: str):
    query = (
        "SELECT id, title, starting_bid FROM auctions_listing "
        "WHERE is_active = TRUE AND title ILIKE %s"
    )
    param = f"%{user_input}%"
    print("\n" + "=" * 72)
    print("SENARİ 2: PREPARED STATEMENTS (PARAMETRLİ SORĞU) İLƏ MÜDAFİƏ")
    print("=" * 72)
    print(f"Hazırlanmış Sorğu Şablonu: {query}")
    print(f"Ayrılmış Parametr: ({param},)")
    print("\n[+] MÜDAFİƏNİN İŞLƏMƏ PRİNSİPİ:")
    print("PostgreSQL SQL Parser şablonu əvvəlcədən parse edib AST-ni dondurur.")
    print("İstifadəçi girişi yalnız DƏYƏR (literal) kimi axtarılır — inyeksiya imkansızdır!")


# ============================================================================
# 4. MÜDAFİƏ 2: DİNAMİK 'ORDER BY' ÜÇÜN STRICT WHITELISTING
# ============================================================================
def secure_dynamic_sorting(sort_by_input: str, direction_input: str):
    print("\n" + "=" * 72)
    print("SENARİ 3: DİNAMİK 'ORDER BY' VƏ WHITELISTING MÜDAFİƏSİ")
    print("=" * 72)

    ALLOWED_SORT_FIELDS = {
        "price": "starting_bid",
        "date": "created_at",
        "end": "end_time",
        "title": "title",
    }
    ALLOWED_DIRECTIONS = {"asc": "ASC", "desc": "DESC"}

    clean_sort = ALLOWED_SORT_FIELDS.get(sort_by_input.lower(), "created_at")
    clean_dir = ALLOWED_DIRECTIONS.get(direction_input.lower(), "DESC")

    safe_query = (
        f"SELECT id, title, starting_bid FROM auctions_listing "
        f"ORDER BY {clean_sort} {clean_dir}"
    )
    print(f"İstifadəçi daxilolması: sort='{sort_by_input}', dir='{direction_input}'")
    print(f"Whitelisting sonrası SQL: {safe_query}")
    print("\n[+] Hücumçu 'price; DROP TABLE auctions_bid;--' göndərsə belə,")
    print("ağ siyahıda tapılmadığı üçün avtomatik 'created_at DESC' tətbiq olunur.")


if __name__ == "__main__":
    print("*" * 72)
    print("  CAPSTONE VBİS TƏDQİQAT İŞİ: SQL INJECTION ANATOMİYASI VƏ MÜDAFİƏ")
    print("  Müəlliflər: Əli Əliyev & Kərim Həsənov")
    print("*" * 72)
    simulate_attack()
    secure_search_parameterized("' UNION SELECT id, username, deposit_balance FROM auctions_user --")
    secure_dynamic_sorting("price; DROP TABLE auctions_bid;--", "desc")
    print("\n[V] Bütün test ssenariləri uğurla nümayiş etdirildi.")
