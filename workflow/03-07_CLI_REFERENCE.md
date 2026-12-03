# Travel V2 · מימוש מסלול ב׳

עץ העבודה תחת `workflow/` מבוסס על V2 שסופק. נקודת הכניסה נשארה `SCRIPTS/03-07_travel_cli.py`. המודולים תחת `SCRIPTS/travel_track_b/` נדרשים לצדה. הדרישות נשארו Python 3.12+, jsonschema ו־PyYAML לפי `requirements-workflow.txt`.

## הערכת שער וצריכת אישורים
```bash
python workflow/SCRIPTS/03-07_travel_cli.py --root . --catalog content-planning/04_CATALOG.json evaluate-gate --review content-planning/Q1_REVIEW.json
python workflow/SCRIPTS/03-07_travel_cli.py --root . --catalog content-planning/04_CATALOG.json stubs --review content-planning/Q1_REVIEW.json --dry-run
python workflow/SCRIPTS/03-07_travel_cli.py --root . --catalog content-planning/04_CATALOG.json write-index --review content-planning/Q1_REVIEW.json --output 00-Index/Q1-Approved.md --dry-run
```

`stubs` דורשת Review של Q1. `import` דורשת `--review` של Q2 עם אותו Manifest ו־Markdown. `write-index` עם Review של Q1 יוצרת אינדקס טיוטה נפרד. ראו [מדיניות האישור החלקי](Q1-Q5_PARTIAL_APPROVAL.md).

## פקודות

הפקודות בדוגמאות מופעלות מתוך `workflow/`. החלף את `SITE` בנתיב לעותק הניסוי ואת נתיב ה־catalog לפי העץ שלך. כל הפלט ב־JSON, מלבד שגיאות מבניות ב־stderr. קוד 0 מציין הצלחה מקומית, 2 מציין שגיאה, חסם או בדיקה שלא אומתה.

```bash
python SCRIPTS/03-07_travel_cli.py --root "$SITE" --catalog content-planning/04_CATALOG.json report
python SCRIPTS/03-07_travel_cli.py --root "$SITE" --catalog content-planning/04_CATALOG.json import-image --candidate content-planning/candidate.json --dry-run
python SCRIPTS/03-07_travel_cli.py --root "$SITE" --catalog content-planning/04_CATALOG.json recover-images --dry-run
python SCRIPTS/03-07_travel_cli.py --root "$SITE" --catalog content-planning/04_CATALOG.json write-index --dry-run
python SCRIPTS/03-07_travel_cli.py --root "$SITE" --catalog content-planning/04_CATALOG.json audit-links
python SCRIPTS/03-07_travel_cli.py --root "$SITE" --catalog content-planning/04_CATALOG.json measure-route --route "$ROUTE_JSON" --evidence-root "$EVIDENCE_DIR"
python SCRIPTS/03-07_travel_cli.py --root "$SITE" --catalog content-planning/04_CATALOG.json check-build --output .quartz-runtime/public --base-url https://example.invalid/travel/ --draft-canary SAMPLE_DRAFT_TOKEN --private-canary SAMPLE_PRIVATE_TOKEN
```

| פקודה | קלט ותוצאה |
|---|---|
| `import-image` | מועמד JSON יחיד. מציג מזהה, נתיבי קבצים ו־SHA256 לפני ואחרי. `--apply` מטמיע Markdown וקרדיט, מוסיף רשומה ל־YAML ומעדכן את סטטוס התמונה ב־catalog. |
| `recover-images` | מציג את הקבצים שיוחזרו, או מחזיר אותם עם `--apply`. משתמש באותו root ובאותו catalog כמו בפעולה שנקטעה. |
| `write-index` | יוצר אינדקס אחד לפי קבוצות, כברירת מחדל `00-Index/Generated-Catalog.md`. `--output` מאפשר שם קובץ ייעודי אחר תחת `00-Index/`. `--apply` כותב או מעדכן פלט מוכר בלבד. |
| `audit-links` | מנתח את נתיבי הפרסום ב־Vault, כולל דפים מחוץ ל־catalog. `--include-drafts` מוסיף אבחון של קישורים היוצאים מטיוטות. דפים ללא קישור נכנס מדווחים בנפרד וללא כשל. |
| `measure-route` | מחשב ומציג מרחק וזמן לפי ראיות הליכה מקומיות, סטיות, חלופות וגובה לפי הצורך. הפלט כולל גאומטריה, SHA256, יחידות, פרטי המקור וחסמים. |
| `check-build` | בודק תיקיית Quartz קיימת בלבד. נדרש נתיב יחסי ל־root, מחוץ לתיקיות המקור הציבוריות. עבור אתר תחת נתיב בסיס, ציין URL מלא ב־`--base-url`. |

