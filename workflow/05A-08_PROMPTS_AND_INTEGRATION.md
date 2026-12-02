# שלב C — פרומפטים, תבניות והרחבת כלי ההטמעה

סטטוס: מימוש מקומי חלקי, לא גרסת שחרור. נבדק מול קובצי Place, Route, AGENTS ו-registry בטמפלט המקורי וכן מבנה registry בירושלים, בקריאה בלבד. לא שונה מאגר GitHub.

## תוצרים

- `PROMPTS/`: 17 פרומפטים ממוספרים, כולל שער 00 וכל Q1–Q5. כל אחד מפנה לחוזה השלב ולמדיניות המאושרת. פרומפטים באנגלית להנחיית הסוכנים; מדריך המשתמש ומפרטי התוכן נשארים בעברית. אין Skills חדשים.
- `TEMPLATES/05D_Nature.md`: תבנית טבע; `05B-05D_IMAGE_CANDIDATE.md`: תבנית מסירת מועמד תמונה; `00-08_AGENT_README_INTEGRATION.md`: הנחיות שילוב תוספתיות לטמפלט.
- `requirements-workflow.txt`: גבולות גרסאות לתלויות הקיימות; טרם בוצעה התקנה או בדיקה בסביבה נקייה.
- CLI: שדות type/tags/priority, כותרת מקורות תואמת למקור, יצירת טיוטת מסלול עם route_map ו-WikiLinks, קשירת JSON וקובצי ראיות באמצעות SHA-256, בדיקת WikiLinks, בדיקת registry מוגבלת ותצוגה מקדימה של אינדקס.

## פקודות חדשות

```sh
python SCRIPTS/03-07_travel_cli.py --root SITE --catalog content-planning/04_CATALOG.json validate --pages --links --registry
python SCRIPTS/03-07_travel_cli.py --root SITE --catalog content-planning/04_CATALOG.json index-preview
python SCRIPTS/03-07_travel_cli.py --root SITE --catalog content-planning/04_CATALOG.json import --manifest MANIFEST --markdown RESEARCH --base-commit BASE_SHA --route ROUTE_JSON --evidence-root EVIDENCE_DIR --dry-run
```

למסלול מדוד נדרשים JSON ונתיב ראיות. `validate --pages --route ROUTE_JSON --evidence-root EVIDENCE_DIR` בודק התאמה ל-hash שהוטמע בדף. שינוי JSON או ראיה מחייב reconciliation וביקורת חוזרת. ה-hash של JSON מבוסס על serialization של הכלי; גם שינוי סדר מפתחות עשוי לחייב התאמה מחדש. `route_map.verified: false` ו-`draft: true` נשארים עד שער פרסום נפרד. אין כאן אימות גאומטרי או אימות שטח. שמות/נתיבי WikiLinks נבדקים מקומית, לא עוגני כותרות או כתובות Quartz.

בדיקת registry מוגבלת לדפי catalog ולתמונות Markdown מרוחקות inline פשוטות. היא בודקת מטא-דאטה, רישיון מתוך רשימת ברירת מחדל, alt והתאמת URL לרשומה; לא תוקף משפטי, זמינות ברשת או זיהוי חזותי. תמונות ב-HTML, reference-style, embeds, hero metadata ופורמטים אחרים דורשות בדיקה נוספת. תמונה עדיין מוטמעת ידנית יחד עם registry לאחר Q2. אין דריסה אוטומטית של רשומות. `index-preview` הוא JSON נגזר, לא כותב אינדקס ציבורי.

## קבלה

| דרישה | מצב | ראיה |
|---|---|---|
| פרומפט לכל שלב ומספור | PASS | 17 קבצים, test_numbered_prompts |
| תבנית טבע ומסירת תמונה | PASS (תבניות בלבד) | TEMPLATES/ |
| יצירת טיוטת מסלול וקישורים | PASS (fixture סינתטי) | test_route_draft_and_replay |
| חסר ראיות, שינוי ראיה, שינוי גרסה | PASS | test_route_missing_evidence, test_route_evidence_change, test_route_revision_conflict, test_route_base_conflict |
| WikiLinks חסרים/עמומים וקישור לטיוטה | PASS (קישורים רגילים) | test_wikilink_missing_ambiguous, test_published_link_to_draft |
| תצוגת אינדקס ללא טיוטות | PASS (JSON בלבד) | test_index_preview_excludes_drafts |
| בדיקת registry מקומית | PASS (פורמט מוגבל) | test_registry_metadata_and_missing_record |
| הטמעת תמונות אוטומטית וכתיבת אינדקסים ציבוריים | PARTIAL | מסירה ובדיקה קיימות; כתיבה טרם מומשה |
| תאימות מלאה לטמפלט, Quartz Build, רינדור RTL, CI, פיילוט | NOT VERIFIED | נדרשת סביבת הטמפלט בפועל |

השלב הבא: השלמת כתיבת אינדקסים והטמעת תמונות בטוחה, שילוב החבילה בטמפלט בסביבת ניסוי, check-build ובדיקת פיילוט. אין שינוי בעיצוב או ב-Quartz pin. אין להציג את החבילה כ-V2 מוכנה לפרסום.
