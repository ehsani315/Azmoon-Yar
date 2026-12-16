# آزمون‌یار (Azmoon-yar)

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Django](https://img.shields.io/badge/Django-5.x-092E20?logo=django&logoColor=white)](https://www.djangoproject.com/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

A Django question bank and exam simulator for Konkur-style tests (Iranian university entrance exams).

**آزمون‌یار** is a Persian, right-to-left web application. It gives students a filterable question bank, timed exams, question-by-question practice, bookmarks, daily notes, and exam analysis with Konkur scoring. Administrators manage subjects, chapters and questions, and can import data from JSON.

Questions are stored as **MathML**, so formulas render without a separate LaTeX build step.

---

## Table of contents

- [Features](#features)
- [Tech stack](#tech-stack)
- [Quick start](#quick-start)
- [Configuration](#configuration)
- [Adding data with management commands](#adding-data-with-management-commands)
- [Pages and URLs](#pages-and-urls)
- [Roles and permissions](#roles-and-permissions)
- [Data model](#data-model)
- [Exam scoring and timing](#exam-scoring-and-timing)
- [Math and text direction](#math-and-text-direction)
- [Project structure](#project-structure)
- [Development and deployment](#development-and-deployment)
- [Contributing](#contributing)
- [Troubleshooting](#troubleshooting)
- [License](#license)

---

## Features

- **Question bank** — filter by year, subject, chapter, question type, difficulty, degree, field or free-text search. Practice a question inline by clicking a choice. Shows 12 questions per page.
- **Exam wizard** — pick subjects and chapters, filter by type, field, degree, difficulty and year range. Optionally exclude questions you have seen, answered correctly, or got wrong, or select only questions you answered wrong before. Choose the count of questions, per-subject or per-difficulty selection, order mode, time limit and exam mode.
- **Two exam modes** — classic exam view (10 questions per page with an answer-sheet grid) and question-by-question mode with instant feedback and explanations.
- **Scoring** — Konkur-style percentage with negative marking, "taraz" (5000-based score), star rating and a per-subject breakdown on the analysis page. Filter the review by all, correct, wrong or unanswered questions.
- **Bookmarks and notes** — bookmark questions, attach personal notes to each bookmark, filter your bookmarks, and build a new exam from bookmarked questions.
- **Exam folders** — group exams in folders, rename them, and flag exams. The exam list has tabs for recent, flagged, not started, completed and half-finished exams, plus title search.
- **Dashboard** — performance summary by week, month or year and per subject, a Jalali calendar with daily notes, and recent exams. Shows test counts for today, this week and this month.
- **Question reports** — users can report a broken question. Admins see the latest 20 reports.
- **Admin panel** — create, edit and delete subjects, chapters and questions, with bulk text-direction control per subject.
- **Dark/light theme** — a toggle in the sidebar and mobile header, stored in `localStorage`.
- **Import commands** — validated JSON import for subjects, chapters, single questions and batches, with `--dry-run`.
- **Superuser API** — JSON endpoints for counts, listing questions and creating questions.

---

## Tech stack

| Layer | Choice |
| --- | --- |
| Backend | Django 5.x (Python 3.10+) |
| Database | SQLite by default (`db.sqlite3`). Change `DATABASES` in `config/settings.py` to use another database. |
| Frontend | Django templates, Tailwind CSS (vendored `static/js/tailwind.min.js`), Alpine.js (vendored `static/js/alpine.min.js`) |
| Fonts | Vazirmatn (vendored `static/fonts/Vazirmatn.woff2`) |
| Math | MathML stored in the database + MathJax 3 (`tex-mml-chtml`, from the jsDelivr CDN) |
| Config | `python-dotenv` reading `.env` |
| Dates | `jdatetime` (Jalali calendar) |
| Images | Pillow |
| Auth | Django's built-in `User` + a `Profile` model |

---

## Quick start

### 1. Prerequisites

- Python **3.10+** with `pip` and `venv`
- Git

### 2. Get the code

```bash
git clone https://github.com/ehsani315/Azmoon-Yar.git
cd Azmoon-Yar
```

### 3. Create and activate a virtual environment

```bash
python3 -m venv .venv

# Linux / macOS
source .venv/bin/activate

# Windows (PowerShell)
.venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

The packages are `Django`, `jdatetime`, `Pillow` and `python-dotenv`.

### 5. Configure the environment

```bash
cp .env.example .env
```

Generate a secret key and put it in `.env`:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

A minimal `.env` for local development:

```dotenv
DJANGO_SECRET_KEY=your-generated-key
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost
```

`.env` is gitignored. Never commit it.

### 6. Create the database

```bash
python manage.py makemigrations
python manage.py migrate
```

### 7. Create an administrator

```bash
python manage.py createsuperuser
```

A `Profile` is created automatically for every user. Superusers can open the admin panel and the Django admin.

### 8. Run the development server

```bash
python manage.py runserver
```

Open <http://127.0.0.1:8000> and log in at `/accounts/login/` (or register a new account first). Start at `/catalog/manage/` to add subjects, chapters and questions, or use the import commands below.

---

## Configuration

All configuration is read from `.env` (see `.env.example`):

| Variable | Default | Description |
| --- | --- | --- |
| `DJANGO_SECRET_KEY` | — | Signing key for sessions and CSRF tokens. **Required when `DJANGO_DEBUG=False`**. In debug mode, a throwaway key is used if it is missing. |
| `DJANGO_DEBUG` | `False` | Set to `True` for development (tracebacks, media file serving). Accepts `1`, `true`, `yes` or `on` as true. |
| `DJANGO_ALLOWED_HOSTS` | `127.0.0.1,localhost` | Comma-separated `Host` headers the site accepts. Add your domain here. |

When `DJANGO_DEBUG=False`, the project also turns on:

- `SECURE_SSL_REDIRECT`
- secure session and CSRF cookies
- one-year HSTS with subdomains and preload

If you terminate TLS at a proxy, make sure it forwards `X-Forwarded-Proto` and set `SECURE_PROXY_SSL_HEADER` to match.

Other settings live in `config/settings.py`:

| Setting | Value |
| --- | --- |
| `LANGUAGE_CODE` | `fa-ir` |
| `TIME_ZONE` | `Asia/Tehran` |
| `USE_TZ` | `True` |
| `LOGIN_URL` | `/accounts/login/` |
| `LOGIN_REDIRECT_URL` | `/dashboard/` |
| `LOGOUT_REDIRECT_URL` | `/accounts/login/` |
| `STATIC_URL` | `/static/` (files in `static/`; `STATIC_ROOT` is not set) |
| `MEDIA_URL` | `/media/` (files in `media/`) |
| `DEFAULT_AUTO_FIELD` | `BigAutoField` |
| Password validator | `MinimumLengthValidator` only |

---

## Adding data with management commands

Four commands live in `catalog/management/commands/`:

| Command | Purpose |
| --- | --- |
| `add_subject` | Create one subject |
| `add_chapter` | Create one chapter under a subject |
| `add_question` | Create one question from a JSON object file |
| `add_questions` | Create many questions from a JSON array file |

All of them:

- accept `--dry-run` to validate everything and write nothing;
- resolve subjects and chapters **case-insensitively**;
- print a `[validated] …` line before writing;
- stop and write nothing when validation fails (invalid JSON, a bad payload, or a missing image exits with a non-zero status; a duplicate subject or chapter is reported and skipped).

### `add_subject` — create one subject

```bash
python manage.py add_subject "ریاضی" --description "ریاضی عمومی" --order 1
```

| Argument / flag | Required | Description |
| --- | --- | --- |
| `name` (positional) | yes | Subject name. Unique, case-insensitive. |
| `--description` | no | Free-text description. Default `""`. |
| `--order` | no | Integer sort order. Default `0`; must be `>= 0`. |
| `--dry-run` | no | Validate only. |

Behavior: refuses an existing name (case-insensitive) with an error message and does **not** create a duplicate.

### `add_chapter` — create one chapter

```bash
python manage.py add_chapter "ریاضی" "مشتق" --order 2
```

| Argument / flag | Required | Description |
| --- | --- | --- |
| `subject` (positional) | yes | Existing subject name, case-insensitive. |
| `name` (positional) | yes | Chapter name, unique per subject (case-insensitive). |
| `--order` | no | Integer sort order. Default `0`; must be `>= 0`. |
| `--dry-run` | no | Validate only. |

Behavior: fails if the subject does not exist (create it with `add_subject` first) or if the chapter already exists under that subject.

### `add_question` — create one question from a JSON file

```bash
python manage.py add_question questions/one.json --dry-run
python manage.py add_question questions/one.json
```

| Argument / flag | Required | Description |
| --- | --- | --- |
| `json_file` (positional) | yes | Path to a file that contains **one** JSON object. |
| `--dry-run` | no | Validate only. |

Behavior: rejects arrays (use `add_questions` for arrays), validates the whole payload, copies referenced images into `media/`, then writes the question and its four choices in one transaction.

### `add_questions` — create many questions from a JSON file

```bash
python manage.py add_questions questions/batch.json --dry-run
python manage.py add_questions questions/batch.json
```

| Argument / flag | Required | Description |
| --- | --- | --- |
| `json_file` (positional) | yes | Path to a file that contains a **JSON array** of question objects. |
| `--dry-run` | no | Validate only. |

Behavior: validates **every** item first. If any item is invalid, nothing is written. If a database write fails midway, earlier questions remain (there is no outer transaction); the error names the failing item.

### Typical flow

```bash
python manage.py add_subject "سیستم عامل" --description "مبانی و مفاهیم سیستم‌عامل" --order 1
python manage.py add_chapter "سیستم عامل" "مبانی سیستم عامل" --order 1
python manage.py add_question questions/os.json --dry-run
python manage.py add_question questions/os.json
```

### Question JSON schema

A single question (`add_question`) is one object. A batch (`add_questions`) is an array of the same objects.

Example object:

```json
{
  "subject": "سیستم عامل",
  "chapter": "مبانی سیستم عامل",
  "text": "کدام بخش از سیستم‌عامل وظیفهٔ تخصیص حافظه به پردازه‌ها را بر عهده دارد؟",
  "text_image": null,
  "question_type": "konkuri",
  "difficulty": "easy",
  "degree": "کارشناسی",
  "field": "مهندسی کامپیوتر",
  "author_year": 1402,
  "explanation": "مدیر حافظه تعیین می‌کند هر پردازه چه بخشی از حافظهٔ اصلی را در اختیار بگیرد و فضای پردازه‌ها را از هم جدا نگه می‌دارد.",
  "explanation_image": null,
  "is_ltr": false,
  "choices": [
    {"order": 1, "text": "مدیر حافظه", "is_correct": true},
    {"order": 2, "text": "زمان‌بند پردازه", "is_correct": false},
    {"order": 3, "text": "مدیر فایل", "is_correct": false},
    {"order": 4, "text": "مدیر ورودی/خروجی", "is_correct": false}
  ]
}
```

| Field | Type | Required | Default | Notes |
| --- | --- | --- | --- | --- |
| `subject` | string | yes | — | Must already exist (case-insensitive). |
| `chapter` | string | yes | — | Must already exist under that subject (case-insensitive). |
| `text` | string | yes* | `""` | Plain text, HTML and MathML are allowed. *Required unless `text_image` is given. |
| `text_image` | string / null | no | `null` | Path to an existing image (see [Images](#images)). |
| `question_type` | string | no | `konkuri` | `konkuri` or `talifi`. |
| `difficulty` | string | no | `medium` | `easy`, `medium` or `hard`. |
| `degree` | string | no | `کارشناسی ارشد` | `کارشناسی`, `کارشناسی ارشد` or `دکتری`. |
| `field` | string | no | `مهندسی کامپیوتر` | Free text; shown in filters. |
| `author_year` | integer | no | `1402` | Strings that contain an integer are accepted and converted. |
| `explanation` | string | no | `""` | Same markup rules as `text`. |
| `explanation_image` | string / null | no | `null` | Path to an existing image. |
| `is_ltr` | boolean | no | `false` | Forces left-to-right rendering for this question (for example, English). Must be a real boolean. |
| `choices` | array | yes | — | Exactly four objects. |

### Choice rules

- Exactly **four** choices, with `order` values `1`, `2`, `3`, `4`, each used once.
- Each choice needs `text` or an image. An empty text with an image is allowed.
- `is_correct` must be a boolean, and **exactly one** choice must be `true`.
- Each choice may have `"image": "path/to/file.png"`.

### Images

`text_image`, `explanation_image` and a choice's `image` take a **path to an existing file**:

- relative to the directory you run the command from (`questions/img/q1.png`), or
- absolute (`/home/user/img/q1.png`).

Validation fails if the file is missing, so run commands from the directory that contains your images.

On write, files are copied into:

- `media/questions/` for `text_image`
- `media/explanations/` for `explanation_image`
- `media/choices/` for choice images

If a filename already exists there, a short uuid suffix is added instead of overwriting. If any copy fails, the question is not created and already-copied images are removed.

---

## Pages and URLs

### HTML pages

| URL | Who | What |
| --- | --- | --- |
| `/` | any | Redirects to the dashboard |
| `/accounts/login/` | public | Login form |
| `/accounts/register/` | public | Registration form |
| `/accounts/logout/` | user | Logout and redirect to login |
| `/dashboard/` | logged in | Performance summary (`?period=weekly\|monthly\|yearly`, `?subject=<id>`), Jalali calendar with daily notes, recent and flagged exams |
| `/catalog/bank/` | logged in | Question bank with filters and inline practice |
| `/catalog/manage/` | admin | Subjects, chapters, questions, direction control, recent reports |
| `/catalog/manage/question/add/` | admin | Create a question |
| `/catalog/manage/question/<id>/edit/` | admin | Edit a question |
| `/catalog/manage/question/<id>/delete/` | admin | Delete a question (POST) |
| `/exams/` | logged in | Exam list, folders, creation wizard |
| `/exams/<id>/take/` | owner | Classic timed exam |
| `/exams/<id>/take-q/` | owner | Question-by-question mode |
| `/exams/<id>/analysis/` | owner | Results, per-subject breakdown, question review (`?filter=all\|correct\|wrong\|unanswered`) |
| `/bookmarks/` | logged in | Bookmarked questions, notes, exam from bookmarks |
| `/admin/` | superuser | Django admin |

Every exam page is scoped to its owner.

### Form endpoints (POST)

| URL | Who | What |
| --- | --- | --- |
| `/catalog/manage/subject/add/` | admin | Create a subject |
| `/catalog/manage/subject/<id>/delete/` | admin | Delete a subject with its chapters and questions |
| `/catalog/manage/subject/<id>/direction/` | admin | Set `is_ltr` on every question of the subject (`direction=ltr\|rtl`) |
| `/catalog/manage/chapter/add/` | admin | Create a chapter |
| `/catalog/manage/chapter/<id>/delete/` | admin | Delete a chapter with its questions |
| `/exams/folder/create/` | logged in | Create an exam folder |
| `/exams/folder/<id>/rename/` | owner | Rename a folder |
| `/exams/folder/<id>/delete/` | owner | Delete a folder |
| `/exams/<id>/delete/` | owner | Delete an exam |
| `/exams/<id>/pause/` | owner | Pause an exam (status `half_finished`) |
| `/exams/<id>/finish/` | owner | Finish an exam and redirect to analysis |

### JSON API endpoints

All JSON endpoints use session authentication and CSRF protection, except the superuser create endpoint which is `csrf_exempt`.

| Method and URL | Who | What |
| --- | --- | --- |
| `POST /catalog/report/` | logged in | Report a question (`question_id`, `reason`) |
| `GET /dashboard/api/performance/` | logged in | Performance counts (`period`, `subject`) |
| `POST /dashboard/note/save/` | logged in | Save a daily note (`date`, `text`) |
| `POST /dashboard/note/<id>/delete/` | owner | Delete a daily note |
| `POST /exams/api/filter-count/` | logged in | Count questions matching wizard filters, per subject and per difficulty |
| `POST /exams/api/create/` | logged in | Create an exam from wizard filters |
| `POST /exams/<id>/api/answer/` | owner | Save or clear an answer, skip, mark choices, or save a note |
| `POST /exams/<id>/toggle-flag/` | owner | Toggle the flag on an exam |
| `POST /exams/<id>/toggle-folder/` | owner | Add or remove an exam from a folder (`folder_id`) |
| `POST /bookmarks/toggle/` | logged in | Toggle a bookmark (`question_id`, optional `eq_id`) |
| `POST /bookmarks/note/` | logged in | Update a bookmark note (`question_id`, `note`) |
| `POST /bookmarks/create-exam/` | logged in | Create an exam from bookmarked questions |
| `GET /api/superuser/stats/` | superuser | Counts of users, subjects, chapters, questions and exams |
| `GET /api/superuser/questions/` | superuser | The latest 100 questions with their choices |
| `POST /api/superuser/questions/create/` | superuser | Create a question; creates the subject and chapter if they do not exist |

Exam wizard filters accept `subject_id`, `chapter_ids`, `question_type`, `fields`, `degrees`, `difficulties`, `year_from`, `year_to` and `conditional_exclude` (`none`, `seen`, `correct`, `seen_wrong`, `wrong_or_unanswered`). Question selection can be a total `questions_count`, `equal_per_subject` with `per_subject_counts`, or `by_difficulty` with `difficulty_counts`. Order modes: `random`, `hard_to_easy`, `easy_to_hard`, `new_to_old`, `old_to_new`.

The superuser create endpoint validates that subject, chapter, text and exactly four choices with text are present and exactly one choice is correct. Its default `author_year` is `1403`.

---

## Roles and permissions

| Role | How it is set | Can do |
| --- | --- | --- |
| Regular user | registration | Question bank, exams, bookmarks, dashboard, question reports |
| Admin | `Profile.is_admin = True` or superuser | Everything above, plus `/catalog/manage/` (subjects, chapters, questions, direction) |
| Superuser | `python manage.py createsuperuser` | Admin panel, Django admin, JSON superuser API |

Registration accepts usernames of 3–30 ASCII letters and digits (`[A-Za-z0-9]{3,30}`) and is case-insensitive unique. Passwords must pass Django's minimum length validator and match the confirmation field. After login, the `next` parameter is validated to prevent open redirects.

---

## Data model

### `accounts`

- **Profile** — one-to-one with `User`: `is_admin`, `full_name`. Created automatically with a `post_save` signal (for superusers `is_admin` defaults to `True`).

### `catalog`

- **Subject** — `name` (unique, case-insensitive), `description`, `order`.
- **Chapter** — FK `subject`, `name` (unique per subject, case-insensitive), `order`.
- **Question** — FK `chapter`; `text`, `text_image`, `question_type`, `difficulty`, `degree`, `field`, `author_year`, `explanation`, `explanation_image`, `is_ltr`, `created_at`; property `correct_choice`.
- **Choice** — FK `question`, `text`, `image`, `is_correct`, `order` (1–4, unique per question).
- **QuestionReport** — `user`, `question`, `reason`, `created_at`.

### `exams`

- **Exam** — `owner`, `title` (unique per owner, case-insensitive), `exam_type` (`exam` / `question_by_question`), `total_time_seconds`, `elapsed_seconds`, `status` (`not_started`, `in_progress`, `completed`, `half_finished`), `created_at`, `started_at`, `finished_at`, `is_flagged`, `question_order_mode`, M2M `folders`.
- **ExamQuestion** — `exam`, `question` (unique per exam), `order`, `selected_choice`, `marked_choice_ids` (rejected choices), `is_marked`, `is_flagged`, `is_skipped`, `answered_at`, `note`.
- **ExamFolder** — `owner`, `name`. Names are unique per owner (case-insensitive).

### `bookmarks`

- **BookmarkedQuestion** — `user`, `question`, `note`, `created_at`; unique per user and question.

### `dashboard`

- **DailyNote** — `user`, `date`, `text`, `created_at`.

---

## Exam scoring and timing

For each question, the result is correct, wrong or unanswered:

```
percent      = (3 * correct - wrong) / (3 * total) * 100
raw_percent  = correct / total * 100
taraz        = clamp(round(5000 + percent * 50), 0, 10000)
```

Rating bands:

| Percent | Stars | Label (Persian) |
| --- | --- | --- |
| `>= 75` | ★★★★★ | فوق‌العاده (رتبه برتر) |
| `>= 55` | ★★★★ | خیلی خوب (قبولی رقابتی) |
| `>= 35` | ★★★ | متوسط (در مسیر پیشرفت) |
| `>= 15` | ★★ | ضعیف (نیازمند تمرین) |
| below `15` | ★ | نمره منفی / بازبینی جدی |

The analysis page also shows these values for each subject.

### Exam timing

- `elapsed_seconds` is stored on pause.
- Resuming sets `started_at` to now.
- Remaining time is `total - (elapsed_seconds + seconds_since_start)`, floored at 0.
- When time runs out, the client posts to `finish` and is redirected to the analysis page.
- If `exam_type` is `question_by_question`, no time limit is set.
- In classic exam mode, each page of the answer sheet shows 10 questions.

---

## Math and text direction

- Question text, choices and explanations are stored with raw MathML (`<math>`, `<mi>`, `<mfrac>`, `<mtable>`, …) and rendered unescaped by the templates.
- `templates/base.html` loads MathJax 3 (`tex-mml-chtml`) from jsDelivr. Browsers with native MathML support still render the equations if the CDN is unreachable.
- Everything is **RTL by default**. `Question.is_ltr = true` renders that question (and its choices) left-to-right with a serif font. Use it for English subjects.
- To flip a whole subject, use the **جهت** dropdown on the subject row in `/catalog/manage/` and press **اعمال**. It updates `is_ltr` on every question of that subject in bulk. Questions added later start RTL until you apply it again, or you can tick the checkbox in the question form.

---

## Project structure

```
config/            settings, root URLs, WSGI
manage.py
accounts/          Profile model, login/register/logout
catalog/           Subject/Chapter/Question/Choice models, bank, admin panel,
                   import commands, superuser JSON API, report endpoint
exams/             Exam/ExamQuestion models, wizard, taking, scoring, analysis
bookmarks/         bookmarked questions, notes, exam from bookmarks
dashboard/         performance, Jalali calendar, daily notes, template filters
templates/         all HTML (base, accounts, catalog, exams, exam_take,
                   analysis, bookmarks, dashboard, modals)
static/            css/app.css, fonts/Vazirmatn.woff2, img/, js/ (vendored
                   tailwind.min.js and alpine.min.js)
media/             uploaded question/choice/explanation images (gitignored)
requirements.txt
.env.example       environment template (the real .env is gitignored)
```

---

## Development and deployment

```bash
python manage.py check              # system checks
python manage.py check --deploy     # production checks (run with DJANGO_DEBUG=False)
python manage.py makemigrations     # after model changes
python manage.py migrate
python manage.py runserver
```

There are no automated tests yet. Run import commands with `--dry-run` before writing to the database.

### Deployment notes

- The project has `config/wsgi.py` only; there is no `asgi.py`.
- When `DJANGO_DEBUG=False`, `SECURE_SSL_REDIRECT`, secure cookies and HSTS are active. Serve the site over HTTPS and add your domain to `DJANGO_ALLOWED_HOSTS`.
- Django only serves `media/` when `DJANGO_DEBUG=True`. In production, serve `media/` through your web server or a proxy.
- `STATIC_ROOT` is not defined. Add it to `config/settings.py` and run `collectstatic` if your server expects a collected static directory.
- Tailwind and Alpine are vendored in `static/js/`; only MathJax loads from the jsDelivr CDN.

---

## Contributing

Bug reports, documentation fixes and question data are all welcome.

1. **Report it first** — open an issue with the exact error message, the URL and the steps that reproduce it.
2. **Fork and branch** — `git checkout -b fix/exam-timer`, one topic per pull request.
3. **Match the existing style** — Django conventions, Persian UI strings, no new dependency unless it is needed.
4. **Fill in the data properly** — every imported question needs four choices, exactly one `is_correct`, a short explanation and the source year.
5. **Verify before pushing** — run `python manage.py check` and `python manage.py add_question questions/os.json --dry-run`.
6. **Open the pull request** describing what changed, why, and which commands you ran.

Never include `.env`, `db.sqlite3`, `media/` or `__pycache__/` in a pull request. They are gitignored and stay out of the repository.

Only add question content you wrote yourself or may redistribute. The question `text`, choices and explanations accept plain text, HTML and MathML.

---

## Troubleshooting

| Symptom | Cause / fix |
| --- | --- |
| `ImproperlyConfigured: DJANGO_SECRET_KEY is missing` | `DJANGO_DEBUG=False` without a key. Add `DJANGO_SECRET_KEY` to `.env`. |
| `Invalid HTTP_HOST header` | The host is not in `DJANGO_ALLOWED_HOSTS`. Add it (comma-separated). |
| `no such table: …` | Run `python manage.py migrate`. |
| Media images 404 | Django serves `media/` only in debug mode. Use a proxy or set `DJANGO_DEBUG=True` locally. |
| Import says `unknown subject` / `unknown chapter` | Create them first with `add_subject` / `add_chapter`. Names are matched case-insensitively but must match exactly otherwise. |
| Import says `image file not found` | Run the command from the directory that contains the images, or use absolute paths. |
| Formulas show as `<math …>` text | The MathML was escaped somewhere. Check that templates render the field with `\|safe` and that MathJax loaded. |
| Persian text renders left-to-right | The question has `is_ltr = true`, or the whole subject was switched to LTR. Fix it in the question form or with the subject **جهت** control. |
| Duplicate subject/chapter or exam title rejected | Subject, chapter and exam names are unique case-insensitively. Pick a different name. |

---

## Repository hygiene

These files are not tracked by git: `db.sqlite3`, `media/`, `.venv/`, `__pycache__/`, `.env`, `.freebuff/` and `staticfiles/`.

After cloning, run `python manage.py migrate` to create a fresh database. Then add your own data, or import it with the management commands.

---

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE).
