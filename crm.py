# CRM System - Full Updated Streamlit App
# Features:
# - Admin can create AGM
# - AGM can create Area Manager
# - Area Manager can create Branch Users (assigned to branches)
# - Branch Users can submit, view, edit, and delete customer leads
# - Role-based navigation and permissions
# - JSON file storage (crm_data.json) with safe load/save

import streamlit as st
import json
import os
from datetime import datetime
import bcrypt
import matplotlib.pyplot as plt

# ---------------------------
# CONFIG
# ---------------------------
st.set_page_config(page_title="CRM System", page_icon="💼", layout="wide", initial_sidebar_state="expanded")
DATA_FILE = "crm_data.json"
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)


# ---------------------------
# HELPERS
# ---------------------------
@st.cache_data
def load_data():
    default = {
        "users": {},
        "customers": {},
        "leads": [],
        "dashboard": {"text": "Welcome to CRM System. Please login to continue.", "image_path": None}
    }
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r") as f:
                data = json.load(f)
        except json.JSONDecodeError:
            st.error("Error loading data file. Starting with fresh data.")
            return default
        # Normalize
        data.setdefault("users", {})
        data.setdefault("customers", {})
        leads_val = data.get("leads", [])
        if isinstance(leads_val, dict):
            data["leads"] = list(leads_val.values())
        else:
            data.setdefault("leads", [])
        data.setdefault("dashboard", {"text": "Welcome to CRM System. Please login to continue.", "image_path": None})
        for lead in data["leads"]:
            if "submitted_by" not in lead:
                lead["submitted_by"] = lead.get("staff_name") or "unknown"
        return data
    else:
        return default


def save_data(data):
    try:
        with open(DATA_FILE, "w") as f:
            json.dump(data, f, indent=2)
        try:
            st.cache_data.clear()
        except Exception:
            pass
        return True
    except Exception as e:
        st.error(f"Error saving data: {e}")
        return False


def hash_password(pw: str) -> str:
    return bcrypt.hashpw(pw.encode(), bcrypt.gensalt()).decode()


