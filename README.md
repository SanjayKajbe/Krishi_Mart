# Krishi Mart

An agricultural marketplace web application built with **Django**. It connects **Farmers**, **Customers**, and **Admin/Shopkeeper** to manage:
- Farmer product submissions + admin approval
- Platform products (catalog) + inventory
- Customer shopping cart + checkout
- Order status workflow
- Farmer sales analytics and invoice/CSV downloads
- Farmer “Kisan Community” public profiles
- OTP-based authentication (email OTP) and forgot/reset password OTP

---

## Features

### Roles
- **Admin**
  - Approve/reject farmer-submitted products
  - Create/manage platform products & inventory
  - Manage order status transitions
  - Handle customer complaints / feedback (reply flow)
  - Remove farmer role back to customer
- **Farmer**
  - Request to become a farmer (submitted to admin)
  - Submit products for admin approval
  - Manage own product details
  - View analytics (total revenue/sales, last 10 days trend, monthly trend)
  - Download **sales history** as CSV
  - Delete old sales (keep dashboard clean)
  - Set farm profile visible in **Kisan Community**
- **Customer**
  - Browse products (search + category filtering)
  - Add products to cart (stock-aware using inventory)
  - Checkout, place/cancel/reorder orders
  - Download order **invoice PDF**
  - View own orders

### Marketplace Workflow (high level)
1. Farmer submits `Product` (pending approval)
2. Admin approves: creates `ShopProduct` + `Inventory` + sale/order records
3. Customer buys from platform `ShopProduct` via cart/checkout
4. Admin updates `ShopOrder.status` through allowed transitions
5. Invoice PDF is generated using ReportLab

---

## Tech Stack

- **Backend**: Python, **Django 6.x**
- **Database**: **MySQL** (configured in `krishimart/settings.py`)
- **PDF generation**: **ReportLab** (invoice download)
- **Image uploads**: Django `ImageField` (Pillow)
- **Email OTP**: SMTP Gmail configured in `krishimart/settings.py`

---

## Database / Models

Django models are implemented in `users/models.py`.

Key models:
- `CustomUser` (roles: `ADMIN`, `FARMER`, `CUSTOMER`) + OTP fields
- `FarmerProfile` (farm details + photos; public in Kisan Community)
- `FarmerRequest` (request to become farmer; approved by admin)
- `Product` (farmer submitted product pending admin approval)
- `Category` (product category)
- `ShopProduct` (platform product visible to customers; supports discounts)
- `Inventory` (stock available for platform products)
- `Cart` (customer cart)
- `ShopOrder` + `ShopOrderItem` (customer orders + line items)
- `Sale` (sales records for farmers)
- `UserContact` (contact/complaint messages; admin replies)

> Note: A `db.sqlite3` file is present in the repo root, but the project `settings.py` is set to **MySQL**.

---

## Project Structure (important folders)

- `krishimart/` → Django project (settings, urls)
- `users/` → main app (models, views, forms, urls)
- `templates/` → Django templates
- `static/` → CSS/JS/static assets
- `media/` → user uploaded images (farm photos, product images, profile pics)
- `fonts/` → used for PDF rendering (DejaVuSans)
- `*.puml` → PlantUML diagram sources

---

## Setup & Run (Local Development)

### 1) Clone
```bash
git clone <YOUR_GITHUB_REPO_URL>
cd Krishi_Mart
```

### 2) Create virtual environment (recommended)
```bat
python -m venv env
env\Scripts\activate
```

### 3) Install dependencies
This project uses these main external libraries:
```bat
pip install django mysqlclient reportlab pillow
```

### 4) Configure MySQL database
Edit `krishimart/settings.py`:
- `DATABASES['default']`
  - `ENGINE = 'django.db.backends.mysql'`
  - `NAME = 'krishimart_db'`
  - `USER`, `PASSWORD`, `HOST`, `PORT`

Create the database in MySQL:
```sql
CREATE DATABASE krishimart_db;
```

### 5) Configure Email OTP (SMTP)
In `krishimart/settings.py`, update:
- `EMAIL_HOST_USER`
- `EMAIL_HOST_PASSWORD`

This app sends OTP emails for:
- Register verification
- Forgot password OTP

### 6) Apply migrations
```bat
python manage.py makemigrations
python manage.py migrate
```

### 7) Create admin user
```bat
python manage.py createsuperuser
```

### 8) Run server
```bat
python manage.py runserver
```

Open:
- `http://127.0.0.1:8000/`

---

## PlantUML Diagrams (generate diagrams from `.puml`)

The repo includes PlantUML code files such as:
- `use_case_diagram.puml`
- `workflow_diagram.puml`
- class diagrams: `overall_class_diagram.puml`, `simple_class_diagram.puml`
- activity diagrams: `checkout_order_activity_diagram.puml`, `cart_management_activity_diagram.puml`,
  `admin_product_approval_activity_diagram.puml`, etc.

### Option A: PlantUML online server
1. Go to any PlantUML online renderer
2. Paste the content of a `.puml` file
3. Render to PNG/SVG/PDF

### Option B: PlantUML locally
1. Install PlantUML (or use the PlantUML jar)
2. Render a file, for example:
   ```bash
   plantuml add_platform_product_activity_diagram.puml
   ```
3. Output images/PDF will be generated next to the source.

---

## Notes
- Do not commit real secrets (OTP email password, Django `SECRET_KEY`) to GitHub.
- For production deployment, set `DEBUG=False` and configure `ALLOWED_HOSTS`.

---

## License
Add your license information here (e.g., MIT).

