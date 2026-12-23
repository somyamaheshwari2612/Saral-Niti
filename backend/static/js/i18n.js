/**
 * Saral Niti - Vernacular i18n Dictionary & Language Engine
 * Supports seamless bilingual switching: English (en) & Hindi (hi)
 * Designed for citizen-first simplicity (Saral Bhasha), replacing heavy bureaucratic legal jargon.
 */

const I18N_TRANSLATIONS = {
  en: {
    // Brand & Nav
    portal_name: "Saral",
    portal_sub: "Govt Scheme Guide",
    nav_home: "Home",
    nav_browse: "Browse Schemes",
    nav_eligibility: "Check If You Qualify",
    nav_about: "About",
    nav_scam: "Spot Fake Schemes",
    nav_install: "Save to Phone",
    lang_toggle: "हिन्दी",

    // Hero Section
    hero_badge: "Govt Scheme Guide • In Simple Words",
    hero_title_1: "Find the Right",
    hero_title_2: "Government Scheme",
    hero_title_3: "In Simple Words for You & Family",
    hero_sub: "Explore public welfare schemes across farming, healthcare, education, and jobs - in simple language with zero paperwork confusion.",
    search_placeholder: "Search schemes by keyword, benefit, or state (e.g. Kisan, Scholarship, PM Awas)...",
    search_btn: "Search",
    popular_label: "Most Searched:",
    chip_eligibility: "Check Eligibility",
    chip_kisan: "PM Kisan",
    chip_ayushman: "Ayushman Bharat",
    chip_scholarships: "Scholarships",
    chip_women: "Women Welfare",
    chip_housing: "Awas Yojana",

    // Metric Stats
    stat_active_schemes: "Govt Schemes",
    stat_target_sectors: "Key Sectors",
    stat_official_free: "Free & Ad-Free",
    stat_ai_fraud: "Direct Portal Links",
    hero_independent_note: "Independent civic discovery tool curated from public data. Always confirm final eligibility on the linked .gov.in portal.",

    // Scheme Directory Headings & Categories
    sec_category_directory: "Category Directory",
    sec_schemes_title: "Explore Welfare Schemes by Sector & Needs",
    sec_schemes_sub: "Find government support for farming, studies, healthcare, pension, and small business",
    cat_all: "All Categories",
    cat_agri: "Agriculture",
    cat_health: "Health",
    cat_edu: "Education",
    cat_housing: "Housing",
    cat_employment: "Employment",
    cat_women: "Women",
    cat_financial: "Financial",
    cat_elderly: "Elderly",
    cat_youth: "Youth",
    cat_disability: "Disability Help",

    // Filter Controls
    btn_adv_filters: "More Filters",
    pill_all: "All Types",
    pill_dbt: "Cash to Bank Account",
    pill_subsidy: "Subsidies",
    pill_loan: "Loans & Credit",
    pill_scholarship: "Scholarships",
    pill_in_kind: "In-Kind",
    pill_insurance: "Insurance",
    btn_reset_filters: "Reset All Filters",
    active_filters_label: "Active Filters:",
    btn_clear_all: "Clear All",
    loading_schemes: "Loading next 24 schemes...",
    btn_load_more: "Load More Schemes",

    // Scheme Cards & Modal
    card_apply: "Apply",
    card_active_title: "Active Scheme",
    card_details: "View Details",
    modal_verified: "Public Snapshot",
    modal_sec_about: "About this Scheme",
    modal_sec_benefits: "Key Benefits",
    modal_sec_eligibility: "Eligibility Criteria",
    modal_sec_docs: "Required Documents",
    modal_sec_tags: "Related Tags",
    modal_btn_apply: "Apply on Official Portal",
    modal_btn_checklist: "Checklist",
    modal_btn_ask_sahayak: "Ask Sahayak",
    modal_btn_share: "Share",
    modal_btn_close: "Close",
    modal_report_outdated: "Report Outdated Info",
    modal_disclaimer: "Citizen Advisory: Informational only. Official terms, deadlines, and benefits must be verified on official ministry portals. Saral Niti is completely free.",
    modal_elig_age: "Age Range",
    modal_elig_gender: "Gender",
    modal_elig_income: "Income Limit",
    modal_elig_state: "Coverage State",
    elig_no_limit: "No limit",
    elig_years: "years",
    elig_all_citizens: "All Citizens",
    elig_all_india: "All India",
    elig_no_income_cap: "No income cap",
    modal_level_state: "State Government",
    modal_level_central: "Central Government",
    modal_verified_prefix: "Snapshot Data",

    // Step 2: 3 Golden Questions & Plain Language Simplifier
    modal_tab_saral: "Plain Summary (Simple Words)",
    modal_tab_official: "Official Text (Gazette)",
    saral_explainer_badge: "Plain Language Explainer",
    saral_read_time: "1-Min Summary",
    golden_q1_title: "1. What Will I Get? (Direct Benefits)",
    golden_q1_sub: "Direct cash transfer, monthly pension, subsidies, or services",
    golden_q2_title: "2. Who Is Eligible? (Qualification Rules)",
    golden_q2_sub: "Simple rules on age, income, occupation, and family status",
    golden_q3_title: "3. What Papers to Bring? (CSC Checklist)",
    golden_q3_sub: "Keep original documents and photocopies ready for Jan Seva Kendra / CSC",
    golden_kendra_tip: "Jan Seva Kendra / CSC Tip: Carry original copies and one self-attested photocopy of each document.",
    saral_dbt_badge: "Direct Bank Transfer (DBT)",
    saral_doc_original: "Original + Copy",
    saral_rule_age: "Age Limit",
    saral_rule_income: "Family Income",
    saral_rule_gender: "Gender",
    saral_rule_state: "State / UT",
    saral_rule_work: "Occupation & Group",

    // Family Vault
    vault_title: "Family Welfare Passbook",
    vault_sub: "Add all household members (parents, children) to discover eligible schemes and consolidated document checklists.",
    vault_add_member: "Add Family Member",

    // Chatbot
    chat_title: "Saral Niti Sahayak",
    chat_status: "Online • Voice & Scheme Assistant",
    chat_placeholder: "Ask about any scheme in English, हिन्दी, or Hinglish...",
    chat_voice_hint: "Listening... Speak now",
    chat_quick_farmer: "🌾 Kisan Schemes",
    chat_quick_student: "🎓 Scholarships",
    chat_quick_health: "🏥 Health & Ayushman",
    chat_quick_pension: "👴 Old Age Pension",

    // Footer
    footer_tagline: "A free info site - not a government website - helping every Indian family find schemes in simple words.",
    footer_links_title: "Quick Links",
    footer_gov_title: "Official Portals",
    footer_contact_title: "Developed By",
    footer_disclaimer: "Always check final rules on the official .gov.in site.",
    footer_back_top: "Back to Top ↑",
    footer_link_home: "Home Portal",
    footer_link_browse: "Browse All Schemes",
    footer_link_eligibility: "Check If You Qualify",
    footer_link_scam: "Scam Checker",
    footer_link_chat: "Ask the Chatbot",
    footer_link_mail: "Mail Us",
    footer_github: "View on GitHub",
    footer_made_with: "© 2026 Saral Niti - Made with ❤️ for the Citizens of India 🇮🇳",
    nav_passbook: "Passbook",
    passbook_title: "My Citizen Passbook",
    passbook_sub: "Saved schemes & combined document checklist",
    passbook_family_btn: "Family Eligibility",
    passbook_print_btn: "Print Checklist",
    passbook_saved_heading: "Saved Schemes",
    passbook_docs_heading: "Combined Document Checklist",
    adv_drawer_title: "More Filters",
    adv_drawer_sub: "Narrow schemes by age, state, income, education, work, or business type",
    adv_card_1: "1. Age, Gender & Category",
    adv_card_2: "2. State & Area",
    adv_card_3: "3. Income & Ration Card",
    adv_card_4: "4. Study & Work",
    adv_card_5: "5. Type of Help Needed",
    adv_card_6: "6. Shop & Business",
    pre_audit_title: "Quick Rejection Check",
    pre_audit_intro: "Check common mistakes (unlinked Aadhaar bank account, name spelling mismatch, expired certificates) before submitting your form so it doesn't get rejected.",
    pre_audit_self_check: "Quick Check Before You Apply",

    // Offline Status & PWA
    offline_banner_text: "📡 Offline Mode Active (Gram Panchayat Cache) - Browsing cached schemes & Welfare Passbook.",
    offline_banner_retry: "Check Connection",
    offline_banner_checking: "Checking network connection...",
    offline_banner_reconnected: "🟢 Reconnected to Saral Niti Network - Live scheme sync enabled.",
    offline_results_count: "Showing <strong>{count}</strong> schemes from Gram Panchayat Offline Cache 📡",
    offline_empty_title: "Could not connect to server",
    offline_empty_sub: "You appear to be offline with no cached schemes yet. Please connect to internet."
  },
  hi: {
    // Brand & Nav
    portal_name: "सरल",
    portal_sub: "सरकारी योजना गाइड",
    nav_home: "होम",
    nav_browse: "सभी योजनाएं",
    nav_eligibility: "क्या मुझे मिलेगा?",
    nav_about: "हमारे बारे में",
    nav_scam: "ठगी से बचें",
    nav_install: "फ़ोन में ऐप सेव करें",
    lang_toggle: "English",

    // Hero Section (Spoken Hindustani - "Saral Bhasha")
    hero_badge: "सरकारी योजना गाइड • आसान भाषा में",
    hero_title_1: "अपने और परिवार के लिए",
    hero_title_2: "सही सरकारी योजना",
    hero_title_3: "सीधे और आसान शब्दों में खोजें",
    hero_sub: "खेती, इलाज, पढ़ाई और नौकरी से जुड़ी सरकारी योजनाओं की सही जानकारी - बिना किसी झंझट या कागज़ की परेशानी के।",
    search_placeholder: "योजना का नाम या अपनी ज़रूरत लिखें...",
    search_btn: "खोजें",
    popular_label: "आम खोज:",
    chip_eligibility: "क्या मुझे मिलेगा?",
    chip_kisan: "पीएम किसान",
    chip_ayushman: "आयुष्मान भारत",
    chip_scholarships: "छात्रवृत्ति",
    chip_women: "महिला और बच्चे",
    chip_housing: "आवास योजना",

    // Metric Stats
    stat_active_schemes: "चल रही योजनाएं",
    stat_target_sectors: "काम की कैटेगरी",
    stat_official_free: "मुफ़्त और बिना विज्ञापन",
    stat_ai_fraud: "सीधे .gov.in लिंक",
    hero_independent_note: "यह एक मुफ़्त जानकारी पोर्टल है, सरकारी वेबसाइट नहीं। पक्के नियम हमेशा असली सरकारी वेबसाइट (.gov.in) पर जांच लें।",

    // Scheme Directory Headings & Categories
    sec_category_directory: "योजनाओं के प्रकार",
    sec_schemes_title: "अपनी ज़रूरत और काम के हिसाब से योजनाएं खोजें",
    sec_schemes_sub: "खेती, पढ़ाई, इलाज, पेंशन और छोटे बिज़नेस से जुड़ी सभी सरकारी योजनाएं देखें",
    cat_all: "सब देखें",
    cat_agri: "खेती-किसानी",
    cat_health: "इलाज और अस्पताल",
    cat_edu: "पढ़ाई और छात्रवृत्ति",
    cat_housing: "घर और मकान",
    cat_employment: "काम और नौकरी",
    cat_women: "महिला और बच्चे",
    cat_financial: "लोन और पैसों की मदद",
    cat_elderly: "बुज़ुर्ग और पेंशन",
    cat_youth: "युवा और हुनर",
    cat_disability: "दिव्यांगों के लिए मदद",

    // Filter Controls
    btn_adv_filters: "और फ़िल्टर",
    pill_all: "सभी प्रकार",
    pill_dbt: "सीधे खाते में पैसे",
    pill_subsidy: "सब्सिडी (छूट)",
    pill_loan: "सस्ता लोन",
    pill_scholarship: "छात्रवृत्ति",
    pill_in_kind: "मुफ़्त सामान/राशन",
    pill_insurance: "बीमा सुरक्षा",
    btn_reset_filters: "सभी फ़िल्टर हटाएं",
    active_filters_label: "लागू फ़िल्टर:",
    btn_clear_all: "सभी हटाएं",
    loading_schemes: "अगली 24 योजनाएं ला रहे हैं...",
    btn_load_more: "और योजनाएं देखें",

    // Scheme Cards & Modal
    card_apply: "आवेदन करें",
    card_active_title: "सक्रिय योजना",
    card_details: "पूरी जानकारी देखें",
    modal_verified: "सार्वजनिक डेटा",
    modal_sec_about: "योजना के बारे में",
    modal_sec_benefits: "ज़रूरी लाभ व फ़ायदे",
    modal_sec_eligibility: "पात्रता (किसे मिलेगा लाभ)",
    modal_sec_docs: "ज़रूरी कागज़ात (दस्तावेज़)",
    modal_sec_tags: "संबंधित विषय",
    modal_btn_apply: "सरकारी पोर्टल पर आवेदन करें",
    modal_btn_checklist: "कागज़ात सूची",
    modal_btn_ask_sahayak: "सरल साथी से पूछें",
    modal_btn_share: "शेयर करें",
    modal_btn_close: "बंद करें",
    modal_report_outdated: "गलत / पुरानी जानकारी बताएं",
    modal_disclaimer: "नागरिक सूचना: यह केवल जानकारी हेतु है। आवेदन करने से पहले आधिकारिक वेबसाइट पर नियम अवश्य जांचें। सरल नीति पूरी तरह निःशुल्क है।",
    modal_elig_age: "उम्र सीमा",
    modal_elig_gender: "लिंग",
    modal_elig_income: "वार्षिक पारिवारिक आय",
    modal_elig_state: "योजना क्षेत्र / राज्य",
    elig_no_limit: "कोई सीमा नहीं",
    elig_years: "वर्ष",
    elig_all_citizens: "सभी नागरिक",
    elig_all_india: "पूरे भारत में लागू",
    elig_no_income_cap: "आय की कोई सीमा नहीं",
    modal_level_state: "राज्य सरकार",
    modal_level_central: "केंद्र सरकार",
    modal_verified_prefix: "डेटा स्नैपशॉट",

    // Step 2: 3 Golden Questions & Plain Language Simplifier
    modal_tab_saral: "सरल सारांश (आसान भाषा)",
    modal_tab_official: "सरकारी विवरण (विभागीय भाषा)",
    saral_explainer_badge: "सरल भाषा में समझें",
    saral_read_time: "1 मिनट में समझें",
    golden_q1_title: "1. मुझे क्या मिलेगा? (सीधा फ़ायदा)",
    golden_q1_sub: "नकद राशि, पेंशन, सब्सिडी या मुफ़्त सरकारी सहायता",
    golden_q2_title: "2. कौन पात्र है? (किसे मिलेगा लाभ)",
    golden_q2_sub: "उम्र, आय, ज़मीन और परिवार से जुड़ी मुख्य शर्तें",
    golden_q3_title: "3. क्या कागज़ ले जाने हैं? (सीएससी चेकलिस्ट)",
    golden_q3_sub: "जन सेवा केंद्र या ऑनलाइन आवेदन हेतु मूल दस्तावेज़",
    golden_kendra_tip: "सीएससी / जन सेवा केंद्र टिप: इन सभी कागज़ातों की मूल प्रति और एक-एक स्वप्रमाणित फ़ोटोकॉपी साथ ले जाएं।",
    saral_dbt_badge: "सीधे बैंक खाते में (DBT)",
    saral_doc_original: "मूल प्रति + फ़ोटोकॉपी",
    saral_rule_age: "उम्र सीमा",
    saral_rule_income: "पारिवारिक आय",
    saral_rule_gender: "लिंग",
    saral_rule_state: "योजना क्षेत्र / राज्य",
    saral_rule_work: "पेशा व वर्ग",

    // Family Vault
    vault_title: "परिवार का वेलफेयर खाता",
    vault_sub: "अपने पूरे परिवार (माता-पिता, बच्चों) को जोड़ें और देखें किसको किस योजना का फ़ायदा मिलेगा।",
    vault_add_member: "नया सदस्य जोड़ें",

    // Chatbot
    chat_title: "सरल नीति साथी",
    chat_status: "सक्रिय • आवाज़ और योजना खोज",
    chat_placeholder: "हिंदी, English या हिंग्लिश में कोई भी सवाल पूछें...",
    chat_voice_hint: "सुन रहा हूँ... कृपया बोलिए",
    chat_quick_farmer: "🌾 किसान योजनाएं",
    chat_quick_student: "🎓 छात्रवृत्ति",
    chat_quick_health: "🏥 स्वास्थ्य व आयुष्मान",
    chat_quick_pension: "👴 वृद्धावस्था पेंशन",

    // Footer
    footer_tagline: "भारत के हर परिवार तक सरकारी योजनाओं की सही जानकारी बिना झंझट और साफ़ तरीके से पहुँचाने की कोशिश।",
    footer_links_title: "ज़रूरी लिंक",
    footer_gov_title: "सरकारी पोर्टल",
    footer_contact_title: "बनाने वाले",
    footer_disclaimer: "पक्के नियम हमेशा सरकारी वेबसाइट पर जांच लें।",
    footer_back_top: "वापस ऊपर जाएं ↑",
    footer_link_home: "होम पेज",
    footer_link_browse: "सभी योजनाएं देखें",
    footer_link_eligibility: "क्या मुझे मिलेगा?",
    footer_link_scam: "ठगी से बचें",
    footer_link_chat: "सरल साथी से बात करें",
    footer_link_mail: "संपर्क / सुझाव",
    footer_github: "गिटहब पर देखें",
    footer_made_with: "© 2026 सरल नीति - भारत के लोगों के लिए बनाया गया",
    nav_passbook: "पासबुक",
    passbook_title: "मेरी पासबुक",
    passbook_sub: "सेव की गई योजनाएं और ज़रूरी कागज़ों की सूची",
    passbook_family_btn: "परिवार के लिए जांचें",
    passbook_print_btn: "लिस्ट प्रिंट करें",
    passbook_saved_heading: "सेव की गई योजनाएं",
    passbook_docs_heading: "सभी ज़रूरी कागज़ एक जगह",
    adv_drawer_title: "और फ़िल्टर",
    adv_drawer_sub: "उम्र, राज्य, कमाई, पढ़ाई, काम या बिज़नेस के हिसाब से योजनाएं छांटें",
    adv_card_1: "1. उम्र, महिला/पुरुष और वर्ग",
    adv_card_2: "2. राज्य और शहर/गांव",
    adv_card_3: "3. कमाई और राशन कार्ड",
    adv_card_4: "4. पढ़ाई और काम",
    adv_card_5: "5. किस तरह की मदद चाहिए",
    adv_card_6: "6. दुकान और बिज़नेस",
    pre_audit_title: "फ़ॉर्म रिजेक्ट होने से बचाएं",
    pre_audit_intro: "फ़ॉर्म भरने से पहले आम गलतियां जांच लें (आधार से जुड़ा बैंक खाता, नाम की स्पेलिंग, पुराने प्रमाण पत्र) ताकि आपका फ़ॉर्म रिजेक्ट न हो।",
    pre_audit_self_check: "फ़ॉर्म भरने से पहले छोटी जांच",

    // Offline Status & PWA
    offline_banner_text: "📡 ऑफलाइन मोड चालू (ग्राम पंचायत सुरक्षित डेटा) - सहेजी गई योजनाएं और कल्याण पासबुक देख रहे हैं।",
    offline_banner_retry: "दोबारा जांचें",
    offline_banner_checking: "इंटरनेट जांच रहे हैं...",
    offline_banner_reconnected: "🟢 सरल नीति से पुनः जुड़ गए - ताज़ा योजनाएं लोड हो रही हैं।",
    offline_results_count: "ग्राम पंचायत सुरक्षित डेटा: <strong>{count}</strong> प्रमुख योजनाएं प्रदर्शित 📡",
    offline_empty_title: "सर्वर से संपर्क नहीं हो सका",
    offline_empty_sub: "आप ऑफलाइन प्रतीत हो रहे हैं। कृपया इंटरनेट कनेक्शन की जांच करें।"
  },
  mr: {
    portal_sub: "सरकारी योजना मार्गदर्शक",
    nav_home: "होम",
    nav_browse: "सर्व योजना",
    nav_eligibility: "मला मिळेल का?",
    nav_about: "आमच्याबद्दल",
    nav_scam: "फसवणूक टाळा",
    nav_passbook: "पासबुक",
    hero_badge: "सरकारी योजना मार्गदर्शक • सोप्या भाषेत",
    hero_title_1: "तुमच्या आणि कुटुंबासाठी",
    hero_title_2: "योग्य सरकारी योजना",
    hero_title_3: "सोप्या शब्दांत शोधा",
    hero_sub: "शेती, उपचार, शिक्षण आणि नोकरीच्या सरकारी योजनांची खरी माहिती - कोणत्याही अडचणीशिवाय.",
    search_placeholder: "योजनेचे नाव किंवा तुमची गरज लिहा...",
    search_btn: "शोधा",
    popular_label: "लोकप्रिय शोध:",
    stat_active_schemes: "सुरू योजना",
    stat_target_sectors: "प्रमुख विभाग",
    stat_official_free: "मोफत आणि जाहिरातमुक्त",
    stat_ai_fraud: "थेट .gov.in लिंक",
    sec_category_directory: "योजनांचे प्रकार",
    sec_schemes_title: "गरजेनुसार सरकारी योजना शोधा",
    cat_all: "सर्व पहा",
    cat_agri: "शेती आणि शेतकरी",
    cat_health: "उपचार आणि आरोग्य",
    cat_edu: "शिक्षण आणि शिष्यवृत्ती",
    cat_housing: "घर आणि निवारा",
    cat_employment: "काम आणि नोकरी",
    cat_women: "महिला आणि मुले",
    cat_financial: "कर्ज आणि आर्थिक मदत",
    cat_elderly: "ज्येष्ठ नागरिक आणि पेन्शन",
    cat_youth: "तरुण आणि कौशल्य",
    cat_disability: "दिव्यांगांसाठी मदत",
    btn_adv_filters: "अधिक फिल्टर",
    passbook_title: "माझे पासबुक",
    passbook_sub: "जतन केलेल्या योजना आणि कागदपत्रांची यादी",
    passbook_family_btn: "कुटुंबासाठी तपासा",
    passbook_print_btn: "यादी प्रिंट करा",
    passbook_saved_heading: "जतन केलेल्या योजना",
    passbook_docs_heading: "एकत्रित कागदपत्र यादी"
  },
  bn: {
    portal_sub: "সরকারি প্রকল্প গাইড",
    nav_home: "হোম",
    nav_browse: "সব প্রকল্প",
    nav_eligibility: "আমি কি পাব?",
    nav_about: "আমাদের সম্পর্কে",
    nav_scam: "প্রতারণা থেকে বাঁচুন",
    nav_passbook: "পাসবুক",
    hero_badge: "সরকারি প্রকল্প গাইড • সহজ ভাষায়",
    hero_title_1: "আপনার ও পরিবারের জন্য",
    hero_title_2: "সঠিক সরকারি প্রকল্প",
    hero_title_3: "সহজ ভাষায় খুঁজুন",
    hero_sub: "চাষ, চিকিৎসা, পড়াশোনা ও চাকরির সরকারি প্রকল্পের সঠিক তথ্য - কোনো ঝামেলা ছাড়াই।",
    search_placeholder: "প্রকল্পের নাম বা প্রয়োজন লিখুন...",
    search_btn: "খুঁজুন",
    popular_label: "জনপ্রিয় খোঁজ:",
    stat_active_schemes: "চলমান প্রকল্প",
    stat_target_sectors: "প্রধান বিভাগ",
    stat_official_free: "বিনামূল্যে ও বিজ্ঞাপনমুক্ত",
    stat_ai_fraud: "সরাসরি .gov.in লিঙ্ক",
    sec_category_directory: "প্রকল্পের ধরন",
    sec_schemes_title: "প্রয়োজন অনুযায়ী প্রকল্প খুঁজুন",
    cat_all: "সব দেখুন",
    cat_agri: "কৃষি ও কৃষক",
    cat_health: "চিকিৎসা ও স্বাস্থ্য",
    cat_edu: "শিক্ষা ও বৃত্তি",
    cat_housing: "বাড়ি ও আবাস",
    cat_employment: "কাজ ও চাকরি",
    cat_women: "মহিলা ও শিশু",
    cat_financial: "ঋণ ও আর্থিক সাহায্য",
    cat_elderly: "বয়স্ক ও পেনশন",
    cat_youth: "যুব ও দক্ষতা",
    cat_disability: "প্রতিবন্ধী সহায়তা",
    btn_adv_filters: "আরও ফিল্টার",
    passbook_title: "আমার পাসবুক",
    passbook_sub: "সংরক্ষিত প্রকল্প ও নথির তালিকা",
    passbook_family_btn: "পরিবারের যোগ্যতা যাচাই",
    passbook_print_btn: "তালিকা প্রিন্ট করুন",
    passbook_saved_heading: "সংরক্ষিত প্রকল্প",
    passbook_docs_heading: "প্রয়োজনীয় নথির তালিকা"
  },
  ta: {
    portal_sub: "அரசு திட்ட வழிகாட்டி",
    nav_home: "முகப்பு",
    nav_browse: "அனைத்து திட்டங்கள்",
    nav_eligibility: "எனக்கு கிடைக்குமா?",
    nav_about: "எங்களை பற்றி",
    nav_scam: "மோசடி சரிபார்ப்பு",
    nav_passbook: "பாஸ்புக்",
    hero_badge: "அரசு திட்ட வழிகாட்டி • எளிய மொழியில்",
    hero_title_1: "உங்கள் குடும்பத்திற்கு",
    hero_title_2: "சரியான அரசு திட்டம்",
    hero_title_3: "எளிய வார்த்தைகளில் கண்டறியுங்கள்",
    hero_sub: "விவசாயம், மருத்துவம், கல்வி மற்றும் வேலைவாய்ப்பு திட்டங்களின் தெளிவான தகவல்கள்.",
    search_placeholder: "திட்டத்தின் பெயர் அல்லது தேவையை எழுதுங்கள்...",
    search_btn: "தேடு",
    popular_label: "பிரபலமான தேடல்கள்:",
    stat_active_schemes: "செயல்பாட்டில் உள்ள திட்டங்கள்",
    stat_target_sectors: "முக்கிய துறைகள்",
    stat_official_free: "இலவசம் • விளம்பரமில்லாது",
    stat_ai_fraud: "நேரடி .gov.in இணைப்பு",
    sec_category_directory: "திட்ட வகைகள்",
    sec_schemes_title: "தேவைக்கேற்ப திட்டங்களை தேடுங்கள்",
    cat_all: "அனைத்தும்",
    cat_agri: "விவசாயம்",
    cat_health: "மருத்துவம்",
    cat_edu: "கல்வி மற்றும் உதவித்தொகை",
    cat_housing: "வீடு மற்றும் குடியிருப்பு",
    cat_employment: "வேலைவாய்ப்பு",
    cat_women: "பெண்கள் மற்றும் குழந்தைகள்",
    cat_financial: "கடன் மற்றும் நிதி உதவி",
    cat_elderly: "முதியோர் மற்றும் ஓய்வூதியம்",
    cat_youth: "இளைஞர் திறன்",
    cat_disability: "மாற்றுத்திறனாளி உதவி",
    btn_adv_filters: "மேலும் வடிகட்டி",
    passbook_title: "எனது பாஸ்புக்",
    passbook_sub: "சேமித்த திட்டங்கள் & ஆவண பட்டியல்",
    passbook_family_btn: "குடும்ப தகுதி சரிபார்ப்பு",
    passbook_print_btn: "பட்டியலை அச்சிடு",
    passbook_saved_heading: "சேமித்த திட்டங்கள்",
    passbook_docs_heading: "தேவையான ஆவணங்கள்"
  },
  te: {
    portal_sub: "ప్రభుత్వ పథకాల మార్గదర్శి",
    nav_home: "హోమ్",
    nav_browse: "అన్ని పథకాలు",
    nav_eligibility: "నాకు వస్తుందా?",
    nav_about: "మా గురించి",
    nav_scam: "మోసాల నుండి రక్షణ",
    nav_passbook: "పాస్‌బుక్",
    hero_badge: "ప్రభుత్వ పథకాల మార్గదర్శి • సులభ భాషలో",
    hero_title_1: "మీ కుటుంబం కోసం",
    hero_title_2: "సరైన ప్రభుత్వ పథకం",
    hero_title_3: "సులభమైన మాటల్లో కనుగొనండి",
    hero_sub: "వ్యవసాయం, ఆరోగ్యం, విద్య మరియు ఉద్యోగ పథకాల స్పష్టమైన సమాచారం.",
    search_placeholder: "పథకం పేరు లేదా మీ అవసరం రాయండి...",
    search_btn: "వెతకండి",
    popular_label: "ప్రసిద్ధ శోధనలు:",
    stat_active_schemes: "అమల్లో ఉన్న పథకాలు",
    stat_target_sectors: "ప్రధాన రంగాలు",
    stat_official_free: "ఉచితం • ప్రకటనలు లేవు",
    stat_ai_fraud: "నేరుగా .gov.in లింక్‌లు",
    sec_category_directory: "పథకాల రకాలు",
    sec_schemes_title: "అవసరం ప్రకారం పథకాలు చూడండి",
    cat_all: "అన్నీ చూడండి",
    cat_agri: "వ్యవసాయం",
    cat_health: "ఆరోగ్యం & ఆసుపత్రి",
    cat_edu: "విద్య & స్కాలర్‌షిప్",
    cat_housing: "ఇల్లు & ఆవాసం",
    cat_employment: "పని & ఉద్యోగం",
    cat_women: "మహిళలు & పిల్లలు",
    cat_financial: "రుణాలు & ఆర్థిక సహాయం",
    cat_elderly: "వృద్ధులు & పెన్షన్",
    cat_youth: "యువత & నైపుణ్యం",
    cat_disability: "దివ్యాంగుల సహాయం",
    btn_adv_filters: "మరిన్ని ఫిల్టర్లు",
    passbook_title: "నా పాస్‌బుక్",
    passbook_sub: "సేవ్ చేసిన పథకాలు & పత్రాల జాబితా",
    passbook_family_btn: "కుటుంబ అర్హత తనిఖీ",
    passbook_print_btn: "జాబితా ప్రింట్ చేయండి",
    passbook_saved_heading: "సేవ్ చేసిన పథకాలు",
    passbook_docs_heading: "అవసరమైన పత్రాలు"
  },
  gu: {
    portal_sub: "સરકારી યોજના માર્ગદર્શક",
    nav_home: "હોમ",
    nav_browse: "બધી યોજનાઓ",
    nav_eligibility: "મને મળશે?",
    nav_about: "અમારા વિશે",
    nav_scam: "છેતરપિંડીથી બચો",
    nav_passbook: "પાસબુક",
    hero_badge: "સરકારી યોજના માર્ગદર્શક • સરળ ભાષામાં",
    hero_title_1: "તમારા અને પરિવાર માટે",
    hero_title_2: "યોગ્ય સરકારી યોજના",
    hero_title_3: "સરળ શબ્દોમાં શોધો",
    hero_sub: "ખેતી, સારવાર, શિક્ષણ અને નોકરીની સરકારી યોજનાઓની સાચી માહિતી.",
    search_placeholder: "યોજનાનું નામ અથવા તમારી જરૂરિયાત લખો...",
    search_btn: "શોધો",
    popular_label: "લોકપ્રિય શોધ:",
    stat_active_schemes: "ચાલુ યોજનાઓ",
    stat_target_sectors: "મુખ્ય વિભાગો",
    stat_official_free: "મફત અને જાહેરાત વગર",
    stat_ai_fraud: "સીધી .gov.in લિંક",
    sec_category_directory: "યોજનાના પ્રકારો",
    sec_schemes_title: "જરૂરિયાત મુજબ યોજનાઓ શોધો",
    cat_all: "બધી જુઓ",
    cat_agri: "ખેતી અને ખેડૂત",
    cat_health: "સારવાર અને આરોગ્ય",
    cat_edu: "શિક્ષણ અને શિષ્યવૃત્તિ",
    cat_housing: "ઘર અને આવાસ",
    cat_employment: "કામ અને નોકરી",
    cat_women: "મહિલા અને બાળકો",
    cat_financial: "લોન અને નાણાકીય મદદ",
    cat_elderly: "વડીલો અને પેન્શન",
    cat_youth: "યુવાનો અને કૌશલ્ય",
    cat_disability: "દિવ્યાંગ સહાય",
    btn_adv_filters: "વધુ ફિલ્ટર",
    passbook_title: "મારી પાસબુક",
    passbook_sub: "સાચવેલી યોજનાઓ અને દસ્તાવેજ યાદી",
    passbook_family_btn: "પરિવાર માટે તપાસો",
    passbook_print_btn: "યાદી પ્રિન્ટ કરો",
    passbook_saved_heading: "સાચવેલી યોજનાઓ",
    passbook_docs_heading: "જરૂરી દસ્તાવેજો"
  },
  kn: {
    portal_sub: "ಸರ್ಕಾರಿ ಯೋಜನೆ ಮಾರ್ಗದರ್ಶಿ",
    nav_home: "ಹೋಮ್",
    nav_browse: "ಎಲ್ಲಾ ಯೋಜನೆಗಳು",
    nav_eligibility: "ನನಗೆ ಸಿಗುತ್ತದೆಯೇ?",
    nav_about: "ನಮ್ಮ ಬಗ್ಗೆ",
    nav_scam: "ವಂಚನೆ ತಪ್ಪಿಸಿ",
    nav_passbook: "ಪಾಸ್‌ಬುಕ್",
    hero_badge: "ಸರ್ಕಾರಿ ಯೋಜನೆ ಮಾರ್ಗದರ್ಶಿ • ಸರಳ ಭಾಷೆಯಲ್ಲಿ",
    hero_title_1: "ನಿಮ್ಮ ಮತ್ತು ಕುಟುಂಬಕ್ಕಾಗಿ",
    hero_title_2: "ಸರಿಯಾದ ಸರ್ಕಾರಿ ಯೋಜನೆ",
    hero_title_3: "ಸರಳ ಪದಗಳಲ್ಲಿ ಹುಡುಕಿ",
    hero_sub: "ಕೃಷಿ, ಆರೋಗ್ಯ, ಶಿಕ್ಷಣ ಮತ್ತು ಉದ್ಯೋಗ ಯೋಜನೆಗಳ ಸ್ಪಷ್ಟ ಮಾಹಿತಿ.",
    search_placeholder: "ಯೋಜನೆಯ ಹೆಸರು ಅಥವಾ ಅಗತ್ಯ ಬರೆಯಿರಿ...",
    search_btn: "ಹುಡುಕಿ",
    popular_label: "ಜನಪ್ರಿಯ ಹುಡುಕಾಟಗಳು:",
    stat_active_schemes: "ಚಾಲ್ತಿಯಲ್ಲಿರುವ ಯೋಜನೆಗಳು",
    stat_target_sectors: "ಪ್ರಮುಖ ವಿಭಾಗಗಳು",
    stat_official_free: "ಉಚಿತ • ಜಾಹೀರಾತು ಇಲ್ಲ",
    stat_ai_fraud: "ನೇರ .gov.in ಲಿಂಕ್‌ಗಳು",
    sec_category_directory: "ಯೋಜನೆಗಳ ವಿಧಗಳು",
    sec_schemes_title: "ಅಗತ್ಯಕ್ಕೆ ತಕ್ಕಂತೆ ಯೋಜನೆಗಳನ್ನು ಹುಡುಕಿ",
    cat_all: "ಎಲ್ಲಾ ನೋಡಿ",
    cat_agri: "ಕೃಷಿ ಮತ್ತು ರೈತರು",
    cat_health: "ಚಿಕಿತ್ಸೆ ಮತ್ತು ಆರೋಗ್ಯ",
    cat_edu: "ಶಿಕ್ಷಣ ಮತ್ತು ವಿದ್ಯಾರ್ಥಿವೇತನ",
    cat_housing: "ಮನೆ ಮತ್ತು ವಸತಿ",
    cat_employment: "ಕೆಲಸ ಮತ್ತು ಉದ್ಯೋಗ",
    cat_women: "ಮಹಿಳೆಯರು ಮತ್ತು ಮಕ್ಕಳು",
    cat_financial: "ಸಾಲ ಮತ್ತು ಆರ್ಥಿಕ ನೆರವು",
    cat_elderly: "ಹಿರಿಯ ನಾಗರಿಕರು ಮತ್ತು ಪಿಂಚಣಿ",
    cat_youth: "ಯುವಜನ ಮತ್ತು ಕೌಶಲ್ಯ",
    cat_disability: "ದಿವ್ಯಾಂಗ ನೆರವು",
    btn_adv_filters: "ಹೆಚ್ಚಿನ ಫಿಲ್ಟರ್",
    passbook_title: "ನನ್ನ ಪಾಸ್‌ಬುಕ್",
    passbook_sub: "ಉಳಿಸಿದ ಯೋಜನೆಗಳು & ದಾಖಲೆಗಳ ಪಟ್ಟಿ",
    passbook_family_btn: "ಕುಟುಂಬದ ಅರ್ಹತೆ ಪರಿಶೀಲಿಸಿ",
    passbook_print_btn: "ಪಟ್ಟಿ ಪ್ರಿಂಟ್ ಮಾಡಿ",
    passbook_saved_heading: "ಉಳಿಸಿದ ಯೋಜನೆಗಳು",
    passbook_docs_heading: "ಬೇಕಾದ ದಾಖಲೆಗಳು"
  }
};

