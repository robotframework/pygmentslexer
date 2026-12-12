"""
    pygments.lexers._robotframework_builtins
    ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

    Section headers, settings and BDD prefixes of Robot Framework's
    languages.

    The data comes from Robot Framework's built-in translations, the
    ``Language`` subclasses in ``robot.conf.languages``, including English.
    Robot Framework is licensed under the Apache License, Version 2.0; the
    Robot Framework Foundation, which holds its rights, contributes these
    names and translations under this module's license. The data has no
    code. The version it was generated from is ``ROBOT_FRAMEWORK_VERSION``.

    Do not edit the data by hand. Run with `python -I` to regenerate it from
    the installed Robot Framework.

    ``LANGUAGES`` maps language codes to language names. ``HEADERS`` and
    ``SETTINGS`` map language codes to the names a language has for section
    headers and settings, keyed by the RF token type Robot Framework gives
    them (``'SETTING HEADER'``, ``'SUITE SETUP'``, ...). Task settings have
    the types of the test settings, as in Robot Framework. Current names
    come before deprecated ones, which are still accepted. Where a language
    uses one name for several settings, the name is listed only under the
    setting Robot Framework resolves it to. English also has the setting
    names Robot Framework accepts in every language but does not translate,
    such as ``Force Tags``. ``BDD_PREFIXES`` maps language codes to the
    prefixes of Given/When/Then style keywords.

    :copyright: Copyright 2012-2015 Nokia Networks and 2016- Robot
        Framework Foundation, see LICENSE.txt.
    :license: BSD, see LICENSE.txt for details.
"""

ROBOT_FRAMEWORK_VERSION = '7.5.1'

LANGUAGES: dict[str, str] = {
    'ar': 'Arabic',
    'bg': 'Bulgarian',
    'bs': 'Bosnian',
    'cs': 'Czech',
    'de': 'German',
    'en': 'English',
    'es': 'Spanish',
    'fi': 'Finnish',
    'fr': 'French',
    'hi': 'Hindi',
    'it': 'Italian',
    'ja': 'Japanese',
    'ko': 'Korean',
    'nl': 'Dutch',
    'pl': 'Polish',
    'pt': 'Portuguese',
    'pt-BR': 'Brazilian Portuguese',
    'ro': 'Romanian',
    'ru': 'Russian',
    'sv': 'Swedish',
    'th': 'Thai',
    'tr': 'Turkish',
    'uk': 'Ukrainian',
    'vi': 'Vietnamese',
    'zh-CN': 'Chinese Simplified',
    'zh-TW': 'Chinese Traditional',
}

