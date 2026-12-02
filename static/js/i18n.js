// i18n Internationalization Engine (RU / EN)
const TRANSLATIONS = {
    ru: {
        // Brand & Navigation
        "brand_name": "Score Leader",
        "brand_platform": "Школьная платформа",
        "nav_groups": "Мои группы",
        "nav_rating": "Рейтинг (Пьедестал)",
        "nav_history": "История начислений",
        "nav_analytics": "Аналитика",
        "nav_settings": "Настройки баллов",
        "nav_home": "Главный экран",
        "nav_logout": "Выйти из аккаунта",

        // Header
        "header_dashboard": "Панель управления",
        "header_classic_formats": "+ Классические форматы",
        "header_create_group": "Создать группу",
        "status_online": "В сети",
        "teacher_role": "Преподаватель",
        "btn_publish": "Опубликовать сайт",
        "nav_publish": "Опубликовать / Доступ",
        "modal_publish_title": "Публикация и доступ к сайту",
        "modal_publish_subtitle": "Сайт доступен для родителей и учеников с любых телефонов и компьютеров",
        "modal_publish_status_online": "Онлайн в Интернете",
        "modal_publish_public_url_label": "Публичная ссылка в Интернете (для всех устройств):",
        "modal_publish_wifi_label": "Ссылка в локальной сети (Wi-Fi в классе):",
        "modal_publish_qr_label": "QR-код для быстрого входа:",
        "modal_publish_qr_hint": "Наведите камеру смартфона, чтобы открыть рейтинг без ввода адреса",
        "modal_publish_share_wa": "WhatsApp",
        "modal_publish_share_tg": "Telegram",
        "modal_publish_share_vk": "ВКонтакте",
        "modal_publish_copy": "Скопировать ссылку",
        "modal_publish_open": "Открыть",
        "modal_publish_download_qr": "Скачать QR-код",
        "modal_publish_permanent_title": "☁️ Бесплатный хостинг 24/7 (Render / Railway)",
        "modal_publish_permanent_desc": "Хотите, чтобы сайт работал круглосуточно, даже когда компьютер выключен? В проекте уже подготовлены файлы render.yaml, Procfile и requirements.txt для бесплатного запуска в 1 клик на Render.com.",
        "toast_link_copied": "Ссылка скопирована в буфер!",
        "menu_share_group": "Поделиться группой / QR-код",

        // Groups Page
        "groups_title": "Мои группы",
        "groups_subtitle": "Выберите группу для выставления баллов или просмотра рейтинга",
        "groups_total": "Всего групп:",
        "groups_new_btn": "Новая группа",
        "groups_students_count": "учеников",
        "groups_open_btn": "Открыть группу",
        "groups_create_new_card": "Создать новую группу",
        "groups_create_new_sub": "Добавить класс или курс",
        "group_actions": "Действия с группой",

        // 3-dot dropdown menu & modals
        "menu_edit_group": "Редактировать группу",
        "menu_dup_group": "Дублировать группу",
        "menu_del_group": "Удалить группу",
        
        "modal_edit_group_title": "Редактирование группы",
        "modal_group_name": "Название группы",
        "modal_group_name_ph": "Например: Английский A1",
        "modal_group_desc": "Описание / Уровень (необязательно)",
        "modal_group_desc_ph": "Например: 12 участников • Начальный уровень",
        "modal_group_card_color": "Цвет карточки группы",
        "modal_group_icon": "Иконка карточки",
        "modal_metric_name": "Название баллов",
        "modal_metric_unit": "Символ / Единица",
        "btn_cancel": "Отмена",
        "btn_save_changes": "Сохранить изменения",

        "modal_dup_title": "Дублировать группу",
        "modal_dup_info": "📋 Создание точной копии:",
        "modal_dup_desc": "Будет создана новая независимая группа со всеми настройками оформления и участниками.",
        "modal_dup_name_label": "Название новой группы",
        "modal_dup_copy_students": "Скопировать список учеников и их аватары",
        "modal_dup_reset_scores": "Сбросить баллы учеников в 0 (для нового триместра)",
        "btn_create_copy": "Создать копию",

        "modal_del_title": "Удалить группу?",
        "modal_del_confirm_prefix": "Вы уверены, что хотите удалить группу ",
        "modal_del_warn": "⚠️ Все ученики, баллы и история начислений этой группы будут безвозвратно удалены.",
        "btn_delete_confirm": "Удалить",

        // Group Detail Page
        "detail_parent_link": "Ссылка для родителей",
        "detail_theme_bg": "Фон темы",
        "detail_tv_view": "Полный просмотр (ТВ)",
        "detail_podium": "Пьедестал",
        "detail_add_student": "Добавить ученика",
        "tab_students": "Ученики",
        "tab_rating": "Рейтинг",
        "tab_history": "История",
        "tab_analytics": "Аналитика",
        "tab_settings": "Настройки группы",
        "search_placeholder": "Поиск ученика...",
        "sort_rating": "Сортировка: Рейтинг ▼",
        "sort_score_asc": "Сортировка: Баллы ▲",
        "sort_name_asc": "Сортировка: По имени (А-Я)",
        "btn_export_excel": "Экспорт (Excel)",
        "th_rank": "#",
        "th_student": "Ученик (кликните для ред.)",
        "th_score": "Баллы",
        "th_actions": "Действия",
        "rank_in_group": "в группе",
        "metric_unit_label": "Единица:",

        // Student Profile Modal
        "modal_student_profile": "Профиль и оформление ученика",
        "modal_student_name": "Имя ученика",
        "modal_student_avatar": "Выберите аватар",
        "modal_student_custom_sym": "Или свой символ:",
        "modal_student_avatar_bg": "Цветной фон аватара",
        "modal_student_row_bg": "Фон строки ученика (в таблице)",
        "modal_student_exact_score": "Точные баллы (⭐)",
        "modal_student_role": "Роль / Статус",
        "modal_student_role_ph": "Капитан, Звезда",
        "btn_save": "Сохранить",
        "btn_delete_student": "Удалить",

        // Colors
        "color_blue": "Голубой",
        "color_pink": "Розовый",
        "color_mint": "Мятный",
        "color_amber": "Золотой",
        "color_purple": "Лаванда",
        "color_white": "Белый (стандарт)",
        "color_sky": "Небесный",
        "color_emerald": "Изумрудный",
        "color_rose": "Розовый",
        "color_orange": "Оранжевый",
        "color_dark": "Тёмный",
        "color_gradient": "Радужный",
        "color_teal": "Морской",
        "color_indigo": "Индиго",

        // Toasts
        "toast_group_updated": "Группа успешно обновлена!",
        "toast_group_duplicated": "Копия группы успешно создана!",
        "toast_group_deleted": "Группа удалена",
        "toast_profile_saved": "Профиль сохранён!",
        "toast_bg_applied": "Фон успешно установлен!"
    },
    en: {
        // Brand & Navigation
        "brand_name": "Score Leader",
        "brand_platform": "School Platform",
        "nav_groups": "My Groups",
        "nav_rating": "Leaderboard (Podium)",
        "nav_history": "Activity History",
        "nav_analytics": "Analytics",
        "nav_settings": "Score Settings",
        "nav_home": "Home Screen",
        "nav_logout": "Sign Out",

        // Header
        "header_dashboard": "Dashboard",
        "header_classic_formats": "+ Classic Formats",
        "header_create_group": "Create Group",
        "status_online": "Online",
        "teacher_role": "Teacher",
        "btn_publish": "Publish Website",
        "nav_publish": "Publish / Share",
        "modal_publish_title": "Website Publishing & Access",
        "modal_publish_subtitle": "Accessible for parents and students from any smartphone or computer",
        "modal_publish_status_online": "Online on the Web",
        "modal_publish_public_url_label": "Public Internet Link (all devices):",
        "modal_publish_wifi_label": "Local Network Link (Classroom Wi-Fi):",
        "modal_publish_qr_label": "QR Code for Instant Mobile Access:",
        "modal_publish_qr_hint": "Point your phone camera to open the leaderboard instantly",
        "modal_publish_share_wa": "WhatsApp",
        "modal_publish_share_tg": "Telegram",
        "modal_publish_share_vk": "VK",
        "modal_publish_copy": "Copy Link",
        "modal_publish_open": "Open Site",
        "modal_publish_download_qr": "Download QR Code",
        "modal_publish_permanent_title": "☁️ Free 24/7 Cloud Hosting (Render / Railway)",
        "modal_publish_permanent_desc": "Want your site online 24/7 even when your PC is turned off? Files render.yaml, Procfile, and requirements.txt are ready in the project folder for 1-click free deployment on Render.com.",
        "toast_link_copied": "Link copied to clipboard!",
        "menu_share_group": "Share Group / QR Code",

        // Groups Page
        "groups_title": "My Groups",
        "groups_subtitle": "Select a group to award points or check leaderboard",
        "groups_total": "Total groups:",
        "groups_new_btn": "New Group",
        "groups_students_count": "students",
        "groups_open_btn": "Open Group",
        "groups_create_new_card": "Create New Group",
        "groups_create_new_sub": "Add a new class or course",
        "group_actions": "Group actions",

        // 3-dot dropdown menu & modals
        "menu_edit_group": "Edit Group",
        "menu_dup_group": "Duplicate Group",
        "menu_del_group": "Delete Group",
        
        "modal_edit_group_title": "Edit Group",
        "modal_group_name": "Group Name",
        "modal_group_name_ph": "e.g., English A1",
        "modal_group_desc": "Description / Level (optional)",
        "modal_group_desc_ph": "e.g., 12 participants • Beginner",
        "modal_group_card_color": "Card Color Theme",
        "modal_group_icon": "Card Icon",
        "modal_metric_name": "Score Name",
        "modal_metric_unit": "Symbol / Unit",
        "btn_cancel": "Cancel",
        "btn_save_changes": "Save Changes",

        "modal_dup_title": "Duplicate Group",
        "modal_dup_info": "📋 Create Exact Copy:",
        "modal_dup_desc": "A new independent group with all settings and students will be created.",
        "modal_dup_name_label": "New Group Name",
        "modal_dup_copy_students": "Copy student list and avatars",
        "modal_dup_reset_scores": "Reset student scores to 0 (for new semester)",
        "btn_create_copy": "Create Copy",

        "modal_del_title": "Delete Group?",
        "modal_del_confirm_prefix": "Are you sure you want to delete group ",
        "modal_del_warn": "⚠️ All students, points, and score history will be permanently deleted.",
        "btn_delete_confirm": "Delete",

        // Group Detail Page
        "detail_parent_link": "Parent Link",
        "detail_theme_bg": "Theme Background",
        "detail_tv_view": "Classroom TV Mode",
        "detail_podium": "Podium",
        "detail_add_student": "Add Student",
        "tab_students": "Students",
        "tab_rating": "Ranking",
        "tab_history": "History",
        "tab_analytics": "Analytics",
        "tab_settings": "Group Settings",
        "search_placeholder": "Search student...",
        "sort_rating": "Sort: Rank ▼",
        "sort_score_asc": "Sort: Points ▲",
        "sort_name_asc": "Sort: By Name (A-Z)",
        "btn_export_excel": "Export (Excel)",
        "th_rank": "#",
        "th_student": "Student (click to edit)",
        "th_score": "Points",
        "th_actions": "Actions",
        "rank_in_group": "in group",
        "metric_unit_label": "Unit:",

        // Student Profile Modal
        "modal_student_profile": "Student Profile & Style",
        "modal_student_name": "Student Name",
        "modal_student_avatar": "Choose Avatar",
        "modal_student_custom_sym": "Or custom symbol:",
        "modal_student_avatar_bg": "Avatar Background Color",
        "modal_student_row_bg": "Table Row Background",
        "modal_student_exact_score": "Exact Points (⭐)",
        "modal_student_role": "Role / Status",
        "modal_student_role_ph": "Captain, Star",
        "btn_save": "Save",
        "btn_delete_student": "Delete",

        // Colors
        "color_blue": "Blue",
        "color_pink": "Pink",
        "color_mint": "Mint",
        "color_amber": "Gold",
        "color_purple": "Lavender",
        "color_white": "White (default)",
        "color_sky": "Sky Blue",
        "color_emerald": "Emerald",
        "color_rose": "Rose",
        "color_orange": "Orange",
        "color_dark": "Dark",
        "color_gradient": "Rainbow",
        "color_teal": "Teal",
        "color_indigo": "Indigo",

        // Toasts
        "toast_group_updated": "Group updated successfully!",
        "toast_group_duplicated": "Group copy created successfully!",
        "toast_group_deleted": "Group deleted",
        "toast_profile_saved": "Profile saved!",
        "toast_bg_applied": "Background applied successfully!"
    }
};

