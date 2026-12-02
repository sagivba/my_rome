# Template Manifest

מסמך זה מתעד מה נשמר, מה הותאם ומה הוצא בעת הפיכת פרויקט הטיול המקורי לטמפלייט כללי.

## נשמר והוכלל

- מבנה Obsidian-first: ה־Markdown Vault הוא מקור האמת.
- שכבות `00-Index`, יעד, טיולי יום, טבע, אנשים, מסלולים ו־Reference.
- Templates לסוגי Note מרכזיים.
- `visit_status` והצגת badge באתר.
- Route metadata וקישורי Google Maps.
- RTL ועברית כברירת מחדל.
- Quartz layout/theme conventions.
- GitHub Pages workflow.
- Source policy, verification queue ומדיניות תמונות.
- `AGENTS.md` כללי לעבודה עם Codex/AI על ה־repository.

## הותאם

- ניווט קשיח ליעד הוחלף ב־`site.config.json` כללי.
- `pageTitle` ו־`baseUrl` הוצאו ממידע אישי/פרויקטלי; GitHub Actions מחשב base URL אוטומטית.
- רכיב המסלול נשמר, אך ה־interactive Leaflet canvas הוסר כדי למנוע dependency נוסף; נשמרו סדר התחנות וקישורי Google Maps.
- Quartz אינו vendored בתוך הטמפלייט. `scripts/prepare-quartz.*` מוריד את `v5.4.2` הרשמי וה־pinned ומחיל `quartz-overrides/`. גם ה־CI משתמש בגרסת Node.js מתוך `.node-version`.
- `content/` symlinks קבועים הוחלפו ב־runtime copy זמני כדי שה־ZIP והעבודה ב־Windows יהיו portable.

## הוצא

- כל תוכן היעד והטיול המקורי.
- תמונות, screenshots ו־trip photo collections.
- פרטי מלון, תאריכים, אנשים, מסעדות ומסלולים ספציפיים.
- Analytics ID ו־repository-specific Pages URL.
- `tmp/`, review artifacts, generated inventories וקבצי עבודה זמניים.
- `.obsidian/workspace.json` ומצב UI אישי.
- עותק Quartz המלא וה־package lock שלו; הם מגיעים מה־tag הרשמי בזמן build.

## עקרון התחזוקה

הטמפלייט צריך להישאר קטן ומכוון מתודולוגיה. קוד framework סטנדרטי נשאר upstream; רק ההבדלים הנדרשים לאתר טיול נשמרים כאן.


- Quartz version pin is stored in `QUARTZ_VERSION`; environment override is temporary and intended for upgrade validation.
