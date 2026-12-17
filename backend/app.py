"""
CraftConnect – Local Artisan & Handicraft Marketplace
Flask Full-Stack Backend Application backed by Supabase (PostgreSQL + Storage)
"""

import os
import random
import urllib.parse
from functools import wraps
from datetime import datetime

from flask import (
    Flask, render_template, request, redirect, url_for,
    flash, session, jsonify
)
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

from supabase_client import sb, SupabaseError, Row

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(BASE_DIR)
FRONTEND_DIR = os.path.join(PROJECT_DIR, 'frontend')

app = Flask(
    __name__,
    template_folder=os.path.join(FRONTEND_DIR, 'templates'),
    static_folder=os.path.join(FRONTEND_DIR, 'static'),
)
app.secret_key = os.environ.get('FLASK_SECRET_KEY')
if not app.secret_key:
    if os.environ.get('VERCEL'):
        raise RuntimeError('FLASK_SECRET_KEY must be configured in Vercel.')
    app.secret_key = 'craftconnect-artisan-marketplace-secret-2026'
app.config['TEMPLATES_AUTO_RELOAD'] = True
app.jinja_env.auto_reload = True

# Local fallback upload paths (used if Supabase Storage upload is restricted)
UPLOAD_IMG_DIR = os.path.join(FRONTEND_DIR, 'static', 'uploads', 'images')
UPLOAD_3D_DIR = os.path.join(FRONTEND_DIR, 'static', 'uploads', 'models3d')
if not os.environ.get('VERCEL'):
    os.makedirs(UPLOAD_IMG_DIR, exist_ok=True)
    os.makedirs(UPLOAD_3D_DIR, exist_ok=True)

app.config['UPLOAD_IMG_DIR'] = UPLOAD_IMG_DIR
app.config['UPLOAD_3D_DIR'] = UPLOAD_3D_DIR
app.config['MAX_CONTENT_LENGTH'] = 32 * 1024 * 1024  # 32MB max upload

ALLOWED_IMAGE_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
ALLOWED_3D_EXTENSIONS = {'glb', 'gltf'}


# ─────────────────────── Helpers ───────────────────────