let currentLang = localStorage.getItem('app_lang') || 'ru';

function t(key, defaultVal = '') {
    const dict = TRANSLATIONS[currentLang] || TRANSLATIONS['ru'];
    return dict[key] !== undefined ? dict[key] : (defaultVal || key);
}

function applyTranslations() {
    const dict = TRANSLATIONS[currentLang] || TRANSLATIONS['ru'];
    document.documentElement.lang = currentLang;

    // 1. Text elements
    document.querySelectorAll('[data-i18n]').forEach(elem => {
        const key = elem.getAttribute('data-i18n');
        if (dict[key] !== undefined) {
            elem.innerText = dict[key];
        }
    });

    // 2. Placeholders
    document.querySelectorAll('[data-i18n-placeholder]').forEach(elem => {
        const key = elem.getAttribute('data-i18n-placeholder');
        if (dict[key] !== undefined) {
            elem.setAttribute('placeholder', dict[key]);
        }
    });

    // 3. Titles / tooltips
    document.querySelectorAll('[data-i18n-title]').forEach(elem => {
        const key = elem.getAttribute('data-i18n-title');
        if (dict[key] !== undefined) {
            elem.setAttribute('title', dict[key]);
        }
    });

    // 4. Update switcher pill styling
    const btnRu = document.getElementById('lang-btn-ru');
    const btnEn = document.getElementById('lang-btn-en');
    if (btnRu && btnEn) {
        if (currentLang === 'ru') {
            btnRu.className = 'px-2.5 py-1 rounded-lg transition-all duration-200 bg-white text-indigo-700 shadow-xs font-black';
            btnEn.className = 'px-2.5 py-1 rounded-lg transition-all duration-200 text-slate-500 hover:text-slate-900 font-bold';
        } else {
            btnEn.className = 'px-2.5 py-1 rounded-lg transition-all duration-200 bg-white text-indigo-700 shadow-xs font-black';
            btnRu.className = 'px-2.5 py-1 rounded-lg transition-all duration-200 text-slate-500 hover:text-slate-900 font-bold';
        }
    }

    // Dispatch event for page-specific hooks
    window.dispatchEvent(new CustomEvent('languageChanged', { detail: { lang: currentLang } }));
}

function setLanguage(lang) {
    if (lang !== 'ru' && lang !== 'en') return;
    currentLang = lang;
    localStorage.setItem('app_lang', lang);
    document.cookie = `app_lang=${lang}; path=/; max-age=31536000`;
    applyTranslations();
}

// Auto-run on load
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', applyTranslations);
} else {
    applyTranslations();
}