let currentLang = 'en';

function getStoredLanguage() {
  try {
    return localStorage.getItem('saral_language') || 'en';
  } catch (e) {
    return 'en';
  }
}

function t(key, fallback = '') {
  const lang = currentLang || 'en';
  if (I18N_TRANSLATIONS[lang] && I18N_TRANSLATIONS[lang][key]) {
    return I18N_TRANSLATIONS[lang][key];
  }
  if (I18N_TRANSLATIONS.en && I18N_TRANSLATIONS.en[key]) {
    return I18N_TRANSLATIONS.en[key];
  }
  return fallback || key;
}

const SUPPORTED_SITE_LANGS = ['en', 'hi', 'mr', 'bn', 'ta', 'te', 'gu', 'kn'];
const SITE_TO_CHAT_LANG = {
  en: 'English', hi: 'Hindi', mr: 'Marathi', bn: 'Bengali',
  ta: 'Tamil', te: 'Telugu', gu: 'Gujarati', kn: 'Kannada'
};

const BETA_LANG_NOTICES = {
  mr: 'बीटा आवृत्ती: मराठी अनुवाद सुरू आहे. काही योजनांची माहिती अजून इंग्रजीत दिसू शकते.',
  bn: 'বিটা সংস্করণ: বাংলা অনুবাদের কাজ চলছে। কিছু প্রকল্পের তথ্য এখনও ইংরেজিতে দেখা যেতে পারে।',
  ta: 'பீட்டா பதிப்பு: தமிழ் மொழிபெயர்ப்பு நடந்து வருகிறது. சில திட்ட விவரங்கள் ஆங்கிலத்தில் இருக்கலாம்.',
  te: 'బీటా వెర్షన్: తెలుగు అనువాదం కొనసాగుతోంది. కొన్ని పథకాల వివరాలు ఇంకా ఆంగ్లంలో కనిపించవచ్చు.',
  gu: 'બીટા આવૃત્તિ: ગુજરાતી અનુવાદનું કામ ચાલુ છે. કેટલીક યોજનાઓની માહિતી હજુ અંગ્રેજીમાં દેખાઈ શકે છે.',
  kn: 'ಬೀಟಾ ಆವೃತ್ತಿ: ಕನ್ನಡ ಅನುವಾದ ಪ್ರಗತಿಯಲ್ಲಿದೆ. ಕೆಲವು ಯೋಜನೆಗಳ ವಿವರಗಳು ಇನ್ನೂ ಇಂಗ್ಲಿಷ್‌ನಲ್ಲಿರಬಹುದು.'
};