def allowed_image(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_IMAGE_EXTENSIONS


def allowed_3d(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_3D_EXTENSIONS


def _save_uploaded_asset(file_storage, folder, local_dir, static_subpath):
    """Upload to Supabase Storage, with a local-only fallback for development."""
    ts = datetime.now().strftime('%Y%m%d%H%M%S')
    fname = secure_filename(f"{ts}_{file_storage.filename}")
    file_bytes = file_storage.read()
    content_type = file_storage.mimetype or 'application/octet-stream'

    try:
        return sb.upload_storage(f"{folder}/{fname}", file_bytes, content_type)
    except SupabaseError:
        if os.environ.get('VERCEL'):
            raise
        os.makedirs(local_dir, exist_ok=True)
        local_path = os.path.join(local_dir, fname)
        with open(local_path, 'wb') as f:
            f.write(file_bytes)
        return url_for('static', filename=f"{static_subpath}/{fname}")


def _flatten_product(p):
    """Normalize embedded category & artisan fields onto a product Row."""
    cat = p.get('categories') or {}
    art = p.get('users') or {}
    if isinstance(cat, dict):
        p['category_name'] = cat.get('name', p.get('category_name', ''))
        p['category_slug'] = cat.get('slug', p.get('category_slug', ''))
    if isinstance(art, dict):
        p['artisan_name'] = art.get('full_name', p.get('artisan_name', ''))
        p['artisan_location'] = art.get('location', p.get('artisan_location', ''))
        if 'id' in art:
            p['artisan_uid'] = art['id']
        if 'avatar' in art:
            p['artisan_avatar'] = art['avatar']
        if 'bio' in art:
            p['artisan_bio'] = art['bio']
        if 'craft_specialty' in art:
            p['craft_specialty'] = art['craft_specialty']
        if 'phone' in art:
            p['artisan_phone'] = art['phone']
    return p


# ─────────────────────── Auth Decorators ───────────────────────

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to continue.', 'warning')
            return redirect(url_for('login', next=request.full_path.rstrip('?')))
        return f(*args, **kwargs)
    return decorated_function


def artisan_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access the Artisan portal.', 'warning')
            return redirect(url_for('login', next=request.full_path.rstrip('?')))
        if session.get('role') != 'artisan':
            flash('Artisan privileges required to access this dashboard.', 'error')
            return redirect(url_for('home'))
        return f(*args, **kwargs)
    return decorated_function


def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in as an administrator.', 'warning')
            return redirect(url_for('login', next=request.full_path.rstrip('?')))
        if session.get('role') != 'admin':
            flash('Administrator privileges required.', 'error')
            return redirect(url_for('home'))
        return f(*args, **kwargs)
    return decorated_function


# ─────────────────────── Global Context Processor ───────────────────────

@app.context_processor
def inject_global_data():
    cart = session.get('cart', {})
    cart_count = sum(cart.values()) if isinstance(cart, dict) else 0

    user_id = session.get('user_id')
    wishlist_count = 0
    current_user = None
    all_categories = []

    try:
        if user_id:
            current_user = sb.select('users', filters={'id': f'eq.{user_id}'}, single=True)
            wishlist_count = sb.count('wishlist', filters={'user_id': f'eq.{user_id}'})
        all_categories = sb.select('categories', order='name.asc')
    except SupabaseError:
        pass

    return {
        'cart_count': cart_count,
        'wishlist_count': wishlist_count,
        'current_user': current_user,
        'all_categories': all_categories,
        'now': datetime.now()
    }


# ─────────────────────── Public Routes ───────────────────────

@app.route('/')
def home():
    featured_products = sb.select(
        'products',
        '*,categories(name),users(full_name,location)',
        filters={'is_featured': 'eq.1', 'stock': 'gt.0'},
        order='created_at.desc',
        limit=8,
    )
    if len(featured_products) < 4:
        featured_products = sb.select(
            'products',
            '*,categories(name),users(full_name,location)',
            order='created_at.desc',
            limit=8,
        )
    for p in featured_products:
        _flatten_product(p)

    categories = sb.select('categories', order='id.asc')
    all_products_meta = sb.select('products', 'id,category_id,artisan_id,model_3d')

    cat_counts = {}
    artisan_counts = {}
    candle_product_id = 16
    for p in all_products_meta:
        cid = p.get('category_id')
        aid = p.get('artisan_id')
        cat_counts[cid] = cat_counts.get(cid, 0) + 1
        artisan_counts[aid] = artisan_counts.get(aid, 0) + 1
        if p.get('model_3d') == 'artisan_packaging_box':
            candle_product_id = p['id']

    for c in categories:
        c['product_count'] = cat_counts.get(c['id'], 0)

    artisans = sb.select(
        'users',
        '*',
        filters={'role': 'eq.artisan', 'approval_status': 'eq.approved'},
    )
    for a in artisans:
        a['product_count'] = artisan_counts.get(a['id'], 0)
    artisans.sort(key=lambda x: (x['product_count'], x['id']), reverse=True)
    artisans = artisans[:8]

    testimonials = sb.select(
        'reviews',
        '*,users(full_name,avatar),products(title)',
        order='rating.desc,created_at.desc',
        limit=4,
    )
    for t in testimonials:
        u = t.get('users') or {}
        pr = t.get('products') or {}
        t['reviewer_name'] = u.get('full_name', 'Verified Buyer')
        t['reviewer_avatar'] = u.get('avatar', '')
        t['product_title'] = pr.get('title', 'Handcrafted Item')

    stats = {
        'artisans': sb.count('users', {'role': 'eq.artisan', 'approval_status': 'eq.approved'}),
        'products': len(all_products_meta),
        'orders': sb.count('orders'),
        'categories': len(categories),
    }

    return render_template(
        'home.html',
        featured_products=featured_products,
        categories=categories,
        artisans=artisans,
        testimonials=testimonials,
        stats=stats,
        candle_product_id=candle_product_id,
    )


@app.route('/shop')
def shop():
    category_id = request.args.get('category', type=int)
    category_slug = request.args.get('slug', '').strip()
    search = request.args.get('search', '').strip()
    sort = request.args.get('sort', 'newest')
    min_price = request.args.get('min_price', type=float)
    max_price = request.args.get('max_price', type=float)
    in_stock_only = request.args.get('in_stock') == '1'
    has_3d_only = request.args.get('has_3d') == '1'

    categories = sb.select('categories', order='name.asc')
    raw_products = sb.select(
        'products',
        '*,categories(name,slug),users(full_name,location)',
        order='created_at.desc',
    )
    all_reviews = sb.select('reviews', 'product_id,rating')

    # Category counts across entire catalog
    cat_counts = {}
    for p in raw_products:
        cid = p.get('category_id')
        cat_counts[cid] = cat_counts.get(cid, 0) + 1
    for c in categories:
        c['product_count'] = cat_counts.get(c['id'], 0)

    # Aggregate ratings per product
    rating_map = {}
    for r in all_reviews:
        pid = r['product_id']
        rating_map.setdefault(pid, []).append(r['rating'])

    products = []
    search_lower = search.lower()
    for p in raw_products:
        _flatten_product(p)
        ratings = rating_map.get(p['id'], [])
        p['avg_rating'] = (sum(ratings) / len(ratings)) if ratings else 0.0
        p['review_count'] = len(ratings)

        if category_id and p.get('category_id') != category_id:
            continue
        if not category_id and category_slug and p.get('category_slug') != category_slug:
            continue
        if search_lower:
            haystack = ' '.join([
                str(p.get('title') or ''),
                str(p.get('description') or ''),
                str(p.get('material') or ''),
                str(p.get('artisan_name') or ''),
            ]).lower()
            if search_lower not in haystack:
                continue
        if min_price is not None and float(p['price']) < min_price:
            continue
        if max_price is not None and float(p['price']) > max_price:
            continue
        if in_stock_only and int(p.get('stock') or 0) <= 0:
            continue
        if has_3d_only and not (p.get('model_3d') or p.get('custom_glb_path')):
            continue

        products.append(p)

    if sort == 'price_low':
        products.sort(key=lambda x: float(x['price']))
    elif sort == 'price_high':
        products.sort(key=lambda x: float(x['price']), reverse=True)
    elif sort == 'rating':
        products.sort(key=lambda x: (x['avg_rating'], str(x.get('created_at', ''))), reverse=True)

    user_wishlist = set()
    if 'user_id' in session:
        w_rows = sb.select('wishlist', 'product_id', filters={'user_id': f"eq.{session['user_id']}"})
        user_wishlist = {r['product_id'] for r in w_rows}

    return render_template(
        'shop.html',
        products=products,
        categories=categories,
        selected_category=category_id,
        selected_slug=category_slug,
        search=search,
        sort=sort,
        min_price=min_price,
        max_price=max_price,
        in_stock_only=in_stock_only,
        has_3d_only=has_3d_only,
        user_wishlist=user_wishlist,
    )


@app.route('/product/<int:product_id>')
def product_detail(product_id):
    product = sb.select(
        'products',
        '*,categories(name,slug),users(id,full_name,avatar,bio,craft_specialty,location,phone)',
        filters={'id': f'eq.{product_id}'},
        single=True,
    )
    if not product:
        flash('Product not found.', 'error')
        return redirect(url_for('shop'))

    _flatten_product(product)

    reviews = sb.select(
        'reviews',
        '*,users(full_name,avatar)',
        filters={'product_id': f'eq.{product_id}'},
        order='created_at.desc',
    )
    for r in reviews:
        u = r.get('users') or {}
        r['reviewer_name'] = u.get('full_name', 'Verified Customer')
        r['reviewer_avatar'] = u.get('avatar', '')

    review_count = len(reviews)
    avg_rating = (sum(r['rating'] for r in reviews) / review_count) if review_count else 0

    related_products = sb.select(
        'products',
        '*,categories(name),users(full_name)',
        filters=[('category_id', f"eq.{product['category_id']}"), ('id', f'neq.{product_id}')],
        limit=4,
    )
    for rp in related_products:
        _flatten_product(rp)

    is_wishlisted = False
    if 'user_id' in session:
        w = sb.select(
            'wishlist',
            'id',
            filters={'user_id': f"eq.{session['user_id']}", 'product_id': f'eq.{product_id}'},
            single=True,
        )
        is_wishlisted = bool(w)

    return render_template(
        'product_detail.html',
        product=product,
        reviews=reviews,
        avg_rating=avg_rating,
        review_count=review_count,
        related_products=related_products,
        is_wishlisted=is_wishlisted,
    )


@app.route('/artisans')
def artisans():
    search = request.args.get('search', '').strip()
    specialty = request.args.get('specialty', '').strip()

    all_artisans = sb.select(
        'users',
        '*',
        filters={'role': 'eq.artisan', 'approval_status': 'eq.approved'},
    )
    all_products = sb.select('products', 'id,artisan_id')

    prod_counts = {}
    for p in all_products:
        aid = p.get('artisan_id')
        prod_counts[aid] = prod_counts.get(aid, 0) + 1

    specialties_set = []
    seen_sp = set()
    artisan_list = []

    for a in all_artisans:
        sp = a.get('craft_specialty')
        if sp and sp not in seen_sp:
            seen_sp.add(sp)
            specialties_set.append(Row({'craft_specialty': sp}))

        a['product_count'] = prod_counts.get(a['id'], 0)

        if search:
            hay = f"{a.get('full_name', '')} {a.get('bio', '')} {a.get('location', '')}".lower()
            if search.lower() not in hay:
                continue
        if specialty:
            if specialty.lower() not in (sp or '').lower():
                continue

        artisan_list.append(a)

    artisan_list.sort(key=lambda x: x['product_count'], reverse=True)
    return render_template(
        'artisans.html',
        artisans=artisan_list,
        search=search,
        specialty=specialty,
        specialties=specialties_set,
    )


@app.route('/artisan/<int:artisan_id>')
def artisan_profile(artisan_id):
    artisan = sb.select(
        'users',
        '*',
        filters={'id': f'eq.{artisan_id}', 'role': 'eq.artisan'},
        single=True,
    )
    if not artisan:
        flash('Artisan profile not found.', 'error')
        return redirect(url_for('artisans'))

    products = sb.select(
        'products',
        '*,categories(name)',
        filters={'artisan_id': f'eq.{artisan_id}'},
        order='created_at.desc',
    )
    for p in products:
        _flatten_product(p)

    return render_template('artisan_profile.html', artisan=artisan, products=products)


@app.route('/about')
def about():
    artisan_count = sb.count('users', {'role': 'eq.artisan', 'approval_status': 'eq.approved'})
    product_count = sb.count('products')
    return render_template('about.html', artisan_count=artisan_count, product_count=product_count)


@app.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        phone = request.form.get('phone', '').strip()
        subject = request.form.get('subject', '').strip()
        message = request.form.get('message', '').strip()

        if not name or not email or not subject or not message:
            flash('Please fill in all required fields.', 'error')
            return render_template('contact.html', name=name, email=email, phone=phone, subject=subject, message=message)

        sb.insert('contact_messages', {
            'name': name,
            'email': email,
            'phone': phone,
            'subject': subject,
            'message': message,
            'status': 'New',
        })

        flash('Thank you! Your inquiry has been submitted. Our craft coordinator will respond within 24 hours.', 'success')
        return redirect(url_for('contact'))

    return render_template('contact.html')


# ─────────────────────── Authentication Routes ───────────────────────

@app.route('/register', methods=['GET', 'POST'])
def register():
    if 'user_id' in session:
        return redirect(url_for('home'))

    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        email = request.form.get('email', '').strip().lower()
        phone = request.form.get('phone', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        role = request.form.get('role', 'customer')
        location = request.form.get('location', '').strip()
        craft_specialty = request.form.get('craft_specialty', '').strip()
        bio = request.form.get('bio', '').strip()

        if not full_name or not email or not password:
            flash('Please fill in all required fields.', 'error')
            return render_template('register.html')

        if len(password) < 6:
            flash('Password must be at least 6 characters long.', 'error')
            return render_template('register.html')

        if password != confirm_password:
            flash('Passwords do not match.', 'error')
            return render_template('register.html')

        if role not in ('customer', 'artisan'):
            role = 'customer'

        existing_email = sb.select('users', 'id', filters={'email': f'ilike.{email}'}, single=True)
        if existing_email:
            flash('An account with this email address already exists. Please log in.', 'error')
            return render_template('register.html')

        base_username = email.split('@')[0].replace('.', '_')
        username = base_username
        existing_uname = sb.select('users', 'id', filters={'username': f'ilike.{username}'}, single=True)
        if existing_uname:
            username = f"{base_username}_{random.randint(100, 999)}"

        approval_status = 'approved'
        avatar_url = 'https://images.unsplash.com/photo-1534528741775-53994a69daeb?auto=format&fit=crop&w=300&q=80'
        if role == 'artisan':
            avatar_url = 'https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?auto=format&fit=crop&w=300&q=80'

        created = sb.insert('users', {
            'username': username,
            'email': email,
            'phone': phone,
            'password': generate_password_hash(password),
            'full_name': full_name,
            'role': role,
            'approval_status': approval_status,
            'location': location,
            'craft_specialty': craft_specialty or None,
            'bio': bio or None,
            'avatar': avatar_url,
            'is_active': 1,
        })
        user_id = created['id']

        session['user_id'] = user_id
        session['username'] = username
        session['full_name'] = full_name
        session['role'] = role
        session['approval_status'] = approval_status

        flash(f'Account created successfully! Welcome to CraftConnect, {full_name}.', 'success')
        if role == 'artisan':
            return redirect(url_for('artisan_dashboard'))
        return redirect(url_for('home'))

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('home'))

    next_url = request.form.get('next') or request.args.get('next', '')

    if request.method == 'POST':
        identifier = request.form.get('identifier', '').strip().lower()
        password = request.form.get('password', '')

        if not identifier or not password:
            flash('Please enter your email and password.', 'error')
            return render_template('login.html', next=next_url)

        user = sb.select('users', '*', filters={'email': f'ilike.{identifier}'}, single=True)
        if not user:
            user = sb.select('users', '*', filters={'username': f'ilike.{identifier}'}, single=True)

        if user and check_password_hash(user['password'], password):
            if not user.get('is_active', 1):
                flash('Your account has been deactivated. Please contact support.', 'error')
                return render_template('login.html', next=next_url)

            session['user_id'] = user['id']
            session['username'] = user['username']
            session['full_name'] = user['full_name']
            session['role'] = user['role']
            session['approval_status'] = user['approval_status']

            flash(f'Welcome back, {user["full_name"]}!', 'success')

            if next_url:
                parsed = urllib.parse.urlsplit(next_url)
                if not parsed.netloc and next_url.startswith('/'):
                    return redirect(next_url)
                if parsed.netloc == request.host and parsed.path.startswith('/'):
                    target = parsed.path + (f'?{parsed.query}' if parsed.query else '')
                    return redirect(target)

            if user['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            elif user['role'] == 'artisan':
                return redirect(url_for('artisan_dashboard'))
            else:
                return redirect(url_for('customer_dashboard'))
        else:
            flash('Invalid email/username or password. Please try again.', 'error')

    return render_template('login.html', next=next_url)


@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out safely.', 'success')
    return redirect(url_for('home'))


@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        new_password = request.form.get('new_password', '')
        confirm_new = request.form.get('confirm_new_password', '')

        if not email or not new_password:
            flash('Please enter your registered email and a new password.', 'error')
            return render_template('forgot_password.html')

        if len(new_password) < 6:
            flash('New password must be at least 6 characters long.', 'error')
            return render_template('forgot_password.html')

        if new_password != confirm_new:
            flash('Passwords do not match.', 'error')
            return render_template('forgot_password.html')

        user = sb.select('users', 'id', filters={'email': f'ilike.{email}'}, single=True)
        if not user:
            flash('No account found with this email address.', 'error')
            return render_template('forgot_password.html')

        sb.update('users', {'password': generate_password_hash(new_password)}, {'id': f"eq.{user['id']}"})

        flash('Your password has been successfully reset! You can now log in with your new credentials.', 'success')
        return redirect(url_for('login'))

    return render_template('forgot_password.html')


# ─────────────────────── Wishlist Routes ───────────────────────

@app.route('/wishlist')
@login_required
def wishlist():
    rows = sb.select(
        'wishlist',
        'id,created_at,products(*,categories(name),users(full_name))',
        filters={'user_id': f"eq.{session['user_id']}"},
        order='created_at.desc',
    )
    items = []
    for r in rows:
        p = r.get('products')
        if p:
            _flatten_product(p)
            p['added_at'] = r.get('created_at', '')
            items.append(p)
    return render_template('wishlist.html', items=items)


@app.route('/wishlist/toggle/<int:product_id>', methods=['POST'])
@login_required
def toggle_wishlist(product_id):
    existing = sb.select(
        'wishlist',
        'id',
        filters={'user_id': f"eq.{session['user_id']}", 'product_id': f'eq.{product_id}'},
        single=True,
    )
    if existing:
        sb.delete('wishlist', {'id': f"eq.{existing['id']}"})
        action = 'removed'
        msg = 'Removed from your Wishlist.'
    else:
        sb.insert('wishlist', {'user_id': session['user_id'], 'product_id': product_id})
        action = 'added'
        msg = 'Added to your Wishlist!'

    count = sb.count('wishlist', {'user_id': f"eq.{session['user_id']}"})

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.is_json:
        return jsonify({'status': 'success', 'action': action, 'message': msg, 'count': count})

    flash(msg, 'success')
    return redirect(request.referrer or url_for('shop'))


# ─────────────────────── Shopping Cart & Checkout ───────────────────────

@app.route('/cart')
def cart():
    cart_dict = session.get('cart', {})
    cart_items = []
    subtotal = 0.0

    if cart_dict:
        pids = ','.join(str(int(pid)) for pid in cart_dict.keys())
        products = sb.select(
            'products',
            '*,categories(name),users(full_name)',
            filters={'id': f'in.({pids})'},
        )
        prod_map = {str(p['id']): _flatten_product(p) for p in products}

        for pid_str, qty in cart_dict.items():
            p = prod_map.get(str(pid_str))
            if p:
                item_total = float(p['price']) * qty
                subtotal += item_total
                cart_items.append({
                    'product': p,
                    'quantity': qty,
                    'item_total': item_total,
                })

    coupon = session.get('coupon', None)
    discount = 0.0
    if coupon == 'CRAFT10':
        discount = subtotal * 0.10
    elif coupon == 'ARTISAN20':
        discount = subtotal * 0.20
    elif coupon == 'WELCOME500':
        discount = min(500.0, subtotal)

    shipping_fee = 0.0 if (subtotal >= 1999 or len(cart_items) == 0) else 99.0
    total = max(0.0, subtotal - discount + shipping_fee)

    return render_template(
        'cart.html',
        cart_items=cart_items,
        subtotal=subtotal,
        discount=discount,
        shipping_fee=shipping_fee,
        total=total,
        coupon=coupon,
    )


@app.route('/cart/add/<int:product_id>', methods=['POST'])
def add_to_cart(product_id):
    quantity = int(request.form.get('quantity', 1))
    if quantity <= 0:
        quantity = 1

    product = sb.select(
        'products',
        'id,title,stock,price',
        filters={'id': f'eq.{product_id}'},
        single=True,
    )

    if not product:
        flash('Product not found.', 'error')
        return redirect(url_for('shop'))

    if int(product['stock']) <= 0:
        flash(f'Sorry, "{product["title"]}" is currently out of stock.', 'error')
        return redirect(request.referrer or url_for('shop'))

    cart_dict = session.get('cart', {})
    current_qty = cart_dict.get(str(product_id), 0)
    new_qty = current_qty + quantity

    if new_qty > int(product['stock']):
        new_qty = int(product['stock'])
        flash(f'Adjusted quantity to maximum available stock ({product["stock"]}).', 'warning')
    else:
        flash(f'Added "{product["title"]}" to your cart.', 'success')

    cart_dict[str(product_id)] = new_qty
    session['cart'] = cart_dict

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.is_json:
        return jsonify({
            'status': 'success',
            'cart_count': sum(cart_dict.values()),
            'message': f'Added "{product["title"]}" to cart.',
        })

    return redirect(request.referrer or url_for('cart'))


@app.route('/cart/update/<int:product_id>', methods=['POST'])
def update_cart(product_id):
    quantity = int(request.form.get('quantity', 1))
    cart_dict = session.get('cart', {})
    pid_str = str(product_id)

    if quantity <= 0:
        cart_dict.pop(pid_str, None)
        flash('Item removed from cart.', 'info')
    else:
        product = sb.select('products', 'stock', filters={'id': f'eq.{product_id}'}, single=True)
        if product and quantity > int(product['stock']):
            cart_dict[pid_str] = int(product['stock'])
            flash(f'Quantity updated to available stock ({product["stock"]}).', 'warning')
        else:
            cart_dict[pid_str] = quantity
            flash('Cart updated.', 'success')

    session['cart'] = cart_dict
    return redirect(url_for('cart'))


@app.route('/cart/remove/<int:product_id>')
def remove_from_cart(product_id):
    cart_dict = session.get('cart', {})
    cart_dict.pop(str(product_id), None)
    session['cart'] = cart_dict
    flash('Item removed from your cart.', 'success')
    return redirect(url_for('cart'))


@app.route('/cart/coupon', methods=['POST'])
def apply_coupon():
    code = request.form.get('coupon_code', '').strip().upper()
    if code in ['CRAFT10', 'ARTISAN20', 'WELCOME500']:
        session['coupon'] = code
        flash(f'Coupon code "{code}" applied successfully!', 'success')
    elif code == 'REMOVE':
        session.pop('coupon', None)
        flash('Coupon removed.', 'info')
    else:
        flash('Invalid coupon code. Try CRAFT10 or ARTISAN20.', 'error')
    return redirect(url_for('cart'))


@app.route('/checkout', methods=['GET', 'POST'])
@login_required
def checkout():
    cart_dict = session.get('cart', {})
    if not cart_dict:
        flash('Your cart is empty. Please add items to checkout.', 'warning')
        return redirect(url_for('shop'))

    pids = ','.join(str(int(pid)) for pid in cart_dict.keys())
    products = sb.select('products', '*', filters={'id': f'in.({pids})'})
    prod_map = {str(p['id']): p for p in products}

    cart_items = []
    subtotal = 0.0
    for pid_str, qty in cart_dict.items():
        p = prod_map.get(str(pid_str))
        if p:
            if qty > int(p['stock']):
                qty = int(p['stock'])
            price = float(p['price'])
            item_total = price * qty
            subtotal += item_total
            cart_items.append({'product': p, 'quantity': qty, 'price': price, 'item_total': item_total})

    if not cart_items:
        flash('Your cart items are no longer available.', 'error')
        return redirect(url_for('shop'))

    coupon = session.get('coupon', None)
    discount = 0.0
    if coupon == 'CRAFT10':
        discount = subtotal * 0.10
    elif coupon == 'ARTISAN20':
        discount = subtotal * 0.20
    elif coupon == 'WELCOME500':
        discount = min(500.0, subtotal)

    shipping_fee = 0.0 if subtotal >= 1999 else 99.0
    total = max(0.0, subtotal - discount + shipping_fee)

    user_addresses = sb.select(
        'addresses',
        '*',
        filters={'user_id': f"eq.{session['user_id']}"},
        order='is_default.desc,created_at.desc',
    )

    if request.method == 'POST':
        address_id = request.form.get('address_id', type=int)
        payment_method = request.form.get('payment_method', 'Card')
        notes = request.form.get('notes', '').strip()

        if not address_id or request.form.get('use_new_address') == '1':
            new_name = request.form.get('new_full_name', '').strip()
            new_phone = request.form.get('new_phone', '').strip()
            new_line = request.form.get('new_address_line', '').strip()
            new_city = request.form.get('new_city', '').strip()
            new_state = request.form.get('new_state', '').strip()
            new_pin = request.form.get('new_pincode', '').strip()

            if not new_name or not new_phone or not new_line or not new_city or not new_pin:
                flash('Please provide complete shipping address details.', 'error')
                return render_template(
                    'checkout.html',
                    cart_items=cart_items,
                    subtotal=subtotal,
                    discount=discount,
                    shipping_fee=shipping_fee,
                    total=total,
                    addresses=user_addresses,
                )

            new_addr = sb.insert('addresses', {
                'user_id': session['user_id'],
                'full_name': new_name,
                'phone': new_phone,
                'address_line': new_line,
                'city': new_city,
                'state': new_state,
                'pincode': new_pin,
                'is_default': 1,
            })
            address_id = new_addr['id']
            shipping_address_str = f"{new_name}, {new_phone}, {new_line}, {new_city}, {new_state} - {new_pin}"
        else:
            addr = sb.select(
                'addresses',
                '*',
                filters={'id': f'eq.{address_id}', 'user_id': f"eq.{session['user_id']}"},
                single=True,
            )
            if not addr:
                flash('Selected address not found. Please select or add an address.', 'error')
                return render_template(
                    'checkout.html',
                    cart_items=cart_items,
                    subtotal=subtotal,
                    discount=discount,
                    shipping_fee=shipping_fee,
                    total=total,
                    addresses=user_addresses,
                )
            shipping_address_str = (
                f"{addr['full_name']}, {addr['phone']}, {addr['address_line']}, "
                f"{addr['city']}, {addr['state']} - {addr['pincode']}"
            )

        order_number = f"ORD-{datetime.now().strftime('%Y%m%d')}-{random.randint(1000, 9999)}"
        created_order = sb.insert('orders', {
            'order_number': order_number,
            'buyer_id': session['user_id'],
            'address_id': address_id,
            'shipping_address': shipping_address_str,
            'subtotal': round(subtotal, 2),
            'discount': round(discount, 2),
            'shipping_fee': round(shipping_fee, 2),
            'total': round(total, 2),
            'payment_method': payment_method,
            'payment_status': 'Paid',
            'status': 'Processing',
            'tracking_number': f"TRK-CC-{random.randint(100000, 999999)}",
            'notes': notes,
        })
        order_id = created_order['id']

        for item in cart_items:
            sb.insert('order_items', {
                'order_id': order_id,
                'product_id': item['product']['id'],
                'artisan_id': item['product']['artisan_id'],
                'quantity': item['quantity'],
                'price': round(item['price'], 2),
                'status': 'Processing',
            })
            new_stock = max(0, int(item['product']['stock']) - item['quantity'])
            sb.update('products', {'stock': new_stock}, {'id': f"eq.{item['product']['id']}"})

        session['cart'] = {}
        session.pop('coupon', None)

        flash(f'Payment successful! Your order #{order_number} has been placed.', 'success')
        return redirect(url_for('order_confirmation', order_id=order_id))

    return render_template(
        'checkout.html',
        cart_items=cart_items,
        subtotal=subtotal,
        discount=discount,
        shipping_fee=shipping_fee,
        total=total,
        addresses=user_addresses,
    )


@app.route('/order/confirmation/<int:order_id>')
@login_required
def order_confirmation(order_id):
    order = sb.select(
        'orders',
        '*',
        filters={'id': f'eq.{order_id}', 'buyer_id': f"eq.{session['user_id']}"},
        single=True,
    )
    if not order:
        flash('Order not found.', 'error')
        return redirect(url_for('customer_dashboard'))

    items = sb.select(
        'order_items',
        '*,products(title,image,categories(name)),users(full_name)',
        filters={'order_id': f'eq.{order_id}'},
    )
    for item in items:
        p = item.get('products') or {}
        u = item.get('users') or {}
        c = p.get('categories') or {}
        item['product_title'] = p.get('title', 'Craft Item')
        item['product_image'] = p.get('image', '')
        item['category_name'] = c.get('name', '')
        item['artisan_name'] = u.get('full_name', '')

    return render_template('order_confirmation.html', order=order, items=items)


# ─────────────────────── Customer Dashboard & Contact Management ───────────────────────

@app.route('/customer/dashboard')
@login_required
def customer_dashboard():
    active_tab = request.args.get('tab', 'orders')

    user = sb.select('users', '*', filters={'id': f"eq.{session['user_id']}"}, single=True)
    orders = sb.select(
        'orders',
        '*,order_items(id)',
        filters={'buyer_id': f"eq.{session['user_id']}"},
        order='created_at.desc',
    )
    for o in orders:
        o['item_count'] = len(o.get('order_items') or [])

    wishlist_rows = sb.select(
        'wishlist',
        'id,created_at,products(*,categories(name),users(full_name))',
        filters={'user_id': f"eq.{session['user_id']}"},
        order='created_at.desc',
    )
    wishlist_items = []
    for wr in wishlist_rows:
        p = wr.get('products')
        if p:
            _flatten_product(p)
            wishlist_items.append(p)

    addresses = sb.select(
        'addresses',
        '*',
        filters={'user_id': f"eq.{session['user_id']}"},
        order='is_default.desc,created_at.desc',
    )

    return render_template(
        'customer_dashboard.html',
        user=user,
        orders=orders,
        wishlist_items=wishlist_items,
        addresses=addresses,
        active_tab=active_tab,
    )


@app.route('/customer/profile/update', methods=['POST'])
@login_required
def update_customer_profile():
    full_name = request.form.get('full_name', '').strip()
    phone = request.form.get('phone', '').strip()
    location = request.form.get('location', '').strip()
    bio = request.form.get('bio', '').strip()
    avatar = request.form.get('avatar', '').strip()

    payload = {
        'full_name': full_name,
        'phone': phone,
        'location': location,
        'bio': bio,
    }
    if avatar:
        payload['avatar'] = avatar

    sb.update('users', payload, {'id': f"eq.{session['user_id']}"})

    session['full_name'] = full_name
    flash('Your profile details have been updated.', 'success')
    return redirect(url_for('customer_dashboard', tab='profile'))


@app.route('/customer/address/add', methods=['POST'])
@login_required
def add_address():
    full_name = request.form.get('full_name', '').strip()
    phone = request.form.get('phone', '').strip()
    address_line = request.form.get('address_line', '').strip()
    city = request.form.get('city', '').strip()
    state = request.form.get('state', '').strip()
    pincode = request.form.get('pincode', '').strip()
    is_default = 1 if request.form.get('is_default') else 0

    if not full_name or not phone or not address_line or not city or not pincode:
        flash('Please fill in all required address fields.', 'error')
        return redirect(url_for('customer_dashboard', tab='addresses'))

    if is_default:
        sb.update('addresses', {'is_default': 0}, {'user_id': f"eq.{session['user_id']}"})

    existing_count = sb.count('addresses', {'user_id': f"eq.{session['user_id']}"})
    if existing_count == 0:
        is_default = 1

    sb.insert('addresses', {
        'user_id': session['user_id'],
        'full_name': full_name,
        'phone': phone,
        'address_line': address_line,
        'city': city,
        'state': state,
        'pincode': pincode,
        'is_default': is_default,
    })

    flash('New address added to your address book.', 'success')
    return redirect(url_for('customer_dashboard', tab='addresses'))


@app.route('/customer/address/edit/<int:address_id>', methods=['POST'])
@login_required
def edit_address(address_id):
    full_name = request.form.get('full_name', '').strip()
    phone = request.form.get('phone', '').strip()
    address_line = request.form.get('address_line', '').strip()
    city = request.form.get('city', '').strip()
    state = request.form.get('state', '').strip()
    pincode = request.form.get('pincode', '').strip()
    is_default = 1 if request.form.get('is_default') else 0

    if is_default:
        sb.update('addresses', {'is_default': 0}, {'user_id': f"eq.{session['user_id']}"})

    sb.update(
        'addresses',
        {
            'full_name': full_name,
            'phone': phone,
            'address_line': address_line,
            'city': city,
            'state': state,
            'pincode': pincode,
            'is_default': is_default,
        },
        {'id': f'eq.{address_id}', 'user_id': f"eq.{session['user_id']}"},
    )

    flash('Address updated successfully.', 'success')
    return redirect(url_for('customer_dashboard', tab='addresses'))


@app.route('/customer/address/delete/<int:address_id>', methods=['POST'])
@login_required
def delete_address(address_id):
    sb.delete('addresses', {'id': f'eq.{address_id}', 'user_id': f"eq.{session['user_id']}"})
    flash('Address removed.', 'success')
    return redirect(url_for('customer_dashboard', tab='addresses'))


@app.route('/customer/address/default/<int:address_id>', methods=['POST'])
@login_required
def set_default_address(address_id):
    sb.update('addresses', {'is_default': 0}, {'user_id': f"eq.{session['user_id']}"})
    sb.update(
        'addresses',
        {'is_default': 1},
        {'id': f'eq.{address_id}', 'user_id': f"eq.{session['user_id']}"},
    )
    flash('Default delivery address updated.', 'success')
    return redirect(url_for('customer_dashboard', tab='addresses'))


# ─────────────────────── Artisan Dashboard ───────────────────────

@app.route('/artisan/dashboard')
@artisan_required
def artisan_dashboard():
    active_tab = request.args.get('tab', 'products')

    artisan = sb.select('users', '*', filters={'id': f"eq.{session['user_id']}"}, single=True)

    products = sb.select(
        'products',
        '*,categories(name)',
        filters={'artisan_id': f"eq.{session['user_id']}"},
        order='created_at.desc',
    )
    for p in products:
        _flatten_product(p)

    order_items = sb.select(
        'order_items',
        'id,quantity,price,status,orders(id,order_number,created_at,shipping_address,status,users(full_name,email,phone)),products(title,image)',
        filters={'artisan_id': f"eq.{session['user_id']}"},
    )
    orders = []
    for oi in order_items:
        o = oi.get('orders') or {}
        u = o.get('users') or {}
        p = oi.get('products') or {}
        orders.append(Row({
            'order_id': o.get('id'),
            'order_number': o.get('order_number', ''),
            'created_at': o.get('created_at', ''),
            'shipping_address': o.get('shipping_address', ''),
            'order_status': o.get('status', 'Processing'),
            'buyer_name': u.get('full_name', 'Customer'),
            'buyer_email': u.get('email', ''),
            'buyer_phone': u.get('phone', ''),
            'item_id': oi['id'],
            'quantity': oi['quantity'],
            'price': oi['price'],
            'item_status': oi['status'],
            'product_title': p.get('title', ''),
            'product_image': p.get('image', ''),
        }))
    orders.sort(key=lambda x: str(x.get('created_at', '')), reverse=True)

    categories = sb.select('categories', order='name.asc')

    total_sales = sum(float(item['price']) * int(item['quantity']) for item in orders)
    total_stock = sum(int(p['stock']) for p in products)

    metrics = {
        'product_count': len(products),
        'orders_count': len(orders),
        'total_sales': total_sales,
        'total_stock': total_stock,
    }

    return render_template(
        'artisan_dashboard.html',
        artisan=artisan,
        products=products,
        orders=orders,
        categories=categories,
        metrics=metrics,
        active_tab=active_tab,
    )


@app.route('/artisan/product/add', methods=['POST'])
@artisan_required
def artisan_add_product():
    title = request.form.get('title', '').strip()
    category_id = request.form.get('category_id', type=int)
    price = request.form.get('price', type=float)
    stock = request.form.get('stock', 5, type=int)
    description = request.form.get('description', '').strip()
    material = request.form.get('material', '').strip()
    dimensions = request.form.get('dimensions', '').strip()
    care_instructions = request.form.get('care_instructions', '').strip()
    model_3d = request.form.get('model_3d', 'vase_terracotta')
    model_type = request.form.get('model_type', 'preset')
    image_url_input = request.form.get('image_url', '').strip()

    if not title or not category_id or price is None or price <= 0:
        flash('Please fill in title, category, and a valid price.', 'error')
        return redirect(url_for('artisan_dashboard', tab='add-product'))

    final_image = 'https://images.unsplash.com/photo-1578749556568-bc2c40e68b61?auto=format&fit=crop&w=800&q=80'
    if 'image_file' in request.files:
        file = request.files['image_file']
        if file and file.filename and allowed_image(file.filename):
            final_image = _save_uploaded_asset(
                file, 'images', app.config['UPLOAD_IMG_DIR'], 'uploads/images'
            )
        elif image_url_input:
            final_image = image_url_input
    elif image_url_input:
        final_image = image_url_input

    custom_glb_path = None
    if 'model_file' in request.files:
        mfile = request.files['model_file']
        if mfile and mfile.filename and allowed_3d(mfile.filename):
            custom_glb_path = _save_uploaded_asset(
                mfile, 'models3d', app.config['UPLOAD_3D_DIR'], 'uploads/models3d'
            )
            model_type = 'custom_glb'

    sb.insert('products', {
        'title': title,
        'description': description,
        'price': price,
        'image': final_image,
        'model_3d': model_3d,
        'model_type': model_type,
        'custom_glb_path': custom_glb_path,
        'category_id': category_id,
        'artisan_id': session['user_id'],
        'stock': stock,
        'material': material,
        'dimensions': dimensions,
        'care_instructions': care_instructions,
        'is_featured': 0,
    })

    flash(f'Product "{title}" added successfully to your workshop catalog!', 'success')
    return redirect(url_for('artisan_dashboard', tab='products'))


@app.route('/artisan/product/edit/<int:product_id>', methods=['GET', 'POST'])
@artisan_required
def artisan_edit_product(product_id):
    product = sb.select(
        'products',
        '*',
        filters={'id': f'eq.{product_id}', 'artisan_id': f"eq.{session['user_id']}"},
        single=True,
    )
    if not product:
        flash('Product not found or access denied.', 'error')
        return redirect(url_for('artisan_dashboard'))

    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        category_id = request.form.get('category_id', type=int)
        price = request.form.get('price', type=float)
        stock = request.form.get('stock', type=int)
        description = request.form.get('description', '').strip()
        material = request.form.get('material', '').strip()
        dimensions = request.form.get('dimensions', '').strip()
        care_instructions = request.form.get('care_instructions', '').strip()
        model_3d = request.form.get('model_3d', product['model_3d'])
        image_url_input = request.form.get('image_url', '').strip()

        final_image = product['image']
        if 'image_file' in request.files:
            file = request.files['image_file']
            if file and file.filename and allowed_image(file.filename):
                final_image = _save_uploaded_asset(
                    file, 'images', app.config['UPLOAD_IMG_DIR'], 'uploads/images'
                )
            elif image_url_input:
                final_image = image_url_input
        elif image_url_input:
            final_image = image_url_input

        custom_glb_path = product.get('custom_glb_path')
        model_type = product.get('model_type', 'preset')
        if 'model_file' in request.files:
            mfile = request.files['model_file']
            if mfile and mfile.filename and allowed_3d(mfile.filename):
                custom_glb_path = _save_uploaded_asset(
                    mfile, 'models3d', app.config['UPLOAD_3D_DIR'], 'uploads/models3d'
                )
                model_type = 'custom_glb'

        sb.update(
            'products',
            {
                'title': title,
                'category_id': category_id,
                'price': price,
                'stock': stock,
                'description': description,
                'material': material,
                'dimensions': dimensions,
                'care_instructions': care_instructions,
                'model_3d': model_3d,
                'image': final_image,
                'custom_glb_path': custom_glb_path,
                'model_type': model_type,
            },
            {'id': f'eq.{product_id}', 'artisan_id': f"eq.{session['user_id']}"},
        )

        flash(f'Product "{title}" updated successfully!', 'success')
        return redirect(url_for('artisan_dashboard', tab='products'))

    categories = sb.select('categories', order='name.asc')
    return render_template('artisan_edit_product.html', product=product, categories=categories)


@app.route('/artisan/product/delete/<int:product_id>', methods=['POST'])
@artisan_required
def artisan_delete_product(product_id):
    product = sb.select(
        'products',
        'title',
        filters={'id': f'eq.{product_id}', 'artisan_id': f"eq.{session['user_id']}"},
        single=True,
    )
    if not product:
        flash('Product not found or access denied.', 'error')
        return redirect(url_for('artisan_dashboard'))

    sb.delete('products', {'id': f'eq.{product_id}', 'artisan_id': f"eq.{session['user_id']}"})
    flash(f'Product "{product["title"]}" was deleted from your store.', 'success')
    return redirect(url_for('artisan_dashboard', tab='products'))


@app.route('/artisan/order/update-status/<int:item_id>', methods=['POST'])
@artisan_required
def artisan_update_order_status(item_id):
    new_status = request.form.get('status', 'Processing')
    updated = sb.update(
        'order_items',
        {'status': new_status},
        {'id': f'eq.{item_id}', 'artisan_id': f"eq.{session['user_id']}"},
    )
    if updated:
        order_id = updated[0].get('order_id')
        if order_id:
            sb.update('orders', {'status': new_status}, {'id': f'eq.{order_id}'})

    flash(f'Order item status updated to "{new_status}".', 'success')
    return redirect(url_for('artisan_dashboard', tab='orders'))


@app.route('/artisan/profile/update', methods=['POST'])
@artisan_required
def update_artisan_profile():
    full_name = request.form.get('full_name', '').strip()
    phone = request.form.get('phone', '').strip()
    craft_specialty = request.form.get('craft_specialty', '').strip()
    workshop_address = request.form.get('workshop_address', '').strip()
    location = request.form.get('location', '').strip()
    bio = request.form.get('bio', '').strip()
    avatar = request.form.get('avatar', '').strip()

    payload = {
        'full_name': full_name,
        'phone': phone,
        'craft_specialty': craft_specialty,
        'workshop_address': workshop_address,
        'location': location,
        'bio': bio,
    }
    if avatar:
        payload['avatar'] = avatar

    sb.update('users', payload, {'id': f"eq.{session['user_id']}"})

    session['full_name'] = full_name
    flash('Your artisan workshop profile and contact info have been updated.', 'success')
    return redirect(url_for('artisan_dashboard', tab='profile'))


# ─────────────────────── Admin Dashboard ───────────────────────

@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():
    active_tab = request.args.get('tab', 'approvals')

    users = sb.select('users', '*', order='created_at.desc')
    products = sb.select(
        'products',
        '*,categories(name),users(full_name)',
        order='created_at.desc',
    )
    categories = sb.select('categories', order='name.asc')
    orders = sb.select(
        'orders',
        '*,users(full_name,email),order_items(id)',
        order='created_at.desc',
    )
    messages = sb.select('contact_messages', '*', order='created_at.desc')

    # Compute counts locally from fetched lists to save roundtrips
    prod_by_artisan = {}
    prod_by_cat = {}
    for p in products:
        _flatten_product(p)
        aid = p.get('artisan_id')
        cid = p.get('category_id')
        prod_by_artisan[aid] = prod_by_artisan.get(aid, 0) + 1
        prod_by_cat[cid] = prod_by_cat.get(cid, 0) + 1

    orders_by_buyer = {}
    total_revenue = 0.0
    for o in orders:
        u = o.get('users') or {}
        o['buyer_name'] = u.get('full_name', 'Customer')
        o['buyer_email'] = u.get('email', '')
        o['item_count'] = len(o.get('order_items') or [])
        bid = o.get('buyer_id')
        orders_by_buyer[bid] = orders_by_buyer.get(bid, 0) + 1
        if o.get('payment_status') == 'Paid':
            total_revenue += float(o.get('total') or 0)

    pending_artisans = []
    total_artisans = 0
    total_customers = 0
    for u in users:
        u['product_count'] = prod_by_artisan.get(u['id'], 0)
        u['order_count'] = orders_by_buyer.get(u['id'], 0)
        if u['role'] == 'artisan':
            if u['approval_status'] == 'approved':
                total_artisans += 1
            elif u['approval_status'] == 'pending':
                pending_artisans.append(u)
        elif u['role'] == 'customer':
            total_customers += 1

    for c in categories:
        c['product_count'] = prod_by_cat.get(c['id'], 0)

    unread_messages = sum(1 for m in messages if m.get('status') == 'New')

    stats = {
        'total_revenue': total_revenue,
        'total_orders': len(orders),
        'total_products': len(products),
        'total_artisans': total_artisans,
        'pending_artisans': len(pending_artisans),
        'total_customers': total_customers,
        'unread_messages': unread_messages,
    }

    return render_template(
        'admin_dashboard.html',
        stats=stats,
        users=users,
        pending_artisans=pending_artisans,
        products=products,
        categories=categories,
        orders=orders,
        messages=messages,
        active_tab=active_tab,
    )


@app.route('/admin/artisan/approve/<int:user_id>', methods=['POST'])
@admin_required
def admin_approve_artisan(user_id):
    sb.update('users', {'approval_status': 'approved'}, {'id': f'eq.{user_id}', 'role': 'eq.artisan'})
    flash('Artisan account approved successfully!', 'success')
    return redirect(url_for('admin_dashboard', tab='approvals'))


@app.route('/admin/artisan/reject/<int:user_id>', methods=['POST'])
@admin_required
def admin_reject_artisan(user_id):
    sb.update('users', {'approval_status': 'rejected'}, {'id': f'eq.{user_id}', 'role': 'eq.artisan'})
    flash('Artisan account rejected.', 'warning')
    return redirect(url_for('admin_dashboard', tab='approvals'))


@app.route('/admin/user/toggle-status/<int:user_id>', methods=['POST'])
@admin_required
def admin_toggle_user_status(user_id):
    if user_id == session['user_id']:
        flash('You cannot deactivate your own admin account.', 'error')
        return redirect(url_for('admin_dashboard', tab='users'))

    user = sb.select('users', 'is_active', filters={'id': f'eq.{user_id}'}, single=True)
    if user:
        new_status = 0 if user['is_active'] else 1
        sb.update('users', {'is_active': new_status}, {'id': f'eq.{user_id}'})
        status_text = 'activated' if new_status else 'deactivated'
        flash(f'User account has been {status_text}.', 'success')
    return redirect(url_for('admin_dashboard', tab='users'))


@app.route('/admin/user/change-role/<int:user_id>', methods=['POST'])
@admin_required
def admin_change_user_role(user_id):
    new_role = request.form.get('role', 'customer')
    if user_id == session['user_id'] and new_role != 'admin':
        flash('You cannot change your own admin role.', 'error')
        return redirect(url_for('admin_dashboard', tab='users'))

    sb.update('users', {'role': new_role}, {'id': f'eq.{user_id}'})
    flash(f'User role updated to {new_role}.', 'success')
    return redirect(url_for('admin_dashboard', tab='users'))


@app.route('/admin/product/toggle-featured/<int:product_id>', methods=['POST'])
@admin_required
def admin_toggle_featured(product_id):
    p = sb.select('products', 'is_featured', filters={'id': f'eq.{product_id}'}, single=True)
    if p:
        new_f = 0 if p['is_featured'] else 1
        sb.update('products', {'is_featured': new_f}, {'id': f'eq.{product_id}'})
        flash('Featured status updated.', 'success')
    return redirect(url_for('admin_dashboard', tab='products'))


@app.route('/admin/product/update-price/<int:product_id>', methods=['POST'])
@admin_required
def admin_update_product_price(product_id):
    price = request.form.get('price', type=float)
    if price is not None and price > 0:
        sb.update('products', {'price': price}, {'id': f'eq.{product_id}'})
        flash('Product price updated dynamically.', 'success')
    return redirect(url_for('admin_dashboard', tab='products'))


@app.route('/admin/product/delete/<int:product_id>', methods=['POST'])
@admin_required
def admin_delete_product(product_id):
    sb.delete('products', {'id': f'eq.{product_id}'})
    flash('Product removed from marketplace.', 'success')
    return redirect(url_for('admin_dashboard', tab='products'))


@app.route('/admin/category/add', methods=['POST'])
@admin_required
def admin_add_category():
    name = request.form.get('name', '').strip()
    icon = request.form.get('icon', '🎨').strip()
    description = request.form.get('description', '').strip()
    image = request.form.get('image', '').strip()

    if not name:
        flash('Category name is required.', 'error')
        return redirect(url_for('admin_dashboard', tab='categories'))

    slug = name.lower().replace(' ', '-').replace('&', 'and')
    try:
        sb.insert('categories', {
            'name': name,
            'slug': slug,
            'icon': icon,
            'description': description,
            'image': image,
        })
        flash(f'Category "{name}" created successfully.', 'success')
    except SupabaseError:
        flash('Category with this name already exists.', 'error')

    return redirect(url_for('admin_dashboard', tab='categories'))


@app.route('/admin/category/delete/<int:cat_id>', methods=['POST'])
@admin_required
def admin_delete_category(cat_id):
    sb.delete('categories', {'id': f'eq.{cat_id}'})
    flash('Category deleted.', 'success')
    return redirect(url_for('admin_dashboard', tab='categories'))


@app.route('/admin/order/update-status/<int:order_id>', methods=['POST'])
@admin_required
def admin_update_order_status(order_id):
    status = request.form.get('status', 'Processing')
    sb.update('orders', {'status': status}, {'id': f'eq.{order_id}'})
    sb.update('order_items', {'status': status}, {'order_id': f'eq.{order_id}'})
    flash(f'Order #{order_id} status updated to {status}.', 'success')
    return redirect(url_for('admin_dashboard', tab='orders'))


@app.route('/admin/message/update-status/<int:msg_id>', methods=['POST'])
@admin_required
def admin_update_message_status(msg_id):
    status = request.form.get('status', 'In Review')
    notes = request.form.get('admin_notes', '').strip()
    payload = {'status': status}
    if notes:
        payload['admin_notes'] = notes
    sb.update('contact_messages', payload, {'id': f'eq.{msg_id}'})
    flash('Message status updated.', 'success')
    return redirect(url_for('admin_dashboard', tab='messages'))


# ─────────────────────── Product Reviews ───────────────────────

@app.route('/review/add/<int:product_id>', methods=['POST'])
@login_required
def add_review(product_id):
    rating = request.form.get('rating', type=int)
    comment = request.form.get('comment', '').strip()

    if not rating or rating < 1 or rating > 5 or not comment:
        flash('Please provide both a star rating and your review comments.', 'error')
        return redirect(url_for('product_detail', product_id=product_id))

    sb.insert('reviews', {
        'product_id': product_id,
        'user_id': session['user_id'],
        'rating': rating,
        'comment': comment,
    })

    flash('Thank you for sharing your artisan review!', 'success')
    return redirect(url_for('product_detail', product_id=product_id))


# ─────────────────────── Application Startup ───────────────────────

if __name__ == '__main__':
    print("\nCraftConnect - Local Artisan & Handicraft Marketplace (Supabase Backend)")
    print(f"   Supabase: {sb.url}")
    print("   URL: http://127.0.0.1:5000\n")
    app.run(host='0.0.0.0', port=5000, debug=False)