HEADERS: dict[str, dict[str, tuple[str, ...]]] = {
    'ar': {
        'COMMENT HEADER': ('التعليقات',),
        'KEYWORD HEADER': ('الأوامر',),
        'SETTING HEADER': ('الإعدادات',),
        'TASK HEADER': ('المهام',),
        'TESTCASE HEADER': ('وضعيات الاختبار',),
        'VARIABLE HEADER': ('المتغيرات',),
    },
    'bg': {
        'COMMENT HEADER': ('Коментари',),
        'KEYWORD HEADER': ('Ключови думи',),
        'SETTING HEADER': ('Настройки',),
        'TASK HEADER': ('Задачи',),
        'TESTCASE HEADER': ('Тестови случаи',),
        'VARIABLE HEADER': ('Променливи',),
    },
    'bs': {
        'COMMENT HEADER': ('Komentari',),
        'KEYWORD HEADER': ('Keywords',),
        'SETTING HEADER': ('Postavke',),
        'TASK HEADER': ('Taskovi',),
        'TESTCASE HEADER': ('Test Cases',),
        'VARIABLE HEADER': ('Varijable',),
    },
    'cs': {
        'COMMENT HEADER': ('Komentáře',),
        'KEYWORD HEADER': ('Klíčová slova',),
        'SETTING HEADER': ('Nastavení',),
        'TASK HEADER': ('Úlohy',),
        'TESTCASE HEADER': ('Testovací případy',),
        'VARIABLE HEADER': ('Proměnné',),
    },
    'de': {
        'COMMENT HEADER': ('Kommentare',),
        'KEYWORD HEADER': ('Schlüsselwörter',),
        'SETTING HEADER': ('Einstellungen',),
        'TASK HEADER': ('Aufgaben',),
        'TESTCASE HEADER': ('Testfälle',),
        'VARIABLE HEADER': ('Variablen',),
    },
    'en': {
        'COMMENT HEADER': ('Comments',),
        'KEYWORD HEADER': ('Keywords',),
        'SETTING HEADER': ('Settings',),
        'TASK HEADER': ('Tasks',),
        'TESTCASE HEADER': ('Test Cases',),
        'VARIABLE HEADER': ('Variables',),
    },
    'es': {
        'COMMENT HEADER': ('Comentarios',),
        'KEYWORD HEADER': ('Palabras clave',),
        'SETTING HEADER': ('Configuraciones',),
        'TASK HEADER': ('Tareas',),
        'TESTCASE HEADER': ('Casos de prueba',),
        'VARIABLE HEADER': ('Variables',),
    },
    'fi': {
        'COMMENT HEADER': ('Kommentit',),
        'KEYWORD HEADER': ('Avainsanat',),
        'SETTING HEADER': ('Asetukset',),
        'TASK HEADER': ('Tehtävät',),
        'TESTCASE HEADER': ('Testit',),
        'VARIABLE HEADER': ('Muuttujat',),
    },
    'fr': {
        'COMMENT HEADER': ('Commentaires',),
        'KEYWORD HEADER': ('Mots-clés',),
        'SETTING HEADER': ('Paramètres',),
        'TASK HEADER': ('Tâches',),
        'TESTCASE HEADER': ('Cas de test', 'Unités de test'),
        'VARIABLE HEADER': ('Variables',),
    },
    'hi': {
        'COMMENT HEADER': ('टिप्पणी',),
        'KEYWORD HEADER': ('कुंजीशब्द',),
        'SETTING HEADER': ('स्थापना',),
        'TASK HEADER': ('कार्य प्रवेशिका',),
        'TESTCASE HEADER': ('नियत कार्य प्रवेशिका',),
        'VARIABLE HEADER': ('चर',),
    },
    'it': {
        'COMMENT HEADER': ('Commenti',),
        'KEYWORD HEADER': ('Parole Chiave',),
        'SETTING HEADER': ('Impostazioni',),
        'TASK HEADER': ('Attività',),
        'TESTCASE HEADER': ('Casi Di Test',),
        'VARIABLE HEADER': ('Variabili',),
    },
    'ja': {
        'COMMENT HEADER': ('コメント',),
        'KEYWORD HEADER': ('キーワード',),
        'SETTING HEADER': ('設定',),
        'TASK HEADER': ('タスク',),
        'TESTCASE HEADER': ('テスト ケース',),
        'VARIABLE HEADER': ('変数',),
    },
    'ko': {
        'COMMENT HEADER': ('의견',),
        'KEYWORD HEADER': ('키워드',),
        'SETTING HEADER': ('설정',),
        'TASK HEADER': ('작업',),
        'TESTCASE HEADER': ('테스트 사례',),
        'VARIABLE HEADER': ('변수',),
    },
    'nl': {
        'COMMENT HEADER': ('Opmerkingen',),
        'KEYWORD HEADER': ('Actiewoorden',),
        'SETTING HEADER': ('Instellingen',),
        'TASK HEADER': ('Taken',),
        'TESTCASE HEADER': ('Testgevallen',),
        'VARIABLE HEADER': ('Variabelen',),
    },
    'pl': {
        'COMMENT HEADER': ('Komentarze',),
        'KEYWORD HEADER': ('Słowa Kluczowe',),
        'SETTING HEADER': ('Ustawienia',),
        'TASK HEADER': ('Zadania',),
        'TESTCASE HEADER': ('Przypadki Testowe',),
        'VARIABLE HEADER': ('Zmienne',),
    },
    'pt': {
        'COMMENT HEADER': ('Comentários',),
        'KEYWORD HEADER': ('Palavras-Chave',),
        'SETTING HEADER': ('Definições',),
        'TASK HEADER': ('Tarefas',),
        'TESTCASE HEADER': ('Casos de Teste',),
        'VARIABLE HEADER': ('Variáveis',),
    },
    'pt-BR': {
        'COMMENT HEADER': ('Comentários',),
        'KEYWORD HEADER': ('Palavras-Chave',),
        'SETTING HEADER': ('Configurações',),
        'TASK HEADER': ('Tarefas',),
        'TESTCASE HEADER': ('Casos de Teste',),
        'VARIABLE HEADER': ('Variáveis',),
    },
    'ro': {
        'COMMENT HEADER': ('Comentarii',),
        'KEYWORD HEADER': ('Cuvinte Cheie',),
        'SETTING HEADER': ('Setari',),
        'TASK HEADER': ('Sarcini',),
        'TESTCASE HEADER': ('Cazuri De Test',),
        'VARIABLE HEADER': ('Variabile',),
    },
    'ru': {
        'COMMENT HEADER': ('Комментарии',),
        'KEYWORD HEADER': ('Ключевые слова',),
        'SETTING HEADER': ('Настройки',),
        'TASK HEADER': ('Задача',),
        'TESTCASE HEADER': ('Заголовки тестов',),
        'VARIABLE HEADER': ('Переменные',),
    },
    'sv': {
        'COMMENT HEADER': ('Kommentarer',),
        'KEYWORD HEADER': ('Nyckelord',),
        'SETTING HEADER': ('Inställningar',),
        'TASK HEADER': ('Taskar',),
        'TESTCASE HEADER': ('Testfall',),
        'VARIABLE HEADER': ('Variabler',),
    },
    'th': {
        'COMMENT HEADER': ('คำอธิบาย',),
        'KEYWORD HEADER': ('คำสั่งเพิ่มเติม',),
        'SETTING HEADER': ('การตั้งค่า',),
        'TASK HEADER': ('งาน',),
        'TESTCASE HEADER': ('การทดสอบ',),
        'VARIABLE HEADER': ('กำหนดตัวแปร',),
    },
    'tr': {
        'COMMENT HEADER': ('Yorumlar',),
        'KEYWORD HEADER': ('Anahtar Kelimeler',),
        'SETTING HEADER': ('Ayarlar',),
        'TASK HEADER': ('Görevler',),
        'TESTCASE HEADER': ('Test Durumları',),
        'VARIABLE HEADER': ('Değişkenler',),
    },
    'uk': {
        'COMMENT HEADER': ('Коментарів',),
        'KEYWORD HEADER': ('Ключових слова',),
        'SETTING HEADER': ('Налаштування',),
        'TASK HEADER': ('Завдань',),
        'TESTCASE HEADER': ('Тест-кейси',),
        'VARIABLE HEADER': ('Змінні',),
    },
    'vi': {
        'COMMENT HEADER': ('Các chú thích',),
        'KEYWORD HEADER': ('Các từ khóa',),
        'SETTING HEADER': ('Cài Đặt',),
        'TASK HEADER': ('Các nghiệm vụ',),
        'TESTCASE HEADER': ('Các kịch bản kiểm thử',),
        'VARIABLE HEADER': ('Các biến số',),
    },
    'zh-CN': {
        'COMMENT HEADER': ('备注',),
        'KEYWORD HEADER': ('关键字',),
        'SETTING HEADER': ('设置',),
        'TASK HEADER': ('任务',),
        'TESTCASE HEADER': ('用例',),
        'VARIABLE HEADER': ('变量',),
    },
    'zh-TW': {
        'COMMENT HEADER': ('備註',),
        'KEYWORD HEADER': ('關鍵字',),
        'SETTING HEADER': ('設置',),
        'TASK HEADER': ('任務',),
        'TESTCASE HEADER': ('案例',),
        'VARIABLE HEADER': ('變量',),
    },
}