function updateLangBetaBanner(lang) {
  const banner = document.getElementById('langBetaBanner');
  const textEl = document.getElementById('langBetaText');
  if (!banner || !textEl) return;
  if (BETA_LANG_NOTICES[lang]) {
    textEl.textContent = BETA_LANG_NOTICES[lang];
    banner.style.display = 'block';
  } else {
    banner.style.display = 'none';
  }
}

function setLanguage(lang) {
  if (!SUPPORTED_SITE_LANGS.includes(lang)) lang = 'en';
  currentLang = lang;
  try {
    localStorage.setItem('saral_language', lang);
    // Sync chatbot preferred reply language when user changes the main site language
    localStorage.setItem('saral_chat_lang', SITE_TO_CHAT_LANG[lang] || 'auto');
  } catch (e) {}

  document.documentElement.setAttribute('lang', lang);
  updateLangBetaBanner(lang);

  const siteSel = document.getElementById('siteLangSelect');
  if (siteSel && siteSel.value !== lang) siteSel.value = lang;
  const chatSel = document.getElementById('chatLangSelect');
  if (chatSel) chatSel.value = SITE_TO_CHAT_LANG[lang] || 'auto';

  // Update text for all elements with data-i18n (graceful fallback to English)
  const translatableElements = document.querySelectorAll('[data-i18n]');
  translatableElements.forEach((el) => {
    const key = el.getAttribute('data-i18n');
    const val = (I18N_TRANSLATIONS[lang] && I18N_TRANSLATIONS[lang][key])
      || (I18N_TRANSLATIONS.en && I18N_TRANSLATIONS.en[key]);
    if (val) {
      if (val.includes('<') && val.includes('>')) {
        el.innerHTML = val;
      } else {
        el.textContent = val;
      }
    }
  });

  // Update placeholders
  const placeholderElements = document.querySelectorAll('[data-i18n-placeholder]');
  placeholderElements.forEach((el) => {
    const key = el.getAttribute('data-i18n-placeholder');
    const val = (I18N_TRANSLATIONS[lang] && I18N_TRANSLATIONS[lang][key])
      || (I18N_TRANSLATIONS.en && I18N_TRANSLATIONS.en[key]);
    if (val) {
      el.setAttribute('placeholder', val);
    }
  });

  // Update titles/tooltips
  const titleElements = document.querySelectorAll('[data-i18n-title]');
  titleElements.forEach((el) => {
    const key = el.getAttribute('data-i18n-title');
    const val = (I18N_TRANSLATIONS[lang] && I18N_TRANSLATIONS[lang][key])
      || (I18N_TRANSLATIONS.en && I18N_TRANSLATIONS.en[key]);
    if (val) {
      el.setAttribute('title', val);
    }
  });

  // Update the language toggle button label
  const langToggleBtn = document.getElementById('langToggleText');
  if (langToggleBtn) {
    langToggleBtn.textContent = lang === 'en' ? 'हिन्दी' : 'English';
  }

  // Update recognition language if speech recognition is active
  if (typeof window !== 'undefined' && window.recognition) {
    window.recognition.lang = lang === 'hi' ? 'hi-IN' : 'en-IN';
  }

  // Update search placeholder immediately
  if (typeof updateSearchPlaceholder === 'function') {
    updateSearchPlaceholder();
  }

  // Trigger event for dynamic components (cards, filters, passbook)
  window.dispatchEvent(new CustomEvent('saralLanguageChange', { detail: { lang } }));
}

function toggleLanguage() {
  const newLang = currentLang === 'en' ? 'hi' : 'en';
  setLanguage(newLang);
}

// Auto-initialize on DOM ready
document.addEventListener('DOMContentLoaded', () => {
  const initialLang = getStoredLanguage();
  setLanguage(initialLang);
});
