# Vacation Travel Guide Template

[לאתר My Rome](https://sagivba.github.io/my_rome/) — מדריך בעברית למקומות, למסלולי הליכה ולטיולי יום ברומא ובסביבתה.

**לפני הקמת אתר חדש:** קראו ואשרו את [מדריך התהליך V2](workflow/00_START_HERE.html). מסמכי השלבים והפרומפטים הממוספרים נמצאים בתיקיית `workflow/`.

פרטי טיול אישיים נשמרים מקומית בלבד ב־`.travel-private/`, מחוץ ל־Git ולנתיבי הפרסום. `90-Reference/Trip-Facts.md` מיועד למידע ציבורי בלבד.

טמפלייט GitHub/Obsidian/Quartz לבניית מאגר ידע ואתר חופשה בעברית. הוא נגזר מארכיטקטורת Travel Knowledge Vault שנבחנה בפרויקט טיול אמיתי, אך אינו מכיל תוכן יעד, תמונות טיול, Analytics ID, נתיבי Pages או artifacts היסטוריים מהפרויקט המקורי.

למיפוי מלא של החלטות keep/adapt/exclude ראו `TEMPLATE-MANIFEST.md`.

## מה נשמר מהפרויקט המקורי

- Obsidian Vault הוא מקור האמת.
- חלוקה בין Indexes, יעד, טיולי יום, אנשים, מסלולים ו־Reference.
- YAML front matter עם `visit_status`, `content_status`, verification ו־`recheck_before_visit`.
- WikiLinks וקבצי Template קנוניים.
- RTL/Hebrew-first publishing.
- Visit Status badge, ניווט ראשי ורכיב Route שמייצר קישורי Google Maps.
- GitHub Pages deployment.
- מדיניות מקורות ותמונות.

## מה הוסר בכוונה

- כל Notes הספציפיים ליעד המקורי.
- כל תמונות הטיול וה־assets הכבדים.
- Google Analytics ID של הפרויקט המקורי.
- `tmp/`, דוחות ביקורת, inventories וקבצי עבודה היסטוריים.
- עותק מלא של Quartz. במקום זאת נעשה bootstrap לגרסה הרשמית וה־pinned `v5.4.2` בזמן build.
- symlinks קבועים ב־repository. בזמן build נוצר עותק זמני ב־`.quartz-runtime/content`, מה שעובד היטב גם ב־Windows.

## 1. יצירת repository חדש

1. חלצו את ה־ZIP לתיקייה חדשה.
2. העלו את התוכן ל־repository חדש ב־GitHub.
3. אם ברצונכם להשתמש בו כ־GitHub Template Repository: `Settings -> General -> Template repository`.
4. פתחו את שורש ה־repository כ־Vault ב־Obsidian.

## 2. התאמה ראשונית

ערכו את `site.config.json`. [מדריך זהות האתר](SITE_CONFIGURATION.md) מכסה לוגו, favicon, צבעים, טיפוגרפיה, ניווט, דף הבית ורכיבים אופציונליים. בדקו את הקובץ עם `node scripts/site-config.mjs`.

- `siteTitle` — שם האתר.
- `baseUrl` - fallback לבנייה מקומית/ידנית. ב־GitHub Actions הערך נגזר אוטומטית משם המשתמש וה־repository.
- `navigation` - תוויות ויעדי הניווט.
- `hiddenTopLevel` - תיקיות שלא יוצגו ב־Explorer.

אחר כך מלאו את `90-Reference/Trip-Facts.md` ושנו את דפי ה־Index לפי היעד.

## 3. עבודה ב־Obsidian

השתמשו ב־Templates בהתאם לסוג ה־Note:

- `Templates/Place.md`
- `Templates/Place-Short.md`
- `Templates/Route.md`
- `Templates/Day-Trip.md`
- `Templates/Person.md`
- `Templates/Reference.md`
- `Templates/Source-Record.md`

שמות קבצים נשארים באנגלית/ASCII; התוכן והתצוגה יכולים להיות בעברית.

## 4. Build מקומי

דרישות:

- Git
- Node.js 24 LTS (גרסת CI ובדיקות ב־`.node-version`)
- npm 10.9.2+ (מומלץ ה־npm המצורף לגרסת Node שב־`.node-version`)
- Python 3.12 עם `python -m pip install -r workflow/requirements-workflow.txt`

Linux / WSL / macOS:

```bash
bash scripts/build-site.sh
```

PowerShell:

```powershell
.\scripts\build-site.ps1
```

לתצוגה מקומית עם שרת פיתוח:

```bash
bash scripts/serve-site.sh
```

או:

```powershell
.\scripts\serve-site.ps1
```

ההרצה הראשונה מורידה את Quartz `v5.4.2` אל `.quartz-runtime/` ומריצה `npm ci` והתקנת פלאגינים דרך ה־CLI המקומי. התיקייה ignored ואינה אמורה להיכנס ל־Git.

## 5. פרסום ב־GitHub Pages

ה־workflow `quality-gates.yml` מריץ בדיקות Python, ולידציה של ה־Vault ו־Build נקי ב־Linux וב־Windows בכל PR. הוא בודק גם קישורים בתוצר ואת החרגת הטיוטות והתוכן הפרטי. הבדיקות זמינות גם כאשר GitHub Pages כבוי.

כדי להפעיל פרסום מ־`main`:

1. בחרו `GitHub Actions` תחת `Settings → Pages → Build and deployment → Source`.
2. הגדירו את משתנה המאגר `DEPLOY_PAGES` לערך `true` תחת `Settings → Secrets and variables → Actions → Variables`.

Push ל־`main` והרצה ידנית מ־`main` מפעילים את `deploy-quartz.yml`. הפרסום מותנה בהצלחה של שני ה־runners ומשתמש בתוצר שנבדק ב־Linux. ה־workflow מחשב את כתובת ברירת המחדל `owner.github.io/repository-name` או `owner.github.io` למאגר אתר המשתמש.

## 6. מבנה התוכן

```text
00-Index/         דפי ניווט ראשיים
01-Destination/   מקומות ורקע ביעד המרכזי
02-Day-Trips/     טיולי יום ואזורים מחוץ ליעד
60-Nature/        טבע ונוף
70-People/        אנשים משמעותיים
80-Routes/        מסלולים
90-Reference/     עובדות טיול, policies, decisions, verification
Templates/        תבניות Notes
assets/           תמונות, קבצים ורישוי (ראו 90-Reference/Image-and-License-Policy.md)
```

אם מוסיפים תיקיית תוכן ראשית חדשה, יש להוסיף אותה גם ל־`scripts/content-paths.txt` כדי שתיכלל בבניית Quartz.

## 7. סטטוס ביקור

הערכים הנתמכים ב־`visit_status`:

- `planned` - מתוכנן
- `possible-stop` - עצירה אפשרית
- `candidate` - מועמד
- `visited` - בוצע
- `partial` - בוצע חלקית
- `skipped` - לא בוצע

Quartz מציג badge אוטומטי כאשר הערך קיים.

## 8. Route + Google Maps

ב־`Templates/Route.md` קיים `route_map.stops`. לכל תחנה מלאו:

```yaml
- page: Place-One
  label: שם התחנה
  lat: 48.0000
  lon: 16.0000
```

כאשר קיימות לפחות שתי תחנות תקינות, האתר מציג רשימת תחנות וקישור ל־Google Maps. מסלולים ארוכים מפוצלים אוטומטית למקטעים כדי לא לאבד תחנות ביניים במובייל.

## 9. מידע משתנה

שעות פתיחה, מחירים, תחבורה, תערוכות, סגירות וכרטיסים אינם עובדות קבועות. שמרו תאריך אימות והוסיפו בדיקות סמוך לנסיעה ל־`90-Reference/Verification-Queue.md`.

## 10. תמונות

לפני פרסום תמונה, ודאו רישיון ומקור. רשמו את המטא־דאטה ב־`assets/licenses/images.yml`. אל תעתיקו תמונות מתוצאות חיפוש או מאתרים מסחריים ללא זכות שימוש מפורשת.

## 11. עדכון Quartz בעתיד

הטמפלט מקבע Quartz `v5.4.2` ב־`QUARTZ_VERSION` ואת Node.js `24.23.0` ב־`.node-version`. לפני שינוי pin מריצים Build נקי ובודקים RTL, מובייל, חיפוש, WikiLinks, מפות, תמונות וסינון טיוטות ותוכן פרטי.

Quartz 5 מפרסם כתובות באותיות קטנות. ב־GitHub Pages הפלאגין Alias Redirects משמר את כתובות הדפים הישנות שנבדלו באותיות גדולות. קישורי WikiLink שמפנים לקובצי ה־Vault ממשיכים להשתמש בשמות הקבצים הקיימים. לפרטים על ההכנה, הפלאגינים והבדיקות ראה [QUARTZ.md](QUARTZ.md).

## 12. איפה משנים את התנהגות האתר

- `site.config.json` — הגדרות זהות האתר לפי [הסכמה](site.config.schema.json).
- `quartz-overrides/quartz.config.yaml` — פלאגינים, ערכת עיצוב, שפה ופריסת ברירת מחדל.
- `quartz-overrides/quartz.ts` — חיבור הגדרות האתר והרכיבים המותאמים.
- `quartz-overrides/quartz/components/` - רכיבי travel custom.
- `quartz-overrides/quartz/styles/custom.scss` - CSS גלובלי.
- `.github/workflows/deploy-quartz.yml` - CI/CD.

## הערת רישוי

Quartz הוא פרויקט MIT של `jackyzha0`; רישיון Quartz נשמר ב־`LICENSE.txt`. הטמפלייט מוריד את Quartz הרשמי בזמן build ומחזיק רק overrides מועטים שנגזרו מהאינטגרציה המקורית.