SETTINGS: dict[str, dict[str, tuple[str, ...]]] = {
    'ar': {
        'ARGUMENTS': ('المعطيات',),
        'DOCUMENTATION': ('التوثيق',),
        'KEYWORD TAGS': ('علامات الأوامر',),
        'LIBRARY': ('المكتبة',),
        'METADATA': ('البيانات الوصفية',),
        'RESOURCE': ('المورد',),
        'SETUP': ('إعداد',),
        'SUITE NAME': ('الاسم',),
        'SUITE SETUP': ('إعداد المجموعة',),
        'SUITE TEARDOWN': ('تفكيك المجموعة',),
        'TAGS': ('العلامات',),
        'TEARDOWN': ('تفكيك',),
        'TEMPLATE': ('قالب',),
        'TEST SETUP': ('تهيئة الاختبار', 'تهيئة المهمة'),
        'TEST TAGS': ('علامات الاختبار', 'علامات المهمة'),
        'TEST TEARDOWN': ('تفكيك الاختبار', 'تفكيك المهمة'),
        'TEST TEMPLATE': ('قالب الاختبار', 'قالب المهمة'),
        'TEST TIMEOUT': ('مهلة الاختبار', 'مهلة المهمة'),
        'TIMEOUT': ('المهلة الزمنية',),
        'VARIABLES': ('المتغيرات',),
    },
    'bg': {
        'ARGUMENTS': ('Аргументи',),
        'DOCUMENTATION': ('Документация',),
        'KEYWORD TAGS': ('Етикети за ключови думи',),
        'LIBRARY': ('Библиотека',),
        'METADATA': ('Метаданни',),
        'RESOURCE': ('Ресурс',),
        'SETUP': ('Първоначални настройки',),
        'SUITE SETUP': ('Първоначални настройки на комплекта',),
        'SUITE TEARDOWN': ('Приключване на комплекта',),
        'TAGS': ('Етикети',),
        'TEARDOWN': ('Приключване',),
        'TEMPLATE': ('Шаблон',),
        'TEST SETUP': ('Първоначални настройки на тестове', 'Първоначални настройки на задачи'),
        'TEST TAGS': ('Етикети за тестове', 'Етикети за задачи'),
        'TEST TEARDOWN': ('Приключване на тестове', 'Приключване на задачи'),
        'TEST TEMPLATE': ('Шаблон за тестове', 'Шаблон за задачи'),
        'TEST TIMEOUT': ('Таймаут за тестове', 'Таймаут за задачи'),
        'TIMEOUT': ('Таймаут',),
        'VARIABLES': ('Променлива',),
    },
    'bs': {
        'ARGUMENTS': ('Argumenti',),
        'DOCUMENTATION': ('Dokumentacija',),
        'KEYWORD TAGS': ('Keyword Tagovi',),
        'LIBRARY': ('Biblioteka',),
        'METADATA': ('Metadata',),
        'RESOURCE': ('Resursi',),
        'SETUP': ('Postavke',),
        'SUITE SETUP': ('Suite Postavke',),
        'SUITE TEARDOWN': ('Suite Teardown',),
        'TAGS': ('Tagovi',),
        'TEARDOWN': ('Teardown',),
        'TEMPLATE': ('Template',),
        'TEST SETUP': ('Test Postavke', 'Task Postavke'),
        'TEST TAGS': ('Test Tagovi', 'Task Tagovi'),
        'TEST TEARDOWN': ('Test Teardown', 'Task Teardown'),
        'TEST TEMPLATE': ('Test Template', 'Task Template'),
        'TEST TIMEOUT': ('Test Timeout', 'Task Timeout'),
        'TIMEOUT': ('Timeout',),
        'VARIABLES': ('Varijable',),
    },
    'cs': {
        'ARGUMENTS': ('Argumenty',),
        'DOCUMENTATION': ('Dokumentace',),
        'KEYWORD TAGS': ('Štítky klíčových slov',),
        'LIBRARY': ('Knihovna',),
        'METADATA': ('Metadata',),
        'RESOURCE': ('Zdroj',),
        'SETUP': ('Příprava',),
        'SUITE NAME': ('Název',),
        'SUITE SETUP': ('Příprava sady',),
        'SUITE TEARDOWN': ('Ukončení sady',),
        'TAGS': ('Štítky',),
        'TEARDOWN': ('Ukončení',),
        'TEMPLATE': ('Šablona',),
        'TEST SETUP': ('Příprava testu', 'Příprava úlohy'),
        'TEST TAGS': ('Štítky testů', 'Štítky úloh'),
        'TEST TEARDOWN': ('Ukončení testu', 'Ukončení úlohy'),
        'TEST TEMPLATE': ('Šablona testu', 'Šablona úlohy'),
        'TEST TIMEOUT': ('Časový limit testu', 'Časový limit úlohy'),
        'TIMEOUT': ('Časový limit',),
        'VARIABLES': ('Proměnná',),
    },
    'de': {
        'ARGUMENTS': ('Argumente',),
        'DOCUMENTATION': ('Dokumentation',),
        'KEYWORD TAGS': ('Schlüsselwortmarker',),
        'LIBRARY': ('Bibliothek',),
        'METADATA': ('Metadaten',),
        'RESOURCE': ('Ressource',),
        'SETUP': ('Vorbereitung',),
        'SUITE NAME': ('Name',),
        'SUITE SETUP': ('Suitevorbereitung',),
        'SUITE TEARDOWN': ('Suitenachbereitung',),
        'TAGS': ('Marker',),
        'TEARDOWN': ('Nachbereitung',),
        'TEMPLATE': ('Vorlage',),
        'TEST SETUP': ('Testvorbereitung', 'Aufgabenvorbereitung'),
        'TEST TAGS': ('Testmarker', 'Aufgabenmarker'),
        'TEST TEARDOWN': ('Testnachbereitung', 'Aufgabennachbereitung'),
        'TEST TEMPLATE': ('Testvorlage', 'Aufgabenvorlage'),
        'TEST TIMEOUT': ('Testzeitlimit', 'Aufgabenzeitlimit'),
        'TIMEOUT': ('Zeitlimit',),
        'VARIABLES': ('Variablen',),
    },
    'en': {
        'ARGUMENTS': ('Arguments',),
        'DEFAULT TAGS': ('Default Tags',),
        'DOCUMENTATION': ('Documentation',),
        'KEYWORD TAGS': ('Keyword Tags',),
        'LIBRARY': ('Library',),
        'METADATA': ('Metadata',),
        'RESOURCE': ('Resource',),
        'RETURN': ('Return',),
        'SETUP': ('Setup',),
        'SUITE NAME': ('Name',),
        'SUITE SETUP': ('Suite Setup',),
        'SUITE TEARDOWN': ('Suite Teardown',),
        'TAGS': ('Tags',),
        'TEARDOWN': ('Teardown',),
        'TEMPLATE': ('Template',),
        'TEST SETUP': ('Test Setup', 'Task Setup'),
        'TEST TAGS': ('Test Tags', 'Task Tags', 'Force Tags'),
        'TEST TEARDOWN': ('Test Teardown', 'Task Teardown'),
        'TEST TEMPLATE': ('Test Template', 'Task Template'),
        'TEST TIMEOUT': ('Test Timeout', 'Task Timeout'),
        'TIMEOUT': ('Timeout',),
        'VARIABLES': ('Variables',),
    },
    'es': {
        'ARGUMENTS': ('Argumentos',),
        'DOCUMENTATION': ('Documentación',),
        'KEYWORD TAGS': ('Etiquetas de palabras clave',),
        'LIBRARY': ('Biblioteca',),
        'METADATA': ('Metadatos',),
        'RESOURCE': ('Recursos',),
        'SETUP': ('Configuración',),
        'SUITE NAME': ('Nombre',),
        'SUITE SETUP': ('Configuración de la Suite',),
        'SUITE TEARDOWN': ('Desmontaje de la Suite',),
        'TAGS': ('Etiquetas',),
        'TEARDOWN': ('Desmontaje',),
        'TEMPLATE': ('Plantilla',),
        'TEST SETUP': ('Configuración de prueba', 'Configuración de tarea'),
        'TEST TAGS': ('Etiquetas de la prueba', 'Etiquetas de las tareas'),
        'TEST TEARDOWN': ('Desmontaje de la prueba', 'Desmontaje de tareas'),
        'TEST TEMPLATE': ('Plantilla de prueba', 'Plantilla de tareas'),
        'TEST TIMEOUT': ('Tiempo de espera de la prueba', 'Tiempo de espera de las tareas'),
        'TIMEOUT': ('Tiempo agotado',),
        'VARIABLES': ('Variable',),
    },
    'fi': {
        'ARGUMENTS': ('Argumentit',),
        'DOCUMENTATION': ('Dokumentaatio',),
        'KEYWORD TAGS': ('Avainsanan Tunnisteet', 'Avainsanan Tagit'),
        'LIBRARY': ('Kirjasto',),
        'METADATA': ('Metatiedot',),
        'RESOURCE': ('Resurssi',),
        'SETUP': ('Alustus',),
        'SUITE NAME': ('Nimi',),
        'SUITE SETUP': ('Setin Alustus',),
        'SUITE TEARDOWN': ('Setin Alasajo',),
        'TAGS': ('Tunnisteet', 'Tagit'),
        'TEARDOWN': ('Alasajo',),
        'TEMPLATE': ('Malli',),
        'TEST SETUP': ('Testin Alustus', 'Tehtävän Alustus'),
        'TEST TAGS': ('Testin Tunnisteet', 'Tehtävän Tunnisteet', 'Tehtävän Tagit', 'Testin Tagit'),
        'TEST TEARDOWN': ('Testin Alasajo', 'Tehtävän Alasajo'),
        'TEST TEMPLATE': ('Testin Malli', 'Tehtävän Malli'),
        'TEST TIMEOUT': ('Testin Aikaraja', 'Tehtävän Aikaraja'),
        'TIMEOUT': ('Aikaraja',),
        'VARIABLES': ('Muuttujat',),
    },
    'fr': {
        'ARGUMENTS': ('Arguments',),
        'DOCUMENTATION': ('Documentation',),
        'KEYWORD TAGS': ('Etiquette de mot-clé',),
        'LIBRARY': ('Bibliothèque',),
        'METADATA': ('Méta-donnée',),
        'RESOURCE': ('Ressource',),
        'SETUP': ('Mise en place',),
        'SUITE NAME': ('Nom',),
        'SUITE SETUP': ('Mise en place de suite',),
        'SUITE TEARDOWN': ('Démontage de suite',),
        'TAGS': ('Étiquette',),
        'TEARDOWN': ('Démontage',),
        'TEMPLATE': ('Modèle',),
        'TEST SETUP': ('Mise en place de test', 'Mise en place de tâche'),
        'TEST TAGS': ('Étiquette de test', 'Étiquette de tâche'),
        'TEST TEARDOWN': ('Démontage de test',),
        'TEST TEMPLATE': ('Modèle de test', 'Modèle de tâche'),
        'TEST TIMEOUT': ('Délai de test', 'Délai de tâche'),
        'TIMEOUT': ("Délai d'attente",),
        'VARIABLES': ('Variable',),
    },
    'hi': {
        'ARGUMENTS': ('प्राचल',),
        'DOCUMENTATION': ('प्रलेखन',),
        'KEYWORD TAGS': ('कुंजीशब्द का उपनाम',),
        'LIBRARY': ('कोड़ प्रतिबिंब संग्रह',),
        'METADATA': ('अधि-आंकड़ा',),
        'RESOURCE': ('संसाधन',),
        'SETUP': ('व्यवस्थापना',),
        'SUITE SETUP': ('जांच की शुरुवात',),
        'TAGS': ('निशान',),
        'TEARDOWN': ('विमोचन',),
        'TEMPLATE': ('साँचा',),
        'TEST SETUP': ('परीक्षण कार्य प्रारंभ',),
        'TEST TAGS': ('जाँचका उपनाम', 'कार्यका उपनाम'),
        'TEST TEARDOWN': ('परीक्षण कार्य अंत',),
        'TEST TEMPLATE': ('परीक्षण ढांचा',),
        'TEST TIMEOUT': ('परीक्षण कार्य समय समाप्त', 'कार्य समयबाह्य'),
        'TIMEOUT': ('समय समाप्त',),
        'VARIABLES': ('चर',),
    },
    'it': {
        'ARGUMENTS': ('Parametri',),
        'DOCUMENTATION': ('Documentazione',),
        'KEYWORD TAGS': ('Tag Parola Chiave',),
        'LIBRARY': ('Libreria',),
        'METADATA': ('Metadati',),
        'RESOURCE': ('Risorsa',),
        'SETUP': ('Configurazione',),
        'SUITE NAME': ('Nome',),
        'SUITE SETUP': ('Configurazione Suite',),
        'SUITE TEARDOWN': ('Distruzione Suite',),
        'TAGS': ('Tag',),
        'TEARDOWN': ('Distruzione',),
        'TEMPLATE': ('Template',),
        'TEST SETUP': ('Configurazione Test', 'Configurazione Attività'),
        'TEST TAGS': ('Tag Del Test', 'Tag Attività'),
        'TEST TEARDOWN': ('Distruzione Test', 'Distruzione Attività'),
        'TEST TEMPLATE': ('Modello Test', 'Modello Attività'),
        'TEST TIMEOUT': ('Timeout Test', 'Timeout Attività'),
        'TIMEOUT': ('Timeout',),
        'VARIABLES': ('Variabile',),
    },
    'ja': {
        'ARGUMENTS': ('引数',),
        'DOCUMENTATION': ('ドキュメント',),
        'KEYWORD TAGS': ('キーワード タグ',),
        'LIBRARY': ('ライブラリ',),
        'METADATA': ('メタデータ',),
        'RESOURCE': ('リソース',),
        'SETUP': ('セットアップ',),
        'SUITE NAME': ('名前',),
        'SUITE SETUP': ('スイート セットアップ',),
        'SUITE TEARDOWN': ('スイート ティアダウン',),
        'TAGS': ('タグ',),
        'TEARDOWN': ('ティアダウン',),
        'TEMPLATE': ('テンプレート',),
        'TEST SETUP': ('テスト セットアップ', 'タスク セットアップ'),
        'TEST TAGS': ('テスト タグ', 'タスク タグ'),
        'TEST TEARDOWN': ('テスト ティアダウン', 'タスク ティアダウン'),
        'TEST TEMPLATE': ('テスト テンプレート', 'タスク テンプレート'),
        'TEST TIMEOUT': ('テスト タイムアウト', 'タスク タイムアウト'),
        'TIMEOUT': ('タイムアウト',),
        'VARIABLES': ('変数',),
    },
    'ko': {
        'ARGUMENTS': ('주장',),
        'DOCUMENTATION': ('문서',),
        'KEYWORD TAGS': ('키워드 태그',),
        'LIBRARY': ('라이브러리',),
        'METADATA': ('메타데이터',),
        'RESOURCE': ('자료',),
        'SETUP': ('설정',),
        'SUITE NAME': ('이름',),
        'SUITE SETUP': ('스위트 설정',),
        'SUITE TEARDOWN': ('스위트 중단',),
        'TAGS': ('태그',),
        'TEARDOWN': ('중단',),
        'TEMPLATE': ('템플릿',),
        'TEST SETUP': ('테스트 설정', '작업 설정'),
        'TEST TAGS': ('테스트 태그', '작업 태그'),
        'TEST TEARDOWN': ('테스트 중단', '작업 중단'),
        'TEST TEMPLATE': ('테스트 템플릿', '작업 템플릿'),
        'TEST TIMEOUT': ('테스트 시간 초과', '작업 시간 초과'),
        'TIMEOUT': ('시간 초과',),
        'VARIABLES': ('변수',),
    },
    'nl': {
        'ARGUMENTS': ('Parameters',),
        'DOCUMENTATION': ('Documentatie',),
        'KEYWORD TAGS': ('Actiewoordlabels',),
        'LIBRARY': ('Bibliotheek',),
        'METADATA': ('Metadata',),
        'RESOURCE': ('Resource',),
        'SETUP': ('Voorbereiding',),
        'SUITE NAME': ('Naam',),
        'SUITE SETUP': ('Suitevoorbereiding',),
        'SUITE TEARDOWN': ('Suite-afronding',),
        'TAGS': ('Labels',),
        'TEARDOWN': ('Afronding',),
        'TEMPLATE': ('Sjabloon',),
        'TEST SETUP': ('Testvoorbereiding', 'Taakvoorbereiding'),
        'TEST TAGS': ('Testlabels', 'Taaklabels'),
        'TEST TEARDOWN': ('Testafronding', 'Taakafronding'),
        'TEST TEMPLATE': ('Testsjabloon', 'Taaksjabloon'),
        'TEST TIMEOUT': ('Testtijdslimiet', 'Taaktijdslimiet'),
        'TIMEOUT': ('Tijdslimiet',),
        'VARIABLES': ('Variabele',),
    },
    'pl': {
        'ARGUMENTS': ('Argumenty',),
        'DOCUMENTATION': ('Dokumentacja',),
        'KEYWORD TAGS': ('Znaczniki Słowa Kluczowego',),
        'LIBRARY': ('Biblioteka',),
        'METADATA': ('Metadane',),
        'RESOURCE': ('Zasób',),
        'SETUP': ('Inicjalizacja',),
        'SUITE NAME': ('Nazwa',),
        'SUITE SETUP': ('Inicjalizacja Zestawu',),
        'SUITE TEARDOWN': ('Ukończenie Zestawu',),
        'TAGS': ('Znaczniki',),
        'TEARDOWN': ('Ukończenie',),
        'TEMPLATE': ('Szablon',),
        'TEST SETUP': ('Inicjalizacja Testu', 'Inicjalizacja Zadania'),
        'TEST TAGS': ('Znaczniki Testu', 'Znaczniki Zadania'),
        'TEST TEARDOWN': ('Ukończenie Testu', 'Ukończenie Zadania'),
        'TEST TEMPLATE': ('Szablon Testu', 'Szablon Zadania'),
        'TEST TIMEOUT': ('Limit Czasowy Testu', 'Limit Czasowy Zadania'),
        'TIMEOUT': ('Limit Czasowy',),
        'VARIABLES': ('Zmienne',),
    },
    'pt': {
        'ARGUMENTS': ('Argumentos',),
        'DOCUMENTATION': ('Documentação',),
        'KEYWORD TAGS': ('Etiquetas de Palavras-Chave',),
        'LIBRARY': ('Biblioteca',),
        'METADATA': ('Metadados',),
        'RESOURCE': ('Recurso',),
        'SETUP': ('Inicialização',),
        'SUITE NAME': ('Nome',),
        'SUITE SETUP': ('Inicialização de Suíte',),
        'SUITE TEARDOWN': ('Finalização de Suíte',),
        'TAGS': ('Etiquetas',),
        'TEARDOWN': ('Finalização',),
        'TEMPLATE': ('Modelo',),
        'TEST SETUP': ('Inicialização de Teste', 'Inicialização de Tarefa'),
        'TEST TAGS': ('Etiquetas de Testes', 'Etiquetas de Tarefas'),
        'TEST TEARDOWN': ('Finalização de Teste', 'Finalização de Tarefa'),
        'TEST TEMPLATE': ('Modelo de Teste', 'Modelo de Tarefa'),
        'TEST TIMEOUT': ('Tempo Limite de Teste', 'Tempo Limite de Tarefa'),
        'TIMEOUT': ('Tempo Limite',),
        'VARIABLES': ('Variável',),
    },
    'pt-BR': {
        'ARGUMENTS': ('Argumentos',),
        'DOCUMENTATION': ('Documentação',),
        'KEYWORD TAGS': ('Keyword Tags',),
        'LIBRARY': ('Biblioteca',),
        'METADATA': ('Metadados',),
        'RESOURCE': ('Recurso',),
        'SETUP': ('Inicialização',),
        'SUITE NAME': ('Nome',),
        'SUITE SETUP': ('Configuração da Suíte',),
        'SUITE TEARDOWN': ('Finalização de Suíte',),
        'TAGS': ('Etiquetas',),
        'TEARDOWN': ('Finalização',),
        'TEMPLATE': ('Modelo',),
        'TEST SETUP': ('Inicialização de Teste', 'Inicialização de Tarefa'),
        'TEST TAGS': ('Test Tags', 'Task Tags'),
        'TEST TEARDOWN': ('Finalização de Teste', 'Finalização de Tarefa'),
        'TEST TEMPLATE': ('Modelo de Teste', 'Modelo de Tarefa'),
        'TEST TIMEOUT': ('Tempo Limite de Teste', 'Tempo Limite de Tarefa'),
        'TIMEOUT': ('Tempo Limite',),
        'VARIABLES': ('Variável',),
    },
    'ro': {
        'ARGUMENTS': ('Argumente',),
        'DOCUMENTATION': ('Documentatie',),
        'KEYWORD TAGS': ('Etichete metode',),
        'LIBRARY': ('Librarie',),
        'METADATA': ('Metadate',),
        'RESOURCE': ('Resursa',),
        'SETUP': ('Setare',),
        'SUITE NAME': ('Nume',),
        'SUITE SETUP': ('Configurare De Suita',),
        'SUITE TEARDOWN': ('Configurare De Intrerupere',),
        'TAGS': ('Etichete',),
        'TEARDOWN': ('Intrerupere',),
        'TEMPLATE': ('Sablon',),
        'TEST SETUP': ('Setare De Test', 'Configuarare activitate'),
        'TEST TAGS': ('Taguri De Test', 'Etichete activitate'),
        'TEST TEARDOWN': ('Inrerupere De Test', 'Intrerupere activitate'),
        'TEST TEMPLATE': ('Sablon De Test', 'Sablon de activitate'),
        'TEST TIMEOUT': ('Timp Expirare Test', 'Timp de expirare activitate'),
        'TIMEOUT': ('Expirare',),
        'VARIABLES': ('Variabila',),
    },
    'ru': {
        'ARGUMENTS': ('Аргументы',),
        'DOCUMENTATION': ('Документация',),
        'KEYWORD TAGS': ('Метки ключевых слов',),
        'LIBRARY': ('Библиотека',),
        'METADATA': ('Метаданные',),
        'RESOURCE': ('Ресурс',),
        'SETUP': ('Инициализация',),
        'SUITE SETUP': ('Инициализация комплекта тестов',),
        'SUITE TEARDOWN': ('Завершение комплекта тестов',),
        'TAGS': ('Метки',),
        'TEARDOWN': ('Завершение',),
        'TEMPLATE': ('Шаблон',),
        'TEST SETUP': ('Инициализация теста', 'Инициализация задания'),
        'TEST TAGS': ('Теги тестов', 'Метки заданий'),
        'TEST TEARDOWN': ('Завершение теста', 'Завершение задания'),
        'TEST TEMPLATE': ('Шаблон теста', 'Шаблон задания'),
        'TEST TIMEOUT': ('Лимит выполнения теста', 'Лимит задания'),
        'TIMEOUT': ('Лимит',),
        'VARIABLES': ('Переменные',),
    },
    'sv': {
        'ARGUMENTS': ('Argument',),
        'DOCUMENTATION': ('Dokumentation',),
        'KEYWORD TAGS': ('Nyckelord taggar',),
        'LIBRARY': ('Bibliotek',),
        'METADATA': ('Metadata',),
        'RESOURCE': ('Resurs',),
        'SETUP': ('Konfigurering',),
        'SUITE NAME': ('Namn',),
        'SUITE SETUP': ('Svit konfigurering',),
        'SUITE TEARDOWN': ('Svit nedrivning',),
        'TAGS': ('Taggar',),
        'TEARDOWN': ('Nedrivning',),
        'TEMPLATE': ('Mall',),
        'TEST SETUP': ('Test konfigurering', 'Task konfigurering'),
        'TEST TAGS': ('Test taggar', 'Arbetsuppgift taggar'),
        'TEST TEARDOWN': ('Test nedrivning', 'Task nedrivning'),
        'TEST TEMPLATE': ('Test mall', 'Task mall'),
        'TEST TIMEOUT': ('Test timeout', 'Task timeout'),
        'TIMEOUT': ('Timeout',),
        'VARIABLES': ('Variabel',),
    },
    'th': {
        'ARGUMENTS': ('ค่าที่ส่งเข้ามา',),
        'DOCUMENTATION': ('เอกสาร',),
        'KEYWORD TAGS': ('กลุ่มของคำสั่งเพิ่มเติม',),
        'LIBRARY': ('ชุดคำสั่งที่ใช้',),
        'METADATA': ('รายละเอียดเพิ่มเติม',),
        'RESOURCE': ('ไฟล์ที่ใช้',),
        'SETUP': ('กำหนดค่าเริ่มต้น',),
        'SUITE SETUP': ('กำหนดค่าเริ่มต้นของชุดการทดสอบ',),
        'SUITE TEARDOWN': ('คืนค่าของชุดการทดสอบ',),
        'TAGS': ('กลุ่ม',),
        'TEARDOWN': ('คืนค่า',),
        'TEMPLATE': ('โครงสร้าง',),
        'TEST SETUP': ('กำหนดค่าเริ่มต้นของการทดสอบ', 'กำหนดค่าเริ่มต้นของงาน'),
        'TEST TAGS': ('กลุ่มของการทดสอบ', 'กลุ่มของงาน'),
        'TEST TEARDOWN': ('คืนค่าของการทดสอบ', 'คืนค่าของงาน'),
        'TEST TEMPLATE': ('โครงสร้างของการทดสอบ', 'โครงสร้างของงาน'),
        'TEST TIMEOUT': ('เวลารอของการทดสอบ', 'เวลารอของงาน'),
        'TIMEOUT': ('หมดเวลา',),
        'VARIABLES': ('ชุดตัวแปร',),
    },
    'tr': {
        'ARGUMENTS': ('Argümanlar',),
        'DOCUMENTATION': ('Dokümantasyon',),
        'KEYWORD TAGS': ('Anahtar Kelime Etiketleri',),
        'LIBRARY': ('Kütüphane',),
        'METADATA': ('Üstveri',),
        'RESOURCE': ('Kaynak',),
        'SETUP': ('Kurulum',),
        'SUITE SETUP': ('Takım Kurulumu',),
        'SUITE TEARDOWN': ('Takım Bitişi',),
        'TAGS': ('Etiketler',),
        'TEARDOWN': ('Bitiş',),
        'TEMPLATE': ('Taslak',),
        'TEST SETUP': ('Test Kurulumu', 'Görev Kurulumu'),
        'TEST TAGS': ('Test Etiketleri', 'Görev Etiketleri'),
        'TEST TEARDOWN': ('Test Bitişi', 'Görev Bitişi'),
        'TEST TEMPLATE': ('Test Taslağı', 'Görev Taslağı'),
        'TEST TIMEOUT': ('Test Zaman Aşımı', 'Görev Zaman Aşımı'),
        'TIMEOUT': ('Zaman Aşımı',),
        'VARIABLES': ('Değişkenler',),
    },
    'uk': {
        'ARGUMENTS': ('Аргументи',),
        'DOCUMENTATION': ('Документація',),
        'KEYWORD TAGS': ('Теги ключових слів',),
        'LIBRARY': ('Бібліотека',),
        'METADATA': ('Метадані',),
        'RESOURCE': ('Ресурс',),
        'SETUP': ('Встановлення',),
        'SUITE SETUP': ('Налаштування Suite',),
        'SUITE TEARDOWN': ('Розбірка Suite',),
        'TAGS': ('Теги',),
        'TEARDOWN': ('Cпростовувати пункт за пунктом',),
        'TEMPLATE': ('Шаблон',),
        'TEST SETUP': ('Налаштування тесту', 'Налаштування завдання'),
        'TEST TAGS': ('Тестові теги', 'Теги завдань'),
        'TEST TEARDOWN': ('Розбирання тестy', 'Розбір завдання'),
        'TEST TEMPLATE': ('Тестовий шаблон', 'Шаблон завдання'),
        'TEST TIMEOUT': ('Час тестування', 'Час очікування завдання'),
        'TIMEOUT': ('Час вийшов',),
        'VARIABLES': ('Змінна',),
    },
    'vi': {
        'ARGUMENTS': ('Các đối số',),
        'DOCUMENTATION': ('Tài liệu hướng dẫn',),
        'KEYWORD TAGS': ('Các từ khóa nhãn',),
        'LIBRARY': ('Thư viện',),
        'METADATA': ('Dữ liệu tham chiếu',),
        'RESOURCE': ('Tài nguyên',),
        'SETUP': ('Tiền thiết lập',),
        'SUITE NAME': ('Tên',),
        'SUITE SETUP': ('Tiền thiết lập bộ kịch bản kiểm thử',),
        'SUITE TEARDOWN': ('Hậu thiết lập bộ kịch bản kiểm thử',),
        'TAGS': ('Các thẻ',),
        'TEARDOWN': ('Hậu thiết lập',),
        'TEMPLATE': ('Mẫu',),
        'TEST SETUP': ('Tiền thiết lập kịch bản kiểm thử', 'Tiền thiểt lập nhiệm vụ'),
        'TEST TAGS': ('Các nhãn kịch bản kiểm thử', 'Các nhãn nhiệm vụ'),
        'TEST TEARDOWN': ('Hậu thiết lập kịch bản kiểm thử', 'Hậu thiết lập nhiệm vụ'),
        'TEST TEMPLATE': ('Mẫu kịch bản kiểm thử', 'Mẫu nhiễm vụ'),
        'TEST TIMEOUT': ('Thời gian chờ kịch bản kiểm thử', 'Thời gian chờ nhiệm vụ'),
        'TIMEOUT': ('Thời gian chờ',),
        'VARIABLES': ('Biến số',),
    },
    'zh-CN': {
        'ARGUMENTS': ('参数',),
        'DOCUMENTATION': ('说明',),
        'KEYWORD TAGS': ('关键字标签',),
        'LIBRARY': ('程序库',),
        'METADATA': ('元数据',),
        'RESOURCE': ('资源文件',),
        'SETUP': ('启程',),
        'SUITE SETUP': ('用例集启程',),
        'SUITE TEARDOWN': ('用例集终程',),
        'TAGS': ('标签',),
        'TEARDOWN': ('终程',),
        'TEMPLATE': ('模板',),
        'TEST SETUP': ('用例启程', '任务启程'),
        'TEST TAGS': ('用例标签', '任务标签'),
        'TEST TEARDOWN': ('用例终程', '任务终程'),
        'TEST TEMPLATE': ('用例模板', '任务模板'),
        'TEST TIMEOUT': ('用例超时', '任务超时'),
        'TIMEOUT': ('超时',),
        'VARIABLES': ('变量文件',),
    },
    'zh-TW': {
        'ARGUMENTS': ('参数',),
        'DOCUMENTATION': ('說明',),
        'KEYWORD TAGS': ('關鍵字標籤',),
        'LIBRARY': ('函式庫',),
        'METADATA': ('元數據',),
        'RESOURCE': ('資源文件',),
        'SETUP': ('啟程',),
        'SUITE SETUP': ('測試套啟程',),
        'SUITE TEARDOWN': ('測試套終程',),
        'TAGS': ('標籤',),
        'TEARDOWN': ('終程',),
        'TEMPLATE': ('模板',),
        'TEST SETUP': ('測試啟程', '任務啟程'),
        'TEST TAGS': ('測試標籤', '任務標籤'),
        'TEST TEARDOWN': ('測試終程', '任務終程'),
        'TEST TEMPLATE': ('測試模板', '任務模板'),
        'TEST TIMEOUT': ('測試逾時', '任務逾時'),
        'TIMEOUT': ('逾時',),
        'VARIABLES': ('變量文件',),
    },
}