פקודות `validate`, `report`, `index-preview`, `stubs` ו־`import` נשארו זמינות. הפלט הוותיק של `index-preview` עדיין מתאר רשומות במצב eligible/published. הפקודה הכותבת מפיקה אינדקס של דפים שכבר מסומנים published, implemented ו־reviewed ושדפי המקור שלהם גלויים. כתיבה דורשת `--apply`. `validate --links` שומרת את בדיקת הדפים ומוסיפה פרטי קישורים ויתומים. `validate --registry` בודקת תמונות Markdown מרוחקות, inline או reference-style, בדפי catalog. קלטי נתיבים ותצורות הקיימים בפקודות הישנות ממשיכים להיות זמינים.

## תמונות ורישיונות

דוגמה מלאה ב־`FIXTURES/TRACK_B/image/candidate.json`. צור קובץ ראיות נפרד תחת `content-planning/` לכל אחד מ־identification, availability ו־license. כל רשומה כוללת `path`, `sha256` ו־`summary`. זמינות כוללת גם `source_http`, `image_http` ו־`content_type`. המועמד כולל `entry_id`, `page`, `page_sha256`, `alt`, `image_url`, `source_url`, `creator`, `license`, `license_url`, `verification_date`, `q2_status`, `reviewer` ו־`media_type`. עבור איור AI השתמש ב־`ai_illustration`. אם נדרש נוסח ייחוס או פירוט שינויים, השתמש בשדות `attribution` ו־`modifications` לצד `creator`.

הפקודה מקבלת CC BY או CC BY-SA בגרסאות הגנריות הנתמכות, CC0 1.0 או Public Domain עם Public Domain Mark, עם כתובת הרישיון המתאימה. מקרי רישוי מיוחדים וגרסאות ported דורשים שילוב ידני והוכחה מתאימה לפי מדיניות האתר. `q2_status: approved` מציין את החלטת הבודק שמסר את המועמד. ה־CLI בודק את החוזה, התאמת הבתים לראיות ואת שלמות ההטמעה. בדיקת מקור חזותית, משפטית וזמינות חיה נשענות על הראיות והבודק. השדה `external_verification` הוא false.

התחל מ־dry-run. צורך בתיקון ידני בדף מחייב SHA256 עדכני כחלק מבדיקה מחודשת. ההטמעה משמרת תוכן, תמונות וקרדיטים קיימים. הכתיבה מוסיפה רק תמונה מרוחקת, ללא הורדה. הרצה חוזרת על הטמעה תואמת מחזירה `unchanged`. מפגש עם רשומת URL קיימת ביעד אחר דורש טיפול ידני. Registry קיים עם רשימת block, או `images: []`, נתמך. רשימת flow שאינה ריקה דורשת שילוב ידני.

בכשל כתיבה רגיל הכלי מחזיר את המקור. בקטיעה לאחר יצירת `.travel-cli-image-journal.json`, הפעל `recover-images` ואחר כך `recover-images --apply` לפי התוצאה. פעולה זו מחזירה את השינויים החלקיים ולא ממשיכה אותם. אפשר להריץ לאחריה שוב את הייבוא. כאשר התהליך נהרג באופן שאינו מפעיל cleanup ייתכן שיישאר `.travel-cli.lock`. ודא שהתהליך הרשום בו הסתיים, ואז הסר את קובץ הנעילה לפני השחזור. אם קובץ נערך ידנית בזמן הקטיעה, השחזור עוצר עם הקונפליקט ושומר את ה־journal. ה־journal כולל עותקים של קבצים ומיועד לשימוש מקומי בלבד. יש לעבוד ללא עורכים מקבילים על אותם קבצים. ההגנה נבדקה בכשלי כתיבה ובקטיעת תהליך מדומה, בסביבת קבצים מקומית.

