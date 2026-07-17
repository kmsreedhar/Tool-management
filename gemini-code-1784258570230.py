import streamlit as st
import pandas as pd
import sqlite3
import datetime
import plotly.express as px

# --- STREAMLIT CONFIGURATION ---
st.set_page_config(page_title="Mould History Card Management System", layout="wide")

DB_FILE = "mould_history_card.db"

def init_db():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    # 1. Mould Master Table Schema
    cursor.execute('''CREATE TABLE IF NOT EXISTS mould_master (
        mould_id TEXT PRIMARY KEY, part_name TEXT, length TEXT, mould_type TEXT,
        material TEXT, mfg_date TEXT, supplier TEXT, operating_temp TEXT,
        critical_areas TEXT, remarks TEXT)''')
        
    # 2. Maintenance History Table Schema
    cursor.execute('''CREATE TABLE IF NOT EXISTS maintenance_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT, date TEXT, mould_id TEXT, part_name TEXT,
        length TEXT, problem_observed TEXT, root_cause TEXT, corrective_action TEXT,
        downtime TEXT, maintenance_by TEXT, verification_by TEXT, next_action TEXT, remarks TEXT)''')
        
    # 3. Preventive Maintenance Table Schema
    cursor.execute('''CREATE TABLE IF NOT EXISTS preventive_maintenance (
        id INTEGER PRIMARY KEY AUTOINCREMENT, mould_id TEXT, pm_activity TEXT, frequency TEXT,
        last_done_date TEXT, next_due_date TEXT, responsible_person TEXT, status TEXT, remarks TEXT)''')
        
    # 4. Helicoil Verification Table Schema
    cursor.execute('''CREATE TABLE IF NOT EXISTS helicoil_verification (
        id INTEGER PRIMARY KEY AUTOINCREMENT, date TEXT, mould_id TEXT, location TEXT, insert_type TEXT,
        bolt_size TEXT, torque_applied REAL, proof_torque REAL, thermal_cycle TEXT,
        insert_movement TEXT, crack_observation TEXT, verified_by TEXT, remarks TEXT)''')
        
    # 5. Mould Life Tracking Table Schema
    cursor.execute('''CREATE TABLE IF NOT EXISTS mould_life_tracking (
        mould_id TEXT PRIMARY KEY, part_name TEXT, expected_life INTEGER, actual_life INTEGER,
        replacement_date TEXT, failure_reason TEXT, action_taken TEXT, remarks TEXT)''')
        
    conn.commit()
    conn.close()

init_db()

def get_connection():
    return sqlite3.connect(DB_FILE)

# --- SIDEBAR NAVIGATION ---
st.sidebar.title("🛠️ Mould Operations")
menu = st.sidebar.radio("Navigate App Modules:", [
    "📋 Executive Dashboard Summary",
    "💾 Master Data Upload & Forms",
    "🔧 Maintenance History Logs",
    "📅 Preventive Maintenance Tracker",
    "🔩 Helicoil Joint Validation",
    "📈 Mould Life & Fatigue Tracking"
])

# --------------------------------------------------------------------------------------------------
# 📋 MODULE 1: EXECUTIVE DASHBOARD SUMMARY
# --------------------------------------------------------------------------------------------------
if menu == "📋 Executive Dashboard Summary":
    st.title("📋 Mould History Card Summary Dashboard")
    st.markdown("---")
    
    conn = get_connection()
    df_m = pd.read_sql("SELECT * FROM mould_master", conn)
    df_h = pd.read_sql("SELECT * FROM maintenance_history", conn)
    df_pm = pd.read_sql("SELECT * FROM preventive_maintenance", conn)
    df_lt = pd.read_sql("SELECT * FROM mould_life_tracking", conn)
    conn.close()
    
    # Metric Callout Row
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total Registered Moulds", len(df_m))
    m2.metric("Total Logged Breakdowns", len(df_h))
    m3.metric("Pending PM Schedules", len(df_pm[df_pm['status'].str.lower() != 'completed']))
    m4.metric("Monitored Service Moulds", len(df_lt))
    
    st.markdown("---")
    
    # Main summary tables matching exact formatting targets
    tab1, tab2, tab3 = st.tabs(["📊 Asset Inventory Overview", "⚙️ Active Breakdown Logs", "⏳ Wear & Life Summary"])
    
    with tab1:
        st.subheader("Current Registered Mould Assets")
        if not df_m.empty:
            st.dataframe(df_m, use_container_width=True)
        else:
            st.info("No records found in Mould Master. Use the Data Upload tab to populate.")
            
    with tab2:
        st.subheader("Maintenance History & Core Incidents")
        if not df_h.empty:
            st.dataframe(df_h, use_container_width=True)
            
            fig = px.histogram(df_h, x="mould_id", color="problem_observed", title="Incidents Count by Mould ID")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No corrective maintenance interventions logged yet.")
            
    with tab3:
        st.subheader("Asset Expected vs. Actual Life Telemetry")
        if not df_lt.empty:
            st.dataframe(df_lt, use_container_width=True)
        else:
            st.info("No active life logs recorded yet.")

