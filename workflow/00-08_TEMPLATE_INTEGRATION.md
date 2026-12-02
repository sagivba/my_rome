# מסלול א׳ — שילוב V2 בטמפלט הקיים

שילוב V2 נבדק מול Quartz v4.5.0 לפני ואחרי המעבר ל־Node.js 24. תצורת הטמפלט הנוכחית משתמשת ב־Quartz v5.4.2. דוח `VALIDATION_RESULTS.md` בחבילת המסירה מתעד את שלושת השלבים ואת היקף הקבלה הסינתטית.

## 1. מבנה השילוב

| נתיב יעד | תוכן |
|---|---|
| `workflow/` | חבילת V2: מדריך 00, מפרטים, STAGES, PROMPTS, SCHEMAS, SCRIPTS, TEMPLATES, tests, FIXTURES ותלויות. לשמור מבנה יחסי של החבילה. |
| `Templates/Nature.md` | העתק של `workflow/TEMPLATES/05D_Nature.md`, רק אם אין קובץ קנוני קיים; אחרת diff ממוקד. |
| `content-planning/` | מלאי, מחקר, ראיות, ממצאים ומצב עבודה ליעד מסוים; לא מתפרסם. במאגר ציבורי רק מידע המותר לפרסום גם כקוד מקור. |
| `.travel-private/` | נתונים אישיים מקומיים בלבד; ignored; לא להעביר ל-Git, למחקר משותף או ל-Build. |
| `README.md`, `AGENTS.md` | תוספת ממוקדת בראש המסמכים, בלי למחוק הוראות קיימות. |
| `.github/workflows/validate-quartz-pr.yml` | מועמד CI לקריאה בלבד ב-PR, לאחר קבלת B ובדיקת אינטגרציה. |

החלטת מימוש: `workflow/` מונע התנגשות בין `SCRIPTS` ל־`scripts` ובין `TEMPLATES` ל־`Templates` במערכות Windows שאינן רגישות לאותיות גדולות/קטנות. אין להעתיק את תיקיות החבילה ישירות לשורש. השמות הממוספרים נשמרים. אין להוסיף `workflow/`, `content-planning/` או `.travel-private/` ל־`scripts/content-paths.txt`.

## 2. פרטיות והפרדת תוכן

הטמפלט המקורי מעתיק את כל `90-Reference/` ל־Quartz, ובו `Trip-Facts.md` הכולל שדות מלון ותאריכים. יש להחליף את תבנית הקובץ הציבורי בגרסה שאינה מבקשת פרטים אישיים, ולהשתמש ב־`.travel-private/03_PRIVATE_TRIP.md` מקומית בלבד. אין לשים מידע אישי ב־`content-planning/` במאגר ציבורי: אי־פרסום ב־Quartz אינו בקרת גישה ל־GitHub. `.gitignore` אינו מסיר קבצים שכבר נמצאים במעקב Git; אם זוהה קובץ רגיש קיים, עצור ודווח לפני פעולה. אין להעביר אסימונים או סודות ל־fixtures או לוגים.

הקובץ `INTEGRATION/00-03_TEMPLATE_PATCH.diff` הוא מועמד לתוספת README/AGENTS/.gitignore ולהחלפת תבנית Trip-Facts הריקה בלבד. אין להפעיל אותו על אתר קיים עם מידע ממשי. בדוק diff וגרסת בסיס לפני יישום. אין לדרוס שינויים חדשים.

## 3. שמות תוצרי עבודה קנוניים

הפרומפטים הממוספרים הם נקודת הייחוס לשמות קבצים. מסמכים ישנים משתמשים לעיתים בשמות לא ממוספרים (`catalog.json`, `destination.json`). בשילוב יש ליישר אותם לשמות הבאים בלי לשנות סכמות:

- `content-planning/03_DESTINATION.json`
- `content-planning/04_CATALOG.json`
- `content-planning/research/05B_<batch-id>.md` ו־`05B_<batch-id>.manifest.json` (או 05C/05D לפי תחום)
- `content-planning/routes/05C_<route-id>.json` וראיות נלוות
- `content-planning/Q1-Q5_FINDINGS.json`
- `content-planning/reports/` — דוחות נגזרים עם מזהה שלב
- `content-planning/WORK_STATE.md`, `CHECKPOINTS.md` — שמות מצב קבועים.

אין ליצור מלאי נוסף. CLI מקבל `--catalog` מפורש, ולכן אין צורך לשנות את הקוד לשם זה.

## 4. אינטגרציה לאחר מסלול ב׳

1. אמת את SHA256 של בסיס B, קרא CHANGE_MANIFEST ודו״ח AC. החל רק שינויים בקוד/סכמות/בדיקות/תלויות, ובדוק כל שינוי חוזה. אל תחליף מסמכי A בגרסה ישנה.
2. השווה את הטמפלט העדכני לקבצים שנבדקו; בדוק AGENTS.md, README, content-paths, pin, Quartz config, scripts Bash/PowerShell, workflow deploy, Trip-Facts. החל את patch רק אם ההקשר תואם. שמור על CSS, רכיבים, ניווט ו־pin.
3. מקם את החבילה תחת workflow/, הוסף Nature לפי הכלל לעיל, וודא הפניות מקומיות. הפעל בדיקות Python מתוך workflow/.
4. צור עותק ניסוי מקומי, לא אתר ירושלים או וינה. ודא שער 00 מתועד; הכנס fixtures סינתטיים בלבד; הרץ CLI לפי מדריך B העדכני. בדוק טיוטות, רישוי, קישורים, מדידה, שימור תוכן והרצה חוזרת.
5. הרץ Build נקי עם הגרסאות המקובעות ב־`QUARTZ_VERSION` וב־`.node-version`. בדוק פלט אמיתי באמצעות check-build ממסלול B, ובדיקה ידנית של RTL, מובייל, חיפוש, מפות, קיפול מבוגרים ותמונות. בדוק גם PowerShell בסביבה מתאימה; אם לא זמינה, NOT VERIFIED.
6. רק לאחר קבלה מקומית, שקול הוספת workflow PR לקריאה בלבד. המועמד ב־INTEGRATION/CI_CANDIDATE אינו מותקן או מופעל. יש להוסיף את פקודת check-build המדויקת אחרי B. אין שינוי ל־deploy-quartz.yml במסגרת A; לפני שחרור יש לבדוק שהפרסום ל-main נשאר מוגן ושערי האיכות מחייבים.
7. בצע פיילוט לפי `00-08_PILOT_ACCEPTANCE.md`. אין לפתוח PR, לדחוף, למזג, לפרסם או לתייג ללא הרשאה מפורשת.

## 5. סטטוס אימות

- Build מקומי של הטמפלט הנקי ושל עותק האינטגרציה הסינתטי עברו ב־Quartz v4.5.0. נוספו locale עברי ותיקונים ממוקדים להפעלת Bash, לסייר, לחיפוש ולרכיב המסלול.
- בדיקות Python 3.12, בדיקת טיפוסי TypeScript ובדיקות Chromium בארבעה רוחבים עברו. בדיקת הפלט אימתה HTML, חיפוש, sitemap ו־RSS. ערכי בדיקה ייחודיים לטיוטה ולנתיב פרטי הוחרגו מהפלט.
- לרגרסיה על Quartz v5.4.2, הרץ את פקודות [מדריך ה־Build](../QUARTZ.md). בדוק PowerShell במערכת ההפעלה הנתמכת, את תוצרי ה־CI ואת יחידות התוכן של היעד לפי היקף המשימה.
