# UniKG

> ✏️ **TODO (Bonu):** one-line pitch in your own words, e.g. "A platform that helps school graduates in Kyrgyzstan find a university, compare programs and track their applications."

<!-- ✏️ TODO (Bonu): add a screenshot of the home page, e.g. docs/screenshot.png -->
<!-- ![UniKG home page](docs/screenshot.png) -->

## The problem

> ✏️ **TODO (Bonu):** 2–3 sentences. Why did you build this? What is hard for applicants in Kyrgyzstan today (information spread across many sites, deadlines, ORT scores...)? Who is it for?

## Features

- **Catalog** of universities and colleges in Kyrgyzstan with filters (city, direction, language, state/private) and side-by-side **comparison**
- **Programs** list with passing scores and score history
- **Tools:**
  - *Match* – enter your ORT score and see where your chances are good
  - *Career test* – a short quiz that suggests study directions
  - *Cost calculator* – tuition plus living costs per city
  - *Prep* – ORT-style practice questions with a mistakes list and a daily streak
- **Personal cabinet:** applications, uploaded documents (private storage), deadline calendar with `.ics` export
- **Parent** and **agent** accounts that can follow a student's progress
- **Grants** page and a **blog**
- **3 languages:** Russian, Kyrgyz, English
- Works as an installable **PWA** with an offline page
- Deadline reminders by e-mail and Telegram (management command)

## Tech stack

- Python 3, Django 5
- SQLite (development)
- Django templates, HTML, CSS, vanilla JavaScript
- Pillow for images

## Run locally

```bash
git clone https://github.com/UnityBonu/UniKG---django.git
cd UniKG---django
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_data      # loads 43 universities/colleges and blog posts
python manage.py runserver
```

Open http://127.0.0.1:8000/.

Settings are read from environment variables. See [`.env.example`](.env.example) for the full list. In development nothing is required: `DJANGO_DEBUG` defaults to `1` and a dev-only secret key is used.

## Tests

```bash
python manage.py test
```

## Project structure

| App | What it does |
|---|---|
| `core` | Home page, grants, PWA (manifest, service worker), languages, seed/reminder commands |
| `catalog` | Universities, colleges, programs, comparison |
| `applications` | Personal cabinet: applications, documents, calendar |
| `accounts` | Login/registration, profile, parent and agent roles |
| `tools` | Match, career test, cost calculator, ORT prep |
| `blog` | Articles for applicants |

## What I learned

> ✏️ **TODO (Bonu):** 3–5 bullet points in your own words. For example: splitting a Django project into apps, keeping secrets in environment variables, translations with `.po` files, private file uploads...

## Next steps

> ✏️ **TODO (Bonu):** what would you add next? (live demo, more tests, mobile layout, ...)
