"""Contenu éditorial initial (modifiable ensuite depuis /admin).

Aucune donnée inventée : pas de tarif, pas de date d'ouverture, pas d'adresse précise,
pas de témoignage, pas de certification, pas d'inscrit.
"""

DEFAULT_SETTINGS = {
    # Identité et coordonnées
    "club_name": "Young Engineers",
    "email": "youngengineers.gabes@gmail.com",
    "phone": "+216 25 676 360",
    "location_ar": "دوار سيدي بوليبابة، بجانب البنك، قابس",
    "location_fr": "Rond-point Sidi Bou Lbaba, à côté de la banque, Gabès",
    "location_en": "Sidi Bou Lbaba roundabout, next to the bank, Gabès",
    # WhatsApp : chiffres seulement, avec l'indicatif du pays (216 = Tunisie)
    "whatsapp": "21625676360",
    # Lien « Voir sur la carte » (modifiable : collez le lien Google Maps exact du club)
    "map_url": "https://www.google.com/maps/search/?api=1&query=Rond-point+Sidi+Bou+Lbaba+Gab%C3%A8s+Tunisie",
    "logo_file": "",
    # Notifications : adresse qui reçoit un e-mail à chaque inscription (vide = pas de notification)
    "notify_email": "",
    # Tarif mensuel par défaut en millimes (50 DT = 50000) ; modifiable dans Membres
    "monthly_fee_millimes": "50000",
    # Réseaux sociaux (vides = non affichés)
    "social_facebook": "",
    "social_instagram": "",
    "social_youtube": "",
    "social_tiktok": "",
    "social_linkedin": "",
    # Section principale
    "hero_title_ar": "طفلك يبني روبوتًا حقيقيًا!",
    "hero_title_fr": "Votre enfant construit un vrai robot !",
    "hero_title_en": "Your child builds a real robot!",
    "hero_subtitle_ar": "روبوتيك وأساسيات البرمجة بطريقة ممتعة: مشاريع حقيقية مع Arduino والمستشعرات والمكوّنات الإلكترونية.",
    "hero_subtitle_fr": "Robotique et bases du code, en s'amusant : de vrais projets avec Arduino, capteurs et composants électroniques.",
    "hero_subtitle_en": "Robotics and coding basics, the fun way: real projects with Arduino, sensors and electronic components.",
    "hero_cta_primary_ar": "سجّل الآن",
    "hero_cta_primary_fr": "Inscrivez-vous maintenant",
    "hero_cta_primary_en": "Register now",
    "hero_cta_secondary_ar": "شاهد المجموعات",
    "hero_cta_secondary_fr": "Voir les groupes",
    "hero_cta_secondary_en": "See the groups",
    # Présentation
    "about_title_ar": "نادٍ مفتوح للشباب المولعين بالتكنولوجيا",
    "about_title_fr": "Un club ouvert aux jeunes passionnés de technologie",
    "about_title_en": "A club open to young technology fans",
    "about_text_ar": "Young Engineers نادٍ للروبوتيك والبرمجة في قابس للأطفال والشباب من 7 إلى 17 سنة. نتعلّم بالممارسة: نبني، نجرّب، نصلح، ونبدأ من جديد.",
    "about_text_fr": "Young Engineers est un club de robotique et de programmation à Gabès pour les enfants et jeunes de 7 à 17 ans. On apprend en pratiquant : on construit, on teste, on répare, et on recommence.",
    "about_text_en": "Young Engineers is a robotics and coding club in Gabès for children and teens aged 7 to 17. We learn by doing: build, test, fix, and go again.",
    # Pages légales
    "data_retention_months": "12",
    "legal_extra_ar": "",
    "legal_extra_fr": "",
    "legal_extra_en": "",
}

DEFAULT_ACTIVITIES = [
    {
        "icon": "robot",
        "title_ar": "الروبوتيك", "title_fr": "Robotique", "title_en": "Robotics",
        "description_ar": "اكتشاف الروبوتات ومكوّناتها وكيفية عملها.",
        "description_fr": "Découvrir les robots et leurs composants.",
        "description_en": "Discover robots and the components they are made of.",
    },
    {
        "icon": "code",
        "title_ar": "البرمجة", "title_fr": "Programmation", "title_en": "Programming",
        "description_ar": "تعلّم كتابة الأكواد وتطوير التفكير المنطقي والبرمجي.",
        "description_fr": "Apprendre à écrire du code et développer une logique informatique.",
        "description_en": "Learn to write code and build computational thinking.",
    },
    {
        "icon": "chip",
        "title_ar": "الإلكترونيات", "title_fr": "Électronique", "title_en": "Electronics",
        "description_ar": "التعرّف على الدارات والمستشعرات والمكوّنات الإلكترونية.",
        "description_fr": "Découvrir les circuits, les capteurs et les composants.",
        "description_en": "Explore circuits, sensors and electronic components.",
    },
    {
        "icon": "wrench",
        "title_ar": "المشاريع التطبيقية", "title_fr": "Projets pratiques", "title_en": "Hands-on projects",
        "description_ar": "تصميم وإنجاز مشاريع تكنولوجية تطبيقية.",
        "description_fr": "Concevoir et réaliser des projets technologiques.",
        "description_en": "Design and build technology projects.",
    },
    {
        "icon": "bulb",
        "title_ar": "الابتكار", "title_fr": "Innovation", "title_en": "Innovation",
        "description_ar": "تحويل فكرة إلى نموذج أولي.",
        "description_fr": "Transformer une idée en prototype.",
        "description_en": "Turn an idea into a prototype.",
    },
]