BDD_PREFIXES: dict[str, tuple[str, ...]] = {
    'ar': ('إذن', 'بافتراض', 'عندما', 'عندها', 'لكن', 'لما', 'و'),
    'bg': ('В случай че', 'И', 'Когато', 'Но', 'Тогава'),
    'bs': ('Ali', 'I', 'Kada', 'Tada', 'Uslovno'),
    'cs': ('A', 'Ale', 'Když', 'Pak', 'Pokud'),
    'de': ('Aber', 'Angenommen', 'Dann', 'Und', 'Wenn'),
    'en': ('And', 'But', 'Given', 'Then', 'When'),
    'es': ('Cuando', 'Dado', 'Entonces', 'Pero', 'Y'),
    'fi': ('Ja', 'Kun', 'Mutta', 'Niin', 'Oletetaan'),
    'fr': (
        'Alors',
        'Donc',
        'Et',
        "Et qu'",
        'Et que',
        'Etant donné',
        "Etant donné qu'",
        'Etant donné que',
        'Etant donnée',
        'Etant données',
        "Lorsqu'",
        'Lorsque',
        'Mais',
        "Mais qu'",
        'Mais que',
        'Quand',
        'Sachant',
        "Sachant qu'",
        'Sachant que',
        'Soit',
        'Étant donné',
        "Étant donné qu'",
        'Étant donné que',
    ),
    'hi': ('और', 'जब', 'तब', 'दिया हुआ', 'परंतु'),
    'it': ('Allora', 'Dato', 'E', 'Ma', 'Quando'),
    'ja': (
        'および',
        'かつ',
        'そして',
        'その時',
        'それから',
        'ただし',
        'ならびに',
        'もし',
        'アクション',
        '且つ',
        '並びに',
        '仮定',
        '但し',
        '前提条件',
        '動作',
        '及び',
        '実行条件',
        '指定',
        '条件',
        '次の場合',
    ),
    'ko': ('그리고', '때', '보다', '주어진', '하지만'),
    'nl': ('Als', 'Dan', 'En', 'Gegeven', 'Maar', 'Stel'),
    'pl': (
        'Ale',
        'Gdy',
        'I',
        'Jeśli',
        'Jeżeli',
        'Kiedy',
        'Mając',
        'Oraz',
        'Wtedy',
        'Zakładając',
        'Zakładając, że',
    ),
    'pt': ('Dado', 'E', 'Então', 'Mas', 'Quando'),
    'pt-BR': ('Dado', 'E', 'Então', 'Mas', 'Quando'),
    'ro': ('Atunci', 'Cand', 'Dar', 'Fie ca', 'Si'),
    'ru': ('Дано', 'И', 'Когда', 'Но', 'Тогда'),
    'sv': ('Då', 'Givet', 'Men', 'När', 'Och'),
    'th': ('กำหนดให้', 'ดังนั้น', 'เมื่อ', 'แต่', 'และ'),
    'tr': ('Ancak', 'Diyelim ki', 'Eğer ki', 'O zaman', 'Ve'),
    'uk': ('Але', 'Дано', 'Коли', 'Та', 'Тоді'),
    'vi': ('Khi', 'Nhưng', 'Thì', 'Và', 'Đã cho'),
    'zh-CN': ('但是', '假定', '并且', '当', '那么'),
    'zh-TW': ('並且', '但是', '假定', '當', '那麼'),
}