## מסלולים וגובה

`FIXTURES/TRACK_B/routes/route.json` הוא מסמך 05C קיים. כל `geometry_ref` מצביע לקובץ JSON מוקלט בתוך `--evidence-root`. דוגמה מלאה ב־`leg-01.json`. `route_sha256` מחושב מייצוג JSON של אובייקט 05C לפי `json_bytes` הקיים, כולל סדר המפתחות, UTF-8 וסיום שורה. החוזה דורש מזהה גרסת הקלטה, מספר מקטע, מקור, תאריך, פרופיל, יחידות m/s, מזהה dataset, וקובע אם הראיה סינתטית.

- לכל מקטע הליכה מסור `chosen` ו־`shortest`, כל אחד עם בקשת קואורדינטות מסודרת ותשובת OSRM מלאה. מסלול עם נקודות מעבר משתמש ב־`via_positions`, הנבדקות לפי סדר ה־waypoints. קו הייחוס מחייב תיעוד של אופטימיזציה למרחק וראיית גישה להולכי רגל. יש לספק ראיה ממקור שמסוגל לבסס מינימום מרחק, גם אם עוטפים את תוצאתו במבנה התגובה הנתמך. תשובה רגילה ממנוע שמיטב זמן בלבד אינה מספקת את הבסיס הזה.
- מרחק המדידה נלקח מהמקטעים המוקלטים. בדיקת אורך הגאומטריה והצמדת הקצוות עד 20 מ׳ משמשות לבדיקת עקביות. סך המרחק והזמן הגולמיים חוזר ב־`provider_totals`. `route_totals` נשאר תואם לסכמת 05C ומחושב מסכום הערכים השלמים שבמקטעים. סטייה מחושבת מול קו הייחוס באותן יחידות ובאותם קצוות. זמן הסטייה נמדד כהפרש חתום מול זמן קו הייחוס למרחק.
- יש להגדיר את נקודת הכניסה, היציאה או נקודת התצפית הרלוונטית ב־`stops[].point`. אפשר לייצג כניסה ויציאה שונות באותו מקום כשתי נקודות עוקבות עם אותו מזהה מקום ועם מקטע ביניהן. מדידה של עצירה כללית ללא נקודת גישה ממשית מסומנת לבדיקה. פער בין קצה מקטע לתחילת המקטע הבא מעל 3 מ׳ מסומן לבדיקה. הכלי לא מוסיף קו חיבור מלאכותי.
- מעל 500 מ׳ נדרשת בדיקת חלופת תחבורה עם תוצאה, מקור ונימוק. כאשר נמצאה חלופה, העבר גם את אובייקט `transit_alternative` תחת `transit_review.alternative`. מקטע תחבורה בפועל מקבל גאומטריה, מרחק, זמן ואסמכתה ב־`transit`. הליכות גישה או מעבר יש לתעד כמקטעי הליכה.
- פרופיל גובה משתמש ב־`elevation.samples` בתצורת `[chainage_m,lon,lat,height_m]` לאורך התוואי שנמדד, עם `source`, `method`, `vertical_datum`, `limitations`, `checked_at`, `resolution_m` ו־`spacing_m`. נדרשים קצוות ודגימה במרווחים מתועדים, עם רזולוציה ומגבלות מקור מפורשות. מדידת גריד יכולה להגיע ממערכת חיצונית. חוסר מופיע כ־null. סיכום עלייה וירידה כולל חישוב חציון מקומי לפי הקוד המותאם מירושלים, ללא מודל קושי ירושלמי.
- מדידה ב־`measure-route` עובדת ב־offline replay בלבד. ברירת המחדל כוללת אפס רשת. ראיה סינתטית, חסם גישה, בדיקת QA חסרה או גובה חסר במסלול מורכב גורמים ל־`blocked`; עדיין מתקבל פירוט כאשר הראיות ניתנות לחישוב. קלט קטוע, לא עקבי או חסר נכשל. `consistent` מתאר התאמה מבנית בתנאים שנבדקו. זכויות מעבר ואישור R3/פרסום נשארים במסגרת Q4/Q5. `validate --route` מחייב replay מתאים ל־R3/R4. חבילות GeoJSON מהשלב הישן עדיין ניתנות לייבוא כטיוטה בלבד, לפי חוזה הייבוא הקודם.
- לא כל ראיית רשת משקפת נגישות ממשית. עבור מנהרות, גשרים, משטחי מעבר או בדיקת שטח נדרשת הראיה המורחבת המתאימה. ה־CLI מצליב קובצי ראיות ומזהים; המומחה בודק את המסקנה המקצועית.

