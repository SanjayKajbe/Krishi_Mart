# Krishi Mart Diagram Generation Prompt

## Project Context
Django-based e-commerce platform "Krishi Mart" connecting farmers with a shopkeeper (admin) and customers.

## Actors
1. **Admin (Shopkeeper)**
2. **Customer**
3. **Farmer** (a Customer who gets approved by Admin)

---

## Flow Requirements

### Customer Flow
1. User lands on page → Registers with email/username → Receives OTP on email → Verifies OTP.
2. Logs in → Browses products → Adds to cart → Checks out (COD only) → Places order.
3. Fills name, address, phone, payment method (COD).
4. Views order status on profile: **Placed → Packed → Shipped → Delivered**.
5. Can update profile, submit complaints/feedback, download invoice, cancel/reorder.

### Become a Farmer Flow
1. Registered Customer clicks **"Become a Farmer"** → Fills form → Request sent to Admin.
2. Admin reviews → Approves/Rejects after call/farm visit.
3. Upon approval: Customer role changes to `FARMER`. Button changes to **"Farmer Dashboard"**.
4. Farmer retains all Customer privileges.

### Farmer Dashboard Flow
1. Access Farmer Dashboard.
2. Add product (name, price per unit, available qty, units) → Send to Admin for approval.
3. Admin reviews product → Enters desired qty, delivery date/time → **Approves** or **Rejects**.
4. If approved: Farmer sees approval, required qty, delivery date → Prepares product.
5. Shopkeeper/Delivery boy picks up product with cash payment.
6. Farmer views: Revenue, Approved/Rejected products, 10-day sales graph, sales history, download CSV report.

### Admin (Shopkeeper) Flow
1. Views customer orders → Updates status (Placed, Packed, Shipped, Delivered).
2. Handles complaints/feedback (reply, resolve, delete).
3. Views farmer requests → Approves/Rejects farmers.
4. Views farmer products → Approves/Rejects with qty and message.
5. Approved products go to **Inventory** (ProductName, Qty, AvailableQty, FarmerName, Status).
6. Admin adds inventory product to Platform via form:
   - Product Name, Category (Fruits, Vegetables, Dairy, Staples, Dry Fruits, Puja Essentials)
   - Price, Discount Price, Unit (Kg, Gram, Liter, Piece)
   - Image, Description, Producer Name, Origin
   - Farming Method (Organic, Natural, Regular)
7. Manages platform products (edit price/discount, delete).
8. Views bestsellers, revenue analytics, low stock alerts.

---

## Diagram Requirements

### 1. Customer/Farmer Use Case Diagram
- **Single Actor**: `User (Customer / Farmer)`.
- **Layout**: `left to right direction`.
- **Customer Section** (package):
  - Register (includes Verify OTP)
  - Login, Update Profile
  - Browse/Search Products
  - Add to Cart, Update/Remove/Clear Cart
  - Checkout (includes Place Order COD)
  - View My Orders & Status
  - Cancel/Reorder, Download Invoice
- **Transition**: Use case **"Become a Farmer"** with a dotted `<<include>>` arrow (`..>`) pointing to **"Access Farmer Dashboard"**.
- **Farmer Section** (package):
  - Access Farmer Dashboard
  - Add Product for Approval
  - View/Edit/Delete My Products
  - View Approved Products
  - View Revenue & Analytics
  - View Sales History (10 Days)
  - Download Sales Report (CSV)
  - Delete Old Sales
  - Fill/Update Farmer Profile
- Connect the actor to all use cases in both sections.

### 2. Class Diagram
- **Arrangement**: Sequential flow packages from left to right:
  1. **Authentication & User Management** (`CustomUser`, `CustomUserRegisterForm`, `CustomerProfileForm`)
  2. **Product Catalog** (`Category`, `ShopProduct`, `ShopProductForm`)
  3. **Customer Shopping & Cart** (`Cart`)
  4. **Order Management** (`ShopOrder`, `ShopOrderItem`)
  5. **Farmer Request & Profile** (`FarmerRequest`, `FarmerProfile`, `FarmerProfileForm`)
  6. **Farmer Product & Sales** (`Product`, `Order`, `Sale`)
  7. **Inventory & Stock** (`Inventory`)
  8. **Communication** (`UserContact`)
- Show all Django model fields with types.
- Show methods: `Cart.total_price()`, `ShopOrderItem.total_price()`, `ShopProduct.discount_percentage()`.
- Show relationships with multiplicities (`1` to `*`, `1` to `1`, etc.).
- Show form-to-model dependencies with dotted arrows.

### 3. Admin Use Case Diagram (Optional)
- **Actor**: Admin/Shopkeeper.
- Use cases grouped by:
  - Dashboard & Analytics
  - Order Management
  - Farmer Management
  - Product Approval
  - Inventory Management
  - Platform Product Management
  - Complaint Handling

---

## Tech Stack
- Django 4.x / 5.x
- Python 3.x
- SQLite
- HTML/CSS/JS frontend

## Output Format
Provide clean, well-commented PlantUML code (`.puml`) for each diagram with proper `skinparam` styling:
- `left to right direction`
- `skinparam packageStyle rectangle`
- `skinparam actorStyle awesome`

