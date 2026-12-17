"""
CraftConnect - Database Initialization & Seed Script
Sets up tables for Users, Categories, Products, Addresses, Orders, Order Items, Wishlist, Reviews, and Contact Messages.
"""

import sqlite3
import os
from werkzeug.security import generate_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'marketplace.db')

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def init_db(force_reseed=False):
    conn = get_connection()
    cursor = conn.cursor()

    if force_reseed:
        # Drop existing tables to rebuild cleanly
        tables = [
            'reviews', 'order_items', 'orders', 'wishlist', 'addresses', 
            'products', 'categories', 'contact_messages', 'users'
        ]
        for t in tables:
            cursor.execute(f"DROP TABLE IF EXISTS {t}")
        conn.commit()

    # 1. Users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            phone TEXT,
            password TEXT NOT NULL,
            full_name TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'customer', -- 'customer', 'artisan', 'admin'
            approval_status TEXT DEFAULT 'approved', -- 'pending', 'approved', 'rejected'
            bio TEXT,
            craft_specialty TEXT,
            workshop_address TEXT,
            location TEXT,
            avatar TEXT DEFAULT 'https://images.unsplash.com/photo-1534528741775-53994a69daeb?auto=format&fit=crop&w=300&q=80',
            is_active INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    ''')

    # 2. Categories table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            slug TEXT UNIQUE NOT NULL,
            icon TEXT,
            description TEXT,
            image TEXT
        );
    ''')

    # 3. Products table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            price REAL NOT NULL,
            image TEXT NOT NULL,
            model_3d TEXT DEFAULT 'vase_terracotta',
            model_type TEXT DEFAULT 'preset', -- 'preset', 'custom_glb'
            custom_glb_path TEXT,
            category_id INTEGER NOT NULL,
            artisan_id INTEGER NOT NULL,
            stock INTEGER DEFAULT 5,
            material TEXT,
            dimensions TEXT,
            care_instructions TEXT,
            is_featured INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE CASCADE,
            FOREIGN KEY (artisan_id) REFERENCES users(id) ON DELETE CASCADE
        );
    ''')

    # 4. Addresses table (Contact & Shipping)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS addresses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            full_name TEXT NOT NULL,
            phone TEXT NOT NULL,
            address_line TEXT NOT NULL,
            city TEXT NOT NULL,
            state TEXT NOT NULL,
            pincode TEXT NOT NULL,
            is_default INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );
    ''')

    # 5. Orders table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_number TEXT UNIQUE NOT NULL,
            buyer_id INTEGER NOT NULL,
            address_id INTEGER,
            shipping_address TEXT,
            subtotal REAL NOT NULL,
            discount REAL DEFAULT 0,
            shipping_fee REAL DEFAULT 0,
            total REAL NOT NULL,
            payment_method TEXT DEFAULT 'Card',
            payment_status TEXT DEFAULT 'Paid',
            status TEXT DEFAULT 'Processing', -- 'Pending', 'Processing', 'Shipped', 'Delivered', 'Cancelled'
            tracking_number TEXT,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (buyer_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (address_id) REFERENCES addresses(id) ON DELETE SET NULL
        );
    ''')

    # 6. Order items table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            artisan_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL DEFAULT 1,
            price REAL NOT NULL,
            status TEXT DEFAULT 'Processing',
            FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
            FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE,
            FOREIGN KEY (artisan_id) REFERENCES users(id) ON DELETE CASCADE
        );
    ''')

    # 7. Wishlist table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS wishlist (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_id, product_id),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
        );
    ''')

    # 8. Reviews table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            rating INTEGER CHECK(rating >= 1 AND rating <= 5),
            comment TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );
    ''')

    # 9. Contact messages table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS contact_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            phone TEXT,
            subject TEXT NOT NULL,
            message TEXT NOT NULL,
            status TEXT DEFAULT 'New', -- 'New', 'In Review', 'Resolved'
            admin_notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    ''')

    conn.commit()

    # Seed data if empty
    user_count = cursor.execute('SELECT COUNT(*) FROM users').fetchone()[0]
    if user_count == 0:
        seed_data(cursor, conn)

    conn.close()
    print("Database initialized successfully.")

def seed_data(cursor, conn):
    print("Seeding initial authentic artisan marketplace data...")

    # Users: Admin, Artisans, Customers
    users = [
        # Admin
        ('admin', 'admin@craftconnect.in', '+91 98111 22233', generate_password_hash('admin123'),
         'Rajeev Sharma', 'admin', 'approved', 'Platform Administrator and Heritage Craft Curator.',
         'Craft Archival & Operations', 'New Delhi Headquarters', 'New Delhi',
         'https://images.unsplash.com/photo-1472099645785-5658abf4ff4e?auto=format&fit=crop&w=300&q=80', 1),
        
        # Artisans
        ('mohan_pottery', 'mohan.pottery@craftconnect.in', '+91 98290 11223', generate_password_hash('artisan123'),
         'Mohan Lal Kumhar', 'artisan', 'approved',
         'National Awardee terracotta artisan with 35 years of dedication to Jaipur blue pottery and earthenware.',
         'Terracotta & Blue Pottery', 'Mohan Pottery Studio, Sanganer', 'Jaipur, Rajasthan',
         'https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?auto=format&fit=crop&w=300&q=80', 1),
         
        ('sunita_textiles', 'sunita.textiles@craftconnect.in', '+91 94150 44556', generate_password_hash('artisan123'),
         'Sunita Devi', 'artisan', 'approved',
         'Master handloom weaver running an all-women cooperative preserving traditional Banarasi Kadwa brocade and Chanderi weaves.',
         'Banarasi Handloom & Silk Weaving', 'Weavers Colony, Ramnagar', 'Varanasi, Uttar Pradesh',
         'https://images.unsplash.com/photo-1573496359142-b8d87734a5a2?auto=format&fit=crop&w=300&q=80', 1),

        ('rameshwar_wood', 'rameshwar.wood@craftconnect.in', '+91 98292 77889', generate_password_hash('artisan123'),
         'Rameshwar Rao', 'artisan', 'approved',
         'Third-generation Sheesham woodworker specializing in traditional Rajasthani floral lattice, brass inlay, and carved sculpture.',
         'Sheesham Woodcarving & Inlay', 'Old Craft Lane, Clock Tower Road', 'Jodhpur, Rajasthan',
         'https://images.unsplash.com/photo-1500648767791-00dcc994a43e?auto=format&fit=crop&w=300&q=80', 1),

        ('sita_paintings', 'sita.paintings@craftconnect.in', '+91 94310 99887', generate_password_hash('artisan123'),
         'Sita Devi', 'artisan', 'approved',
         'State-honored Madhubani artist using natural mineral and plant pigments to portray folklore, nature, and sacred motifs.',
         'Madhubani & Mithila Paintings', 'Ranti Village Art Ashram', 'Madhubani, Bihar',
         'https://images.unsplash.com/photo-1544005313-94ddf0286df2?auto=format&fit=crop&w=300&q=80', 1),

        ('meenakshi_brass', 'meenakshi.brass@craftconnect.in', '+91 94440 33445', generate_password_hash('artisan123'),
         'Meenakshi Sundaram', 'artisan', 'approved',
         'Master metallurgist continuing the ancient Chola lost-wax bronze and brass casting tradition crafting temple Diyas and Urlis.',
         'Lost-Wax Brass & Bronze Casting', 'Brass Smiths Street, Swamimalai', 'Thanjavur, Tamil Nadu',
         'https://images.unsplash.com/photo-1560250097-0b93528c311a?auto=format&fit=crop&w=300&q=80', 1),

        ('tarun_bamboo', 'tarun.bamboo@craftconnect.in', '+91 94350 22334', generate_password_hash('artisan123'),
         'Tarun Gogoi', 'artisan', 'approved',
         'Eco-artisan crafting organic bamboo lamps, baskets, and tableware, empowering rural riverine craft clusters.',
         'Assamese Bamboo & Cane Craft', 'Majuli River Crafts Center', 'Majuli, Assam',
         'https://images.unsplash.com/photo-1519085360753-af0119f7cbe7?auto=format&fit=crop&w=300&q=80', 1),

        ('kavita_jewels', 'kavita.jewels@craftconnect.in', '+91 98299 66778', generate_password_hash('artisan123'),
         'Kavita Verma', 'artisan', 'approved',
         'Heritage jewellery artisan combining Kundan, Meenakari enamel, and filigree with ethically sourced materials.',
         'Handmade Kundan & Silver Jewellery', 'Silversmith Mohalla, City Palace Area', 'Udaipur, Rajasthan',
         'https://images.unsplash.com/photo-1580489944761-15a19d654956?auto=format&fit=crop&w=300&q=80', 1),

        ('ananya_eco', 'ananya.eco@craftconnect.in', '+91 98300 55667', generate_password_hash('artisan123'),
         'Ananya Mukherjee', 'artisan', 'approved',
         'Eco-craft designer creating zero-waste home decor, natural jute macrame, and recycled terracotta planter pottery.',
         'Eco-friendly Crafts & Jute Art', 'Shantiniketan Rural Studio', 'Bolpur, West Bengal',
         'https://images.unsplash.com/photo-1534528741775-53994a69daeb?auto=format&fit=crop&w=300&q=80', 1),

        ('hubballi_artisan', 'hubballi.artisan@gmail.com', '0123456789', generate_password_hash('artisan123'),
         'Kasturi Bai Hubballi', 'artisan', 'approved',
         'Master Kasuti embroidery artisan and state awardee leading a cooperative of 60 women weavers in Hubballi, preserving ancient Chalukyan geometric embroidery traditions.',
         'GI-Tagged Kasuti Embroidery & Navalgund Weaves', 'Kasuti Heritage Kendra, Court Circle', 'Hubballi, Karnataka',
         'https://images.unsplash.com/photo-1573496359142-b8d87734a5a2?auto=format&fit=crop&w=300&q=80', 1),

        # Pending Artisan for testing Admin approval workflow
        ('govind_crafts', 'govind@craftconnect.in', '+91 99887 76655', generate_password_hash('artisan123'),
         'Govind Ram', 'artisan', 'pending',
         'Emerging Dokra metal casting artisan from Bastar seeking platform verification.',
         'Bastar Dokra Metal Craft', 'Tribal Craft Cluster', 'Bastar, Chhattisgarh',
         'https://images.unsplash.com/photo-1506794778202-cad84cf45f1d?auto=format&fit=crop&w=300&q=80', 1),

        # Customers
        ('arjun_patel', 'arjun@example.com', '+91 98450 12345', generate_password_hash('customer123'),
         'Arjun Patel', 'customer', 'approved',
         'Architect and passionate collector of authentic Indian folk art and eco crafts.',
         None, None, 'Bengaluru, Karnataka',
         'https://images.unsplash.com/photo-1535713875002-d1d0cf377fde?auto=format&fit=crop&w=300&q=80', 1),

        ('priya_sharma', 'priya.sharma@example.com', '+91 98201 67890', generate_password_hash('customer123'),
         'Priya Sharma', 'customer', 'approved',
         'Interior stylist passionate about supporting rural women craft cooperatives.',
         None, None, 'Mumbai, Maharashtra',
         'https://images.unsplash.com/photo-1494790108377-be9c29b29330?auto=format&fit=crop&w=300&q=80', 1)
    ]

    cursor.executemany('''
        INSERT INTO users (username, email, phone, password, full_name, role, approval_status,
                           bio, craft_specialty, workshop_address, location, avatar, is_active)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', users)

    # Categories (8 required categories)
    categories = [
        ('Pottery and Ceramics', 'pottery-ceramics', '🏺',
         'Hand-thrown clay vases, terracotta tea sets, and hand-painted Jaipur blue pottery.',
         'https://images.unsplash.com/photo-1578749556568-bc2c40e68b61?auto=format&fit=crop&w=800&q=80'),
        ('Wooden Handicrafts', 'wooden-handicrafts', '🪵',
         'Intricately carved Sheesham wood sculptures, brass-inlaid jewelry boxes, and jali panels.',
         'https://images.unsplash.com/photo-1544816155-12df9643f363?auto=format&fit=crop&w=800&q=80'),
        ('Handmade Jewellery', 'handmade-jewellery', '💍',
         'Traditional Kundan, Meenakari enamel necklaces, silver tribal filigree, and ethnic earrings.',
         'https://images.unsplash.com/photo-1599643478518-a784e5dc4c8f?auto=format&fit=crop&w=800&q=80'),
        ('Traditional Paintings', 'traditional-paintings', '🎨',
         'Original Madhubani, Tanjore gold foil, and Pichwai paintings made with organic natural pigments.',
         'https://images.unsplash.com/photo-1579783900882-c0d3dad7b119?auto=format&fit=crop&w=800&q=80'),
        ('Handloom and Textiles', 'handloom-textiles', '🧵',
         'Pure Banarasi Kadwa silk scarves, hand-spun Khadi stoles, and hand-block printed cotton tapestries.',
         'https://images.unsplash.com/photo-1610030469983-98e550d6193c?auto=format&fit=crop&w=800&q=80'),
        ('Bamboo Products', 'bamboo-products', '🎍',
         'Handwoven Assamese bamboo baskets, sculptural cane pendant lamps, and eco-friendly desk organizers.',
         'https://images.unsplash.com/photo-1590736969955-71cc94801759?auto=format&fit=crop&w=800&q=80'),
        ('Home Decorations', 'home-decorations', '🪔',
         'Handcrafted Chola brass diyas, traditional peacock urlis, hanging bells, and festive brassware.',
         'https://images.unsplash.com/photo-1605647540924-852290f6b0d5?auto=format&fit=crop&w=800&q=80'),
        ('Eco-friendly Crafts', 'eco-friendly-crafts', '🌿',
         'Upcycled terracotta planters, golden jute macrame hanging pods, and biodegradable natural crafts.',
         'https://images.unsplash.com/photo-1485955900006-10f4d324d411?auto=format&fit=crop&w=800&q=80'),
    ]

    cursor.executemany('''
        INSERT INTO categories (name, slug, icon, description, image)
        VALUES (?, ?, ?, ?, ?)
    ''', categories)

    # Products (2 per category = 16 rich realistic products)
    # Artisan IDs: 2: Mohan, 3: Sunita, 4: Rameshwar, 5: Sita, 6: Meenakshi, 7: Tarun, 8: Kavita, 9: Ananya
    products = [
        # Category 1: Pottery and Ceramics
        ('Handcrafted Terracotta Kalash Vase',
         'Hand-thrown on traditional potter wheel in Sanganer. Decorated with geometric tribal ochre etching and coated with organic earthen glaze. Ideal for dry floral arrangements or traditional home entry decor.',
         1850.00,
         'https://images.unsplash.com/photo-1578749556568-bc2c40e68b61?auto=format&fit=crop&w=800&q=80',
         'vase_terracotta', 'preset', None, 1, 2, 8,
         'Natural Riverbed Terracotta Clay', 'Height: 12 inches, Diameter: 7 inches', 'Wipe with soft damp cloth. Avoid harsh chemicals.', 1),

        ('Jaipur Blue Pottery Floral Urn',
         'Authentic GI-tagged Jaipur Blue Pottery crafted from Egyptian paste, quartz powder, and natural cobalt oxide pigments. Hand-painted with delicate Mughal floral vines.',
         2490.00,
         'https://images.unsplash.com/photo-1610701596007-11502861dcfa?auto=format&fit=crop&w=800&q=80',
         'vase_terracotta', 'preset', None, 1, 2, 5,
         'Quartz & Feldspar Blue Glaze', 'Height: 10 inches, Base: 4.5 inches', 'Handle with care. Gentle hand wash only.', 1),

        # Category 2: Wooden Handicrafts
        ('Hand-Carved Sheesham Treasure Box',
         'Solid Sheesham rosewood keepsake box with hand-carved floral trellis lid and solid brass corner inlay accents. Finished with natural beeswax polish and velvet interior lining.',
         2750.00,
         'https://images.unsplash.com/photo-1544816155-12df9643f363?auto=format&fit=crop&w=800&q=80',
         'wooden_box', 'preset', None, 2, 4, 6,
         'Reclaimed Seasoned Sheesham Wood & Brass', '10 x 6 x 4.5 inches', 'Keep away from direct heat and excessive moisture.', 1),

        ('Royal Jodhpur Carved Wooden Elephant',
         'Hand-sculpted single-block Sheesham elephant sculpture depicting royal ceremonial caparison and tusks. Each carve stroke reflects Rajasthani heritage craftsmanship.',
         3400.00,
         'https://images.unsplash.com/photo-1582562124811-c09040d0a901?auto=format&fit=crop&w=800&q=80',
         'wooden_box', 'preset', None, 2, 4, 3,
         'Seasoned Sheesham Rosewood', '8 x 4 x 7 inches', 'Dust regularly with soft dry microfiber cloth.', 0),

        # Category 3: Handmade Jewellery
        ('Kundan & Meenakari Royal Choker Set',
         'Heirloom bridal choker necklace set featuring 24K gold foil setting, green Meenakari floral reverse enamel, uncut faux polki gems, and cultured emerald bead drops with matching earrings.',
         5890.00,
         'https://images.unsplash.com/photo-1599643478518-a784e5dc4c8f?auto=format&fit=crop&w=800&q=80',
         'jewelry_necklace', 'preset', None, 3, 8, 4,
         'Brass alloy with 24K Gold plating, Enamel, Semi-precious stones', 'Necklace adjustable; Earrings: 2.2 inches', 'Store in airtight pouch. Keep away from perfumes and hairsprays.', 1),

        ('Banjara Tribal Silver Filigree Earrings',
         'Artisanal oxidized 925 sterling silver dangle earrings crafted using traditional filigree wirework with tinkling ghungroo bells and antique patina finish.',
         1950.00,
         'https://images.unsplash.com/photo-1535632066927-ab7c9ab60908?auto=format&fit=crop&w=800&q=80',
         'jewelry_necklace', 'preset', None, 3, 8, 9,
         'Oxidized 925 Silver', 'Length: 3 inches', 'Wipe with silver polishing cloth.', 0),

        # Category 4: Traditional Paintings
        ('Madhubani Tree of Life Canvas Painting',
         'Original Mithila folk painting painted on handmade cotton canvas by Sita Devi. Utilizes natural bamboo nibs and organic dyes extracted from turmeric, indigo, and marigold petals.',
         4800.00,
         'https://images.unsplash.com/photo-1579783900882-c0d3dad7b119?auto=format&fit=crop&w=800&q=80',
         'madhubani_canvas', 'preset', None, 4, 5, 2,
         'Handmade Canvas & Organic Vegetable Dyes', '24 x 36 inches (Unframed canvas)', 'Framing under glass recommended. Keep away from direct sunlight.', 1),

        ('Tanjore Gold Foil Ganesha Artwork',
         'Sacred Tanjore painting adorned with 22-carat gold foil leaf embossing, Jaipur semi-precious stones, and vibrant natural tempera colors on teakwood framing.',
         6900.00,
         'https://images.unsplash.com/photo-1582561141703-a1f734dc385b?auto=format&fit=crop&w=800&q=80',
         'madhubani_canvas', 'preset', None, 4, 5, 3,
         '22K Gold Foil, Semi-Precious Stones, Teakwood frame', '16 x 20 inches', 'Clean glass front with dry lint-free cloth.', 0),

        # Category 5: Handloom and Textiles
        ('Hubballi Kasuti Hand-Embroidered Silk Stole',
         'Authentic GI-tagged Kasuti embroidery hand-stitched with counting-thread precision using ancient Gavanti and Murgi stitches. Handcrafted by master artisans in Hubballi, Karnataka on pure handloom mulberry silk.',
         3450.00,
         'https://images.unsplash.com/photo-1610030469983-98e550d6193c?auto=format&fit=crop&w=800&q=80',
         'handloom_stole', 'preset', None, 5, 10, 8,
         'Pure Handloom Mulberry Silk & Cotton Threads', 'Length: 2.2 meters, Width: 28 inches', 'Dry clean only. Roll in muslin cloth.', 1),

        ('Varanasi Pure Katan Silk Banarasi Stole',
         'Woven on traditional pit-looms in Varanasi over 3 weeks. Featuring real metallic gold Zari floral jaal and contrasting meenakari pallu border. Feather-light yet royal drape.',
         3900.00,
         'https://images.unsplash.com/photo-1610030469983-98e550d6193c?auto=format&fit=crop&w=800&q=80',
         'handloom_stole', 'preset', None, 5, 3, 7,
         '100% Pure Mulberry Silk & Gold Zari', 'Length: 2.2 meters, Width: 28 inches', 'Dry clean only. Roll in muslin cloth.', 1),

        ('Chanderi Handloom Cotton-Silk Dupatta',
         'Translucent, lustrous handwoven Chanderi dupatta embellished with golden zari booties and delicate ashrafi motifs. Hand-dyed in natural madder root red.',
         2250.00,
         'https://images.unsplash.com/photo-1607344645866-009c320c5ab8?auto=format&fit=crop&w=800&q=80',
         'handloom_stole', 'preset', None, 5, 3, 10,
         'Chanderi Silk-Cotton blend', 'Length: 2.5 meters', 'Dry clean recommended.', 0),

        # Category 6: Bamboo Products
        ('Handwoven Assamese Cane Storage Basket',
         'Organic bamboo basket hand-plaited by Majuli artisans with sturdy cross-weave handle and interlocking lid. Breathable, durable, and 100% biodegradable.',
         1250.00,
         'https://images.unsplash.com/photo-1590736969955-71cc94801759?auto=format&fit=crop&w=800&q=80',
         'bamboo_basket', 'preset', None, 6, 7, 12,
         'Treated Wild Cane & Bamboo', 'Diameter: 12 inches, Height: 10 inches', 'Keep in dry ventilated space. Wipe with dry brush.', 1),

        ('Sculptural Bamboo Filament Desk Lamp',
         'Contemporary ambient desk lamp featuring bent-bamboo shade casting meditative shadow patterns. Equipped with brass socket and braided textile cord.',
         2100.00,
         'https://images.unsplash.com/photo-1513519245088-0e12902e5a38?auto=format&fit=crop&w=800&q=80',
         'bamboo_basket', 'preset', None, 6, 7, 5,
         'Natural Bamboo & Solid Brass fittings', 'Height: 14 inches, Width: 9 inches', 'Use LED warm filament bulbs up to 40W equivalent.', 0),

        # Category 7: Home Decorations
        ('Traditional Swamimalai Brass Peacock Urli',
         'Handcrafted Chola-style brass urli bowl featuring detailed peacock handles. Designed to float fragrant marigold and rose petals with floating diyas during celebrations.',
         3200.00,
         'https://images.unsplash.com/photo-1605647540924-852290f6b0d5?auto=format&fit=crop&w=800&q=80',
         'brass_diya', 'preset', None, 7, 6, 6,
         'Heavy Sand-cast Bell Metal Brass', 'Diameter: 11 inches, Weight: 2.4 kg', 'Polish occasionally with brasso or lemon-tamarind water.', 1),

        ('Handcrafted Hanging Brass Temple Bell',
         'Acoustic resonant brass pooja bell suspended with intricate chain links and sculpted Lord Ganesha finial. Produces a serene, sustaining chime.',
         1890.00,
         'https://images.unsplash.com/photo-1584551246679-0daf3d275d0f?auto=format&fit=crop&w=800&q=80',
         'brass_diya', 'preset', None, 7, 6, 8,
         'Sonorous Bell Brass', 'Total length: 22 inches, Bell: 4.5 inches', 'Wipe with soft cotton cloth.', 0),

        # Category 8: Eco-friendly Crafts
        ('Pure Forest Beeswax Artisanal Botanical Candle',
         'Hand-poured in small batches using pure Himalayan forest beeswax and crackling FSC-certified organic wooden wicks. Packaged in custom linocut-illustrated FSC unbleached cardstock with terracotta honeycomb engraving, bee motifs, and artisanal stamps. Phthalate and paraben-free with a clean 60-hour burn time.',
         1650.00,
         '/static/images/artisan_packaging_ref.jpg',
         'artisan_packaging_box', 'preset', None, 8, 9, 14,
         '100% Forest Beeswax, FSC Wooden Wick, Linocut Cardstock Box', 'Box: 3.5 x 3.5 x 3.5 inches, Burn Time: 60 Hours', 'Trim wick to 1/4 inch before lighting. Burn on heat-resistant surface.', 1),

        ('Hand-Thrown Terracotta Planter with Saucer',
         'Porous natural clay indoor planter with drainage tray. Naturally aerates soil and prevents root rot while lending a warm rustic earthy charm to urban living spaces.',
         850.00,
         'https://images.unsplash.com/photo-1485955900006-10f4d324d411?auto=format&fit=crop&w=800&q=80',
         'eco_planter', 'preset', None, 8, 9, 15,
         'High-fired Terracotta Earthenware', 'Diameter: 7.5 inches, Height: 7 inches', 'Wash with plain water.', 1),

        ('Braided Natural Jute Hanging Plant Pod',
         'Eco-conscious hanging macrame pod braided from unbleached golden jute fiber. Supports pots from 5 to 9 inches, perfect for trailing indoor ivy and ferns.',
         690.00,
         'https://images.unsplash.com/photo-1544816155-12df9643f363?auto=format&fit=crop&w=800&q=80',
         'eco_planter', 'preset', None, 8, 9, 20,
         '100% Biodegradable Bengal Jute', 'Total Hanging Length: 36 inches', 'Indoor use recommended. Spot clean with damp sponge.', 0)
    ]

    cursor.executemany('''
        INSERT INTO products (title, description, price, image, model_3d, model_type, custom_glb_path,
                              category_id, artisan_id, stock, material, dimensions, care_instructions, is_featured)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', products)

    # Dynamic IDs for customers
    arjun_id = cursor.execute("SELECT id FROM users WHERE username = 'arjun_patel'").fetchone()[0]
    priya_id = cursor.execute("SELECT id FROM users WHERE username = 'priya_sharma'").fetchone()[0]

    # Addresses for Arjun and Priya
    addresses = [
        (arjun_id, 'Arjun Patel', '+91 98450 12345', 'Flat 402, Shanti Vihar, 14th Main, Indiranagar',
         'Bengaluru', 'Karnataka', '560038', 1),
        (arjun_id, 'Arjun Patel (Office)', '+91 98450 12345', 'Design Studio, 3rd Floor, Brigade Towers, MG Road',
         'Bengaluru', 'Karnataka', '560001', 0),
        (priya_id, 'Priya Sharma', '+91 98201 67890', 'B-12, Sagar Tarang, Sea Face Road, Worli',
         'Mumbai', 'Maharashtra', '400018', 1)
    ]
    cursor.executemany('''
        INSERT INTO addresses (user_id, full_name, phone, address_line, city, state, pincode, is_default)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', addresses)

    # Reviews
    reviews = [
        (1, arjun_id, 5, 'The terracotta finish on this Kalash is mesmerizing! Packed with supreme care and arrived intact in Bengaluru.'),
        (1, priya_id, 5, 'Authentic fragrance of clay. Master Mohan Lal is truly a gem of our handicraft tradition.'),
        (3, arjun_id, 5, 'Exceptional Sheesham carving. The brass inlay work catches the light beautifully on my study desk.'),
        (5, priya_id, 5, 'Wore this royal choker for my cousin’s wedding and received dozens of compliments! Very comfortable.'),
        (7, arjun_id, 5, 'The Madhubani Tree of Life painting has revitalized my living room. You can feel the soul of Mithila in every stroke.'),
        (9, priya_id, 4, 'Breathtaking silk luster and pure gold zari weave. Worth every rupee to support Sunita Devi’s weaver collective.')
    ]
    cursor.executemany('''
        INSERT INTO reviews (product_id, user_id, rating, comment)
        VALUES (?, ?, ?, ?)
    ''', reviews)

    # Sample Wishlist items for Arjun
    wishlist_items = [
        (arjun_id, 2),
        (arjun_id, 7),
        (arjun_id, 13)
    ]
    cursor.executemany('''
        INSERT INTO wishlist (user_id, product_id)
        VALUES (?, ?)
    ''', wishlist_items)

    # Sample completed order for Arjun
    cursor.execute('''
        INSERT INTO orders (order_number, buyer_id, address_id, shipping_address, subtotal, discount, shipping_fee, total,
                            payment_method, payment_status, status, tracking_number, notes)
        VALUES ('ORD-2026-9041', ?, 1,
                'Arjun Patel, +91 98450 12345, Flat 402, Shanti Vihar, 14th Main, Indiranagar, Bengaluru, Karnataka - 560038',
                4600.00, 460.00, 0.00, 4140.00, 'UPI', 'Paid', 'Delivered', 'DEL-IN-9874102', 'Please ring the doorbell upon arrival.')
    ''', (arjun_id,))
    order_id = cursor.lastrowid

    cursor.executemany('''
        INSERT INTO order_items (order_id, product_id, artisan_id, quantity, price, status)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', [
        (order_id, 1, 2, 1, 1850.00, 'Delivered'),
        (order_id, 3, 4, 1, 2750.00, 'Delivered')
    ])

    # Sample Contact Messages for Admin review
    contact_msgs = [
        ('Rohit Malhotra', 'rohit.m@gmail.com', '+91 98711 00223', 'Custom Bulk Corporate Gifting Inquiry',
         'Hello CraftConnect team, we are seeking 80 handcrafted Jaipur blue pottery sets or wooden desk boxes for our annual leadership conclave in Delhi. Can we connect with master artisans for bespoke branding?',
         'New', None),
        ('Kavita Nair', 'kavita.nair@hotmail.com', '+91 94470 55661', 'Artisan Onboarding Consultation',
         'I represent a cluster of 45 traditional bell-metal craftswomen in Mannar, Kerala. How can we verify our cooperative under the Artisan portal?',
         'In Review', 'Sent documentation requirements on Nov 25.'),
        ('Devendra Joshi', 'd.joshi@outlook.com', '+91 98250 88990', 'Inquiry regarding GI certification authenticity',
         'Very impressed by your platform. Could you share details on how authenticity is guaranteed for the Banarasi silk sarees?',
         'Resolved', 'Explained our GI tag verification and direct artisan sourcing guarantee.')
    ]
    cursor.executemany('''
        INSERT INTO contact_messages (name, email, phone, subject, message, status, admin_notes)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', contact_msgs)

    conn.commit()
    print("Seed data inserted successfully!")

if __name__ == '__main__':
    init_db(force_reseed=True)