def check_password(pw: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(pw.encode(), hashed.encode())
    except Exception:
        return False


def generate_customer_id(leads_list):
    # sequential 3-digit id
    last_id = 0
    for lead in leads_list:
        try:
            cid = int(str(lead.get("customer_id", "")).lstrip("0") or 0)
            if cid > last_id:
                last_id = cid
        except Exception:
            continue
    return str(last_id + 1).zfill(3)

# ---------------------------
# STATUS LABELS
# ---------------------------
# ---------------------------
# STATUS LABELS (extended with Insurance)
# ---------------------------
status_labels = {
    "submitted": ("🔴 Submitted", "#ff6b6b"),
    "approved_by_area_manager": ("🟡 Area Manager Approved", "#ffd93d"),
    "approved_by_agm": ("🟢 AGM Approved", "#6bcf7f"),
    # Insurance-specific statuses
    "insurance_submitted": ("🔴 Insurance Submitted", "#ff6b6b"),
    "insurance_approved_by_area_manager": ("🟡 Insurance - Area Manager Approved", "#ffd93d"),
    "insurance_approved_by_agm": ("🟢 Insurance - AGM Approved", "#6bcf7f"),
}


# ---------------------------
# INITIAL DB & ADMIN CREATION
# ---------------------------
db = load_data()
if "ADMIN" not in db["users"]:
    db["users"]["ADMIN"] = {
        "username": "ADMIN",
        "password": hash_password("ADMIN123#"),
        "role": "admin",
        "assigned_branches": [],
        "created_by": "system",
        "created_at": str(datetime.now())
    }
    save_data(db)

# ---------------------------
# SESSION STATE
# ---------------------------
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "user" not in st.session_state:
    st.session_state.user = None
if "page" not in st.session_state:
    st.session_state.page = "submit_customer"

# ---------------------------
# UI: Custom CSS
# ---------------------------
def apply_custom_css():
    st.markdown('''
    <style>
    html, body, [class*="css"] { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; }
    .stApp { background-color: #f8fafc; }
    section[data-testid="stSidebar"] { background: linear-gradient(180deg, #e2e8f0 0%, #cbd5e1 100%); color: #334155; padding: 1rem; }
    div.stButton > button { border-radius: 8px; }
    input, textarea, select { border-radius: 8px !important; }
    </style>
    ''', unsafe_allow_html=True)
apply_custom_css()

# ---------------------------
# PAGES
# ---------------------------
def login_page():
    db_local = load_data()
    st.markdown('<div style="margin-top:40px;"></div>', unsafe_allow_html=True)
    col1, col_div, col2 = st.columns([1, 0.02, 3], gap="large")
    with col1:
        st.markdown('<div style="font-size:1.4rem; font-weight:700; color:#1e293b;">🔐 Sign In</div>',
                    unsafe_allow_html=True)
        username = st.text_input("👤 Username", placeholder="Enter username", key="login_username")
        password = st.text_input("🔒 Password", type="password", placeholder="Enter password", key="login_password")
        if st.button("Sign In", key="login_btn"):
            db_now = load_data()
            if username in db_now["users"]:
                user_data = db_now["users"][username]
                if check_password(password, user_data["password"]):
                    st.session_state.logged_in = True
                    st.session_state.user = user_data
                    st.toast(f"✅ Welcome, {username}!", icon="🎉")
                    try:
                        st.rerun()
                    except AttributeError:
                        st.experimental_rerun()
                else:
                    st.error("❌ Invalid password.")
            else:
                st.error("❌ Username not found.")
    with col_div:
        st.markdown('<div style="border-left:2px solid #e2e8f0; height:400px;"></div>', unsafe_allow_html=True)
    with col2:
        st.subheader("CRM System")
        dashboard_text = db_local.get("dashboard", {}).get("text", "Welcome to CRM System. Please login to continue.")
        st.markdown(f'<div style="color:#475569; font-size:15px;">{dashboard_text}</div>', unsafe_allow_html=True)

        # Display dashboard image if uploaded
        dashboard_img_path = db_local.get("dashboard", {}).get("image_path")
        if dashboard_img_path and os.path.exists(dashboard_img_path):
            st.image(dashboard_img_path, use_column_width=True)


def reports_page(db_local):
    st.header("📊 Reports & Analytics")
    customers_list = list(db_local.get("customers", {}).values()) if db_local.get("customers") else db_local.get("leads", [])
    users = list(db_local.get("users", {}).values())
    user = st.session_state.user
    col1, col2 = st.columns(2, gap="large")
    with col1:
        st.subheader("🏢 Branch-wise Customer Distribution")
        branch_counts = {}
        for c in customers_list:
            branch = c.get("branch", "Unassigned")
            branch_counts[branch] = branch_counts.get(branch, 0) + 1
        if branch_counts:
            fig, ax = plt.subplots(figsize=(8, 5))
            bars = ax.bar(list(branch_counts.keys()), list(branch_counts.values()), edgecolor='white', linewidth=1.5)
            ax.set_title("Branch-wise Customer Count", fontsize=14, fontweight='bold', pad=20)
            ax.set_ylabel("Number of Customers", fontsize=12)
            ax.set_xlabel("Branch", fontsize=12)
            ax.tick_params(axis="x", rotation=45)
            for bar in bars:
                h = bar.get_height()
                ax.text(bar.get_x() + bar.get_width() / 2., h + 0.05, f'{int(h)}', ha='center', va='bottom', fontweight='bold')
            plt.tight_layout()
            st.pyplot(fig)
        else:
            st.info("📋 No customer data available for branch-wise analysis.")
    with col2:
        st.subheader("📈 Customer Status Distribution")
        status_counts = {}
        for c in customers_list:
            status = c.get("status", "submitted")
            status_counts[status] = status_counts.get(status, 0) + 1
        if status_counts:
            labels = [status_labels.get(k, (k.title(), "#94a3b8"))[0] for k in status_counts.keys()]
            fig, ax = plt.subplots(figsize=(8, 6))
            wedges, texts, autotexts = ax.pie(list(status_counts.values()), labels=labels, autopct='%1.1f%%', startangle=90, explode=(0.05,) * len(status_counts))
            ax.axis("equal")
            ax.set_title("Customer Status Distribution", fontsize=14, fontweight='bold', pad=20)
            plt.setp(autotexts, size=10, weight="bold")
            st.pyplot(fig)
        else:
            st.info("📋 No customer data available for status analysis.")


def create_agm_page(user, db_local):
    if user.get("role") != "admin":
        st.warning("Access denied. Admins only.")
        return
    st.header("👥 Create New AGM")

    new_username = st.text_input("AGM Username", placeholder="Enter unique username", key="create_agm_username")
    new_password = st.text_input("AGM Password", type="password", placeholder="Enter secure password (min 6 chars)", key="create_agm_password")
    department = st.selectbox(
        "Select Department",
        ["Sales", "MFI", "Recovery", "Legal", "Insurance"],
        key="agm_department"
    )

    if st.button("✅ Create AGM", key="create_agm_btn"):
        if not new_username:
            st.error("❌ Username is required")
        elif new_username in db_local["users"]:
            st.error("❌ Username already exists")
        elif len(new_password) < 6:
            st.error("❌ Password must be at least 6 characters")
        else:
            db_local["users"][new_username] = {
                "username": new_username,
                "password": hash_password(new_password),
                "role": "AGM",
                "department": department,
                "assigned_branches": [],
                "created_by": user["username"],
                "created_at": str(datetime.now())
            }
            if save_data(db_local):
                st.success(f"✅ AGM ({department}) created successfully!")
                try:
                    st.rerun()
                except AttributeError:
                    st.experimental_rerun()


def create_area_manager_page(user, db_local):
    # Only AGM or Admin can create Area Managers
    if user.get("role") not in ["AGM", "admin"]:
        st.warning("Access denied. AGMs only.")
        return

    st.header("👥 Create New Area Manager")
    am_username = st.text_input("Area Manager Username", placeholder="Enter unique username", key="am_username")
    am_password = st.text_input("Password", type="password", placeholder="Enter secure password (min 6 chars)", key="am_password")
    am_branches = st.text_input("Assign Branches (comma-separated)", placeholder="e.g., Branch A, Branch B", key="am_branches")

    # AGM’s department is fixed
    if user.get("role") == "AGM":
        department = user.get("department", "Unknown")
        st.info(f"Department: {department} (auto-assigned)")
    else:
        department = st.selectbox(
            "Select Department",
            ["Sales", "MFI", "Recovery", "Legal", "Insurance"],
            key="agm_department"
        )

    if st.button("✅ Create Area Manager", key="am_create_btn"):
        if not am_username:
            st.error("❌ Username is required")
        elif am_username in db_local["users"]:
            st.error("❌ Username already exists")
        elif len(am_password) < 6:
            st.error("❌ Password must be at least 6 characters")
        else:
            branches = [b.strip() for b in am_branches.split(",") if b.strip()]
            db_local["users"][am_username] = {
                "username": am_username,
                "password": hash_password(am_password),
                "role": "area_manager",
                "department": department,
                "assigned_branches": branches,
                "created_by": user["username"],
                "created_at": str(datetime.now())
            }
            if save_data(db_local):
                st.success(f"✅ Area Manager ({department}) created successfully!")
                try:
                    st.rerun()
                except AttributeError:
                    st.experimental_rerun()


def create_branch_user_page(user, db_local):
    st.header("👥 Create New Branch User")
    bu_username = st.text_input("Branch User Username", placeholder="Enter unique username", key="bu_username")
    bu_password = st.text_input("Password", type="password", placeholder="Enter secure password (min 6 chars)", key="bu_password")

    # Department auto-assigned from creator
    if user.get("role") in ["area_manager", "AGM"]:
        department = user.get("department", "Unknown")
        st.info(f"Department: {department} (auto-assigned)")
    else:
        department = st.selectbox(
            "Select Department",
            ["Sales", "MFI", "Recovery", "Legal", "Insurance"],
            key="agm_department"
        )

    if user.get("role") == "area_manager":
        options = [""] + user.get("assigned_branches", [])
        bu_branch = st.selectbox("Assign Branch", options=options, key="bu_branch_select")
    else:
        bu_branch = st.text_input("Assign Branch", placeholder="Enter branch name", key="bu_branch_input")

    if st.button("✅ Create Branch User", type="primary", key="bu_create_btn"):
        if not bu_username:
            st.error("❌ Username is required")
        elif bu_username in db_local["users"]:
            st.error("❌ Username already exists")
        elif len(bu_password) < 6:
            st.error("❌ Password must be at least 6 characters")
        elif not bu_branch:
            st.error("❌ Branch assignment is required")
        else:
            db_local["users"][bu_username] = {
                "username": bu_username,
                "password": hash_password(bu_password),
                "role": "branch",
                "department": department,
                "assigned_branches": [bu_branch.strip()],
                "created_by": user["username"],
                "created_at": str(datetime.now())
            }
            if save_data(db_local):
                st.success(f"✅ Branch User ({department}) created successfully!")
                try:
                    st.rerun()
                except AttributeError:
                    st.experimental_rerun()


def submit_customer_page(user, db_local):
    st.markdown('<h2 class="main-header">Submit Customer Lead</h2>', unsafe_allow_html=True)
    if "leads" not in db_local or not isinstance(db_local["leads"], list):
        db_local["leads"] = []
    leads = db_local["leads"]
    new_customer_id = generate_customer_id(leads)
    col1, col2, col3 = st.columns(3)
    with col1:
        # Branch selection: if branch user, default to their branch
        if user.get("role") == "branch":
            branch_options = user.get("assigned_branches", []) or [""]
            branch = st.selectbox("Branch", options=branch_options, index=0 if branch_options else 0, key="branch")
        else:
            branch = st.selectbox("Branch", ["Branch A", "Branch B", "Branch C"], key="branch")
        staff = st.text_input("Staff Name", key="staff_name")
        customer_name = st.text_input("Customer Name", key="customer_name")
    with col2:
        phone_number = st.text_input("Phone Number", key="phone_number")
        marketing_type = st.selectbox("Marketing Type", ["Type 1", "Type 2"], key="marketing_type")
        product_type = st.text_input("Product Type", key="product_type")
    with col3:
        job = st.text_input("Job", key="job")
        age = st.number_input("Age", min_value=1, max_value=120, key="age")
        location = st.text_input("Location", key="location")
        lead_type = st.selectbox("Lead Type", ["New", "Existing"], key="lead_type")
    submitted = st.button("Submit Lead", key="submit_lead")
    if submitted:
        if not customer_name or not staff:
            st.warning("Please fill at least Staff Name and Customer Name!")
        else:
            new_lead = {
                "customer_id": new_customer_id,
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "branch": branch,
                "staff_name": staff,
                "customer_name": customer_name,
                "phone_number": phone_number,
                "marketing_type": marketing_type,
                "product_type": product_type,
                "job": job,
                "age": age,
                "location": location,
                "lead_type": lead_type,
                "submitted_by": user.get("username", "unknown"),
                "status": "submitted"
            }
            leads.append(new_lead)
            db_local["leads"] = leads
            if save_data(db_local):
                st.success(f"✅ Lead submitted successfully! 🆔 Customer ID: {new_customer_id}")
                try:
                    st.rerun()
                except AttributeError:
                    st.experimental_rerun()
def submit_insurance_page(user, db_local):
    st.markdown('<h2 class="main-header">Submit Insurance Customer</h2>', unsafe_allow_html=True)
    if "leads" not in db_local or not isinstance(db_local["leads"], list):
        db_local["leads"] = []
    leads = db_local["leads"]
    new_customer_id = generate_customer_id(leads)

    col1, col2 = st.columns(2)
    with col1:
        customer_name = st.text_input("Customer Name", key="ins_customer_name")
        phone_number = st.text_input("Phone Number", key="ins_phone_number")
    with col2:
        aadhaar = st.text_input("Aadhaar Number", key="ins_aadhaar")
        # optional: branch selection same as other page:
        if user.get("role") == "branch":
            branch_options = user.get("assigned_branches", []) or [""]
            branch = st.selectbox("Branch", options=branch_options, index=0 if branch_options else 0, key="ins_branch")
        else:
            branch = st.selectbox("Branch", ["Branch A", "Branch B", "Branch C"], key="ins_branch")

    submitted = st.button("Submit Insurance Customer", key="submit_insurance_lead")
    if submitted:
        if not customer_name or not phone_number or not aadhaar:
            st.warning("Please fill Name, Phone Number and Aadhaar.")
        else:
            new_lead = {
                "customer_id": new_customer_id,
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "branch": branch,
                "staff_name": user.get("username", "unknown"),
                "customer_name": customer_name,
                "phone_number": phone_number,
                "aadhaar": aadhaar,
                "department": "Insurance",                     # important flag
                "submitted_by": user.get("username", "unknown"),
                "status": "insurance_submitted"               # insurance-specific status
            }
            leads.append(new_lead)
            db_local["leads"] = leads
            if save_data(db_local):
                st.success(f"✅ Insurance customer submitted! 🆔 Customer ID: {new_customer_id}")
                try:
                    st.rerun()
                except AttributeError:
                    st.experimental_rerun()


def activities_page(user, db_local):
    st.header("📋 Activities - Submitted Leads")
    leads = db_local.get("leads", [])
    if not isinstance(leads, list):
        leads = list(leads) if leads else []
        db_local["leads"] = leads

    # Role-based filtering
    if user.get("role") == "branch":
        leads = [
            l for l in leads
            if l.get("submitted_by") == user.get("username")
            or l.get("branch") in user.get("assigned_branches", [])
        ]
    elif user.get("role") == "area_manager":
        leads = [l for l in leads if l.get("branch") in user.get("assigned_branches", [])]
    # admin and AGM see all

    if not leads:
        st.info("No leads available for your role.")
        return

    st.metric("📊 Total Leads", len(leads))

    if st.checkbox("Show table view"):
        table_rows = []
        for l in leads:
            table_rows.append({
                "ID": l.get("customer_id"),
                "Name": l.get("customer_name"),
                "Phone": l.get("phone_number"),
                "Branch": l.get("branch"),
                "Submitted By": l.get("submitted_by"),
                "Timestamp": l.get("timestamp")
            })
        st.table(table_rows)

    for idx, l in enumerate(leads):
        cid = l.get("customer_id", f"IDX-{idx}")
        title = f"🆔 {cid} | 👤 {l.get('customer_name','N/A')} | 📞 {l.get('phone_number','N/A')} | 🏢 {l.get('branch','Unassigned')}"
        with st.expander(title):
            col1, col2, col3 = st.columns(3)
            with col1:
                st.write(f"**Staff:** {l.get('staff_name','N/A')}")
                st.write(f"**Marketing Type:** {l.get('marketing_type','N/A')}")
                st.write(f"**Product Type:** {l.get('product_type','N/A')}")
            with col2:
                st.write(f"**Job:** {l.get('job','N/A')}")
                st.write(f"**Age:** {l.get('age','N/A')}")
                st.write(f"**Location:** {l.get('location','N/A')}")
            with col3:
                st.write(f"**Lead Type:** {l.get('lead_type','N/A')}")
                st.write(f"**Submitted By:** {l.get('submitted_by','N/A')}")
                st.write(f"**Timestamp:** {l.get('timestamp','N/A')}")

                # --- Edit button ---
                if st.button("✏️ Edit Lead", key=f"edit_{cid}"):
                    st.session_state["edit_lead_cid"] = cid
                    st.session_state["edit_lead_idx"] = idx
                    try:
                        st.rerun()
                    except AttributeError:
                        st.experimental_rerun()

                # --- Delete button ---
                if st.button("🗑️ Delete Lead", key=f"del_{cid}"):
                    data_now = load_data()
                    leads_now = data_now.get("leads", [])
                    removed = False
                    for i, existing in enumerate(leads_now):
                        if existing.get("customer_id") == cid:
                            del leads_now[i]
                            removed = True
                            break
                    if not removed:
                        for i, existing in enumerate(leads_now):
                            if existing.get("timestamp") == l.get("timestamp") and existing.get("customer_name") == l.get("customer_name"):
                                del leads_now[i]
                                removed = True
                                break
                    data_now["leads"] = leads_now
                    if save_data(data_now):
                        st.success(f"Lead {cid} deleted successfully!")
                        try:
                            st.rerun()
                        except AttributeError:
                            st.experimental_rerun()

                # --- Insurance approval controls ---
                # Show approve buttons only for insurance leads
                if l.get("department") == "Insurance":
                    cur_status = l.get("status", "")
                    # Area Manager can approve insurance_submitted -> insurance_approved_by_area_manager
                    if user.get("role") == "area_manager" and cur_status == "insurance_submitted":
                        if st.button("✅ Approve (Area Manager)", key=f"ins_am_approve_{cid}"):
                            data_now = load_data()
                            for lead in data_now.get("leads", []):
                                if lead.get("customer_id") == cid:
                                    lead["status"] = "insurance_approved_by_area_manager"
                                    lead["approved_by_area_manager_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                                    lead["approved_by_area_manager"] = user.get("username")
                                    break
                            if save_data(data_now):
                                st.success("✅ Insurance lead approved by Area Manager.")
                                try:
                                    st.rerun()
                                except AttributeError:
                                    st.experimental_rerun()

                    # AGM can approve after area manager approval
                    if user.get("role") == "AGM" and cur_status == "insurance_approved_by_area_manager":
                        if st.button("✅ Approve (AGM)", key=f"ins_agm_approve_{cid}"):
                            data_now = load_data()
                            for lead in data_now.get("leads", []):
                                if lead.get("customer_id") == cid:
                                    lead["status"] = "insurance_approved_by_agm"
                                    lead["approved_by_agm_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                                    lead["approved_by_agm"] = user.get("username")
                                    break
                            if save_data(data_now):
                                st.success("✅ Insurance lead approved by AGM.")
                                try:
                                    st.rerun()
                                except AttributeError:
                                    st.experimental_rerun()

                    # Optional: show who approved and when
                    if cur_status in ("insurance_approved_by_area_manager", "insurance_approved_by_agm"):
                        st.write(f"**Status:** {cur_status.replace('_', ' ').title()}")

    # --- Edit Lead Form ---
    if st.session_state.get("edit_lead_cid"):
        cid = st.session_state.get("edit_lead_cid")
        data_now = load_data()
        leads_now = data_now.get("leads", [])
        lead_to_edit = None
        edit_index = None
        for i, lead in enumerate(leads_now):
            if lead.get("customer_id") == cid:
                lead_to_edit = lead
                edit_index = i
                break
        if not lead_to_edit:
            st.error("Could not find the selected lead to edit.")
            st.session_state.pop("edit_lead_cid", None)
        else:
            st.markdown("---")
            st.header(f"✏️ Edit Lead {cid}")
            with st.form(key=f"edit_form_{cid}"):
                e_branch = st.text_input("Branch", value=lead_to_edit.get("branch", ""))
                e_staff = st.text_input("Staff Name", value=lead_to_edit.get("staff_name", ""))
                e_customer_name = st.text_input("Customer Name", value=lead_to_edit.get("customer_name", ""))
                e_phone = st.text_input("Phone Number", value=lead_to_edit.get("phone_number", ""))
                e_marketing_type = st.text_input("Marketing Type", value=lead_to_edit.get("marketing_type", ""))
                e_product_type = st.text_input("Product Type", value=lead_to_edit.get("product_type", ""))
                e_job = st.text_input("Job", value=lead_to_edit.get("job", ""))
                e_age = st.number_input("Age", min_value=1, max_value=120, value=int(lead_to_edit.get("age") or 25))
                e_location = st.text_input("Location", value=lead_to_edit.get("location", ""))
                e_lead_type = st.selectbox("Lead Type", ["New", "Existing"], index=0 if lead_to_edit.get("lead_type") == "New" else 1)
                submitted = st.form_submit_button("💾 Save Changes")
                if submitted:
                    if user.get("role") == "branch":
                        allowed_branches = user.get("assigned_branches", [])
                        if lead_to_edit.get("branch") not in allowed_branches and lead_to_edit.get("submitted_by") != user.get("username"):
                            st.error("You don't have permission to edit this lead.")
                        else:
                            leads_now[edit_index].update({
                                "branch": e_branch,
                                "staff_name": e_staff,
                                "customer_name": e_customer_name,
                                "phone_number": e_phone,
                                "marketing_type": e_marketing_type,
                                "product_type": e_product_type,
                                "job": e_job,
                                "age": e_age,
                                "location": e_location,
                                "lead_type": e_lead_type,
                                "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                                "updated_by": user.get("username")
                            })
                            data_now["leads"] = leads_now
                            if save_data(data_now):
                                st.success("✅ Lead updated successfully!")
                                st.session_state.pop("edit_lead_cid", None)
                                try:
                                    st.rerun()
                                except AttributeError:
                                    st.experimental_rerun()
                    else:
                        leads_now[edit_index].update({
                            "branch": e_branch,
                            "staff_name": e_staff,
                            "customer_name": e_customer_name,
                            "phone_number": e_phone,
                            "marketing_type": e_marketing_type,
                            "product_type": e_product_type,
                            "job": e_job,
                            "age": e_age,
                            "location": e_location,
                            "lead_type": e_lead_type,
                            "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                            "updated_by": user.get("username")
                        })
                        data_now["leads"] = leads_now
                        if save_data(data_now):
                            st.success("✅ Lead updated successfully!")
                            st.session_state.pop("edit_lead_cid", None)
                            try:
                                st.rerun()
                            except AttributeError:
                                st.experimental_rerun()


def settings_page(user, db_local):
    if user.get("role") != "admin":
        st.warning("Access denied. Admins only.")
        return
    st.header("⚙️ Admin Settings")
    st.subheader("Dashboard Configuration")
    col1, col2 = st.columns(2)
    with col1:
        dashboard_text = st.text_area("Dashboard Welcome Text", value=db_local.get("dashboard", {}).get("text", "Welcome to CRM System. Please login to continue."), height=100, key="settings_dashboard_text")
    with col2:
        dashboard_img = st.file_uploader("Upload Dashboard Image", type=["png", "jpg", "jpeg"], key="settings_dashboard_img")
        if db_local.get("dashboard", {}).get("image_path") and os.path.exists(db_local["dashboard"]["image_path"]):
            st.image(db_local["dashboard"]["image_path"], caption="Current Dashboard Image", use_column_width=True)
            if st.button("🗑️ Delete Dashboard Image", key="delete_dashboard_img"):
                try:
                    os.remove(db_local["dashboard"]["image_path"])
                except Exception as e:
                    st.error(f"❌ Could not delete image: {str(e)}")
                db_local["dashboard"]["image_path"] = None
                if save_data(db_local):
                    st.success("✅ Dashboard image deleted successfully!")
                    try:
                        st.rerun()
                    except AttributeError:
                        st.experimental_rerun()

    if st.button("💾 Update Dashboard", type="primary", key="update_dashboard_btn"):
        db_local["dashboard"]["text"] = dashboard_text
        if dashboard_img:
            img_path = os.path.join(UPLOAD_DIR, f"dashboard_{int(datetime.now().timestamp())}.jpg")
            with open(img_path, "wb") as f:
                f.write(dashboard_img.getbuffer())
            db_local["dashboard"]["image_path"] = img_path
        if save_data(db_local):
            st.success("✅ Dashboard settings updated successfully!")
            try:
                st.rerun()
            except AttributeError:
                st.experimental_rerun()

    st.subheader("📈 System Stats")
    total_customers = len(db_local.get("customers", {})) or len(db_local.get("leads", []))
    total_users = len(db_local.get("users", {}))
    pending = len([l for l in db_local.get("leads", []) if l.get("status") == "submitted"])
    c1, c2, c3 = st.columns(3)
    with c1:
        st.metric("👥 Total Users", total_users)
    with c2:
        st.metric("📊 Total Customers", total_customers)
    with c3:
        st.metric("⏳ Pending Approvals", pending)
    st.subheader("👤 All Users")
    for uname, udata in list(db_local.get("users", {}).items()):
        with st.expander(f"{uname} | Role: {udata.get('role','')} | Created By: {udata.get('created_by','')}", expanded=False):
            st.write(f"**Username:** {udata.get('username')}")
            st.write(f"**Role:** {udata.get('role')}")
            st.write(f"**Assigned Branches:** {', '.join(udata.get('assigned_branches', [])) or 'None'}")
            st.write(f"**Created At:** {udata.get('created_at')}")
            with st.form(key=f"edit_user_form_{uname}"):
                new_pw = st.text_input("New Password (leave blank to keep current)", type="password", key=f"edit_pw_{uname}")
                if udata.get('role') in ["area_manager", "branch"]:
                    new_branches = st.text_input("Edit Assigned Branches (comma-separated)", value=", ".join(udata.get("assigned_branches", [])), key=f"edit_br_{uname}")
                submitted = st.form_submit_button("💾 Update User")
                if submitted:
                    if new_pw:
                        db_local["users"][uname]["password"] = hash_password(new_pw)
                    if udata.get('role') in ["area_manager", "branch"]:
                        db_local["users"][uname]["assigned_branches"] = [b.strip() for b in new_branches.split(",") if b.strip()]
                    if save_data(db_local):
                        st.success(f"✅ User {uname} updated successfully!")
                        try:
                            st.rerun()
                        except AttributeError:
                            st.experimental_rerun()

            if uname != "ADMIN":
                if st.button(f"🗑️ Delete User {uname}", key=f"del_user_{uname}"):
                    try:
                        del db_local["users"][uname]
                        if save_data(db_local):
                            st.warning(f"⚠️ User {uname} deleted successfully!")
                            try:
                                st.rerun()
                            except AttributeError:
                                st.experimental_rerun()


                    except Exception as e:
                        st.error(f"❌ Error deleting user: {str(e)}")

# ---------------------------
# DASHBOARD ROUTER
# ---------------------------

def dashboard():
    user = st.session_state.user
    db_local = load_data()

    with st.sidebar:
        cols = st.columns([6, 1])
        with cols[0]:
            st.markdown(f"<h2>👤 {user.get('username','')}</h2>", unsafe_allow_html=True)
        with cols[1]:
            if st.button("", key="logout_btn", help="Logout"):
                st.session_state.logged_in = False
                st.session_state.user = None
                try:
                    st.rerun()
                except AttributeError:
                    st.experimental_rerun()

        st.markdown("---")
        if st.button("📝 Submit Customer Lead"):
            st.session_state.page = "submit_customer"
        if st.button("📋 View Activities"):
            st.session_state.page = "activities"

        # ✅ Insurance branch/department users
        if user.get("department") == "Insurance" or (
            user.get("role") == "branch" and user.get("department") == "Insurance"
        ):
            if st.button("🩺 Submit Insurance Customer"):
                st.session_state.page = "submit_insurance"

        # role-based creation buttons
        if user.get("role") == "admin":
            if st.button("👑 Create AGM"):
                st.session_state.page = "create_agm"
        if user.get("role") in ["AGM", "admin"]:
            if st.button("👔 Create Area Manager"):
                st.session_state.page = "create_area_manager"
        if user.get("role") in ["area_manager", "AGM", "admin"]:
            if st.button("🏢 Create Branch User"):
                st.session_state.page = "create_branch_user"
        if user.get("role") == "admin":
            if st.button("⚙️ Settings"):
                st.session_state.page = "settings"
        if st.button("📊 Reports"):
            st.session_state.page = "reports"

    # page routing
    page = st.session_state.get("page", "submit_customer")
    if page == "submit_customer":
        submit_customer_page(user, db_local)
    elif page == "activities":
        activities_page(user, db_local)
    elif page == "create_agm":
        create_agm_page(user, db_local)
    elif page == "create_area_manager":
        create_area_manager_page(user, db_local)
    elif page == "create_branch_user":
        create_branch_user_page(user, db_local)
    elif page == "settings":
        settings_page(user, db_local)
    elif page == "reports":
        reports_page(db_local)
    elif page == "submit_insurance":  # ✅ new insurance page route
        submit_insurance_page(user, db_local)
    else:
        st.info("Page not found.")

    save_data(db_local)

# ---------------------------
# MAIN
# ---------------------------

def main():
    if not st.session_state.logged_in:
        login_page()
    else:
        dashboard()

if __name__ == "__main__":
    main()