## קישורים ואינדקס

בדיקת המקור משתמשת בנתיבי הפרסום של התבנית. היא כוללת WikiLinks קצרים ומלאים, aliases, embeds, עוגני כותרות ובלוקים, קישורי Markdown נפוצים, הפניות reference-style ונכסים. קישור ציבורי לטיוטה/פרטי, יעד חסר או עמימות הם חסמים. אינדקס ציבורי מפורש נחשב מקור לקישור נכנס. עמודי אינדקס עצמם מוחרגים מרשימת היתומים. האבחון סטטי עם כללי slug מקורבים ל־Markdown/Quartz. הוא לא מרנדר HTML בתוך Markdown, לא מפענח כל תבנית CommonMark רב־שורתית ולא בודק כתובות חיצוניות. עוגן סופי נבדק ב־Build. תיקון קישור נשאר פעולה מפורשת של העורך.

האינדקס מיועד לקובץ מחולל בלבד. הקובץ מזוהה לפי סמן בראשו ו־SHA256 של תוכנו. טקסט ידני, סמן כפול, קובץ ששונה והתנגשויות שם עוצרים כתיבה. קבצי אינדקס ידניים יכולים לקשר לקובץ המחולל לאחר בדיקה של מסלול א׳.

## פלט Build

הבדיקה נכתבה עבור התצורה הקיימת ובה index.html, static/contentIndex.json, sitemap.xml ו־index.xml. הגדר ב־Build הפיילוט canary ייחודי ב־draft ו־canary נפרד בתוכן private, ואז העבר את אותם ערכים לפקודה. בדיקת פלט מחפשת ערכים שסופקו, נתיבי טיוטה ידועים, יעדים ועוגנים שבורים. ה־CLI לא מכניס canary למקור ומניח שהערכים שקיבל הם אלו ששולבו לפני ה־Build. אין לציין בו סודות. תוצאות כוללות SHA256 לארטיפקטים שנבדקו. לכל רשומה במצב published נבדקים גם קיום מקור תואם, draft: false, reviewed/implemented, ונוכחות ב־HTML, באינדקס החיפוש וב־sitemap. RSS אינו חייב לכלול את כל הדפים. לא מבוצעת הרצת Quartz, בדיקת דפדפן, בדיקת יעד חיצוני או בדיקת ניווט שמבוצע ב־JavaScript. דווח בנפרד אם ה־Build הוכן ידנית ומשמש קלט לבדיקה.

## בדיקות

```bash
python --version
python -m pip check
python -m unittest discover -s tests -p 'test_*.py' -v
 # Optional integration smoke harness, in the delivery package only:
python ../VALIDATION/run_smoke.py
```

מפת דרישות, סטטוס ומגבלות ההרצה מפורטים ב־`../HANDOFF_EVIDENCE/TASK-B_RESULTS.md`. הקבצים המצורפים ב־`FIXTURES/TRACK_B/` הם fixtures. ה־response הארכיוני מירושלים נכלל לבדיקת התאמת ה־Parser בלבד.

## שמירת טיוטות מחקר לאחר Q2

