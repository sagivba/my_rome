# הגדרת זהות אתר

ערכו את `site.config.json` בשורש ה־Vault. הסכמה `site.config.schema.json` נותנת השלמה ושגיאות בעורכים שתומכים ב־JSON Schema. אפשר להתחיל מהקובץ הקיים ולהגדיר רק את השדות שרוצים לשנות. קובץ מהפורמט הקודם וגם אובייקט ריק מקבלים את ברירות המחדל של הטמפלט. שדות שלא הוגדרו בתוך ערכת צבעים יורשים את ערכי Quartz של הטמפלט.

## שדות

| שדה | שימוש | ברירת מחדל |
|---|---|---|
| `siteTitle`, `explorerTitle` | שם האתר ותווית הסייר | מדריך הטיול שלי, תוכן האתר |
| `baseUrl` | דומיין ונתיב פרסום, בלי `https://` | הערך לדוגמה בקובץ. ב־GitHub Actions נקבע לפי המאגר באמצעות `QUARTZ_BASE_URL`. |
| `branding.logo` | `path` לקובץ תמונה תחת `assets/images/`. `showTitle: false` מציג לוגו בלבד עם שם נגיש לקישור הבית. | כותרת הטמפלט המקורית |
| `branding.favicon` | נתיב לקובץ PNG תחת `assets/images/` | הסמל של Quartz |
| `branding.titleSuffix` | סיומת לכותרות הדפדפן. כללו את המפריד הרצוי בסיומת. | מחרוזת ריקה |
| `theme.fontOrigin` | `googleFonts` או `local`. במצב `local` משתמשים בגופנים המותקנים אצל הקורא וב־fallback של Quartz. | `googleFonts` |
| `theme.typography` | `title`, `header`, `body`, `code`. אפשר לדרוס כל אחד בנפרד. | הגופנים שב־`quartz.config.yaml` |
| `theme.colors.lightMode`, `theme.colors.darkMode` | צבעי הרקע, הטקסט והקישורים לכל מצב. השתמשו ב־hex בן שש ספרות. `highlight` ו־`textHighlight` מאפשרים גם ערוץ שקיפות. | צבעי הטמפלט לכל מצב |
| `navigation` | מערך מסודר של `label` ו־`slug`. המערך הריק מסתיר את התפריט. | ששת הקישורים המקוריים |
| `hiddenTopLevel` | שמות תיקיות שיישארו מוסתרות בסייר | `Templates`, ‏`assets`, ‏`90-Reference` |
| `home.sections` | סדר הצגת `intro`, ‏`quickLinks`, ‏`statistics` ו־`content` בדף הבית. `statistics` מציג את „העיר במספרים” לפי הערכים שפורסמו ומקשר לקטלוג הידע. | `["content"]` כשלא הוגדר ערך |
| `home.intro` | `heading`, `text` אופציונלי ו־`photo` אופציונלי עם קובץ מקומי, טקסט חלופי, כיתוב, יוצר, מקור ורישיון | נדרש כש־`intro` מופיע בסדר הסעיפים |
| `home.quickLinks` | `heading`, מערך `items` של קישורים ו־`style` מסוג `cards` או `list` | הצגה ככרטיסים כשמוגדר הסעיף |
| `home.markdownPath` | Note ציבורי תחת `00-Index/` המשמש תוכן לדף הבית. ה־Note לא יגדיר `permalink`. | `00-Index/Home.md` |
| `components` | דגלי הפעלה לרכיבים | כל הרכיבים פעילים לפי כללי הפריסה של Quartz |

ערכי `slug` בקישורים הם נתיבי Vault מהשורש ללא סיומת `.md`, למשל `00-Index/Day-Trips`. השתמשו ב־`index` לדף הבית. Quartz בונה את הכתובות הקנוניות ומשאיר את נתיבי הכתיבה ב־Vault. `hiddenTopLevel` משפיע על התצוגה בסייר בלבד. כללי הפרסום והטיוטות נשלטים לפי מדיניות ה־Vault.

אפשר לכבות ב־`components` את `navigation`, ‏`explorer`, ‏`routeMap`, ‏`visitStatus`, ‏`search`, ‏`darkMode`, ‏`graph`, ‏`backlinks`, ‏`tableOfContents`, ‏`breadcrumbs`, ‏`contentMeta`, ‏`tagList` ו־`footer`. כיבוי `search` מסתיר את ממשק החיפוש ומשאיר את אינדקס Quartz המשמש גם רכיבים אחרים. כיבוי תצוגה אינו אמצעי להגבלת גישה. נכסי מיתוג הם תמונות המיועדות לפרסום לפי [מדיניות הרישוי](90-Reference/Image-and-License-Policy.md).

## אימות ובנייה

```bash
node scripts/site-config.mjs
bash scripts/build-site.sh
```

ב־PowerShell אפשר להריץ `node scripts/site-config.mjs` ולאחר מכן `.\scripts\build-site.ps1`. סקריפטי ההכנה בודקים את הקובץ ואז מחילים את הצבעים, הרכיבים והמיתוג על עותק ה־runtime בלבד. בעת שינוי תצורה או תמונת מיתוג בזמן preview, הפעל מחדש את שרת הפיתוח.

דוגמה קצרה שמוסיפה פתיח ומציגה אחריו את ה־Markdown הקיים:

```json
{
  "$schema": "./site.config.schema.json",
  "siteTitle": "מדריך טיולים מקומי",
  "home": {
    "sections": ["intro", "content"],
    "intro": {
      "heading": "מתכננים את הטיול",
      "text": "כל המסלולים והאתרים במקום אחד."
    }
  },
  "components": { "graph": false }
}
```

שתי תצורות מלאות נמצאות ב־[workflow/FIXTURES/site-identity](workflow/FIXTURES/site-identity). לשחזור מקומי השתמשו בעותק עבודה נפרד לכל תצורה, העתיקו את קובץ ה־JSON הרצוי לשורש בשם `site.config.json`, והריצו את הפקודות הבאות מהשורש:

```bash
python workflow/FIXTURES/site-identity/make-assets.py .
cp workflow/FIXTURES/site-identity/Synthetic-Desert-Home.md 00-Index/
node scripts/site-config.mjs
bash scripts/build-site.sh
```

מקור דף הבית החלופי והלוגואים הם נתוני בדיקה. [דוח האימות](workflow/SITE_IDENTITY_VALIDATION.md) כולל את ההשוואה החזותית.