# --------------------------------------------------------------------------------------------------
# 💾 MODULE 2: MASTER DATA UPLOAD & FORMS
# --------------------------------------------------------------------------------------------------
elif menu == "💾 Master Data Upload & Forms":
    st.title("💾 Master Data Ingestion & Registry")
    st.markdown("---")
    
    st.subheader("📥 Bulk Spreadsheet Template Ingestion Engine")
    uploaded_file = st.file_uploader("Upload matching Mould History Excel workbook file", type=["xlsx"])
    
    if uploaded_file:
        try:
            # Parse precisely based on sheet headers starting at index row 1
            df_excel = pd.read_excel(uploaded_file, sheet_name="Mould Master", skiprows=1)
            df_excel.columns = [str(c).strip() for c in df_excel.columns]
            
            st.write("Parsed Excel Preview Data:", df_excel.head(5))
            
            if st.button("Commit Excel Data Stream to Backend DB"):
                conn = get_connection()
                for _, row in df_excel.iterrows():
                    if pd.isna(row.get('Mould ID')): continue
                    conn.execute("""
                        INSERT OR REPLACE INTO mould_master (mould_id, part_name, length, mould_type, material, mfg_date, supplier, operating_temp, critical_areas, remarks)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (str(row.get('Mould ID')), str(row.get('Part Name(OD)', '')), str(row.get('Mould Length ', '')), str(row.get('Mould Type', '')),
                          str(row.get('Material', '')), str(row.get('Manufacturing Date', '')), str(row.get('Supplier', '')),
                          str(row.get('Operating Temperature', '')), str(row.get('Critical Areas', '')), str(row.get('Remarks', ''))))
                conn.commit()
                conn.close()
                st.success("Successfully parsed and populated Mould Master database rows!")
        except Exception as e:
            st.error(f"Failed parsing columns framework: {e}")

    st.markdown("---")
    st.subheader("➕ Single Manual Component Registration")
    with st.form("manual_mould"):
        c1, c2, c3 = st.columns(3)
        mid = c1.text_input("Mould ID*")
        pname = c2.text_input("Part Name(OD)")
        mlength = c3.text_input("Mould Length")
        
        c4, c5, c6 = st.columns(3)
        mtype = c4.text_input("Mould Type")
        mat = c5.selectbox("Material Type", ["Aluminium", "Tool Steel", "Other"])
        mfg = c6.date_input("Manufacturing Date")
        
        c7, c8 = st.columns(2)
        sup = c7.text_input("Supplier")
        optemp = c8.text_input("Operating Temperature")
        
        crit = st.text_area("Critical Areas")
        rem = st.text_area("Remarks")
        
        if st.form_submit_button("Save Asset"):
            if not mid:
                st.error("Unique Mould ID is strictly required.")
            else:
                conn = get_connection()
                conn.execute("INSERT OR REPLACE INTO mould_master VALUES (?,?,?,?,?,?,?,?,?,?)",
                             (mid, pname, mlength, mtype, mat, str(mfg), sup, optemp, crit, rem))
                conn.commit()
                conn.close()
                st.success(f"Successfully created entry for Mould ID: {mid}")

# --------------------------------------------------------------------------------------------------
# 🔧 MODULE 3: MAINTENANCE HISTORY LOGS
# --------------------------------------------------------------------------------------------------
elif menu == "🔧 Maintenance History Logs":
    st.title("🔧 Maintenance History Logs")
    st.markdown("---")
    
    conn = get_connection()
    mould_ids = [r[0] for r in conn.execute("SELECT mould_id FROM mould_master").fetchall()]
    conn.close()
    
    with st.form("maint_entry"):
        col1, col2, col3 = st.columns(3)
        m_date = col1.date_input("Date", datetime.date.today())
        m_id = col2.selectbox("Mould ID Selection", mould_ids if mould_ids else ["No Master Data Found"])
        m_dt = col3.text_input("Downtime (e.g. 1 week, 4 hours)")
        
        prob = st.text_area("Problem Observed")
        cause = st.text_area("Root Cause")
        act = st.text_area("Corrective Action")
        
        col4, col5, col6 = st.columns(3)
        m_by = col4.text_input("Maintenance By")
        v_by = col5.text_input("Verification By")
        nxt = col6.text_input("Next Action Required")
        
        rem = st.text_input("Remarks Fields")
        
        if st.form_submit_button("Record History Log Entry"):
            conn = get_connection()
            # Fetch default dimensions from master to preserve historical context mapping automatically
            m_master = conn.execute("SELECT part_name, length FROM mould_master WHERE mould_id = ?", (m_id,)).fetchone()
            p_name = m_master[0] if m_master else ""
            l_val = m_master[1] if m_master else ""
            
            conn.execute("""INSERT INTO maintenance_history (date, mould_id, part_name, length, problem_observed, root_cause, corrective_action, downtime, maintenance_by, verification_by, next_action, remarks)
                            VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                         (str(m_date), m_id, p_name, l_val, prob, cause, act, m_dt, m_by, v_by, nxt, rem))
            conn.commit()
            conn.close()
            st.success("Maintenance log committed to database.")