הפקודות רצות מקומית; אינן עורכות את הקטלוג, דפי האתר, הקלט או החלטות Q1/Q2, ואינן עולות למאגר. קבצים דרך `--root` הם נתיבים יחסיים בטוחים.

```bash
python workflow/SCRIPTS/03-07_travel_cli.py --root . --catalog content-planning/04_CATALOG.json \
  preserve-drafts --review content-planning/q2/review.json --manifest content-planning/q2/manifest.json \
  --markdown content-planning/q2/research.md --findings content-planning/q2/findings.json \
  --inventory content-planning/q2/disclosure.json --dry-run
# Repeat with --apply after inspecting the preview.
python workflow/SCRIPTS/03-07_travel_cli.py --root . --catalog content-planning/04_CATALOG.json \
  validate-drafts --batch BATCH_ID
```

המלאי לפי [Q2_DRAFT_INVENTORY](SCHEMAS/Q2_DRAFT_INVENTORY.schema.json) חייב לכלול את מזהה הסבב, את טביעת קלט Q2 (`input_sha256` מה־Review), את טביעות ה־Review והממצאים, בודק ואת `core_disclosure_reviewed: true` רק לאחר בדיקת פרטיות וזכויות למסמכי הליבה. סמנו `artifact_inventory_complete: true` רק לאחר השוואה לחבילת 06 ורישום כל הראיות הרלוונטיות. טביעות Review וממצאים הן SHA256 של `json_bytes(read_json(path))` ולא של הרווחים בקובץ המקורי; לדוגמה:

```bash
PYTHONPATH=workflow/SCRIPTS python -c 'import sys; from travel_track_b.common import read_json,json_bytes,sha256; print(*(sha256(json_bytes(read_json(p))) for p in sys.argv[1:]),sep="\n")' \
  content-planning/q2/review.json content-planning/q2/findings.json
```

- `resume`: הוראה לכל מזהה שלא אושר, גם ללא גוף מחקר. `artifacts`: רשומה אחת לכל ראיה רלוונטית בקלט; קובץ משותף מופיע פעם אחת עם כל המזהים. ל־`retain` נדרשים נתיב תחת `content-planning/` ולא בתוך ארכיון הטיוטות, SHA256 של הבתים, בסיס זכויות ובדיקת פרטיות מפורשת. נתוני מסלול והקלטות גאומטריה נשמרים עם נתיבי התאמה ל־Resume. לתצלום ראיה או למסמך בפורמט PNG, JPEG, WebP או PDF נדרש גם `binary_reviewed: true` לאחר בדיקת תוכן ומטא־דאטה (לרבות מידע מוטמע), בנוסף לבדיקת זכות הפצה ולטביעת הבתים המדויקת. הכלי בודק חתימת קובץ אך אינו פותח מסמך או תמונה. אין לארכב ZIP וקבצים הרצתיים; יש למפות את פריטי הראיה בנפרד. תעדו חומר חסר, פרטי, בפורמט שאינו נתמך או ללא רישוי ב־`withhold` עם סיבה מקודדת בלבד, ללא נתיב או העתק. אין לטעון שראיה הועברה אם נכלל רק סימון.
- הטיוטות נשמרות כצילום מצב: [קבלה אחת לכל סבב](SCHEMAS/Q2_DRAFT_RECEIPT.schema.json), וגופי מחקר וראיות מאוחסנים פעם אחת לפי SHA256. הרצה זהה אינה כותבת מחדש. קלט אחר לאותו מזהה סבב נעצר במקום לדרוס; לאחר עבודה נוספת יש להפיק מזהה סבב חדש וקלט Q2 חדש. `validate-drafts` בודקת שלמות וקישורים לאובייקטים. השער עצמו ממשיך להיקבע רק ב־`evaluate-gate`.
- `import --apply` של סבב שאושר חלקית מחייב קבלה תואמת. סבב חסום עדיין אינו ניתן לייבוא. שימור אינו דורש פרסום. בדיקות הנתיבים ודפוסי הסודות אינן תחליף לבדיקת זכויות ופרטיות של אדם. הארכיון המקומי אינו גיבוי מרוחק.
