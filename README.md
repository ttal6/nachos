# Nachos Episode Automation

מטרה: להפוך את התהליך ל-95% אוטומטי, עם 5% עבודה ידנית רק כש-Cloudflare דורש אימות אנושי.

## מה הסקריפט עושה

`scripts/auto_episode_links.py` מבצע אוטומציה ל:
1. פתיחת Chromium עם פרופיל קבוע (כדי לשמור session/cookies).
2. מעבר לעמוד עונה/פרקים.
3. עצירה קצרה לפתרון ידני של Cloudflare/Login (רק אם צריך).
4. חילוץ אוטומטי של לינקי פרקים.
5. שמירת cookies בפורמט Netscape + storage state.
6. הדפסת פקודת `yt-dlp` לשליפת לינקים ישירים/הורדה.

## התקנה מהירה

```bash
python -m pip install playwright
python -m playwright install chromium
```

## שימוש

```bash
python scripts/auto_episode_links.py "https://nachostv.com/your-season-page"
```

אופציונלי:

```bash
python scripts/auto_episode_links.py "https://nachostv.com/your-season-page" \
  --profile-dir .browser-profile \
  --output-dir output
```

## פלט

בתיקיית `output/`:
- `episode_links.txt` – כל לינקי הפרקים שנמצאו.
- `nachos_cookies.txt` – cookies מעודכנים לשימוש בכלי הורדה.
- `storage_state.json` – מצב session מלא לשימוש עתידי.

## המשך אוטומטי להורדה

שליפת לינקי סטרים:

```bash
yt-dlp --cookies output/nachos_cookies.txt -a output/episode_links.txt --get-url > output/stream_links.txt
```

הורדת הפרקים עצמם:

```bash
yt-dlp --cookies output/nachos_cookies.txt -a output/episode_links.txt
```

## שיטת עבודה מומלצת (95/5)

- 95% אוטומטי: הסקריפט עושה extraction + cookie export + generation של פקודות.
- 5% ידני: רק לפתור Cloudflare/2FA אם נדרש, ואז Enter והמשך אוטומטי.
- טיפ: להשתמש תמיד באותו `--profile-dir` כדי למזער אימותים חוזרים.