# --------------------------------------------------------------------------------------------------
# 📅 MODULE 4: PREVENTIVE MAINTENANCE TRACKER
# --------------------------------------------------------------------------------------------------
elif menu == "📅 Preventive Maintenance Tracker":
    st.title("📅 Scheduled Preventive Maintenance Workflow")
    st.markdown("---")
    
    conn = get_connection()
    mould_ids = [r[0] for r in conn.execute("SELECT mould_id FROM mould_master").fetchall()]
    conn.close()
    
    with st.form("pm_form_entry"):
        c1, c2, c3 = st.columns(3)
        p_id = c1.selectbox("Target Mould Reference ID", mould_ids)
        p_act = c2.text_input("PM Core Activity Description")
        p_freq = c3.selectbox("Frequency", ["Daily", "Weekly", "Monthly", "Quarterly", "Semi-Annually"])
        
        c4, c5, c6 = st.columns(3)
        p_last = c4.date_input("Last Completed Run Date")
        p_next = c5.date_input("Next Due Target Date")
        p_resp = c6.text_input("Responsible Professional Person")
        
        p_stat = st.selectbox("Current Activity Status Flag", ["Scheduled", "In Progress", "Completed", "Overdue"])
        p_rem = st.text_input("Remarks")
        
        if st.form_submit_button("Schedule / Update PM Activity Record"):
            conn = get_connection()
            conn.execute("""INSERT INTO preventive_maintenance (mould_id, pm_activity, frequency, last_done_date, next_due_date, responsible_person, status, remarks)
                            VALUES (?,?,?,?,?,?,?,?)""", (p_id, p_act, p_freq, str(p_last), str(p_next), p_resp, p_stat, p_rem))
            conn.commit()
            conn.close()
            st.success("Preventive Routine Activity set successfully.")

