from datetime import datetime
import os
import sqlite3
import streamlit as st
from PIL import Image

# Import per ReportLab (PDF)
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Image as RLImage, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

# Configurazione pagina Streamlit
st.set_page_config(
    page_title="MAGIC SHOPPING HOUSE",
    page_icon="🛍️",
    layout="wide"
)

# --- DATABASE SETUP & AGGIORNAMENTO AUTOMATICO ---
def init_db():
    conn = sqlite3.connect('magic_shop.db', check_same_thread=False)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS products (
        code TEXT PRIMARY KEY, name TEXT, cat TEXT, price REAL, discount REAL, stock INTEGER, desc TEXT, img TEXT, supplier TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS clients (
        id INTEGER PRIMARY KEY AUTOINCREMENT, company TEXT, p_iva TEXT, phone TEXT, email TEXT, address TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT, client_company TEXT, items TEXT, total REAL, date TEXT)''')
    
    # Migrazioni tabelle se mancano colonne
    try: c.execute("ALTER TABLE orders ADD COLUMN date TEXT")
    except sqlite3.OperationalError: pass
    try: c.execute("ALTER TABLE orders ADD COLUMN client_company TEXT")
    except sqlite3.OperationalError: pass
    try: c.execute("ALTER TABLE products ADD COLUMN supplier TEXT")
    except sqlite3.OperationalError: pass
    
    conn.commit()
    conn.close()

init_db()

# --- GESTIONE SESSIONE UTENTE ---
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False
if 'user_role' not in st.session_state:
    st.session_state.user_role = None # 'client' o 'admin'
if 'client_data' not in st.session_state:
    st.session_state.client_data = None
if 'cart' not in st.session_state:
    st.session_state.cart = []

# ==========================================
# 1. SCHERMATA DI LOGIN / REGISTRAZIONE
# ==========================================
def show_login_page():
    st.markdown("<h1 style='text-align: center;'>MAGIC SHOPPING HOUSE</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: gray; font-style: italic;'>\"Dove ogni ricerca svela un tesoro. La tua riscoperta quotidiana.\"</p>", unsafe_allow_html=True)
    st.markdown("---")
    
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        tab_login, tab_reg, tab_admin = st.tabs(["🔑 Accesso Cliente", "📝 Registrazione Azienda", "🛡️ Area Admin"])
        
        # --- TAB ACCESSO CLIENTE ---
        with tab_login:
            st.subheader("Accesso al Catalogo")
            piva_input = st.text_input("Inserisci Partita IVA o Codice Fiscale", key="login_piva")
            
            if st.button("Accedi al Catalogo", use_container_width=True, type="primary"):
                if not piva_input.strip():
                    st.error("Inserisci una Partita IVA o Codice Fiscale valida.")
                else:
                    conn = sqlite3.connect('magic_shop.db')
                    c = conn.cursor()
                    c.execute("SELECT company, email, p_iva, phone, address FROM clients WHERE p_iva = ?", (piva_input.strip(),))
                    data = c.fetchone()
                    conn.close()
                    
                    if data:
                        st.session_state.client_data = {
                            "company": data[0], "email": data[1], "p_iva": data[2], "phone": data[3], "address": data[4]
                        }
                        st.session_state.logged_in = True
                        st.session_state.user_role = "client"
                        st.rerun()
                    else:
                        st.error("Partita IVA non trovata nel sistema. Registrati prima di effettuare l'accesso.")

        # --- TAB REGISTRAZIONE CLIENTE ---
        with tab_reg:
            st.subheader("Registrazione Nuova Azienda")
            reg_company = st.text_input("Ragione Sociale *")
            reg_piva = st.text_input("Partita IVA / Codice Fiscale *")
            reg_phone = st.text_input("Telefono")
            reg_email = st.text_input("Email *")
            reg_address = st.text_input("Indirizzo completo (Sede)")
            
            if st.button("Registra e Accedi", use_container_width=True):
                if not reg_company or not reg_piva or not reg_email:
                    st.error("Ragione Sociale, P.IVA ed Email sono obbligatorie!")
                else:
                    try:
                        conn = sqlite3.connect('magic_shop.db')
                        conn.execute("INSERT INTO clients (company, p_iva, phone, email, address) VALUES (?, ?, ?, ?, ?)",
                                     (reg_company, reg_piva, reg_phone, reg_email, reg_address))
                        conn.commit()
                        conn.close()
                        
                        st.session_state.client_data = {
                            "company": reg_company, "email": reg_email, "p_iva": reg_piva, "phone": reg_phone, "address": reg_address
                        }
                        st.session_state.logged_in = True
                        st.session_state.user_role = "client"
                        st.success("Registrazione completata con successo!")
                        st.rerun()
                    except sqlite3.IntegrityError:
                        st.error("Questa Partita IVA risulta già registrata nel sistema!")
                    except Exception as e:
                        st.error(f"Errore durante il salvataggio: {e}")

        # --- TAB ADMIN ---
        with tab_admin:
            st.subheader("Accesso Pannello Amministratore")
            admin_pass = st.text_input("Password Admin", type="password", key="admin_pwd")
            
            if st.button("Accedi come Admin", use_container_width=True):
                if admin_pass == "admin123":
                    st.session_state.logged_in = True
                    st.session_state.user_role = "admin"
                    st.rerun()
                else:
                    st.error("Password Admin errata! (Default: admin123)")

# ==========================================
# 2. LATO CLIENTE (CATALOGO, CARRELLO, ORDINI)
# ==========================================
def show_client_app():
    client = st.session_state.client_data
    st.sidebar.title(f"Area Clienti")
    st.sidebar.markdown(f"**Azienda:** {client['company']}")
    st.sidebar.markdown(f"**P.IVA:** {client['p_iva']}")
    
    if st.sidebar.button("🔄 Logout"):
        st.session_state.logged_in = False
        st.session_state.user_role = None
        st.session_state.client_data = None
        st.session_state.cart = []
        st.rerun()
        
    st.title("MAGIC SHOPPING HOUSE - Catalogo Prodotti")
    st.markdown(f"*\"Dove ogni ricerca svela un tesoro. La tua riscoperta quotidiana.\"* — Benvenuto, **{client['company']}**")
    st.markdown("---")
    
    tab_cat, tab_orders = st.tabs(["🛒 Catalogo & Carrello", "📦 I miei Ordini & Storico PDF"])
    
    with tab_cat:
        col_main, col_cart = st.columns([2.2, 1])
        
        with col_main:
            st.subheader("Filtri di Ricerca")
            f_col1, f_col2, f_col3 = st.columns(3)
            
            with f_col1:
                search_query = st.text_input("Cerca nome, codice...", "")
            
            conn = sqlite3.connect('magic_shop.db')
            cats = [r[0] for r in conn.execute("SELECT DISTINCT cat FROM products WHERE cat IS NOT NULL AND cat != ''").fetchall()]
            supps = [r[0] for r in conn.execute("SELECT DISTINCT supplier FROM products WHERE supplier IS NOT NULL AND supplier != ''").fetchall()]
            
            with f_col2:
                selected_cat = st.selectbox("Categoria", ["Tutte le categorie"] + cats)
            with f_col3:
                selected_supp = st.selectbox("Fornitore", ["Tutti i fornitori"] + supps)
                
            query_sql = "SELECT code, name, cat, price, discount, stock, desc, img, supplier FROM products WHERE 1=1"
            params = []
            
            if selected_cat != "Tutte le categorie":
                query_sql += " AND cat = ?"
                params.append(selected_cat)
            if selected_supp != "Tutti i fornitori":
                query_sql += " AND supplier = ?"
                params.append(selected_supp)
            if search_query:
                query_sql += " AND (LOWER(code) LIKE ? OR LOWER(name) LIKE ? OR LOWER(desc) LIKE ?)"
                q_like = f"%{search_query.lower()}%"
                params.extend([q_like, q_like, q_like])
                
            products = conn.execute(query_sql, params).fetchall()
            conn.close()
            
            if not products:
                st.info("Nessun prodotto trovato con i filtri selezionati.")
            else:
                st.markdown(f"**Trovati {len(products)} articoli:**")
                for p in products:
                    code, name, cat, price, discount, stock, desc, img, supplier = p
                    prezzo_finale = price * (1 - discount / 100)
                    
                    with st.container(border=True):
                        p_col1, p_col2 = st.columns([1, 3])
                        with p_col1:
                            if img and os.path.exists(img):
                                try:
                                    st.image(img, width=100)
                                except:
                                    st.text("[Errore Foto]")
                            else:
                                st.text("[No Foto]")
                                
                        with p_col2:
                            st.markdown(f"#### {name}")
                            st.markdown(f"**Codice:** `{code}` | **Categoria:** {cat if cat else 'N/D'} | **Fornitore:** {supplier if supplier else 'N/D'}")
                            
                            price_txt = f"Prezzo: **€{price:.2f}**"
                            if discount > 0:
                                price_txt += f" (-{discount}% ➔ **€{prezzo_finale:.2f}**)"
                            st.markdown(price_txt)
                            st.markdown(f"Disponibilità magazzino: **{stock}**")
                            
                            with st.expander("📄 Visualizza descrizione completa"):
                                st.write(desc if desc else "Nessuna descrizione presente.")
                                
                            q_add = st.number_input(f"Quantità", min_value=1, max_value=max(1, stock), value=1, key=f"qty_{code}")
                            if st.button("🛒 Aggiungi al Carrello", key=f"add_{code}"):
                                # Aggiungi al carrello in session_state
                                found = False
                                for item in st.session_state.cart:
                                    if item['code'] == code:
                                        if item['qty'] + q_add > stock:
                                            st.error("Quantità superiore alla disponibilità in magazzino!")
                                        else:
                                            item['qty'] += q_add
                                            st.success("Quantità aggiornata nel carrello!")
                                        found = True
                                        break
                                if not found:
                                    if q_add > stock:
                                        st.error("Quantità superiore alla disponibilità in magazzino!")
                                    else:
                                        st.session_state.cart.append({
                                            "code": code, "name": name, "price": prezzo_finale, "qty": q_add, "img": img
                                        })
                                        st.success("Prodotto aggiunto al carrello!")
                                        st.rerun()

        with col_cart:
            st.subheader("🛒 Il tuo Carrello")
            if not st.session_state.cart:
                st.info("Il carrello è vuoto.")
            else:
                imponibile = 0
                for idx, item in enumerate(st.session_state.cart):
                    sub = item['price'] * item['qty']
                    imponibile += sub
                    
                    st.markdown(f"**{item['name']}**")
                    st.markdown(f"{item['qty']}x €{item['price']:.2f} = **€{sub:.2f}**")
                    if st.button("🗑️ Rimuovi", key=f"rem_{idx}"):
                        st.session_state.cart.pop(idx)
                        st.rerun()
                    st.markdown("---")
                    
                iva = imponibile * 0.22
                totale = imponibile + iva
                
                st.markdown(f"Imponibile: **€{imponibile:.2f}**")
                st.markdown(f"IVA (22%): **€{iva:.2f}**")
                st.markdown(f"### TOTALE: €{totale:.2f}")
                
                if st.button("Invia Ordine", type="primary", use_container_width=True):
                    # Registra ordine nel DB e scala giacenze
                    conn = sqlite3.connect('magic_shop.db')
                    items_str = ", ".join([f"{i['qty']}x {i['code']} ({i['name']})" for i in st.session_state.cart])
                    current_date = datetime.now().strftime("%Y-%m-%d %H:%M")
                    
                    for item in st.session_state.cart:
                        conn.execute("UPDATE products SET stock = stock - ? WHERE code = ?", (item['qty'], item['code']))
                        
                    conn.execute("INSERT INTO orders (client_company, items, total, date) VALUES (?, ?, ?, ?)",
                                 (client['company'], items_str, totale, current_date))
                    conn.commit()
                    conn.close()
                    
                    st.success("Ordine inviato con successo e giacenze aggiornate!")
                    st.session_state.cart = []
                    st.rerun()

    with tab_orders:
        st.subheader("Storico Ordini Effettuati")
        conn = sqlite3.connect('magic_shop.db')
        orders = conn.execute("SELECT id, items, total, date FROM orders WHERE client_company = ?", (client['company'],)).fetchall()
        conn.close()
        
        if not orders:
            st.info("Non hai ancora effettuato alcun ordine.")
        else:
            for o in orders:
                o_id, o_items, o_total, o_date = o
                with st.container(border=True):
                    st.markdown(f"#### Ordine #{o_id} — Data: {o_date}")
                    st.markdown(f"**Articoli:** {o_items}")
                    st.markdown(f"**Totale (IVA inclusa):** €{o_total:.2f}")

# ==========================================
# 3. LATO ADMIN (GESTIONE PRODOTTI & CLIENTI)
# ==========================================
def show_admin_app():
    st.sidebar.title("Pannello Admin")
    if st.sidebar.button("🔄 Logout"):
        st.session_state.logged_in = False
        st.session_state.user_role = None
        st.rerun()
        
    st.title("MAGIC SHOPPING HOUSE - Gestione Amministrativa")
    st.markdown("---")
    
    adm_tab1, adm_tab2, adm_tab3 = st.tabs(["➕ Inserisci Prodotto", "✏️ Modifica Prodotto", "🏢 Clienti & Ordini"])
    
    with adm_tab1:
        st.subheader("Inserisci Nuovo Articolo in Magazzino")
        with st.form("new_product_form"):
            code = st.text_input("Codice Articolo *")
            name = st.text_input("Nome Prodotto *")
            cat = st.text_input("Categoria")
            supplier = st.text_input("Fornitore")
            price = st.number_input("Prezzo Listino (€)", min_value=0.0, format="%.2f")
            discount = st.number_input("Sconto (%)", min_value=0.0, max_value=100.0, format="%.2f")
            stock = st.number_input("Quantità in Magazzino", min_value=0, step=1)
            desc = st.text_area("Descrizione Completa")
            img_path = st.text_input("Percorso o URL Immagine (es. assets/foto.jpg)")
            
            submitted = st.form_submit_button("Salva Articolo")
            if submitted:
                if not code or not name:
                    st.error("Codice e Nome sono obbligatori!")
                else:
                    try:
                        conn = sqlite3.connect('magic_shop.db')
                        conn.execute("INSERT INTO products (code, name, cat, price, discount, stock, desc, img, supplier) VALUES (?,?,?,?,?,?,?,?,?)",
                                     (code, name, cat, price, discount, stock, desc, img_path, supplier))
                        conn.commit()
                        conn.close()
                        st.success("Articolo inserito correttamente nel catalogo!")
                    except sqlite3.IntegrityError:
                        st.error("Il codice articolo esiste già nel database!")
                    except Exception as e:
                        st.error(f"Errore: {e}")

    with adm_tab2:
        st.subheader("Modifica Articolo Esistente")
        conn = sqlite3.connect('magic_shop.db')
        prods = conn.execute("SELECT code, name FROM products").fetchall()
        conn.close()
        
        if not prods:
            st.info("Nessun prodotto disponibile per la modifica.")
        else:
            prod_dict = {f"[{p[0]}] {p[1]}": p[0] for p in prods}
            selected_p_str = st.selectbox("Seleziona Prodotto", list(prod_dict.keys()))
            selected_code = prod_dict[selected_p_str]
            
            conn = sqlite3.connect('magic_shop.db')
            p_data = conn.execute("SELECT code, name, cat, price, discount, stock, desc, img, supplier FROM products WHERE code = ?", (selected_code,)).fetchone()
            conn.close()
            
            if p_data:
                with st.form("edit_product_form"):
                    e_name = st.text_input("Nome Prodotto", value=p_data[1])
                    e_cat = st.text_input("Categoria", value=p_data[2] if p_data[2] else "")
                    e_supplier = st.text_input("Fornitore", value=p_data[8] if p_data[8] else "")
                    e_price = st.number_input("Prezzo Listino (€)", value=float(p_data[3]), format="%.2f")
                    e_discount = st.number_input("Sconto (%)", value=float(p_data[4]), format="%.2f")
                    e_stock = st.number_input("Quantità in Magazzino", value=int(p_data[5]), step=1)
                    e_desc = st.text_area("Descrizione Completa", value=p_data[6] if p_data[6] else "")
                    e_img = st.text_input("Percorso Immagine", value=p_data[7] if p_data[7] else "")
                    
                    e_submitted = st.form_submit_button("Aggiorna Articolo")
                    if e_submitted:
                        conn = sqlite3.connect('magic_shop.db')
                        conn.execute("""UPDATE products SET name = ?, cat = ?, price = ?, discount = ?, stock = ?, desc = ?, img = ?, supplier = ? WHERE code = ?""",
                                     (e_name, e_cat, e_price, e_discount, e_stock, e_desc, e_img, e_supplier, selected_code))
                        conn.commit()
                        conn.close()
                        st.success(f"Articolo '{selected_code}' aggiornato con successo!")

    with adm_tab3:
        st.subheader("Anagrafica Clienti & Storico Ordini")
        conn = sqlite3.connect('magic_shop.db')
        clients = conn.execute("SELECT * FROM clients").fetchall()
        conn.close()
        
        if not clients:
            st.info("Nessun cliente registrato.")
        else:
            for c in clients:
                c_id, company, piva, phone, email, address = c
                with st.container(border=True):
                    st.markdown(f"### 🏢 {company}")
                    st.markdown(f"**P.IVA:** {piva} | **Tel:** {phone} | **Email:** {email}")
                    st.markdown(f"**Indirizzo:** {address}")
                    
                    conn = sqlite3.connect('magic_shop.db')
                    orders = conn.execute("SELECT id, items, total, date FROM orders WHERE client_company = ?", (company,)).fetchall()
                    conn.close()
                    
                    st.markdown(f"📦 **Ordini effettuati:** {len(orders)}")
                    for o in orders:
                        st.markdown(f"- *Ordine #{o[0]} del {o[3]}* — Totale: **€{o[2]:.2f}** ({o[1]})")

# --- CONTROLLER PRINCIPALE ---
if not st.session_state.logged_in:
    show_login_page()
else:
    if st.session_state.user_role == "client":
        show_client_app()
    elif st.session_state.user_role == "admin":
        show_admin_app()