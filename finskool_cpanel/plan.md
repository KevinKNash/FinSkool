# TheFinSkool — Django Online Education Platform Project Plan

## 1. Overview & Goals
Build **TheFinSkool**, a modular Python Django web application where learners browse, search, purchase ($1 per pre-recorded 15–20 minute trading video lesson or full-course bundle, no subscription), and watch pre-recorded lecture videos in their personal library.

### Agreed Design & Technical Decisions
1. **Access & Pricing Model**: Pay-per-lesson only (`$1.00` USD default per lesson, configurable in Django Admin) plus "Add all remaining lessons" course bundle action, with no recurring subscription.
2. **Layout & Visual Theme**:
   - **Layout**: Follows `TheFinSkool.html` — sticky top navigation bar (brand, live search, cart drawer trigger with badge, login/account dropdown), hero strip with 3 KPI stat cards, education risk disclaimer bar, 2-column catalog workspace (sticky left course filter rail + right responsive lesson card grid), My Library section/page, slide-over Cart drawer, Auth modal, and Video Player modal.
   - **Theme**: Follows `Landing Page Design Tips for High Conversions.jpeg` — vibrant blue (`#2563EB` / `#2B7FFF`), crisp white rounded cards (`rounded-2xl`), electric lime-green (`#B4F03D`) accents & highlight pills, dark slate typography (`#0F172A`), and `Sora` + `Source Sans 3` fonts.
3. **Video Hosting & Playback**: Hybrid support in Django Admin for both **uploaded video files** (`FileField`, served via an access-controlled HTTP Range-supporting streaming view for HTML5 `<video>`) and **external video/embed URLs** (YouTube, Vimeo, or direct MP4/stream URLs), with a clean styled placeholder screen when a lesson does not yet have a video attached.
4. **Checkout & Payments**: Database-backed `Cart` → `Order` → `UserLessonAccess` pipeline with an instant **Demo Checkout** (generates an order & receipt and unlocks lessons immediately), abstracted behind a `PaymentProvider` service interface so Stripe/other providers can be swapped in later.
5. **Authentication & Student Experience**: Custom email-based authentication (`accounts.User` with `email` as login identifier + `full_name`), guest session cart automatically merged into the user's cart upon login/signup, dedicated **Student Dashboard** (`/dashboard/`), and **My Library** (`/library/`) with watch-progress tracking (`watched_seconds`, `completed`).
6. **Catalog Seeding & Thumbnails**: Idempotent `seed_catalog` management command pre-seeding all **7 courses** and **84 lessons** from `TheFinSkool.html`, rendering deterministic SVG chart thumbnails by default while supporting optional custom image uploads (`ImageField`) in Django Admin.
7. **Tech Stack**: Python 3.11.9 + Django 5.2.20 in existing `./venv`, Django Templates + Tailwind CSS via CDN, SQLite + Django ORM, built-in Django Admin.

---

## 2. Modular Project Structure

