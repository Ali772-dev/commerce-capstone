(function () {
    const lang = document.documentElement.getAttribute('lang') || 'az';
    if (lang === 'az') return;

    const dict = {
        en: {
            "Canlı Hərraclar": "Live Auctions",
            "Aktiv Hərrac": "Active Auctions",
            "Aktiv Hərraclar": "Active Auctions",
            "Məhsul Mövcuddur": "Items Available",
            "Təklif Ver": "Place Bid",
            "Bax / Təklif Ver": "View / Bid",
            "Ətraflı Bax": "View Details",
            "Cari Qiymət": "Current Price",
            "Cari Təklif": "Current Bid",
            "Başlanğıc Qiymət": "Starting Price",
            "Axtar": "Search",
            "Sırala": "Sort",
            "Bütün Kateqoriyalar": "All Categories",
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
            "Bütün aktiv hərraclar": "All active auctions",
            "Platformadakı Əsas Rolunuz:": "Your Primary Role:",
            "Alıcı (Təklif verən)": "Buyer (Bidder)",
            "Satıcı (Hərrac açan)": "Seller (Auctioneer)",
        },
        ru: {
            "Canlı Hərraclar": "Живые Аукционы",
            "Aktiv Hərrac": "Активных аукционов",
            "Aktiv Hərraclar": "Активные аукционы",
            "Məhsul Mövcuddur": "Товаров доступно",
            "Təklif Ver": "Сделать ставку",
            "Bax / Təklif Ver": "Смотреть / Ставка",
            "Ətraflı Bax": "Подробнее",
            "Cari Qiymət": "Текущая цена",
            "Cari Təklif": "Текущая ставка",
            "Başlanğıc Qiymət": "Начальная цена",
            "Axtar": "Поиск",
            "Sırala": "Сортировка",
            "Bütün Kateqoriyalar": "Все категории",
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
            "Bütün aktiv hərraclar": "Все активные аукционы",
            "Platformadakı Əsas Rolunuz:": "Ваша основная роль:",
            "Alıcı (Təklif verən)": "Покупатель (Ставки)",
            "Satıcı (Hərrac açan)": "Продавец (Лоты)",
        },
        tr: {
            "Canlı Hərraclar": "Canlı Açık Artırmalar",
            "Aktiv Hərrac": "Aktif Açık Artırma",
            "Aktiv Hərraclar": "Aktif Açık Artırmalar",
            "Məhsul Mövcuddur": "Ürün Mevcut",
            "Təklif Ver": "Teklif Ver",
            "Bax / Təklif Ver": "İncele / Teklif Ver",
            "Ətraflı Bax": "Detayları Gör",
            "Cari Qiymət": "Güncel Fiyat",
            "Cari Təklif": "Güncel Teklif",
            "Başlanğıc Qiymət": "Başlangıç Fiyatı",
            "Axtar": "Ara",
            "Sırala": "Sırala",
            "Bütün Kateqoriyalar": "Tüm Kategoriler",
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
            "Bütün aktiv hərraclar": "Tüm aktif açık artırmalar",
            "Platformadakı Əsas Rolunuz:": "Platformdaki Ana Rolünüz:",
            "Alıcı (Təklif verən)": "Alıcı (Teklif veren)",
            "Satıcı (Hərrac açan)": "Satıcı (İlan açan)",
        }
    };

    const map = dict[lang];
    if (!map) return;

    function translateNode(root) {
        const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, null, false);
        const nodes = [];
        let n;
        while ((n = walker.nextNode())) {
            if (!n.parentElement) continue;
            const tag = n.parentElement.tagName;
            if (tag === 'SCRIPT' || tag === 'STYLE' || tag === 'TEXTAREA') continue;
            nodes.push(n);
        }
        for (const node of nodes) {
            const raw = node.nodeValue;
            const trimmed = raw.trim();
            if (!trimmed) continue;
            if (map[trimmed]) {
                node.nodeValue = raw.replace(trimmed, map[trimmed]);
            }
        }
    }

    document.addEventListener('DOMContentLoaded', function () {
        translateNode(document.body);
    });
})();
