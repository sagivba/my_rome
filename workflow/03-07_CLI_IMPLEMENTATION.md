# כלי אוטומציה מקומי — שלב B

מימוש ראשוני של CLI, לא גרסת שחרור. Python 3.12+; נבדק מקומית ב-Python 3.13.5, jsonschema 4.26.0 ו-PyYAML 6.0.3 שהיו מותקנים מראש. אין קריאות רשת, LLM, פעולות Git כותבות או פרסום. כל הדוגמאות ב-FIXTURES סינתטיות.

## שימוש

הפקודות הבאות מיועדות למאגר ניסוי עם catalog תקין מחוץ לנתיבי הפרסום. אין להפעיל apply על מאגר קיים לפני שילוב התבניות ובדיקת התאימות. יש להחליף את הנתיבים וה-SHA בערכים המתאימים.

```sh
python SCRIPTS/03-07_travel_cli.py --root /path/to/site --catalog content-planning/04_CATALOG.json validate
python SCRIPTS/03-07_travel_cli.py --root /path/to/site --catalog content-planning/04_CATALOG.json report
python SCRIPTS/03-07_travel_cli.py --root /path/to/site --catalog content-planning/04_CATALOG.json stubs --dry-run
python SCRIPTS/03-07_travel_cli.py --root /path/to/site --catalog content-planning/04_CATALOG.json stubs --apply
python SCRIPTS/03-07_travel_cli.py --root /path/to/site --catalog content-planning/04_CATALOG.json import --manifest /path/to/manifest.json --markdown /path/to/research.md --base-commit BASE_SHA --dry-run
```

לאחר בדיקת ה-diff, ניתן להחליף dry-run ב-apply. validate מקבל גם --profile, --manifest יחד עם --markdown, --route (ניתן לחזור עליו), --findings, --pages, --evidence-root. פלט JSON; קוד יציאה 0 הצלחה, 2 שגיאת אימות או קונפליקט. קונפליקט ברמת יחידה אינו מונע טיפול ביחידות תקינות אחרות; קלט מבני לא תקין או נתיב מסוכן עוצר לפני כתיבה. ברירת המחדל בפקודות שינוי היא dry-run.

## בטיחות והמשך עבודה

- כתיבה רק עם apply. נעילה מקומית מונעת שני מופעים כותבים של הכלי; אין לערוך ידנית במקביל. לאחר קטיעה קשה, קובץ .travel-cli.lock עשוי להישאר: יש לוודא שאין תהליך פעיל לפני הסרה ידנית. אין מנגנון נעילה מבוזר.
- כתיבה אטומית לכל קובץ, rollback במקרה של כשל כתיבה רגיל; התאוששות מכתיבה של דף לפני catalog באמצעות התאמה מדויקת לבתים שהכלי מייצר. אין טרנזקציה של מערכת קבצים מרובת קבצים ואין הבטחת התאוששות מכשל דיסק.
- לא דורסים דף קיים או Stub ששונה. רק Stub שנוצר על ידי הכלי ניתן למילוי אוטומטי. שינוי תוכן קיים דורש diff ידני. בדיקת base_commit מחייבת התאמה ל-HEAD כאשר root הוא מאגר Git; אם בוצע commit נוסף מאז המחקר, נדרש reconciliation מפורש. ללא Git, נבדקת התאמה ל-SHA שסופק בלבד.
- כל דף נוצר עם draft: true. אישור מחקר אינו אישור פרסום. תוכן למבוגרים מסומן במקור בשורות נפרדות `<!-- adult:start -->` ו-`<!-- adult:end -->`; מומר ל-details סגור עם אזהרה. רינדור בפועל ב-Quartz עדיין לא נבדק.
- אין הטמעה אוטומטית של תמונות או HTML חופשי בשלב זה. תמונה דורשת שילוב registry; מסלול דורש תבנית וראיות מסלול. אין לנסות לעקוף חסם באמצעות שינוי סימון. המנגנון אינו sanitizer אבטחה מלא.

## קבלת שלב B

| דרישה | מצב | ראיה |
|---|---|---|
| סכמות, מזהים, נתיבים, scope, מקור, מכסת טבע | PASS | test_numbered_schemas.py, test_travel_cli.py |
| manifest ומכנה קפוא, פירוק בלוקים | PASS | test_frozen_denominator, test_bad_markers |
| מדידת מסלול: סדר, סכומים, 200/500 מטר, גישה ומורכבות | PASS (עקביות מקומית) | test_route_rules |
| דוחות לפי מלאי, מכנה לא ידוע | PASS | test_unknown_denominator |
| Stub, dry-run, import, diff, הרצה חוזרת | PASS | FileTests |
| מניעת דריסה, symlink, case collision, נעילה, rollback | PASS (תרחישים שנבדקו) | FileTests |
| סימון טיוטה ובלוק מבוגרים | PASS (Markdown בלבד) | test_draft_flag_and_duplicate_yaml, test_adult_markers_and_media |
| התאמה מלאה לתבניות המקור, יצירת אינדקסים, תמונות/registry, מסלולים, WikiLinks | NOT VERIFIED / PARTIAL | דורש השלמת C ושילוב Q3 |
| אימות תוכן, רישוי, גאומטריה ותוקף ראיות בפועל | NOT VERIFIED | דורש מחקר וביקורת; בדיקת קיום קובצי ראיה אינה אימותם |
| check-build, אי חשיפת טיוטות, רינדור, CI ופיילוט | NOT STARTED | שלב D |

בדיקות: `python -m unittest discover -s tests -v` — 35 עברו (14 סכמות + 21 CLI). ראו Q3_CLI_TEST_RESULTS.txt. בדיקת תחביר py_compile עברה. אין מאגר Git מקומי בחבילה ולכן בדיקות diff ו-Build לא בוצעו. אין שינוי ב-GitHub.

## המשך

C: תבניות, פרומפטים, השלמת התאמה ל-front matter ול-registry המקוריים, אינדקסים וקישורים, מסלולים. D: check-build, CI, פיילוט והוכחת אי פרסום טיוטות. יש להוסיף תלות מפורשת לסביבת הפרויקט ולבדוק Bash/PowerShell בשילוב. אין להכריז על V2 כגרסה מוכנה לפני השלבים הללו.
