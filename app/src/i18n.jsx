import { createContext, useCallback, useContext, useEffect, useState } from "react";

export const LANGS = ["ar", "fr", "en"];

const D = {
  ar: {
    nav_home: "الرئيسية", nav_plants: "الموسوعة", nav_scan: "تعرّف", nav_map: "الخريطة", nav_account: "حسابي",
    home_title: "تعرّف على نباتات الجزائر", home_sub: "صوّر النبات، وابحث في قاعدة موثّقة بالمصادر.",
    home_cta: "صوّر نباتًا", home_search: "ابحث عن نبات بأي لغة", home_note: "النتائج تقدير آلي وليست تأكيدًا علميًا. لا تعتمد عليها لتحديد سمّية نبات أو صلاحيته للأكل.",
    scan_title: "تعرّف على نبات", scan_camera: "الكاميرا", scan_gallery: "المعرض", scan_hint: "أضف حتى 5 صور: ورقة، زهرة، ثمرة، لحاء أو النبات كاملًا.",
    scan_submit: "حلّل الصور", scan_keep: "احتفظ بصوري في حسابي", scan_training: "أسمح باستعمال صوري لتحسين التعرف مستقبلًا",
    scan_login_to_keep: "سجّل الدخول إن أردت الاحتفاظ بصورك.", analyzing: "جارٍ التحليل…", remove: "حذف",
    organ_auto: "تلقائي", organ_leaf: "ورقة", organ_flower: "زهرة", organ_fruit: "ثمرة", organ_bark: "لحاء", organ_habit: "النبات كاملًا", organ_other: "آخر",
    res_map_title: "خريطة رصد النبات", res_map_loading: "جارٍ تحميل مواقع الرصد…", res_map_empty: "لا توجد مواقع رصد جغرافية متاحة لهذا الاسم حالياً.", res_map_note: "النقاط تمثل سجلات رصد وليست حدود الانتشار الكامل للنبات.", res_map_local: "GreenLens DZ", res_map_global: "GBIF",
    res_title: "نتيجة التعرف", res_no_match_title: "تعذّر التعرّف على النبات", res_no_match_message: "عذراً، تعذّر التعرّف على النبات. حاول مجدداً بصورة أوضح.", res_try_again: "حاول مرة أخرى", res_verified_info: "معلومات نباتية موثوقة", res_accepted_name: "الاسم المقبول", res_taxonomic_rank: "الرتبة التصنيفية", res_algeria_records: "سجلات الرصد في الجزائر", res_research_unavailable: "لا تتوفر حالياً معلومات بحثية إضافية لهذا النبات.", res_report_button: "Rapport", res_report_title: "التقرير النباتي", res_no_sources: "لا توجد مصادر موثقة متاحة حالياً.", res_report_partial: "التقرير محدود لأن هذا النبات غير موثق بعد في موسوعة GreenLens DZ.", res_open_full_card: "عرض البطاقة الموسوعية", res_feedback: "إرسال ملاحظة أو تصحيح",
    res_uncertain: "النتيجة غير مؤكدة. جرّب صورًا أوضح، وأضف صورة لورقة أو زهرة من قرب.", res_no_candidates: "لم يتم العثور على مرشحين.",
    res_view_card: "عرض البطاقة", res_not_in_db: "غير موثّق بعد في قاعدة GreenLens DZ",
    res_disclaimer: "التعرّف آلي وقد يخطئ. عند الشك، أعد التصوير ولا تعتمد على النتيجة لاتخاذ قرارات صحية أو غذائية.",
    res_report: "الإبلاغ عن خطأ أو اقتراح اسم", res_delete_images: "حذف صوري المحفوظة", res_images_deleted: "تم حذف الصور.",
    rep_title: "بلاغ", rep_kind_wrong: "التعرف خاطئ", rep_kind_name: "اقتراح اسم", rep_kind_other: "أخرى", rep_name: "الاسم المقترح", rep_note: "ملاحظة",
    rep_image: "صورة (اختياري)", rep_send: "إرسال البلاغ", rep_sent: "شكرًا، تم استلام بلاغك.",
    pl_title: "الموسوعة", pl_search: "ابحث بالاسم العلمي أو العربي أو الفرنسي أو الإنجليزي", pl_empty: "لا توجد نباتات منشورة تطابق بحثك بعد.", pl_more: "عرض المزيد",
    pl_family: "الفصيلة", pl_habit: "الشكل", pl_origin: "الأصل", pl_habitat: "الموطن", pl_flowering: "موسم الإزهار", pl_names: "الأسماء", pl_sources: "المصادر",
    pl_images: "الصور", pl_map: "التوزيع", pl_map_local: "نقاط GreenLens DZ", pl_map_global: "مشاهدات GBIF", pl_map_note: "المواقع تمثل مشاهدات مسجلة ولا تحدد كامل نطاق انتشار النبات.", pl_verified: "راجعه مختص علميًا", pl_reviewed_on: "تاريخ المراجعة", pl_disclaimer: "معلومات موسوعية للاطلاع فقط. ليست نصيحة طبية ولا تحكم على صلاحية النبات للأكل.",
    pl_license: "الترخيص", fav_add: "أضف للمفضلة", fav_remove: "إزالة من المفضلة", pl_login_fav: "سجّل الدخول لاستعمال المفضلة.",
    origin_native: "أصلي", origin_endemic: "متوطّن", origin_introduced: "مُدخَل", origin_naturalized: "متأقلم", origin_cultivated: "مزروع", origin_unknown: "غير محدد",
    habit_tree: "شجرة", habit_shrub: "شجيرة", habit_herb: "عشبة", habit_grass: "نجيل", habit_climber: "متسلّق", habit_succulent: "عصاريّ", habit_aquatic: "مائي", habit_other: "آخر",
    map_title: "توزّع النباتات حول العالم", map_intro: "ابحث عن نبات لعرض نقاط رصده في GreenLens DZ وGBIF. اضغط على نقطة لعرض معلوماتها.", map_search: "ابحث باسم النبات العلمي أو الشائع (3 أحرف على الأقل)", map_points_note: "مواقع مسجّلة في قاعدة البيانات", map_empty: "لا توجد نقاط رصد لهذا البحث بعد.", map_local_note: "نقاط موثقة في GreenLens DZ", map_gbif_note: "نقاط رصد عالمية من GBIF", map_gbif_warning: "تعذر تحميل بيانات GBIF الآن؛ تظهر نقاط GreenLens DZ فقط.", map_data_notice: "نقاط الرصد تمثل مشاهدات مسجلة، ولا تحدد وحدها كامل نطاق انتشار النبات.",
    acc_title: "حسابي", login: "دخول", register: "إنشاء حساب", email: "البريد الإلكتروني", password: "كلمة المرور", password_hint: "10 أحرف على الأقل",
    language: "اللغة", otp_title: "أدخل رمز التحقق", otp_sent: "أرسلنا رمزًا من 6 أرقام إلى {email}. صلاحيته 5 دقائق.", otp_code: "الرمز", otp_verify: "تأكيد",
    otp_resend: "إعادة إرسال الرمز", otp_left: "الوقت المتبقي: {time}", otp_expired: "انتهت صلاحية الرمز. أعد إرسال رمز جديد.",
    twofa_title: "التحقق بخطوتين", twofa_code: "رمز التطبيق (6 أرقام)", twofa_recovery: "أو رمز استرداد", logout: "تسجيل الخروج",
    sessions: "الأجهزة والجلسات", session_current: "هذا الجهاز", revoke: "إنهاء الجلسة", fav_title: "المفضلة", hist_title: "سجل التعرف", empty_list: "لا يوجد شيء هنا بعد.",
    twofa_setup: "تفعيل التحقق بخطوتين", twofa_secret: "أضف هذا المفتاح إلى تطبيق المصادقة ثم أدخل الرمز:", twofa_enable: "تفعيل", twofa_recovery_codes: "احفظ رموز الاسترداد (تظهر مرة واحدة):", twofa_on: "التحقق بخطوتين مفعّل.",
    credits_title: "الاعتمادات والحدود", credits_text: "خدمة التعرف على الصور مبنية على واجهة Pl@ntNet للتعرف على النباتات (my.plantnet.org). خرائط © مساهمو OpenStreetMap.",
    credits_note: "المعلومات النباتية تأتي من قاعدة GreenLens DZ بعد مراجعة علمية، مع ذكر المصدر والترخيص. التعرف الآلي قد يخطئ.",
    err_invalid_credentials: "البريد أو كلمة المرور غير صحيحة.", err_account_temporarily_locked: "تم تقييد الحساب مؤقتًا بعد محاولات فاشلة. حاول لاحقًا.",
    err_rate_limited: "طلبات كثيرة. انتظر قليلًا ثم أعد المحاولة.", err_invalid_code: "الرمز غير صحيح. المحاولات المتبقية: {n}", err_code_expired_restart: "انتهت صلاحية الرمز وأُلغي التسجيل. ابدأ من جديد.",
    err_too_many_attempts_resend: "استُنفدت المحاولات. أعد إرسال رمز جديد.", err_registration_not_found: "لا يوجد تسجيل قيد التأكيد. ابدأ من جديد.",
    err_ai_timeout: "استغرق التحليل وقتًا طويلًا. أعد المحاولة.", err_ai_quota: "الخدمة مشغولة حاليًا. حاول لاحقًا.", err_ai_error: "تعذّر التحليل الآن.", err_ai_unreachable: "تعذّر الوصول لخدمة التعرف.",
    err_ai_not_configured: "خدمة التعرف غير مفعّلة بعد.", err_invalid_image: "الملف ليس صورة صالحة.", err_unsupported_format: "صيغة الصورة غير مدعومة (JPEG أو PNG أو WebP).",
    err_image_too_small: "الصورة صغيرة جدًا.", err_image_too_large: "الصورة كبيرة جدًا.", err_images_count_1_to_5: "اختر من 1 إلى 5 صور.",
    or_divider: "أو", err_invalid_google_token: "تعذّر التحقق من حساب Google.", err_google_email_not_verified: "بريد Google غير موثّق.", err_google_not_configured: "الدخول عبر Google غير مفعّل بعد.", err_google_account_mismatch: "هذا البريد مرتبط بحساب Google آخر.", err_account_suspended: "الحساب معلّق.",
    err_network: "تعذّر الاتصال بالخادم.", err_email_send_failed: "تعذّر إرسال البريد. حاول مجددًا.", err_unauthorized: "سجّل الدخول أولًا.", err_invalid_input: "تحقق من المدخلات.", err_generic: "حدث خطأ. حاول مجددًا.",
  },
  fr: {
    nav_home: "Accueil", nav_plants: "Encyclopédie", nav_scan: "Scanner", nav_map: "Carte", nav_account: "Compte",
    home_title: "Identifiez les plantes d'Algérie", home_sub: "Photographiez une plante et consultez une base documentée et sourcée.",
    home_cta: "Photographier une plante", home_search: "Rechercher une plante dans toutes les langues", home_note: "Les résultats sont des estimations automatiques, pas une confirmation scientifique. Ne vous y fiez pas pour juger de la toxicité ou de la comestibilité.",
    scan_title: "Identifier une plante", scan_camera: "Appareil photo", scan_gallery: "Galerie", scan_hint: "Ajoutez jusqu'à 5 photos : feuille, fleur, fruit, écorce ou plante entière.",
    scan_submit: "Analyser les photos", scan_keep: "Conserver mes photos dans mon compte", scan_training: "J'autorise l'usage de mes photos pour améliorer la reconnaissance plus tard",
    scan_login_to_keep: "Connectez-vous pour conserver vos photos.", analyzing: "Analyse en cours…", remove: "Retirer",
    organ_auto: "Auto", organ_leaf: "Feuille", organ_flower: "Fleur", organ_fruit: "Fruit", organ_bark: "Écorce", organ_habit: "Plante entière", organ_other: "Autre",
    res_map_title: "Carte des observations", res_map_loading: "Chargement des observations…", res_map_empty: "Aucune observation géographique disponible pour ce nom actuellement.", res_map_note: "Les points représentent des observations enregistrées, pas toute l’aire de répartition.", res_map_local: "GreenLens DZ", res_map_global: "GBIF",
    res_title: "Résultat", res_no_match_title: "Plante non identifiée", res_no_match_message: "Désolé, la plante n’a pas pu être identifiée. Réessayez avec une photo plus nette.", res_try_again: "Réessayer", res_verified_info: "Informations botaniques vérifiées", res_accepted_name: "Nom accepté", res_taxonomic_rank: "Rang taxonomique", res_algeria_records: "Observations enregistrées en Algérie", res_research_unavailable: "Aucune information de recherche supplémentaire n’est disponible pour le moment.", res_report_button: "Rapport", res_report_title: "Rapport botanique", res_no_sources: "Aucune source vérifiée n’est disponible pour le moment.", res_report_partial: "Rapport limité : cette plante n’est pas encore documentée dans l’encyclopédie GreenLens DZ.", res_open_full_card: "Ouvrir la fiche encyclopédique", res_feedback: "Envoyer un commentaire ou une correction",
    res_uncertain: "Résultat incertain. Essayez des photos plus nettes, avec une feuille ou une fleur de près.", res_no_candidates: "Aucun candidat trouvé.",
    res_view_card: "Voir la fiche", res_not_in_db: "Pas encore documentée dans GreenLens DZ",
    res_disclaimer: "L’identification est automatique et peut être erronée. En cas de doute, reprenez la photo et ne vous fiez pas au résultat pour une décision sanitaire ou alimentaire.",
    res_report: "Signaler une erreur ou proposer un nom", res_delete_images: "Supprimer mes photos conservées", res_images_deleted: "Photos supprimées.",
    rep_title: "Signalement", rep_kind_wrong: "Identification erronée", rep_kind_name: "Proposer un nom", rep_kind_other: "Autre", rep_name: "Nom proposé", rep_note: "Remarque",
    rep_image: "Photo (facultatif)", rep_send: "Envoyer le signalement", rep_sent: "Merci, votre signalement est reçu.",
    pl_title: "Encyclopédie", pl_search: "Nom scientifique, arabe, français ou anglais", pl_empty: "Aucune plante publiée ne correspond pour l'instant.", pl_more: "Voir plus",
    pl_family: "Famille", pl_habit: "Port", pl_origin: "Origine", pl_habitat: "Habitat", pl_flowering: "Floraison", pl_names: "Noms", pl_sources: "Sources",
    pl_images: "Images", pl_map: "Répartition", pl_map_local: "Points GreenLens DZ", pl_map_global: "Observations GBIF", pl_map_note: "Les points représentent des observations enregistrées, pas toute l’aire de répartition.", pl_verified: "Relue scientifiquement", pl_reviewed_on: "Date de relecture", pl_disclaimer: "Information encyclopédique à titre indicatif. Ce n'est pas un avis médical ni un avis de comestibilité.",
    pl_license: "Licence", fav_add: "Ajouter aux favoris", fav_remove: "Retirer des favoris", pl_login_fav: "Connectez-vous pour utiliser les favoris.",
    origin_native: "Indigène", origin_endemic: "Endémique", origin_introduced: "Introduite", origin_naturalized: "Naturalisée", origin_cultivated: "Cultivée", origin_unknown: "Non précisé",
    habit_tree: "Arbre", habit_shrub: "Arbuste", habit_herb: "Herbe", habit_grass: "Graminée", habit_climber: "Grimpante", habit_succulent: "Succulente", habit_aquatic: "Aquatique", habit_other: "Autre",
    map_title: "Répartition mondiale des plantes", map_intro: "Recherchez une plante pour afficher les observations de GreenLens DZ et de GBIF. Sélectionnez un point pour voir ses informations.", map_search: "Nom scientifique ou commun (3 caractères minimum)", map_points_note: "localisations enregistrées dans la base", map_empty: "Aucune observation trouvée pour cette recherche.", map_local_note: "points vérifiés dans GreenLens DZ", map_gbif_note: "observations mondiales GBIF", map_gbif_warning: "Données GBIF indisponibles ; seuls les points GreenLens DZ sont affichés.", map_data_notice: "Les observations enregistrées ne représentent pas nécessairement toute l’aire de répartition de la plante.",
    acc_title: "Mon compte", login: "Connexion", register: "Créer un compte", email: "E-mail", password: "Mot de passe", password_hint: "10 caractères minimum",
    language: "Langue", otp_title: "Saisissez le code", otp_sent: "Un code à 6 chiffres a été envoyé à {email}. Valable 5 minutes.", otp_code: "Code", otp_verify: "Confirmer",
    otp_resend: "Renvoyer le code", otp_left: "Temps restant : {time}", otp_expired: "Code expiré. Demandez un nouveau code.",
    twofa_title: "Vérification en deux étapes", twofa_code: "Code de l'application (6 chiffres)", twofa_recovery: "ou code de récupération", logout: "Se déconnecter",
    sessions: "Appareils et sessions", session_current: "Cet appareil", revoke: "Terminer la session", fav_title: "Favoris", hist_title: "Historique", empty_list: "Rien ici pour l'instant.",
    twofa_setup: "Activer la double vérification", twofa_secret: "Ajoutez cette clé à votre application d'authentification puis saisissez le code :", twofa_enable: "Activer", twofa_recovery_codes: "Conservez ces codes de récupération (affichés une seule fois) :", twofa_on: "Double vérification activée.",
    credits_title: "Crédits et limites", credits_text: "L'identification d'images repose sur l'API de reconnaissance Pl@ntNet (my.plantnet.org). Cartes © contributeurs OpenStreetMap.",
    credits_note: "Les informations botaniques viennent de la base GreenLens DZ, relues scientifiquement, avec source et licence. L'identification automatique peut se tromper.",
    err_invalid_credentials: "E-mail ou mot de passe incorrect.", err_account_temporarily_locked: "Compte temporairement restreint après des échecs. Réessayez plus tard.",
    err_rate_limited: "Trop de requêtes. Patientez puis réessayez.", err_invalid_code: "Code incorrect. Tentatives restantes : {n}", err_code_expired_restart: "Code expiré, inscription annulée. Recommencez.",
    err_too_many_attempts_resend: "Tentatives épuisées. Renvoyez un nouveau code.", err_registration_not_found: "Aucune inscription en attente. Recommencez.",
    err_ai_timeout: "L'analyse a pris trop de temps. Réessayez.", err_ai_quota: "Service saturé pour le moment. Réessayez plus tard.", err_ai_error: "Analyse impossible pour l'instant.", err_ai_unreachable: "Service d'identification injoignable.",
    err_ai_not_configured: "Le service d'identification n'est pas encore activé.", err_invalid_image: "Ce fichier n'est pas une image valide.", err_unsupported_format: "Format non pris en charge (JPEG, PNG ou WebP).",
    err_image_too_small: "Image trop petite.", err_image_too_large: "Image trop volumineuse.", err_images_count_1_to_5: "Choisissez de 1 à 5 photos.",
    or_divider: "ou", err_invalid_google_token: "Impossible de vérifier le compte Google.", err_google_email_not_verified: "E-mail Google non vérifié.", err_google_not_configured: "La connexion Google n'est pas encore activée.", err_google_account_mismatch: "Cet e-mail est lié à un autre compte Google.", err_account_suspended: "Compte suspendu.",
    err_network: "Impossible de joindre le serveur.", err_email_send_failed: "Envoi de l'e-mail impossible. Réessayez.", err_unauthorized: "Connectez-vous d'abord.", err_invalid_input: "Vérifiez les champs.", err_generic: "Une erreur est survenue. Réessayez.",
  },
  en: {
    nav_home: "Home", nav_plants: "Encyclopedia", nav_scan: "Scan", nav_map: "Map", nav_account: "Account",
    home_title: "Identify the plants of Algeria", home_sub: "Photograph a plant and look it up in a documented, sourced database.",
    home_cta: "Photograph a plant", home_search: "Search a plant in any language", home_note: "Results are automatic estimates, not scientific confirmation. Do not rely on them to judge toxicity or edibility.",
    scan_title: "Identify a plant", scan_camera: "Camera", scan_gallery: "Gallery", scan_hint: "Add up to 5 photos: leaf, flower, fruit, bark or the whole plant.",
    scan_submit: "Analyze photos", scan_keep: "Keep my photos in my account", scan_training: "I allow my photos to be used to improve recognition later",
    scan_login_to_keep: "Sign in to keep your photos.", analyzing: "Analyzing…", remove: "Remove",
    organ_auto: "Auto", organ_leaf: "Leaf", organ_flower: "Flower", organ_fruit: "Fruit", organ_bark: "Bark", organ_habit: "Whole plant", organ_other: "Other",
    res_map_title: "Plant observation map", res_map_loading: "Loading observation locations…", res_map_empty: "No georeferenced observations are currently available for this name.", res_map_note: "Points represent recorded observations, not the complete distribution range.", res_map_local: "GreenLens DZ", res_map_global: "GBIF",
    res_title: "Result", res_no_match_title: "Plant not identified", res_no_match_message: "Sorry, the plant could not be identified. Please try again with a clearer photo.", res_try_again: "Try again", res_verified_info: "Verified botanical information", res_accepted_name: "Accepted name", res_taxonomic_rank: "Taxonomic rank", res_algeria_records: "Recorded observations in Algeria", res_research_unavailable: "No additional research information is available for this plant right now.", res_report_button: "Rapport", res_report_title: "Botanical report", res_no_sources: "No verified sources are currently available.", res_report_partial: "This report is limited because the plant is not yet documented in the GreenLens DZ encyclopedia.", res_open_full_card: "Open encyclopedia entry", res_feedback: "Send feedback or correction",
    res_uncertain: "Uncertain result. Try clearer photos, including a close-up of a leaf or flower.", res_no_candidates: "No candidates found.",
    res_view_card: "View card", res_not_in_db: "Not yet documented in GreenLens DZ",
    res_disclaimer: "Identification is automated and can be wrong. If uncertain, take another photo and do not rely on the result for health or food decisions.",
    res_report: "Report an error or suggest a name", res_delete_images: "Delete my kept photos", res_images_deleted: "Photos deleted.",
    rep_title: "Report", rep_kind_wrong: "Wrong identification", rep_kind_name: "Suggest a name", rep_kind_other: "Other", rep_name: "Suggested name", rep_note: "Note",
    rep_image: "Photo (optional)", rep_send: "Send report", rep_sent: "Thanks, your report was received.",
    pl_title: "Encyclopedia", pl_search: "Scientific, Arabic, French or English name", pl_empty: "No published plants match yet.", pl_more: "Show more",
    pl_family: "Family", pl_habit: "Habit", pl_origin: "Origin", pl_habitat: "Habitat", pl_flowering: "Flowering", pl_names: "Names", pl_sources: "Sources",
    pl_images: "Images", pl_map: "Distribution", pl_map_local: "GreenLens DZ points", pl_map_global: "GBIF observations", pl_map_note: "Points are recorded observations, not the complete distribution range.", pl_verified: "Scientifically reviewed", pl_reviewed_on: "Reviewed on", pl_disclaimer: "Encyclopedic information for reference only. Not medical advice and not an edibility judgment.",
    pl_license: "License", fav_add: "Add to favorites", fav_remove: "Remove from favorites", pl_login_fav: "Sign in to use favorites.",
    origin_native: "Native", origin_endemic: "Endemic", origin_introduced: "Introduced", origin_naturalized: "Naturalized", origin_cultivated: "Cultivated", origin_unknown: "Unspecified",
    habit_tree: "Tree", habit_shrub: "Shrub", habit_herb: "Herb", habit_grass: "Grass", habit_climber: "Climber", habit_succulent: "Succulent", habit_aquatic: "Aquatic", habit_other: "Other",
    map_title: "Global plant distribution", map_intro: "Search for a plant to view GreenLens DZ and GBIF observation points. Select a point to see its details.", map_search: "Scientific or common name (at least 3 characters)", map_points_note: "locations recorded in the database", map_empty: "No observation points found for this search yet.", map_local_note: "verified GreenLens DZ points", map_gbif_note: "global GBIF observations", map_gbif_warning: "GBIF data is unavailable right now; only GreenLens DZ points are shown.", map_data_notice: "Recorded observations do not necessarily represent the plant's full distribution range.",
    acc_title: "My account", login: "Sign in", register: "Create account", email: "Email", password: "Password", password_hint: "At least 10 characters",
    language: "Language", otp_title: "Enter the code", otp_sent: "A 6-digit code was sent to {email}. Valid for 5 minutes.", otp_code: "Code", otp_verify: "Confirm",
    otp_resend: "Resend code", otp_left: "Time left: {time}", otp_expired: "Code expired. Request a new one.",
    twofa_title: "Two-step verification", twofa_code: "App code (6 digits)", twofa_recovery: "or recovery code", logout: "Sign out",
    sessions: "Devices and sessions", session_current: "This device", revoke: "End session", fav_title: "Favorites", hist_title: "History", empty_list: "Nothing here yet.",
    twofa_setup: "Turn on two-step verification", twofa_secret: "Add this key to your authenticator app, then enter the code:", twofa_enable: "Turn on", twofa_recovery_codes: "Save these recovery codes (shown once):", twofa_on: "Two-step verification is on.",
    credits_title: "Credits and limits", credits_text: "Image identification is based on the Pl@ntNet plant recognition API (my.plantnet.org). Maps © OpenStreetMap contributors.",
    credits_note: "Botanical information comes from the GreenLens DZ database after scientific review, with source and license. Automatic identification can be wrong.",
    err_invalid_credentials: "Incorrect email or password.", err_account_temporarily_locked: "Account temporarily restricted after failed attempts. Try again later.",
    err_rate_limited: "Too many requests. Wait a moment and retry.", err_invalid_code: "Wrong code. Attempts left: {n}", err_code_expired_restart: "Code expired and registration was cancelled. Start again.",
    err_too_many_attempts_resend: "No attempts left. Request a new code.", err_registration_not_found: "No registration pending. Start again.",
    err_ai_timeout: "The analysis took too long. Retry.", err_ai_quota: "Service busy right now. Try later.", err_ai_error: "Analysis unavailable right now.", err_ai_unreachable: "Identification service unreachable.",
    err_ai_not_configured: "The identification service is not enabled yet.", err_invalid_image: "That file is not a valid image.", err_unsupported_format: "Unsupported format (JPEG, PNG or WebP).",
    err_image_too_small: "Image too small.", err_image_too_large: "Image too large.", err_images_count_1_to_5: "Choose 1 to 5 photos.",
    or_divider: "or", err_invalid_google_token: "Could not verify the Google account.", err_google_email_not_verified: "Google email not verified.", err_google_not_configured: "Google sign-in is not enabled yet.", err_google_account_mismatch: "This email is linked to a different Google account.", err_account_suspended: "Account suspended.",
    err_network: "Cannot reach the server.", err_email_send_failed: "Could not send the email. Retry.", err_unauthorized: "Sign in first.", err_invalid_input: "Check the fields.", err_generic: "Something went wrong. Retry.",
  },
};

const Ctx = createContext(null);
export const useI18n = () => useContext(Ctx);

export function LangProvider({ children }) {
  const [lang, setLang] = useState(() => {
    const s = localStorage.getItem("gl_lang");
    return LANGS.includes(s) ? s : "ar";
  });
  useEffect(() => {
    document.documentElement.lang = lang;
    document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
    localStorage.setItem("gl_lang", lang);
  }, [lang]);

  const t = useCallback(
    (key, vars) => {
      let s = D[lang][key] ?? D.en[key] ?? key;
      if (vars) for (const [k, v] of Object.entries(vars)) s = s.replace(`{${k}}`, v);
      return s;
    },
    [lang]
  );
  // Message d'erreur localisé à partir d'une ApiError
  const et = useCallback(
    (e) => {
      const key = `err_${e?.code}`;
      const n = e?.data?.attempts_left;
      return D[lang][key] || D.en[key] ? t(key, { n: n ?? "" }) : t("err_generic");
    },
    [lang, t]
  );
  return <Ctx.Provider value={{ lang, setLang, t, et }}>{children}</Ctx.Provider>;
}