```text
FinSkool/
├── venv/                           # Existing virtual environment (Python 3.11.9, Django 5.2.20)
├── manage.py
├── plan.md                         # This project plan
├── requirements.txt                # Pinned Python dependencies (Django, Pillow for ImageField, etc.)
├── db.sqlite3                      # SQLite database
├── media/                          # User-uploaded lesson videos and custom thumbnails
├── static/
│   └── js/
│       ├── charts.js               # Deterministic SVG chart generator (ported from TheFinSkool.html)
│       └── app.js                  # Cart drawer, modal, live search/filter, and progress tracking JS
├── templates/
│   ├── base.html                   # Master layout (Tailwind CDN config, Google Fonts, modals, toasts)
│   └── partials/
│       ├── _header.html            # Sticky top bar (logo, search, cart button, auth/account dropdown)
│       ├── _footer.html            # Brand footer & trading risk disclaimer
│       ├── _cart_drawer.html       # Slide-over cart drawer with demo checkout form
│       ├── _auth_modal.html        # Login / Create Account modal
│       └── _player_modal.html      # Video player modal (HTML5 video / iframe / placeholder)
├── config/                         # Django project settings & root routing
│   ├── __init__.py
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
└── apps/
    ├── accounts/                   # Custom email User model, Auth views, Student Dashboard
    │   ├── admin.py
    │   ├── forms.py
    │   ├── models.py               # User (AbstractBaseUser + PermissionsMixin, email login)
    │   ├── urls.py
    │   ├── views.py
    │   ├── tests.py
    │   └── templates/accounts/
    │       ├── login.html
    │       ├── register.html
    │       └── dashboard.html
    ├── catalog/                    # Courses, Lessons, Search/Filter, Seeder command
    │   ├── admin.py
    │   ├── models.py               # Course, Lesson
    │   ├── management/commands/
    │   │   └── seed_catalog.py
    │   ├── urls.py
    │   ├── views.py
    │   ├── tests.py
    │   └── templates/catalog/
    │       ├── home.html
    │       └── partials/
    │           ├── _course_rail.html
    │           └── _lesson_grid.html
    ├── cart/                       # Session & DB-backed Cart + guest cart merge
    │   ├── admin.py
    │   ├── context_processors.py
    │   ├── models.py               # Cart, CartItem
    │   ├── services.py
    │   ├── urls.py
    │   ├── views.py
    │   └── tests.py
    ├── orders/                     # Orders, OrderItems, PaymentProvider abstraction
    │   ├── admin.py
    │   ├── models.py               # Order, OrderItem
    │   ├── services.py             # PaymentProvider + DemoPaymentProvider
    │   ├── urls.py
    │   ├── views.py
    │   ├── tests.py
    │   └── templates/orders/
    │       └── receipt.html
    └── library/                    # Lesson ownership, protected video streaming, watch progress
        ├── admin.py
        ├── models.py               # UserLessonAccess, LessonProgress
        ├── services.py
        ├── urls.py
        ├── views.py
        ├── tests.py
        └── templates/library/
            └── my_library.html
```

---

## 3. Database Schema (SQLite + Django ORM)

### `accounts`
- **`User`** (inherits `AbstractBaseUser`, `PermissionsMixin`):
  - `email` (`EmailField`, unique=True) — `USERNAME_FIELD`
  - `full_name` (`CharField`, max_length=150)
  - `is_active` (`BooleanField`, default=True)
  - `is_staff` (`BooleanField`, default=False)
  - `date_joined` (`DateTimeField`, auto_now_add=True)

### `catalog`
- **`Course`**:
  - `slug` (`SlugField`, unique=True)
  - `name` (`CharField`, max_length=120)
  - `level` (`CharField`, choices: `Beginner`, `Intermediate`, `Advanced`, `All levels`)
  - `description` (`TextField`, blank=True)
  - `sort_order` (`PositiveIntegerField`, default=0)
  - `is_published` (`BooleanField`, default=True)
- **`Lesson`**:
  - `course` (`ForeignKey(Course, related_name='lessons', on_delete=CASCADE)`)
  - `slug` (`SlugField`, unique=True)
  - `lesson_number` (`PositiveIntegerField`)
  - `title` (`CharField`, max_length=200)
  - `description` (`TextField`, blank=True)
  - `duration_minutes` (`PositiveIntegerField`, default=15)
  - `price_usd` (`DecimalField`, max_digits=6, decimal_places=2, default=Decimal('1.00'))
  - `video_file` (`FileField(upload_to='lessons/videos/', blank=True, null=True)`)
  - `video_url` (`URLField(blank=True)`) — supports YouTube/Vimeo/direct stream URLs
  - `thumbnail` (`ImageField(upload_to='lessons/thumbnails/', blank=True, null=True)`)
  - `chart_seed` (`PositiveIntegerField`, default=1)
  - `chart_kind` (`PositiveSmallIntegerField`, default=0)
  - `is_published` (`BooleanField`, default=True)
  - `created_at` / `updated_at` (`DateTimeField`)