# --------------------------------------------------------------------------------------------------
# 🔩 MODULE 5: HELICOIL JOINT VALIDATION
# --------------------------------------------------------------------------------------------------
elif menu == "🔩 Helicoil Joint Validation":
    st.title("🔩 Helicoil Verification and Torque Audit Protocol")
    st.markdown("---")
    
    conn = get_connection()
    mould_ids = [r[0] for r in conn.execute("SELECT mould_id FROM mould_master").fetchall()]
    conn.close()
    
    with st.form("helicoil_form"):
        col1, col2, col3 = st.columns(3)
        h_date = col1.date_input("Inspection Audit Date")
        h_id = col2.selectbox("Mould Serial Under Analysis", mould_ids)
        h_loc = col3.text_input("Inspected Coordinate Location")
        
        col4, col5 = st.columns(2)
        h_type = col4.text_input("Insert Type Specification")
        h_bolt = col5.text_input("Bolt Core Size Requirement")
        
        col6, col7, col8 = st.columns(3)
        h_trq = col6.number_input("Torque Applied (Nm)", value=0.0)
        h_prf = col7.number_input("Proof Torque Metric (Nm)", value=0.0)
        h_cyc = st.selectbox("Thermal Cycle Completed Status", ["Yes", "No"])
        
        col9, col10 = st.columns(2)
        h_mov = col9.selectbox("Observed Structural Insert Movement", ["None", "Displaced", "Stripped Thread"])
        h_crk = col10.selectbox("Microstructural Fracture/Crack Observation", ["No Crack", "Surface Hairline", "Core Delamination"])
        
        h_vby = st.text_input("Verified Sign-off Professional Name")
        h_rem = st.text_area("Remarks Statement")
        
        if st.form_submit_button("Archive Inspection Records Ledger"):
            conn = get_connection()
            conn.execute("""INSERT INTO helicoil_verification (date, mould_id, location, insert_type, bolt_size, torque_applied, proof_torque, thermal_cycle, insert_movement, crack_observation, verified_by, remarks)
                            VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""", (str(h_date), h_id, h_loc, h_type, h_bolt, h_trq, h_prf, h_cyc, h_mov, h_crk, h_vby, h_rem))
            conn.commit()
            conn.close()
            st.success("Helicoil testing metrics successfully saved to persistent matrix data layer.")

# --------------------------------------------------------------------------------------------------
# 📈 MODULE 6: MOULD LIFE & FATIGUE TRACKING
# --------------------------------------------------------------------------------------------------
elif menu == "📈 Mould Life & Fatigue Tracking":
    st.title("📈 Functional Mould Service Life & Total Lifecycle Metrics")
    st.markdown("---")
    
    conn = get_connection()
    mould_ids = [r[0] for r in conn.execute("SELECT mould_id FROM mould_master").fetchall()]
    conn.close()
    
    with st.form("life_tracking_form"):
        cx1, cx2, cx3 = st.columns(3)
        l_id = cx1.selectbox("Select Target Mould ID Profile", mould_ids)
        l_exp = cx2.number_input("Expected Design Fatigue Life (Total Cycles Limit)", value=500000)
        l_act = cx3.number_input("Actual Logged Production Cycles Counter", value=0)
        
        cx4 = st.columns(1)[0]
        l_rep = cx4.date_input("Anticipated Safe Component Replacement Target Date")
        
        l_fail = st.text_area("Observed Microscopic Failure Mode/Reason")
        l_tk = st.text_area("Corrective Action & Strategic Resolution Step Taken")
        l_rem = st.text_input("Remarks Summary Notes")
        
        if st.form_submit_button("Preserve Tool Lifecycle Metrics Update"):
            conn = get_connection()
            m_master = conn.execute("SELECT part_name FROM mould_master WHERE mould_id = ?", (l_id,)).fetchone()
            p_name = m_master[0] if m_master else ""
            
            conn.execute("""INSERT OR REPLACE INTO mould_life_tracking (mould_id, part_name, expected_life, actual_life, replacement_date, failure_reason, action_taken, remarks)
                            VALUES (?,?,?,?,?,?,?,?)""", (l_id, p_name, int(l_exp), int(l_act), str(l_rep), l_fail, l_tk, l_rem))
            conn.commit()
            conn.close()
            st.success("Lifecycle framework status parameters stored.")
            plotly
