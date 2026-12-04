# בנייה מקומית ו־GitHub Pages

- Quartz `v5.4.2` מקובע ב־`QUARTZ_VERSION`.
- Node.js `24.23.0` מקובע ב־`.node-version` ומשמש גם ב־GitHub Actions.
- דרישות מקומיות כוללות Git, ענף Node.js 24 LTS ו־npm 10.9.2 ומעלה. מומלץ להשתמש ב־npm שמגיע עם גרסת Node המקובעת. להכנת התוכן ולבדיקות ה־workflow השתמשו ב־Python 3.12 עם `workflow/requirements-workflow.txt`.

## הפעלה

Linux / WSL / macOS:

```bash
bash scripts/build-site.sh
bash scripts/serve-site.sh
```

PowerShell:

```powershell
.\scripts\build-site.ps1
.\scripts\serve-site.ps1
```

סקריפט ההכנה מוריד את תג Quartz המדויק ל־`.quartz-runtime/`, מחיל את `quartz-overrides/`, ומעתיק אליו את תיקיות התוכן שמוגדרות ב־`scripts/content-paths.txt`. ההעתקה מדלגת על טיוטות, קבצים שמסומנים כפרטיים ונתיבים פרטיים. דף הבית מבוסס כברירת מחדל על `00-Index/Home.md`. סקריפט ההכנה מאמת את `site.config.json` ובונה את דף הבית רק ממקור שעבר את סינון הפרסום. ההכנה מריצה `npm ci` עם ה־lockfile של התג בריצה הראשונה ואת `node quartz/bootstrap-cli.mjs plugin install` לפני הבנייה. הפלאגינים שבשימוש מגיעים עם Quartz ונעולים ב־lockfile של התג. פלט הבנייה נמצא ב־`.quartz-runtime/public/`.

`site.config.json` מגדיר את [זהות האתר](SITE_CONFIGURATION.md), כולל מיתוג, ניווט וכתובת ברירת מחדל. `QUARTZ_BASE_URL` מאפשר לדרוס את כתובת הפרסום לצורך CI או בדיקה, בפורמט `owner.github.io/repo`. כדי לבדוק שרת מקומי תחת נתיב משנה, למשל:

```bash
QUARTZ_BASE_URL=localhost:8080/travel bash scripts/serve-site.sh --baseDir travel
```

## תצורת Quartz 5

- הגדרות, פלאגינים ופריסה נמצאים ב־`quartz-overrides/quartz.config.yaml`. `quartz-overrides/quartz.ts` מחבר את הגדרות האתר, הניווט, תג הביקור, המפה, סינון הסייר ומניעת כותרת כפולה.
- שמות ונתיבי קובצי ה־Vault נשארים כפי שהם. Quartz 5 מפיק כתובות קנוניות באותיות קטנות ומוסיף הפניות מכתובות ישנות ב־filesystem רגיש לאותיות, כמו ב־Linux ב־GitHub Actions. במערכות קבצים שאינן רגישות לאותיות Quartz מדלג על הפניות המקרה.
- שינוי pin מחייב Build נקי ובדיקות הקבלה. אפשר לנסות תג Quartz 5 מדויק דרך `QUARTZ_VERSION` במשתני הסביבה. כדי לחזור ל־Quartz 4, השתמשו ב־checkout של commit מלפני השדרוג כדי לקבל גם את ה־overrides והסקריפטים המתאימים לגרסה.
- Graph ב־Quartz 5 טוען D3 ו־PixiJS מ־jsDelivr עם בדיקת SRI. יש לבדוק את טעינת הגרף גם בסביבות עם גישה מוגבלת ל־CDN.

[מדריך המיגרציה הרשמי ל־Quartz 5](https://github.com/jackyzha0/quartz/blob/v5.4.2/docs/getting-started/migrating.md)

## קישורי מפה וניווט רגלי

הרכיב `PlaceMapLinks` מופיע בדפי המקומות הרשומים ב־`quartz-overrides/quartz/components/placeMapLocations.json`. המפתח הוא הנתיב המדויק של קובץ ה־Markdown ב־Vault. לכל מקום שומרים `location` עם קואורדינטות WGS84 ומקור. אם ידועה כניסה או נקודת גישה מתועדת, מוסיפים `navigation`. בהיעדרה קישור ההליכה משתמש ב־`location`.

אחרי בנייה, אפשר לבדוק את כל הדפים והקישורים בפקודה `python scripts/check-place-map-links.py --expected-count 70`. כשמרחיבים את הרשימה, אפשר לעדכן את המספר או להשמיט את הדגל.

חלק מהקואורדינטות מבוססות על [נתוני OpenStreetMap contributors](https://www.openstreetmap.org/copyright). המקור לכל נקודה רשום ליד הקואורדינטות.
