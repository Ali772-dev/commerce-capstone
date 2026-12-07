(function () {
    const lang = (document.documentElement.getAttribute('lang') || 'az').toLowerCase();
    if (lang === 'az' || !['en', 'ru', 'tr'].includes(lang)) return;

    const dict = {
        en: {
            "Canlı və Dəqiq Vaxtlı Açıq-Artırma": "Live & Precisely Timed Auctions",
            "Onlayn Hərrac və Açıq-Artırma Sistemi": "Online Auction & Bidding Platform",
            "Ənənəvi hərracların çatışmazlıqlarını aradan qaldıran, şəffaf, dəqiq bitmə vaxtına və avtomatlaşdırılmış qiymətləndirməyə malik mərkəzləşdirilmiş platforma.": "A centralized, transparent auction platform with exact closing times and automated bidding.",
            "Canlı Hərraclar": "Live Auctions",
            "Aktiv Hərrac": "Active Auctions",
            "Aktiv Hərraclar": "Active Auctions",
            "Kateqoriya": "Category",
            "Rəsmi Valyuta": "Official Currency",
            "Bakı Vaxtı": "Baku Time",
            "Açar Sözlə Axtarış": "Keyword Search",
            "Məhsul adı və ya təsvir...": "Product name or description...",
            "Bütün Kateqoriyalar": "All Categories",
            "Qiymət Aralığı (₼ AZN)": "Price Range (₼ AZN)",
            "Sıralama": "Sort By",
            "Ən Yeni Əlavə Edilən": "Newest First",
            "Vaxtı Bitmək Üzrə": "Ending Soon",
            "Əvvəlcə Ucuz": "Price: Low to High",
            "Əvvəlcə Baha": "Price: High to Low",
            "Süzgəclə": "Filter",
            "Təmizlə": "Reset",
            "Məhsul Mövcuddur": "Items Available",
            "Təklif Ver": "Place Bid",
            "Bax / Təklif Ver": "View / Bid",
            "Ətraflı Bax": "View Details",
            "Cari Qiymət": "Current Price",
            "Cari Təklif": "Current Bid",
            "Başlanğıc Qiymət": "Starting Price",
            "Axtar": "Search",
            "Sırala": "Sort",
            "Elektronika": "Electronics",
            "Dəb və Geyim": "Fashion & Apparel",
            "Məişət və Ev": "Home & Living",
            "Kitablar": "Books",
            "Nəqliyyat": "Vehicles",
            "Oyuncaq və Əyləncə": "Toys & Entertainment",
            "Satıcı": "Seller",
            "Alıcı": "Buyer",
            "Qalib": "Winner",
            "Bitmə vaxtı": "Ends at",
            "Bitməsinə qalan vaxt": "Time Remaining",
            "İstək Siyahısı": "Watchlist",
            "Elan Yerləşdir": "Create Listing",
            "Cüzdanım": "My Wallet",
            "Balansı Artır": "Top Up Balance",
            "Ödəniş və Çatdırılma": "Payment & Delivery",
            "Sifariş və Çatdırılma": "Order & Delivery",
            "Çatdırılma Üsulu və Ödəniş": "Delivery Method & Payment",
            "Kuryer / Karqo Seçimi": "Courier / Cargo Selection",
            "Çatdırılma Ünvanı": "Delivery Address",
            "Ödəniş Üsulunu Seçin": "Select Payment Method",
            "Geri Qayıt": "Go Back",
            "Sifarişdən İmtina Et": "Cancel Order",
            "Ana Səhifə": "Home",
            "Kateqoriyalar": "Categories",
            "İstifadəçilər": "Users",
            "Şərhlər": "Comments",
            "Təklif Tarixçəsi": "Bid History",
            "CANLI": "LIVE",
            "BİTDİ": "ENDED",
            "Platformadakı Əsas Rolunuz:": "Your Primary Role:",
            "Alıcı (Təklif verən)": "Buyer (Bidder)",
            "Satıcı (Hərrac açan)": "Seller (Auctioneer)",
            "İstifadəçi adı (Unikal)": "Username (Unique)",
            "E-poçt ünvanı (Unikal - BR-1)": "Email address (Unique)",
            "Şifrənin Təkrarı": "Confirm Password",
            "Google (Gmail) ilə Giriş": "Sign in with Google (Gmail)",
            "Apple ID (iOS) ilə Giriş": "Sign in with Apple ID (iOS)",
            "Google ilə Davam Et": "Continue with Google",
            "Apple ilə Davam Et": "Continue with Apple",
            "Ləğv et": "Cancel",
        },
        ru: {
            "Canlı və Dəqiq Vaxtlı Açıq-Artırma": "Живые и точные онлайн-аукционы",
            "Onlayn Hərrac və Açıq-Artırma Sistemi": "Платформа онлайн-аукционов и торгов",
            "Ənənəvi hərracların çatışmazlıqlarını aradan qaldıran, şəffaf, dəqiq bitmə vaxtına və avtomatlaşdırılmış qiymətləndirməyə malik mərkəzləşdirilmiş platforma.": "Централизованная и прозрачная аукционная платформа с точным временем завершения и автоматическими ставками.",
            "Canlı Hərraclar": "Живые Аукционы",
            "Aktiv Hərrac": "Активных аукционов",
            "Aktiv Hərraclar": "Активные аукционы",
            "Kateqoriya": "Категория",
            "Rəsmi Valyuta": "Валюта",
            "Bakı Vaxtı": "Бакинское время",
            "Açar Sözlə Axtarış": "Поиск по слову",
            "Məhsul adı və ya təsvir...": "Название товара или описание...",
            "Bütün Kateqoriyalar": "Все категории",
            "Qiymət Aralığı (₼ AZN)": "Диапазон цен (₼ AZN)",
            "Sıralama": "Сортировка",
            "Ən Yeni Əlavə Edilən": "Сначала новые",
            "Vaxtı Bitmək Üzrə": "Скоро завершаются",
            "Əvvəlcə Ucuz": "Сначала дешёвые",
            "Əvvəlcə Baha": "Сначала дорогие",
            "Süzgəclə": "Фильтр",
            "Təmizlə": "Сбросить",
            "Məhsul Mövcuddur": "Товаров доступно",
            "Təklif Ver": "Сделать ставку",
            "Bax / Təklif Ver": "Смотреть / Ставка",
            "Ətraflı Bax": "Подробнее",
            "Cari Qiymət": "Текущая цена",
            "Cari Təklif": "Текущая ставка",
            "Başlanğıc Qiymət": "Начальная цена",
            "Axtar": "Поиск",
            "Sırala": "Сортировка",
            "Elektronika": "Электроника",
            "Dəb və Geyim": "Мода и одежда",
            "Məişət və Ev": "Дом и быт",
            "Kitablar": "Книги",
            "Nəqliyyat": "Транспорт",
            "Oyuncaq və Əyləncə": "Игрушки и досуг",
            "Satıcı": "Продавец",
            "Alıcı": "Покупатель",
            "Qalib": "Победитель",
            "Bitmə vaxtı": "Окончание",
            "Bitməsinə qalan vaxt": "Осталось времени",
            "İstək Siyahısı": "Избранное",
            "Elan Yerləşdir": "Создать лот",
            "Cüzdanım": "Мой кошелёк",
            "Balansı Artır": "Пополнить баланс",
            "Ödəniş və Çatdırılma": "Оплата и доставка",
            "Sifariş və Çatdırılma": "Заказ и доставка",
            "Çatdırılma Üsulu və Ödəniş": "Способ доставки и оплата",
            "Kuryer / Karqo Seçimi": "Выбор курьера / карго",
            "Çatdırılma Ünvanı": "Адрес доставки",
            "Ödəniş Üsulunu Seçin": "Выберите способ оплаты",
            "Geri Qayıt": "Назад",
            "Sifarişdən İmtina Et": "Отменить заказ",
            "Ana Səhifə": "Главная",
            "Kateqoriyalar": "Категории",
            "İstifadəçilər": "Пользователи",
            "Şərhlər": "Комментарии",
            "Təklif Tarixçəsi": "История ставок",
            "CANLI": "LIVE",
            "BİTDİ": "ЗАВЕРШЕН",
            "Platformadakı Əsas Rolunuz:": "Ваша основная роль:",
            "Alıcı (Təklif verən)": "Покупатель (Ставки)",
            "Satıcı (Hərrac açan)": "Продавец (Лоты)",
            "İstifadəçi adı (Unikal)": "Имя пользователя (Уникальное)",
            "E-poçt ünvanı (Unikal - BR-1)": "Email адрес (Уникальный)",
            "Şifrənin Təkrarı": "Повторите пароль",
            "Google (Gmail) ilə Giriş": "Вход через Google (Gmail)",
            "Apple ID (iOS) ilə Giriş": "Вход через Apple ID (iOS)",
            "Google ilə Davam Et": "Продолжить через Google",
            "Apple ilə Davam Et": "Продолжить через Apple",
            "Ləğv et": "Отмена",
        },
        tr: {
            "Canlı və Dəqiq Vaxtlı Açıq-Artırma": "Canlı ve Tam Zamanlı Açık Artırma",
            "Onlayn Hərrac və Açıq-Artırma Sistemi": "Online Açık Artırma ve Teklif Platformu",
            "Ənənəvi hərracların çatışmazlıqlarını aradan qaldıran, şəffaf, dəqiq bitmə vaxtına və avtomatlaşdırılmış qiymətləndirməyə malik mərkəzləşdirilmiş platforma.": "Şeffaf, kesin bitiş süreli ve otomatik teklif sistemine sahip merkezi açık artırma platformu.",
            "Canlı Hərraclar": "Canlı Açık Artırmalar",
            "Aktiv Hərrac": "Aktif Açık Artırma",
            "Aktiv Hərraclar": "Aktif Açık Artırmalar",
            "Kateqoriya": "Kategori",
            "Rəsmi Valyuta": "Resmi Para Birimi",
            "Bakı Vaxtı": "Bakü Saati",
            "Açar Sözlə Axtarış": "Anahtar Kelime Ara",
            "Məhsul adı və ya təsvir...": "Ürün adı veya açıklama...",
            "Bütün Kateqoriyalar": "Tüm Kategoriler",
            "Qiymət Aralığı (₼ AZN)": "Fiyat Aralığı (₼ AZN)",
            "Sıralama": "Sıralama",
            "Ən Yeni Əlavə Edilən": "En Yeni Eklenen",
            "Vaxtı Bitmək Üzrə": "Süresi Bitmek Üzere",
            "Əvvəlcə Ucuz": "Önce Ucuz",
            "Əvvəlcə Baha": "Önce Pahalı",
            "Süzgəclə": "Filtrele",
            "Təmizlə": "Temizle",
            "Məhsul Mövcuddur": "Ürün Mevcut",
            "Təklif Ver": "Teklif Ver",
            "Bax / Təklif Ver": "İncele / Teklif Ver",
            "Ətraflı Bax": "Detayları Gör",
            "Cari Qiymət": "Güncel Fiyat",
            "Cari Təklif": "Güncel Teklif",
            "Başlanğıc Qiymət": "Başlangıç Fiyatı",
            "Axtar": "Ara",
            "Sırala": "Sırala",
            "Elektronika": "Elektronik",
            "Dəb və Geyim": "Moda ve Giyim",
            "Məişət və Ev": "Ev ve Yaşam",
            "Kitablar": "Kitaplar",
            "Nəqliyyat": "Vasıta",
            "Oyuncaq və Əyləncə": "Oyuncak ve Eğlence",
            "Satıcı": "Satıcı",
            "Alıcı": "Alıcı",
            "Qalib": "Kazanan",
            "Bitmə vaxtı": "Bitiş zamanı",
            "Bitməsinə qalan vaxt": "Kalan Süre",
            "İstək Siyahısı": "İzleme Listesi",
            "Elan Yerləşdir": "İlan Ver",
            "Cüzdanım": "Cüzdanım",
            "Balansı Artır": "Bakiye Yükle",
            "Ödəniş və Çatdırılma": "Ödeme ve Teslimat",
            "Sifariş və Çatdırılma": "Sipariş ve Teslimat",
            "Çatdırılma Üsulu və Ödəniş": "Teslimat Yöntemi ve Ödeme",
            "Kuryer / Karqo Seçimi": "Kurye / Kargo Seçimi",
            "Çatdırılma Ünvanı": "Teslimat Adresi",
            "Ödəniş Üsulunu Seçin": "Ödeme Yöntemi Seçin",
            "Geri Qayıt": "Geri Dön",
            "Sifarişdən İmtina Et": "Siparişi İptal Et",
            "Ana Səhifə": "Ana Sayfa",
            "Kateqoriyalar": "Kategoriler",
            "İstifadəçilər": "Kullanıcılar",
            "Şərhlər": "Yorumlar",
            "Təklif Tarixçəsi": "Teklif Geçmişi",
            "CANLI": "CANLI",
            "BİTDİ": "BİTTİ",
            "Platformadakı Əsas Rolunuz:": "Platformdaki Ana Rolünüz:",
            "Alıcı (Təklif verən)": "Alıcı (Teklif veren)",
            "Satıcı (Hərrac açan)": "Satıcı (İlan açan)",
            "İstifadəçi adı (Unikal)": "Kullanıcı adı (Benzersiz)",
            "E-poçt ünvanı (Unikal - BR-1)": "E-posta adresi (Benzersiz)",
            "Şifrənin Təkrarı": "Şifre Tekrarı",
            "Google (Gmail) ilə Giriş": "Google (Gmail) ile Giriş",
            "Apple ID (iOS) ilə Giriş": "Apple ID (iOS) ile Giriş",
            "Google ilə Davam Et": "Google ile Devam Et",
            "Apple ilə Davam Et": "Apple ile Devam Et",
            "Ləğv et": "İptal",
        }
    };

    const staticMap = dict[lang] || {};
    const cacheKey = 'fs_i18n_' + lang + '_v1';
    let cache = {};
    try {
        cache = JSON.parse(localStorage.getItem(cacheKey) || '{}');
    } catch (e) {
        cache = {};
    }

    function saveCache() {
        try {
            localStorage.setItem(cacheKey, JSON.stringify(cache));
        } catch (e) {}
    }

    function shouldSkipText(str) {
        if (!str || str.length < 2) return true;
        if (/^[\d\s.,:%+\-₼$€£/()@#:|•–—]+$/.test(str)) return true;
        if (/^(FireSale|AZN|UTC|AZ|EN|RU|TR|LIVE|HTTP|https?:\/\/)/i.test(str)) return true;
        if (/^[a-z0-9._-]+@[a-z0-9.-]+\.[a-z]{2,}$/i.test(str)) return true;
        return false;
    }

    async function fetchTranslation(text) {
        const url = 'https://translate.googleapis.com/translate_a/single?client=gtx&sl=az&tl=' +
            encodeURIComponent(lang) + '&dt=t&q=' + encodeURIComponent(text);
        const resp = await fetch(url);
        if (!resp.ok) return null;
        const data = await resp.json();
        if (Array.isArray(data) && Array.isArray(data[0])) {
            return data[0].map(part => part[0]).join('');
        }
        return null;
    }

    async function translatePage() {
        // 1. Translate placeholders
        const inputs = document.querySelectorAll('input[placeholder], textarea[placeholder]');
        for (const el of inputs) {
            if (el.closest('[data-no-translate]')) continue;
            const ph = (el.getAttribute('placeholder') || '').trim();
            if (staticMap[ph]) {
                el.setAttribute('placeholder', staticMap[ph]);
            } else if (cache[ph]) {
                el.setAttribute('placeholder', cache[ph]);
            }
        }

        // 2. Walk all text nodes
        const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, null, false);
        const dynamicNodes = [];
        let node;
        while ((node = walker.nextNode())) {
            const parent = node.parentElement;
            if (!parent) continue;
            const tag = parent.tagName;
            if (tag === 'SCRIPT' || tag === 'STYLE' || tag === 'TEXTAREA' || tag === 'CODE') continue;
            if (parent.closest('[data-no-translate]')) continue;

            const raw = node.nodeValue;
            const trimmed = raw.trim();
            if (shouldSkipText(trimmed)) continue;

            if (staticMap[trimmed]) {
                node.nodeValue = raw.replace(trimmed, staticMap[trimmed]);
            } else if (cache[trimmed]) {
                node.nodeValue = raw.replace(trimmed, cache[trimmed]);
            } else {
                // Only auto-translate strings that look like Azerbaijani / sentence text
                if (/[əğıöüşçƏĞIÖÜŞÇ]|\s/.test(trimmed)) {
                    dynamicNodes.push({ node, raw, trimmed });
                }
            }
        }

        // 3. Batch-translate remaining dynamic text nodes (product titles, descriptions, etc.)
        const uniqueTexts = [...new Set(dynamicNodes.map(item => item.trimmed))];
        if (uniqueTexts.length === 0) return;

        const sep = '\n|||\n';
        const batchSize = 15;
        for (let i = 0; i < uniqueTexts.length; i += batchSize) {
            const batch = uniqueTexts.slice(i, i + batchSize);
            try {
                const joined = batch.join(sep);
                const translated = await fetchTranslation(joined);
                if (translated) {
                    const parts = translated.split(/\s*\|\|\|\s*/);
                    if (parts.length === batch.length) {
                        batch.forEach((orig, idx) => {
                            if (parts[idx]) cache[orig] = parts[idx].trim();
                        });
                        saveCache();
                    }
                }
            } catch (e) {
                break;
            }
        }

        for (const item of dynamicNodes) {
            if (cache[item.trimmed]) {
                item.node.nodeValue = item.raw.replace(item.trimmed, cache[item.trimmed]);
            }
        }
    }

    document.addEventListener('DOMContentLoaded', translatePage);
})();
