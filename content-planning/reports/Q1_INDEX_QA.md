# Q1 — ביקורת אינדקס (בדיקה עצמית, לא שער עצמאי)

**תוצאה: CONDITIONAL / NOT PASSED.** בדיקה מבנית מלאה של החבילה; בדיקה מחקרית מוגבלת לראיות שנפתחו ולממצאים המתועדים. הבודקת היא אותה מערכת שערכה את המחקר. לא ניתנה חתימת Q1 עצמאית.

בסיס `802f5a96a6745ea428af29f019a84365920673f5`; תאריך 2026-12-02. 228 יחידות מזוהות; 207 בקטלוג; 21 ממתינות; 156 נקודות ייחוס; 153 כתובות מקור; 31 ממצאים, מהם 9 major פתוחים (כולל חסם הרצת CLI).

## בדיקות וראיות

| בדיקה | תוצאה |
|---|---|
| זהות ומזהים ונתיבי יעד | PASS בחבילה; ללא בדיקת התנגשות מול checkout |
| סכמה ומקורות/שיוך scope | PASS באמצעות פונקציות מקור מקומיות; לא CLI מלא |
| מלאי ומכנים סגורים | PASS התאמה חשבונאית; לא מיצוי גאוגרפי |
| קואורדינטות | PASS התאמה לרשומת הראיה ולטווח גאוגרפי; לא אימות גאודטי עצמאי |
| כפילויות נקודת ייחוס | 20 זוגות רובע–אתר; הסבר ותיעוד, לא ניווט |
| כפילות שמות | תוקן שם טיול היום לאוסטיה; אין מיזוג מזהים |
| נכונות מקורות והקשר ליעד | PARTIAL: מקורות שנפתחו בשלבי המחקר; לא אימות עצמאי של כל URL |
| CLI המקורי ב-checkout | BLOCKED: העברת המאגר לריצה מקומית לא הצליחה |
| Q1 עצמאי | NOT PASSED |

## ממצאים

| מזהה | יחידה | חומרה | סטטוס | ממצא |
|---|---|---|---|---|
| Q1-0001 | DAYTRIP-0004 | minor | fixed | Shared Italian name Ostia Antica before revision |
| Q1-0002 | PLACE-1105 | info | fixed | Intentional shared published landmark pin, not district centroid |
| Q1-0003 | PLACE-1096 | info | fixed | Intentional shared published landmark pin, not district centroid |
| Q1-0004 | PLACE-1088 | info | fixed | Intentional shared published landmark pin, not district centroid |
| Q1-0005 | PLACE-1095 | info | fixed | Intentional shared published landmark pin, not district centroid |
| Q1-0006 | PLACE-1097 | info | fixed | Intentional shared published landmark pin, not district centroid |
| Q1-0007 | PLACE-1107 | info | fixed | Intentional shared published landmark pin, not district centroid |
| Q1-0008 | PLACE-1087 | info | fixed | Intentional shared published landmark pin, not district centroid |
| Q1-0009 | PLACE-1100 | info | fixed | Intentional shared published landmark pin, not district centroid |
| Q1-0010 | PLACE-1092 | info | fixed | Intentional shared published landmark pin, not district centroid |
| Q1-0011 | PLACE-1098 | info | fixed | Intentional shared published landmark pin, not district centroid |
| Q1-0012 | PLACE-1106 | info | fixed | Intentional shared published landmark pin, not district centroid |
| Q1-0013 | PLACE-1099 | info | fixed | Intentional shared published landmark pin, not district centroid |
| Q1-0014 | PLACE-1101 | info | fixed | Intentional shared published landmark pin, not district centroid |
| Q1-0015 | PLACE-1090 | info | fixed | Intentional shared published landmark pin, not district centroid |
| Q1-0016 | PLACE-1093 | info | fixed | Intentional shared published landmark pin, not district centroid |
| Q1-0017 | PLACE-1094 | info | fixed | Intentional shared published landmark pin, not district centroid |
| Q1-0018 | PLACE-1102 | info | fixed | Intentional shared published landmark pin, not district centroid |
| Q1-0019 | PLACE-1103 | info | fixed | Intentional shared published landmark pin, not district centroid |
| Q1-0020 | PLACE-1104 | info | fixed | Intentional shared published landmark pin, not district centroid |
| Q1-0021 | PLACE-1108 | info | fixed | Intentional shared published landmark pin, not district centroid |
| Q1-0022 | PLACE-0001 | major | open | Published map reference is not confirmed monument geometry or competing address exists; independent corroboration pending |
| Q1-0023 | PLACE-0002 | major | open | Published map reference is not confirmed monument geometry or competing address exists; independent corroboration pending |
| Q1-0024 | PLACE-0003 | major | open | Published map reference is not confirmed monument geometry or competing address exists; independent corroboration pending |
| Q1-0025 | PLACE-0016 | major | open | Published map reference is not confirmed monument geometry or competing address exists; independent corroboration pending |
| Q1-0026 | PLACE-0019 | major | open | Published map reference is not confirmed monument geometry or competing address exists; independent corroboration pending |
| Q1-0027 | PLACE-0020 | major | open | Published map reference is not confirmed monument geometry or competing address exists; independent corroboration pending |
| Q1-0028 | PLACE-1046 | major | open | Published map reference is not confirmed monument geometry or competing address exists; independent corroboration pending |
| Q1-0029 | PLACE-1083 | major | open | Published map reference is not confirmed monument geometry or competing address exists; independent corroboration pending |
| Q1-0030 | PLACE-0017 | minor | fixed | Earlier municipal pin displaced approximately 0.86 km |
| Q1-0031 | PLACE-0001 | major | open | Exact copied validation functions run on standalone files only; CLI entrypoint not executed |

## מועמדים שטרם הוכנסו לקטלוג

הסכמה אינה מאפשרת מקום פיזי ללא קואורדינטות. המזהים נשמרו. אין להמציא נקודות או להסיק כשרות מהופעה ברשימה.

| מזהה | מקום |
|---|---|
| PLACE-1044 | Polledrara di Cecanibbio |
| PLACE-1049 | Villa Doria Pamphilj necropolis |
| PLACE-1056 | Villa Gregoriana |
| PLACE-1058 | Temple of the Sibyl |
| PLACE-1062 | Forte Bravetta memorial park |
| PLACE-1065 | Gasometer |
| PLACE-1068 | Tor Marancia Park |
| PLACE-1070 | Ba'Ghetto |
| PLACE-1071 | Ba'Ghetto Milky |
| PLACE-1072 | Bellacarne |
| PLACE-1073 | Casalino Osteria |
| PLACE-1074 | C'e Pasta e pizza |
| PLACE-1075 | Dolce Kosher |
| PLACE-1076 | Little Tripoli |
| PLACE-1077 | Renato al Ghetto |
| PLACE-1078 | Su Ghetto |
| PLACE-1079 | Yotvata |
| PLACE-1082 | Casale di Roma Vecchia |
| PLACE-1085 | Appian Way |
| PLACE-1109 | House of Lorenzo Manilio |
| PLACE-1111 | Santa Maria in Campitelli |

## החלטת שער

אין לאשר Q1 מלא. נדרש לסגור את הממצאים המהותיים, להשלים את המועמדים והמקבצים הפתוחים, להריץ את ה-CLI המקורי בגרסת הבסיס ולבצע סקירה עצמאית. אין ליצור Stubs, להתחיל 05 או לפרסם על בסיס חבילה זו בלבד.