if __name__ == '__main__':  # pragma: no cover
    from pathlib import Path
    from typing import Any

    from robot.api import Token
    from robot.conf import Languages
    from robot.conf.languages import En, Language
    from robot.parsing.lexer import settings as setting_lexers
    from robot.version import VERSION

    _DATA_START = '\nROBOT_FRAMEWORK_VERSION = '
    _DATA_END = "\n\nif __name__ == '__main__':"
    _MAX_LINE_LENGTH = 100
    # English section header name -> RF token type.
    _HEADER_TYPES = {
        En.settings_header: Token.SETTING_HEADER,
        En.variables_header: Token.VARIABLE_HEADER,
        En.test_cases_header: Token.TESTCASE_HEADER,
        En.tasks_header: Token.TASK_HEADER,
        En.keywords_header: Token.KEYWORD_HEADER,
        En.comments_header: Token.COMMENT_HEADER,
    }

    def builtin_languages() -> list[Any]:
        """The ``Language`` subclasses shipped with Robot Framework, by code."""
        languages = [language() for language in Language.__subclasses__()
                     if language.__module__ == 'robot.conf.languages']
        return sorted(languages, key=lambda language: str(language.code))

    def setting_type(english_name: str) -> str:
        """The RF token type Robot Framework's settings lexer gives a setting,
        such as ``TEST SETUP`` for ``Task Setup``."""
        lexer = setting_lexers.SuiteFileSettings(Languages())
        statement = [Token(None, english_name)]
        lexer._lex_setting(statement, lexer.aliases.get(english_name,
                                                        english_name))
        return str(statement[0].type)

    def untranslated_settings() -> list[str]:
        """Setting names that Robot Framework's settings lexers accept, but
        that ``Language`` does not translate, such as ``Force Tags``."""
        lexers: list[Any] = [
            lexer for lexer in vars(setting_lexers).values()
            if isinstance(lexer, type)
            and issubclass(lexer, setting_lexers.Settings)]
        names = {name for lexer in lexers
                 for name in (*lexer.names, *lexer.aliases)}
        return sorted(names - set(En().settings))

    def names(translations: dict[Any, Any], deprecations: dict[str, str],
              types: dict[str, str]) -> dict[str, tuple[str, ...]]:
        """RF token type -> current and deprecated names, as RF resolves them.

        ``translations`` maps translated names to English ones, with a name
        used for several settings already resolved to one of them;
        ``deprecations`` maps deprecated names to the English ones.
        """
        resolved: dict[str, list[str]] = {}
        for name, english in translations.items():
            if name:
                resolved.setdefault(types[english], []).append(str(name))
        for name, english in sorted(deprecations.items()):
            resolved[types[english]].append(name)
        return {token_type: tuple(resolved[token_type])
                for token_type in sorted(resolved)}

    def deprecated_names(language: Any, translations: dict[Any, Any]
                         ) -> dict[str, str]:
        """Deprecated name -> English name, for names in ``translations``."""
        return {str(old): str(translations[new])
                for old, (new, _) in language.deprecations.items()
                if new in translations}

    def data_source() -> str:
        """The source code of the data part of this module."""
        languages = builtin_languages()
        setting_types = {name: setting_type(name)
                         for name in En().settings if name}
        headers = {}
        settings = {}
        for language in languages:
            code = str(language.code)
            # RF looks deprecated names up in headers first.
            header_deprecations = deprecated_names(language, language.headers)
            setting_deprecations = {
                old: new for old, new
                in deprecated_names(language, language.settings).items()
                if old not in header_deprecations}
            headers[code] = names(language.headers, header_deprecations,
                                  _HEADER_TYPES)
            settings[code] = names(language.settings, setting_deprecations,
                                   setting_types)
        english = settings['en']
        for name in untranslated_settings():
            token_type = setting_type(name)
            english[token_type] = (*english.get(token_type, ()), name)
        settings['en'] = dict(sorted(english.items()))
        lines = [f'ROBOT_FRAMEWORK_VERSION = {VERSION!r}', '',
                 'LANGUAGES: dict[str, str] = {']
        lines += [f'    {str(language.code)!r}: {str(language.name)!r},'
                  for language in languages]
        lines.append('}')
        for variable, data in (('HEADERS', headers), ('SETTINGS', settings)):
            lines += ['', f'{variable}: dict[str, dict[str, tuple[str, ...]]] = {{']
            for code, by_type in data.items():
                lines.append(f'    {code!r}: {{')
                for token_type, values in by_type.items():
                    lines += entry(8, token_type, values)
                lines.append('    },')
            lines.append('}')
        lines += ['', 'BDD_PREFIXES: dict[str, tuple[str, ...]] = {']
        for language in languages:
            prefixes = tuple(sorted(str(prefix)
                                    for prefix in language.bdd_prefixes))
            lines += entry(4, str(language.code), prefixes)
        lines.append('}')
        return '\n'.join(lines) + '\n'

    def entry(indent: int, key: str, values: tuple[str, ...]) -> list[str]:
        """The lines of ``key: values,``; one value per line if too long."""
        prefix = ' ' * indent + f'{key!r}: ('
        joined = ', '.join(repr(value) for value in values)
        line = f"{prefix}{joined}{',' if len(values) == 1 else ''}),"
        if len(line) <= _MAX_LINE_LENGTH:
            return [line]
        return [prefix, *(f"{' ' * indent}    {value!r}," for value in values),
                ' ' * indent + '),']

    def regenerate(path: str) -> None:
        """Replace the data part of the module at ``path``."""
        content = Path(path).read_text(encoding='utf-8')
        start = content.index(_DATA_START) + 1
        end = content.index(_DATA_END)
        content = content[:start] + data_source() + content[end:]
        with Path(path).open('w', encoding='utf-8', newline='\n') as target:
            target.write(content)

    regenerate(__file__)
    print(f'Regenerated {__file__} from Robot Framework {VERSION}.')  # noqa: T201
