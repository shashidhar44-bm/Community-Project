# CraftConnect – Local Artisan & Handicraft Marketplace

CraftConnect is a modern, responsive, full-stack online marketplace built to bridge generational master craftspeople, rural artisan cooperatives, and conscious patrons. Designed with a traditional Indian handicraft aesthetic (warm terracotta, cream, sheesham wood brown, brass, and herbal green), the platform provides complete role-based portals for **Customers**, **Artisans**, and **Platform Administrators**, alongside an interactive **3D Web Visualizer** powered by Three.js.

---

## 🎨 Key Features

### 1. Traditional Indian Handicraft UI & UX
- Warm terracotta (`#C85A32`), cream ivory (`#FDFBF7`), seasoned sheesham brown (`#3D2314`), herbal green (`#2D5A27`), and brass gold (`#D4A017`) color palette.
- Typography: *Cinzel* classical serif headers paired with *Plus Jakarta Sans*.
- Smooth micro-interactions, responsive mobile drawer menu, quick category filters, and live flash alerts.

### 2. 3D Product Visualization Engine (Three.js)
- **360° Orbit Rotation:** Drag with mouse or touch to inspect crafts from every angle.
- **Zoom & Auto-Rotation:** In and out zoom controls, auto-spin toggle, viewpoint reset, and studio lighting switcher (Warm Gallery, Bright Studio, Daylight).
- **Procedural 3D Models:** Realistic procedural 3D models for all 8 categories (Terracotta Kalash Vase, Carved Sheesham Box, Kundan Jewellery Medallion, Madhubani Stretched Canvas, Banarasi Silk Stole, Bamboo Basket, Brass Diya Lamp with animated flame light, and Terracotta Planter).
- **Custom 3D Model Uploads:** Full support for uploading custom `.glb` / `.gltf` files by artisans with graceful fallback.
- **2D / 3D Toggle:** Seamless switching between high-resolution 2D photography and interactive 3D view on both product cards and detail pages.

### 3. Complete Product Marketplace (8 Categories)
1. **Pottery and Ceramics** (Hand-thrown terracotta kalash, Jaipur blue pottery)
2. **Wooden Handicrafts** (Sheesham carved jewelry boxes, jodhpur elephants)
3. **Handmade Jewellery** (Kundan choker sets, silver tribal filigree)
4. **Traditional Paintings** (Madhubani folk art on canvas, Tanjore gold foil)
5. **Handloom and Textiles** (Pure Banarasi silk stoles, Chanderi dupattas)
6. **Bamboo Products** (Assamese cane storage baskets, sculptural desk lamps)
7. **Home Decorations** (Swamimalai brass urlis, hanging temple bells)
8. **Eco-friendly Crafts** (High-fired terracotta planters, jute hanging pods)

- Full CRUD: Add, edit, delete (with confirmation), dynamic price update, stock management.
- Multi-parameter filtering: Text search, category filter, price range slider/inputs, in-stock filter, 3D model filter, and sorting (Newest, Price: Low to High, Price: High to Low, Highest Rated).

### 4. Role-Based Authentication & User Dashboards
- **Role System:** Customer, Artisan, Admin.
- **Customer Dashboard:** Profile management, order history with live status tracking progress bar, wishlist management, and saved address book (Contact Management: add, edit, delete, set default).
- **Artisan Studio Dashboard:** Overview metrics (earnings, products, orders, stock), add new craft, edit craft, delete craft, upload images & 3D models, view customer orders with delivery addresses, and update fulfillment status (`Processing`, `Shipped`, `Delivered`).
- **Administrator Console:** Marketplace GMV & statistics, artisan account verification (Approve / Reject), user account management (activate/deactivate, role change), product catalog management (dynamic price editing, toggle featured), category management, and customer contact message management.

### 5. Shopping Cart, Checkout & Simulated Payment Gateway
- Live subtotal, tax breakdown, and automatic free shipping for orders above ₹1,999.
- Discount promo codes: `CRAFT10` (10% off), `ARTISAN20` (20% off), `WELCOME500` (₹500 off).
- Saved address selection at checkout or 1-click new shipping address creation.
- Payment Sandbox Simulator: Credit/Debit Card, UPI / QR, Net Banking, and Cash on Delivery.
- Order Confirmation with itemized invoice breakdown, tracking code, and printable receipt.

### 6. Contact Management & Inquiries
- Address book storing Full name, Phone, Address line, City, State, and PIN code.
- Contact Us page saving customer inquiries directly to the database for administrative review and response.

---

## ⚡ Demo Credentials

| Role | Username / Email | Password |
|---|---|---|
| **Administrator** | `admin@craftconnect.in` | `admin123` |
| **Master Artisan** | `mohan.pottery@craftconnect.in` | `artisan123` |
| **Customer** | `arjun@example.com` | `customer123` |

*(Quick-fill buttons are also provided on the login page for instant demonstration)*

---

## 🗄️ Supabase Backend Integration

CraftConnect is connected to **Supabase** (`https://itnkrayljggqvcmpwypf.supabase.co`):
- **PostgreSQL Database (`supabase_client.py`):** All 9 tables (`users`, `categories`, `products`, `addresses`, `orders`, `order_items`, `wishlist`, `reviews`, `contact_messages`) are hosted in Supabase Postgres and queried via PostgREST.
- **Supabase Storage (`craft-assets`):** Product images and custom 3D `.glb`/`.gltf` uploads are stored in the `craft-assets` public Storage bucket (with automatic local fallback if bucket policies restrict anonymous uploads).
- **Security & RLS (`supabase_rls_policies.sql`):** Review `supabase_rls_policies.sql` and add your `SUPABASE_SERVICE_ROLE_KEY` to `.env` before enabling Row Level Security on all public tables in the Supabase SQL Editor.

---

## 🚀 Running the Application

1. **Configure `.env`:**
   Ensure `SUPABASE_URL` and `SUPABASE_ANON_KEY` (and optionally `SUPABASE_SERVICE_ROLE_KEY`) are set in `.env`.

2. **Run Automated Test Suite:**
   ```bash
   python backend/test_app.py
   ```

3. **Start the Web Application:**
   ```bash
   python backend/app.py
   ```

4. **Open in Browser:**
   ```
   http://127.0.0.1:5000
   ```