### `cart`
- **`Cart`**:
  - `user` (`OneToOneField(User, null=True, blank=True, on_delete=CASCADE)`)
  - `session_key` (`CharField(max_length=64, null=True, blank=True, db_index=True)`)
  - `updated_at` (`DateTimeField`, auto_now=True)
- **`CartItem`**:
  - `cart` (`ForeignKey(Cart, related_name='items', on_delete=CASCADE)`)
  - `lesson` (`ForeignKey(Lesson, on_delete=CASCADE)`)
  - `added_at` (`DateTimeField`, auto_now_add=True)
  - `UniqueConstraint(fields=['cart', 'lesson'])`

### `orders`
- **`Order`**:
  - `order_number` (`CharField`, unique=True, indexed)
  - `user` (`ForeignKey(User, related_name='orders', on_delete=PROTECT)`)
  - `receipt_email` (`EmailField`)
  - `total_usd` (`DecimalField`, max_digits=8, decimal_places=2)
  - `status` (`CharField`, choices: `pending`, `paid`, `failed`, `refunded`)
  - `payment_provider` (`CharField`, default='demo')
  - `provider_reference` (`CharField`, blank=True)
  - `created_at` (`DateTimeField`, auto_now_add=True)
- **`OrderItem`**:
  - `order` (`ForeignKey(Order, related_name='items', on_delete=CASCADE)`)
  - `lesson` (`ForeignKey(Lesson, on_delete=PROTECT)`)
  - `unit_price_usd` (`DecimalField`, max_digits=6, decimal_places=2)

### `library`
- **`UserLessonAccess`**:
  - `user` (`ForeignKey(User, related_name='lesson_accesses', on_delete=CASCADE)`)
  - `lesson` (`ForeignKey(Lesson, related_name='user_accesses', on_delete=CASCADE)`)
  - `order` (`ForeignKey(Order, null=True, blank=True, on_delete=SET_NULL)`)
  - `granted_at` (`DateTimeField`, auto_now_add=True)
  - `UniqueConstraint(fields=['user', 'lesson'])`
- **`LessonProgress`**:
  - `user` (`ForeignKey(User, related_name='lesson_progress', on_delete=CASCADE)`)
  - `lesson` (`ForeignKey(Lesson, related_name='progress_records', on_delete=CASCADE)`)
  - `watched_seconds` (`PositiveIntegerField`, default=0)
  - `completed` (`BooleanField`, default=False)
  - `last_watched_at` (`DateTimeField`, auto_now=True)
  - `UniqueConstraint(fields=['user', 'lesson'])`

---

## 4. Step-by-Step Implementation Phases

### Step 1: Project Scaffold & Base Configuration
- Install `Pillow` in `./venv` (needed for `ImageField` on `Lesson.thumbnail`) and freeze `requirements.txt`.
- Initialize Django project in `config/` and create modular apps under `apps/`: `accounts`, `catalog`, `cart`, `orders`, `library`.
- Configure `config/settings.py`: `AUTH_USER_MODEL = 'accounts.User'`, SQLite database, `TEMPLATES` pointing to root `templates/`, `STATICFILES_DIRS`, `MEDIA_ROOT`, and `cart.context_processors.cart_context`.
- Configure `config/urls.py` to route each app cleanly and serve media files safely.

### Step 2: Custom User & Authentication (`accounts`)
- Implement `accounts.User` (email-based login) and `UserManager`.
- Register `User` in Django Admin with clean search, filters, and fieldsets.
- Build registration, login, and logout views supporting both AJAX modal submissions (JSON response) and full-page fallback forms (`/accounts/login/`, `/accounts/register/`).
- Hook signal/service to merge any anonymous session cart into the authenticated user's cart on login/register.