DEFAULT_FAQS = [
    {
        "question_ar": "لمن يتوجّه النادي؟",
        "question_fr": "À qui s'adresse le club ?",
        "question_en": "Who is the club for?",
        "answer_ar": "يتوجّه نادي Young Engineers إلى الأطفال والشباب من 7 إلى 17 سنة الراغبين في اكتشاف التكنولوجيا والتعلّم بالممارسة وتنمية إبداعهم.",
        "answer_fr": "Young Engineers s'adresse aux enfants et jeunes de 7 à 17 ans qui souhaitent découvrir la technologie, apprendre en pratiquant et développer leur créativité.",
        "answer_en": "Young Engineers is for children and teens aged 7 to 17 who want to discover technology, learn by doing and grow their creativity.",
    },
    {
        "question_ar": "ما هو السن المطلوب؟",
        "question_fr": "Quel âge faut-il avoir ?",
        "question_en": "What age do you need to be?",
        "answer_ar": "يستقبل النادي من 7 إلى 17 سنة، في مجموعتين: 7–11 سنة (الأحد من 15:00 إلى 17:00) و12–17 سنة (الأحد من 09:00 إلى 12:00).",
        "answer_fr": "Le club accueille de 7 à 17 ans, en deux groupes : 7–11 ans (dimanche 15h00–17h00) et 12–17 ans (dimanche 9h00–12h00).",
        "answer_en": "The club welcomes ages 7 to 17, in two groups: 7–11 (Sundays 3:00–5:00 pm) and 12–17 (Sundays 9:00 am–12:00 pm).",
    },
    {
        "question_ar": "هل يجب أن أعرف البرمجة مسبقًا؟",
        "question_fr": "Faut-il déjà connaître la programmation ?",
        "question_en": "Do I need to know programming already?",
        "answer_ar": "لا. نبدأ بالأساسيات: الروبوتيك وأساسيات البرمجة، والمبتدئون مرحَّب بهم.",
        "answer_fr": "Non. On commence par les bases : robotique et bases du code. Les débutants sont les bienvenus.",
        "answer_en": "No. We start with the basics: robotics and coding basics. Beginners are welcome.",
    },
    {
        "question_ar": "أين يوجد النادي؟",
        "question_fr": "Où se trouve le club ?",
        "question_en": "Where is the club located?",
        "answer_ar": "دوار سيدي بوليبابة، بجانب البنك، قابس.",
        "answer_fr": "Rond-point Sidi Bou Lbaba, à côté de la banque, à Gabès.",
        "answer_en": "Sidi Bou Lbaba roundabout, next to the bank, in Gabès.",
    },
    {
        "question_ar": "كيف أسجّل طفلي؟",
        "question_fr": "Comment inscrire mon enfant ?",
        "question_en": "How do I register my child?",
        "answer_ar": "اضغط على «سجّل الآن» واملأ الاسم والسن ورقم هاتفك. سنتّصل بك لتأكيد التسجيل.",
        "answer_fr": "Appuyez sur « Inscrivez-vous maintenant » et indiquez le prénom, l'âge et votre téléphone. Nous vous appelons pour confirmer l'inscription.",
        "answer_en": "Tap “Register now” and enter your child's name, age and your phone number. We will call you to confirm the registration.",
    },
    {
        "question_ar": "كيف أطلب معلومات إضافية؟",
        "question_fr": "Comment demander des informations ?",
        "question_en": "How can I ask for information?",
        "answer_ar": "راسلونا على واتساب أو اتصلوا بنا على الرقم +216 25 676 360، أو على youngengineers.gabes@gmail.com.",
        "answer_fr": "Écrivez-nous sur WhatsApp ou appelez-nous au +216 25 676 360, ou par email à youngengineers.gabes@gmail.com.",
        "answer_en": "Message us on WhatsApp or call +216 25 676 360, or email youngengineers.gabes@gmail.com.",
    },
]