### Step 3: Course & Lesson Catalog + Seeder (`catalog`)
- Implement `Course` and `Lesson` models with helper methods (e.g., `embed_url` parser for YouTube/Vimeo, `video_source_type` returning `'file' | 'embed' | 'direct_url' | 'placeholder'`).
- Build rich Django Admin for `Course` (inline `Lesson` editing, `sort_order`) and `Lesson` (list filter by course/published, bulk publish/unpublish, price updates).
- Create `python manage.py seed_catalog` to populate the exact 7 courses and 84 lessons from `TheFinSkool.html` idempotently.

### Step 4: Theme, Layout & Storefront UI (`templates` + `catalog` views)
- Build `templates/base.html` using Tailwind CSS CDN with custom theme tokens matching the JPEG (`#2563EB` vibrant blue, `#B4F03D` lime accents, white `rounded-2xl` cards, `Sora` & `Source Sans 3` fonts).
- Implement `catalog/views.py` storefront (`/`):
  - Hero banner with total lessons, total courses, and `$1` per video stat cards.
  - Risk disclaimer banner.
  - Sticky left Course Rail (`All lessons` + 7 courses with counts + dynamic "Add all N remaining lessons for $X" button).
  - Live search input (`?q=`) & course filter (`?course=`) returning either full page or grid partial for snappy filtering without losing state.
  - Responsive lesson card grid with deterministic SVG chart thumbnails (via `static/js/charts.js`) or custom uploaded image, `#N` badge, play icon, duration badge, course label, title, `$1` price, and stateful action button (`Add` / `In cart` / `Watch`).

### Step 5: Cart System (`cart`)
- Implement `Cart` and `CartItem` models and `cart/services.py` (supports anonymous `session_key` and logged-in `user`, filters out lessons the user already owns).
- Endpoints for `POST /cart/add/<lesson_id>/`, `POST /cart/add-course/<course_slug>/`, `POST /cart/remove/<lesson_id>/`, and `GET /cart/drawer/`.
- Slide-over cart drawer UI synced with header cart badge count.

### Step 6: Checkout & Order Fulfillment (`orders`)
- Implement `Order` and `OrderItem` models plus `orders/services.py` with a `PaymentProvider` interface and `DemoPaymentProvider`.
- Checkout endpoint (`POST /orders/checkout/`): requires authenticated user (or prompts login/inline quick-signup if guest), creates `Order` + `OrderItem`s, runs `DemoPaymentProvider.charge()`, creates `UserLessonAccess` records, clears `Cart`, and returns receipt URL / JSON update.
- Receipt view (`/orders/receipt/<order_number>/`) and Django Admin order management.

### Step 7: Protected Video Player, Library & Student Dashboard (`library` & `accounts`)
- Build `GET /library/stream/<lesson_id>/` with ownership verification (`UserLessonAccess` or `is_staff`) and HTTP `Range` byte-serving (`206 Partial Content`) so uploaded HTML5 `<video>` files can seek smoothly.
- Build `GET /library/player/<lesson_id>/` (JSON/HTML fragment) that opens the video player modal with:
  - HTML5 `<video controls>` for `video_file` or direct MP4 URLs
  - Responsive `<iframe>` for YouTube/Vimeo embed URLs
  - Styled chart-backdrop placeholder if no video is uploaded/linked yet
- Implement watch-progress endpoint (`POST /library/progress/<lesson_id>/`) updating `watched_seconds` and `completed`.
- Implement **My Library** (`/library/` + home `#library` section) and **Student Dashboard** (`/dashboard/`) showing total owned lessons, completed count, watch time, continue-watching cards, and order history.

### Step 8: Automated Tests & Verification
- Write Django unit & integration tests across `accounts`, `catalog`, `cart`, `orders`, and `library`:
  - Seeder creates 7 courses & 84 lessons idempotently
  - Search & course filtering
  - Guest cart creation, duplicate prevention, and merge on login
  - Checkout creates `Order`, `OrderItem`, `UserLessonAccess`, and clears cart
  - Video stream endpoint blocks non-owners (`403` / `302`) and streams (`200`/`206`) for owners
  - Progress endpoint updates completion state
- Run `python manage.py check`, `python manage.py test`, and verify UI in live browser.
