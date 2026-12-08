import os
import re
import json
import copy
from datetime import datetime, date
import pandas as pd
import streamlit as st
import plotly.graph_objects as go

# ==============================================================================
# KONFIGURASI HALAMAN & GAYA TAMPILAN
# ==============================================================================
st.set_page_config(
    page_title="Sistem Operasional Personil & Lintasan Pos Control (PT. MGI / CBU)",
    page_icon="🚌",
    layout="wide",
    initial_sidebar_state="collapsed"
)

st.markdown("""
<style>
    .block-container { padding-top: 1.2rem; padding-bottom: 2rem; max-width: 1600px; }
    .header-box {
        background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
        color: white;
        padding: 1rem 1.5rem;
        border-radius: 12px;
        margin-bottom: 1rem;
        border-left: 6px solid #2563eb;
    }
    .header-title { font-size: 1.35rem; font-weight: 800; margin: 0; letter-spacing: -0.01em; }
    .header-sub { font-size: 0.82rem; color: #cbd5e1; margin-top: 0.25rem; }
    div[data-testid="stMetric"] {
        background-color: #ffffff;
        border: 1px solid #e2e8f0;
        padding: 0.75rem 1rem;
        border-radius: 10px;
        box-shadow: 0 1px 2px rgba(0,0,0,0.03);
    }
</style>
""", unsafe_allow_html=True)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DATA_FILE = os.path.join(BASE_DIR, "default_data.json")
STATE_DATA_FILE = os.path.join(BASE_DIR, "app_state_data.json")

MONTH_NAMES = [
    "JANUARI", "FEBRUARI", "MARET", "APRIL", "MEI", "JUNI",
    "JULI", "AGUSTUS", "SEPTEMBER", "OKTOBER", "NOVEMBER", "DESEMBER"
]

DS_METRIC_META = {
    "PENDAPATAN": {"label": "Pendapatan (Rp)", "unit": "Rp", "is_rp": True},
    "KARCIS": {"label": "Karcis (Penumpang)", "unit": "Pnp", "is_rp": False},
    "RITASE": {"label": "Ritase (Rit)", "unit": "Rit", "is_rp": False},
    "BIS_OPS": {"label": "Bis Operasi (BO)", "unit": "Unit", "is_rp": False},
}

# ==============================================================================
# FUNGSI PENYIMPANAN & UTILITAS DATA
# ==============================================================================
def load_default_data():
    if os.path.exists(DEFAULT_DATA_FILE):
        with open(DEFAULT_DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "pengemudi": [],
        "kondektur": [],
        "bodies": [],
        "rutes": ["SUMBER-CIKARANG", "SUMEDANG-BEKASI", "WADO-BEKASI"],
        "lintasanData": [],
        "dataSystem": {"sheets": {}, "years": [2025, 2026], "months": MONTH_NAMES}
    }

def load_app_state():
    if os.path.exists(STATE_DATA_FILE):
        try:
            with open(STATE_DATA_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return load_default_data()

def save_app_state(data):
    with open(STATE_DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

if "app_data" not in st.session_state:
    st.session_state.app_data = load_app_state()

def fmt_num(n):
    try:
        return f"{int(round(float(n))):,}".replace(",", ".")
    except Exception:
        return "0"

def fmt_rp(n):
    return f"Rp {fmt_num(n)}"

def hitung_lama_hari(tgl_mulai_str):
    if not tgl_mulai_str:
        return "-"
    t = str(tgl_mulai_str).strip()
    dt_mulai = None
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%Y/%m/%d"):
        try:
            dt_mulai = datetime.strptime(t, fmt).date()
            break
        except Exception:
            continue
    if dt_mulai is None:
        try:
            dt_mulai = pd.to_datetime(t, errors="coerce").date()
            if pd.isna(dt_mulai):
                return "-"
        except Exception:
            return "-"
    today = date.today()
    diff = (today - dt_mulai).days + 1
    return f"{max(1, diff)} Hari"

def ds_num_val(v):
    if isinstance(v, (int, float)) and not pd.isna(v):
        return float(v)
    return 0.0

# ==============================================================================
# HEADER UTAMA
# ==============================================================================
today_str = date.today().strftime("%d/%m/%Y")
st.markdown(f"""
<div class="header-box">
    <div class="header-title">🚌 SISTEM OPERASIONAL PERSONIL & LINTASAN POS CONTROL</div>
    <div class="header-sub">PT. MGI / CBU &nbsp;|&nbsp; Tanggal Hari Ini: <b>{today_str}</b> &nbsp;|&nbsp; Penyimpanan Otomatis Lokal (JSON)</div>
</div>
""", unsafe_allow_html=True)

col_nav, col_reset = st.columns([8, 2])
with col_nav:
    active_module = st.radio(
        "Pilih Modul Operasional:",
        ["👥 Data Kerja Personil", "📊 Lintasan & Pos Control (2025-2026)", "💼 DATA SYSTEM"],
        horizontal=True,
        label_visibility="collapsed"
    )
with col_reset:
    if st.button("🔄 Reset ke Data Awal", use_container_width=True):
        st.session_state.app_data = load_default_data()
        save_app_state(st.session_state.app_data)
        st.success("Semua data dikembalikan ke kondisi awal!")
        st.rerun()

data = st.session_state.app_data

# ==============================================================================
# MODUL 1: DATA KERJA PERSONIL (PENGEMUDI & KONDEKTUR)
# ==============================================================================
if active_module == "👥 Data Kerja Personil":
    pengemudi = data.get("pengemudi", [])
    kondektur = data.get("kondektur", [])
    bodies = data.get("bodies", [])
    rutes = data.get("rutes", [])

    # Statistik Ringkas
    d_on = sum(1 for x in pengemudi if x.get("status") == "ON")
    d_off = sum(1 for x in pengemudi if x.get("status") == "OFF")
    c_on = sum(1 for x in kondektur if x.get("status") == "ON")
    c_off = sum(1 for x in kondektur if x.get("status") == "OFF")
    all_personil = pengemudi + kondektur
    cnt_libur = sum(1 for x in all_personil if x.get("status") == "LIBUR")
    cnt_sakit = sum(1 for x in all_personil if x.get("status") == "SAKIT")
    cnt_izin = sum(1 for x in all_personil if x.get("status") == "IZIN")

    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("Pengemudi Total", f"{len(pengemudi)} Org", f"{d_on} ON / {d_off} OFF")
    m2.metric("Kondektur Total", f"{len(kondektur)} Org", f"{c_on} ON / {c_off} OFF")
    m3.metric("Total Dinas (ON)", f"{d_on + c_on} Org")
    m4.metric("Total OFF", f"{d_off + c_off} Org")
    m5.metric("Libur / Sakit / Izin", f"{cnt_libur + cnt_sakit + cnt_izin} Org", f"L:{cnt_libur} S:{cnt_sakit} I:{cnt_izin}")

    # Tools Expander: Tambah Personil, Kelola Body & Rute, Upload/Export CSV
    t1, t2, t3 = st.columns(3)
    with t1:
        with st.expander("➕ Tambah Pengemudi / Kondektur Baru", expanded=False):
            with st.form("form_tambah_personil", clear_on_submit=True):
                in_role = st.selectbox("Jabatan / Bagian", ["PENGEMUDI", "KONDEKTUR"])
                in_nik = st.text_input("No. Induk", placeholder="Contoh: P32609006")
                in_nama = st.text_input("Nama Lengkap", placeholder="Contoh: AHMAD FAUZI")
                in_body = st.selectbox("No. Body (Opsional)", [""] + sorted(bodies))
                in_rute = st.selectbox("Rute (Opsional)", [""] + sorted(rutes))
                submitted = st.form_submit_button("Simpan Personil", use_container_width=True)
                if submitted:
                    if not in_nik.strip() or not in_nama.strip():
                        st.error("No. Induk dan Nama wajib diisi!")
                    else:
                        new_item = {
                            "id": f"{'P' if in_role == 'PENGEMUDI' else 'K'}-{int(datetime.now().timestamp()*1000)}",
                            "noInduk": in_nik.strip().upper(),
                            "nama": in_nama.strip().upper(),
                            "status": "OFF",
                            "tglMulai": "",
                            "body": in_body,
                            "rute": in_rute,
                            "ket": ""
                        }
                        if in_role == "PENGEMUDI":
                            data["pengemudi"].append(new_item)
                        else:
                            data["kondektur"].append(new_item)
                        save_app_state(data)
                        st.success(f"{new_item['nama']} berhasil ditambahkan!")
                        st.rerun()

    with t2:
        with st.expander("🚌 Kelola Master No. Body & Rute", expanded=False):
            c_b, c_r = st.columns(2)
            with c_b:
                new_body = st.text_input("Tambah No. Body", placeholder="C18041").strip().upper()
                if st.button("+ Tambah Body") and new_body:
                    if new_body not in data["bodies"]:
                        data["bodies"].append(new_body)
                        save_app_state(data)
                        st.rerun()
                del_body = st.selectbox("Hapus No. Body", [""] + sorted(data["bodies"]))
                if st.button("Hapus Body") and del_body:
                    data["bodies"] = [b for b in data["bodies"] if b != del_body]
                    save_app_state(data)
                    st.rerun()
            with c_r:
                new_rute = st.text_input("Tambah Rute", placeholder="SUMEDANG-CIKARANG").strip().upper()
                if st.button("+ Tambah Rute") and new_rute:
                    if new_rute not in data["rutes"]:
                        data["rutes"].append(new_rute)
                        save_app_state(data)
                        st.rerun()
                del_rute = st.selectbox("Hapus Rute", [""] + sorted(data["rutes"]))
                if st.button("Hapus Rute") and del_rute:
                    data["rutes"] = [r for r in data["rutes"] if r != del_rute]
                    save_app_state(data)
                    st.rerun()

    with t3:
        with st.expander("📂 Upload & Ekspor CSV Personil", expanded=False):
            csv_mode = st.radio("Metode Upload CSV:", ["Merge (Update & Tambah)", "Replace (Ganti Semua)"], horizontal=True)
            uploaded_csv = st.file_uploader("Pilih file CSV Personil", type=["csv"])
            if uploaded_csv is not None:
                try:
                    raw_text = uploaded_csv.getvalue().decode("utf-8-sig")
                    sep = ";" if raw_text.splitlines()[0].count(";") > raw_text.splitlines()[0].count(",") else ","
                    uploaded_csv.seek(0)
                    df_up = pd.read_csv(uploaded_csv, sep=sep, dtype=str).fillna("")
                    df_up.columns = [c.strip().upper() for c in df_up.columns]
                    st.caption(f"Terbaca {len(df_up)} baris dari CSV.")
                    if st.button("Terapkan Update CSV", type="primary", use_container_width=True):
                        new_drv, new_cnd = [], []
                        for idx, r in df_up.iterrows():
                            nik = str(r.get("NO INDUK", r.get("NIK", ""))).strip().upper()
                            nama = str(r.get("NAMA", r.get("NAMA LENGKAP", ""))).strip().upper()
                            if not nik or not nama:
                                continue
                            bag = str(r.get("BAGIAN", r.get("JABATAN", ""))).strip().upper()
                            if not bag:
                                bag = "KONDEKTUR" if nik.startswith("K") else "PENGEMUDI"
                            st_val = str(r.get("STATUS", "OFF")).strip().upper()
                            if st_val not in ["ON", "OFF", "LIBUR", "SAKIT", "IZIN"]:
                                st_val = "OFF"
                            tgl_m = str(r.get("TGL MULAI", "")).strip()
                            body_v = str(r.get("NO BODY", r.get("BODY", ""))).strip().upper()
                            rute_v = str(r.get("RUTE", "")).strip().upper()
                            ket_v = str(r.get("KETERANGAN", r.get("KET", ""))).strip()
                            if body_v and body_v not in data["bodies"]:
                                data["bodies"].append(body_v)
                            if rute_v and rute_v not in data["rutes"]:
                                data["rutes"].append(rute_v)

                            rec_obj = {
                                "id": f"{'K' if 'KONDEKTUR' in bag else 'P'}-{int(datetime.now().timestamp()*1000)}-{idx}",
                                "noInduk": nik, "nama": nama, "status": st_val,
                                "tglMulai": tgl_m, "body": body_v, "rute": rute_v, "ket": ket_v
                            }
                            if "REPLACE" in csv_mode.upper():
                                (new_cnd if "KONDEKTUR" in bag else new_drv).append(rec_obj)
                            else:
                                target = data["kondektur"] if "KONDEKTUR" in bag else data["pengemudi"]
                                found = next((x for x in target if x["noInduk"] == nik), None)
                                if found:
                                    found.update({
                                        "nama": nama, "status": st_val,
                                        "tglMulai": tgl_m or found.get("tglMulai", ""),
                                        "body": body_v or found.get("body", ""),
                                        "rute": rute_v or found.get("rute", ""),
                                        "ket": ket_v if ket_v else found.get("ket", "")
                                    })
                                else:
                                    target.append(rec_obj)
                        if "REPLACE" in csv_mode.upper():
                            if new_drv:
                                data["pengemudi"] = new_drv
                            if new_cnd:
                                data["kondektur"] = new_cnd
                        save_app_state(data)
                        st.success("Data CSV berhasil diterapkan!")
                        st.rerun()
                except Exception as e:
                    st.error(f"Gagal membaca CSV: {e}")

            # Tombol Download CSV
            rows_export = []
            for bag_lbl, lst in [("PENGEMUDI", pengemudi), ("KONDEKTUR", kondektur)]:
                for i, p in enumerate(lst, 1):
                    rows_export.append({
                        "BAGIAN": bag_lbl, "NO": i, "NO INDUK": p.get("noInduk", ""),
                        "NAMA": p.get("nama", ""), "STATUS": p.get("status", "OFF"),
                        "TGL MULAI": p.get("tglMulai", ""),
                        "DURASI": hitung_lama_hari(p.get("tglMulai", "")),
                        "NO BODY": p.get("body", ""), "RUTE": p.get("rute", ""),
                        "KETERANGAN": p.get("ket", "")
                    })
            df_exp = pd.DataFrame(rows_export)
            st.download_button(
                "💾 Download Semua Data Personil (.csv)",
                data=df_exp.to_csv(index=False).encode("utf-8-sig"),
                file_name=f"DATA_KERJA_PERSONIL_{date.today().isoformat()}.csv",
                mime="text/csv",
                use_container_width=True
            )

    # Filter Bar
    st.markdown("#### 🔍 Filter & Editor Data Kerja Personil")
    f1, f2, f3, f4 = st.columns([2, 2, 2, 3])
    with f1:
        f_bagian = st.selectbox("Tampilkan Bagian", ["Semua (Pengemudi & Kondektur)", "Hanya Pengemudi", "Hanya Kondektur"])
    with f2:
        f_status = st.selectbox("Filter Status", ["ALL", "ON", "OFF", "NON_ON (OFF/Libur/Sakit/Izin)", "LIBUR", "SAKIT", "IZIN"])
    with f3:
        all_rutes_opt = ["ALL", "TANPA RUTE"] + sorted(list(set(rutes + [x.get("rute", "") for x in all_personil if x.get("rute")])))
        f_rute = st.selectbox("Filter Rute", all_rutes_opt)
    with f4:
        f_search = st.text_input("Cari Nama / No. Induk / No. Body", placeholder="Ketik kata kunci...").strip().lower()

    def filter_personil_list(lst):
        out = []
        for p in lst:
            st_p = p.get("status", "OFF")
            if f_status == "NON_ON (OFF/Libur/Sakit/Izin)":
                if st_p == "ON":
                    continue
            elif f_status != "ALL" and st_p != f_status:
                continue

            rt_p = p.get("rute", "")
            if f_rute == "TANPA RUTE" and rt_p != "":
                continue
            elif f_rute not in ["ALL", "TANPA RUTE"] and rt_p != f_rute:
                continue

            if f_search:
                hay = f"{p.get('nama','')} {p.get('noInduk','')} {p.get('body','')} {p.get('ket','')}".lower()
                if f_search not in hay:
                    continue
            out.append(p)
        return out

    def render_personil_editor(role_key, title_label):
        raw_list = data[role_key]
        filtered = filter_personil_list(raw_list)
        st.subheader(f"{title_label} ({len(filtered)} dari {len(raw_list)} personil)")
        if not filtered:
            st.info("Tidak ada data personil yang sesuai dengan filter.")
            return

        df_view = pd.DataFrame([
            {
                "ID": p["id"],
                "NO INDUK": p.get("noInduk", ""),
                "NAMA": p.get("nama", ""),
                "STATUS": p.get("status", "OFF"),
                "TGL MULAI": p.get("tglMulai", ""),
                "DURASI": hitung_lama_hari(p.get("tglMulai", "")),
                "NO BODY": p.get("body", ""),
                "RUTE": p.get("rute", ""),
                "KETERANGAN": p.get("ket", ""),
                "HAPUS": False
            }
            for p in filtered
        ])

        body_opts = [""] + sorted(list(set(data["bodies"] + [p.get("body", "") for p in raw_list if p.get("body")])))
        rute_opts = [""] + sorted(list(set(data["rutes"] + [p.get("rute", "") for p in raw_list if p.get("rute")])))

        edited_df = st.data_editor(
            df_view,
            key=f"editor_{role_key}",
            hide_index=True,
            use_container_width=True,
            height=430,
            column_config={
                "ID": None,
                "NO INDUK": st.column_config.TextColumn("NO INDUK", disabled=True, width="small"),
                "NAMA": st.column_config.TextColumn("NAMA", width="medium"),
                "STATUS": st.column_config.SelectboxColumn("STATUS", options=["ON", "OFF", "LIBUR", "SAKIT", "IZIN"], required=True, width="small"),
                "TGL MULAI": st.column_config.TextColumn("TGL MULAI (YYYY-MM-DD)", width="small"),
                "DURASI": st.column_config.TextColumn("DURASI", disabled=True, width="small"),
                "NO BODY": st.column_config.SelectboxColumn("NO BODY", options=body_opts, width="small"),
                "RUTE": st.column_config.SelectboxColumn("RUTE", options=rute_opts, width="medium"),
                "KETERANGAN": st.column_config.TextColumn("KETERANGAN", width="medium"),
                "HAPUS": st.column_config.CheckboxColumn("HAPUS?", default=False, width="small")
            }
        )

        if st.button(f"💾 Simpan Perubahan {title_label}", key=f"save_{role_key}", type="primary"):
            id_map = {p["id"]: p for p in raw_list}
            ids_to_delete = set()
            for _, row in edited_df.iterrows():
                pid = row["ID"]
                if row["HAPUS"]:
                    ids_to_delete.add(pid)
                elif pid in id_map:
                    old_st = id_map[pid].get("status")
                    new_st = row["STATUS"]
                    tgl_m = str(row["TGL MULAI"] or "").strip()
                    if old_st != new_st and not tgl_m:
                        tgl_m = date.today().isoformat()
                    id_map[pid]["nama"] = str(row["NAMA"] or "").strip().upper()
                    id_map[pid]["status"] = new_st
                    id_map[pid]["tglMulai"] = tgl_m
                    id_map[pid]["body"] = str(row["NO BODY"] or "").strip()
                    id_map[pid]["rute"] = str(row["RUTE"] or "").strip()
                    id_map[pid]["ket"] = str(row["KETERANGAN"] or "").strip()

            if ids_to_delete:
                data[role_key] = [p for p in raw_list if p["id"] not in ids_to_delete]
            save_app_state(data)
            st.success(f"Perubahan {title_label} berhasil disimpan!")
            st.rerun()

    if f_bagian in ["Semua (Pengemudi & Kondektur)", "Hanya Pengemudi"]:
        render_personil_editor("pengemudi", "BAGIAN 1: DATA KERJA PENGEMUDI")
    if f_bagian in ["Semua (Pengemudi & Kondektur)", "Hanya Kondektur"]:
        render_personil_editor("kondektur", "BAGIAN 2: DATA KERJA KONDEKTUR")


# ==============================================================================
# MODUL 2: LINTASAN DAN POS CONTROL (BULANAN & TAHUNAN 2025-2026)
# ==============================================================================
elif active_module == "📊 Lintasan & Pos Control (2025-2026)":
    lintasan_list = data.get("lintasanData", [])

    def calc_month_totals(m_obj):
        t = {
            "sc_ckr": [0, 0, 0], "sc_smb": [0, 0, 0],
            "wb_bks": [0, 0, 0], "wb_wdo": [0, 0, 0],
            "sb_bks": [0, 0], "sb_smd": [0, 0],
            "ln_sc_ckr": [0]*5, "ln_sc_smb": [0]*5,
            "ln_wb_bks": [0]*5, "ln_wb_wdo": [0]*2,
            "ln_sb_bks": [0]*3, "ln_sb_smd": [0]*2,
            "km_pnp": [0]*4, "cg": [0]*4,
            "komisiRp": m_obj.get("komisiRp", {"klari": 0, "kadipaten": 0, "gtTimur": 0, "gtCitali": 0})
        }
        for d in m_obj.get("days", []):
            for i in range(3):
                t["sc_ckr"][i] += int(d.get("sc_ckr", [0]*3)[i] or 0)
                t["sc_smb"][i] += int(d.get("sc_smb", [0]*3)[i] or 0)
                t["wb_bks"][i] += int(d.get("wb_bks", [0]*3)[i] or 0)
                t["wb_wdo"][i] += int(d.get("wb_wdo", [0]*3)[i] or 0)
                t["ln_sb_bks"][i] += int(d.get("ln_sb_bks", [0]*3)[i] or 0)
            for i in range(2):
                t["sb_bks"][i] += int(d.get("sb_bks", [0]*2)[i] or 0)
                t["sb_smd"][i] += int(d.get("sb_smd", [0]*2)[i] or 0)
                t["ln_wb_wdo"][i] += int(d.get("ln_wb_wdo", [0]*2)[i] or 0)
                t["ln_sb_smd"][i] += int(d.get("ln_sb_smd", [0]*2)[i] or 0)
            for i in range(5):
                t["ln_sc_ckr"][i] += int(d.get("ln_sc_ckr", [0]*5)[i] or 0)
                t["ln_sc_smb"][i] += int(d.get("ln_sc_smb", [0]*5)[i] or 0)
                t["ln_wb_bks"][i] += int(d.get("ln_wb_bks", [0]*5)[i] or 0)
            for i in range(4):
                t["km_pnp"][i] += int(d.get("km_pnp", [0]*4)[i] or 0)
                t["cg"][i] += int(d.get("cg", [0]*4)[i] or 0)

        t["totPosSC"] = sum(t["sc_ckr"]) + sum(t["sc_smb"])
        t["totPosWB"] = sum(t["wb_bks"]) + sum(t["wb_wdo"])
        t["totPosSB"] = sum(t["sb_bks"]) + sum(t["sb_smd"])
        t["grandPos"] = t["totPosSC"] + t["totPosWB"] + t["totPosSB"]

        t["totLnSC"] = sum(t["ln_sc_ckr"]) + sum(t["ln_sc_smb"])
        t["totLnWB"] = sum(t["ln_wb_bks"]) + sum(t["ln_wb_wdo"])
        t["totLnSB"] = sum(t["ln_sb_bks"]) + sum(t["ln_sb_smd"])
        t["grandLn"] = t["totLnSC"] + t["totLnWB"] + t["totLnSB"]

        t["totKomisiPnp"] = sum(t["km_pnp"])
        rp = t["komisiRp"]
        t["totKomisiRp"] = sum(int(rp.get(k, 0) or 0) for k in ["klari", "kadipaten", "gtTimur", "gtCitali"])
        return t

    # Upload / Export Excel Expander
    with st.expander("📁 Upload / Download File Excel Lintasan & Pos Control (.xlsx)", expanded=False):
        cu1, cu2 = st.columns([7, 3])
        with cu1:
            up_lx = st.file_uploader("Upload File Excel LINTASAN DAN POS CONTROL (.xlsx)", type=["xlsx", "xls"])
            if up_lx is not None and st.button("Import & Update Data Excel Lintasan", type="primary"):
                try:
                    df_raw = pd.read_excel(up_lx, sheet_name=0, header=None)
                    rows = df_raw.where(pd.notnull(df_raw), None).values.tolist()
                    m_map = {m: i+1 for i, m in enumerate(MONTH_NAMES)}
                    ym = re.search(r"20\d{2}", up_lx.name)
                    fb_year = int(ym.group(0)) if ym else date.today().year
                    blocks = []
                    for r_idx, row in enumerate(rows):
                        c2 = row[2] if len(row) > 2 else None
                        if c2 and "BULAN" in str(c2).upper():
                            blocks.append((r_idx, str(c2).strip().upper()))
                    imported_cnt = 0
                    for b_idx, (r_bul, title) in enumerate(blocks):
                        parts = title.replace("BULAN", "").strip().split()
                        m_name = parts[0] if parts else "JANUARI"
                        m_num = m_map.get(m_name, b_idx + 1)
                        yr = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else fb_year
                        next_lim = blocks[b_idx + 1][0] if b_idx + 1 < len(blocks) else len(rows)
                        days_arr = []
                        kom_rp = {"klari": 0, "kadipaten": 0, "gtTimur": 0, "gtCitali": 0}
                        for r in range(r_bul + 3, next_lim):
                            row = rows[r]
                            tgl = row[0] if len(row) > 0 else None
                            hari = str(row[1] or "").strip().upper() if len(row) > 1 else ""
                            if hari == "TOTAL":
                                for rr in range(r + 1, min(r + 5, next_lim)):
                                    r_sub = rows[rr]
                                    if len(r_sub) > 52 and isinstance(r_sub[49], (int, float)) and r_sub[49] > 10000:
                                        kom_rp = {
                                            "klari": int(round(r_sub[49] or 0)),
                                            "kadipaten": int(round(r_sub[50] or 0)),
                                            "gtTimur": int(round(r_sub[51] or 0)),
                                            "gtCitali": int(round(r_sub[52] or 0)),
                                        }
                                break
                            if isinstance(tgl, (int, float)) and 1 <= int(tgl) <= 31:
                                def nv(idx):
                                    if idx < len(row) and row[idx] is not None:
                                        try:
                                            return int(round(float(row[idx])))
                                        except Exception:
                                            return 0
                                    return 0
                                days_arr.append({
                                    "tgl": int(tgl), "hari": hari,
                                    "sc_ckr": [nv(2), nv(3), nv(4)],
                                    "sc_smb": [nv(5), nv(6), nv(7)],
                                    "wb_bks": [nv(9), nv(10), nv(11)],
                                    "wb_wdo": [nv(12), nv(13), nv(14)],
                                    "sb_bks": [nv(16), nv(17)],
                                    "sb_smd": [nv(18), nv(19)],
                                    "ln_sc_ckr": [nv(24), nv(25), nv(26), nv(27), nv(28)],
                                    "ln_sc_smb": [nv(29), nv(30), nv(31), nv(32), nv(33)],
                                    "ln_wb_bks": [nv(35), nv(36), nv(37), nv(38), nv(39)],
                                    "ln_wb_wdo": [nv(40), nv(41)],
                                    "ln_sb_bks": [nv(43), nv(44), nv(45)],
                                    "ln_sb_smd": [nv(46), nv(47)],
                                    "km_pnp": [nv(49), nv(50), nv(51), nv(52)],
                                    "cg": [nv(56), nv(57), nv(58), nv(59)]
                                })
                        new_m = {"year": yr, "month": m_num, "monthName": m_name, "days": days_arr, "komisiRp": kom_rp}
                        idx_exist = next((i for i, x in enumerate(data["lintasanData"]) if x["year"] == yr and x["month"] == m_num), -1)
                        if idx_exist >= 0:
                            data["lintasanData"][idx_exist] = new_m
                        else:
                            data["lintasanData"].append(new_m)
                        imported_cnt += 1
                    save_app_state(data)
                    st.success(f"Berhasil mengimpor {imported_cnt} blok bulan!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Gagal memproses file Excel: {e}")

    # Kontrol Filter Lintasan
    years_avail = sorted(list(set(m["year"] for m in lintasan_list))) or [2025, 2026]
    c1, c2, c3 = st.columns([3, 2, 3])
    with c1:
        view_mode = st.radio("Mode Tampilan:", ["📅 Rekap Bulanan (Harian)", "📈 Rekap Tahunan (Jan-Des)"], horizontal=True)
    with c2:
        sel_year = st.selectbox("Tahun:", years_avail, index=len(years_avail)-1)
    with c3:
        year_months = sorted([m for m in lintasan_list if m["year"] == sel_year], key=lambda x: x["month"])
        month_opts = {f"{m['monthName']} ({m['month']})": m["month"] for m in year_months}
        if view_mode.startswith("📅") and month_opts:
            sel_month_label = st.selectbox("Bulan:", list(month_opts.keys()), index=len(month_opts)-1)
            sel_month_num = month_opts[sel_month_label]
        else:
            sel_month_num = year_months[0]["month"] if year_months else 1

    if not year_months:
        st.warning("Belum ada data untuk tahun terpilih.")
    else:
        if view_mode.startswith("📅"):
            m_obj = next((m for m in year_months if m["month"] == sel_month_num), year_months[0])
            tot = calc_month_totals(m_obj)

            # KPI Cards
            k1, k2, k3, k4, k5 = st.columns(5)
            k1.metric("Total Pos Control", fmt_num(tot["grandPos"]), f"{m_obj['monthName']} {sel_year}")
            k2.metric("Sumber - Cikarang", fmt_num(tot["totPosSC"]))
            k3.metric("Wado - Bekasi", fmt_num(tot["totPosWB"]))
            k4.metric("Sumedang - Bekasi", fmt_num(tot["totPosSB"]))
            k5.metric("Total Raihan Lintasan", fmt_num(tot["grandLn"]), f"Komisi: {fmt_rp(tot['totKomisiRp'])}")

            # Grafik Harian (Plotly)
            days = m_obj.get("days", [])
            fig = go.Figure()
            x_lbl = [f"{d['tgl']} ({d['hari'][:3]})" for d in days]
            fig.add_trace(go.Bar(name="Sumber-Cikarang", x=x_lbl, y=[sum(d["sc_ckr"])+sum(d["sc_smb"]) for d in days], marker_color="#2563eb"))
            fig.add_trace(go.Bar(name="Wado-Bekasi", x=x_lbl, y=[sum(d["wb_bks"])+sum(d["wb_wdo"]) for d in days], marker_color="#059669"))
            fig.add_trace(go.Bar(name="Sumedang-Bekasi", x=x_lbl, y=[sum(d["sb_bks"])+sum(d["sb_smd"]) for d in days], marker_color="#f59e0b"))
            fig.update_layout(
                barmode="stack", height=310, margin=dict(l=10, r=10, t=35, b=10),
                title=f"Grafik Harian Penumpang Pos Control — {m_obj['monthName']} {sel_year}",
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
            )
            st.plotly_chart(fig, use_container_width=True)

            # Sub-tabs Kategori Tabel
            tab_pos, tab_ln, tab_kom, tab_cg = st.tabs([
                "1. Pos Control (3 Trayek)",
                "2. Raihan Pnp Lintasan",
                "3. Komisi Pengurus & Rp",
                "4. Pos Cigasong (CBU vs Primajasa)"
            ])

            with tab_pos:
                df_pos = pd.DataFrame([
                    {
                        "TGL": d["tgl"], "HARI": d["hari"],
                        "SC_TJ": d["sc_ckr"][0], "SC_101": d["sc_ckr"][1], "SC_62": d["sc_ckr"][2],
                        "SC_KLARI": d["sc_smb"][0], "SC_102": d["sc_smb"][1], "SC_TJSARI": d["sc_smb"][2],
                        "WB_RPRT_BKS": d["wb_bks"][0], "WB_SS_BKS": d["wb_bks"][1], "WB_TC62": d["wb_bks"][2],
                        "WB_TC39": d["wb_wdo"][0], "WB_SS_WDO": d["wb_wdo"][1], "WB_RPRT_WDO": d["wb_wdo"][2],
                        "SB_SS_BKS": d["sb_bks"][0], "SB_TC62": d["sb_bks"][1],
                        "SB_TC39": d["sb_smd"][0], "SB_SS_SMD": d["sb_smd"][1],
                        "TOTAL_HARIAN": sum(d["sc_ckr"])+sum(d["sc_smb"])+sum(d["wb_bks"])+sum(d["wb_wdo"])+sum(d["sb_bks"])+sum(d["sb_smd"])
                    }
                    for d in days
                ])
                ed_pos = st.data_editor(df_pos, hide_index=True, use_container_width=True, height=450, disabled=["TGL", "HARI", "TOTAL_HARIAN"])
                                # JUMLAH DI BAWAH TABEL POS CONTROL - otomatis ngitung
                total_pos = {"TGL": "JUMLAH", "HARI": ""}
                for c in df_pos.columns:
                    if c not in ["TGL", "HARI"]:
                        try:
                            total_pos[c] = int(ed_pos[c].sum())
                        except Exception:
                            total_pos[c] = 0
                st.dataframe(pd.DataFrame([total_pos]), hide_index=True, use_container_width=True)
                if st.button("💾 Simpan Edit Pos Control", key="save_pos_btn", type="primary"):
                    for idx, r in ed_pos.iterrows():
                        days[idx]["sc_ckr"] = [int(r["SC_TJ"]), int(r["SC_101"]), int(r["SC_62"])]
                        days[idx]["sc_smb"] = [int(r["SC_KLARI"]), int(r["SC_102"]), int(r["SC_TJSARI"])]
                        days[idx]["wb_bks"] = [int(r["WB_RPRT_BKS"]), int(r["WB_SS_BKS"]), int(r["WB_TC62"])]
                        days[idx]["wb_wdo"] = [int(r["WB_TC39"]), int(r["WB_SS_WDO"]), int(r["WB_RPRT_WDO"])]
                        days[idx]["sb_bks"] = [int(r["SB_SS_BKS"]), int(r["SB_TC62"])]
                        days[idx]["sb_smd"] = [int(r["SB_TC39"]), int(r["SB_SS_SMD"])]
                    save_app_state(data)
                    st.success("Data Pos Control tersimpan!")
                    st.rerun()

            with tab_ln:
                agen_lbl = "AGEN" if sel_year >= 2026 else "KOMISI"
                df_ln = pd.DataFrame([
                    {
                        "TGL": d["tgl"], "HARI": d["hari"],
                        "SC_SMB": d["ln_sc_ckr"][0], "SC_RG": d["ln_sc_ckr"][1], "SC_CG": d["ln_sc_ckr"][2], "SC_KD": d["ln_sc_ckr"][3], f"SC_{agen_lbl}_1": d["ln_sc_ckr"][4],
                        "SC_CKR": d["ln_sc_smb"][0], "SC_TJPURA": d["ln_sc_smb"][1], "SC_LKLARI": d["ln_sc_smb"][2], f"SC_{agen_lbl}_2": d["ln_sc_smb"][3], "SC_CIKOPO": d["ln_sc_smb"][4],
                        "WB_WADO": d["ln_wb_bks"][0], "WB_DRAJA": d["ln_wb_bks"][1], "WB_SRAJA": d["ln_wb_bks"][2], "WB_SMD": d["ln_wb_bks"][3], "WB_CLNYI": d["ln_wb_bks"][4],
                        "WB_BEKASI": d["ln_wb_wdo"][0], "WB_GT": d["ln_wb_wdo"][1],
                        "SB_SMD": d["ln_sb_bks"][0], "SB_GTCITALI": d["ln_sb_bks"][1], "SB_CILEUNYI": d["ln_sb_bks"][2],
                        "SB_BEKASI": d["ln_sb_smd"][0], "SB_GTTIMUR": d["ln_sb_smd"][1],
                    }
                    for d in days
                ])
                ed_ln = st.data_editor(df_ln, hide_index=True, use_container_width=True, height=450, disabled=["TGL", "HARI"])
                if st.button("💾 Simpan Edit Raihan Lintasan", key="save_ln_btn", type="primary"):
                    for idx, r in ed_ln.iterrows():
                        days[idx]["ln_sc_ckr"] = [int(r["SC_SMB"]), int(r["SC_RG"]), int(r["SC_CG"]), int(r["SC_KD"]), int(r[f"SC_{agen_lbl}_1"])]
                        days[idx]["ln_sc_smb"] = [int(r["SC_CKR"]), int(r["SC_TJPURA"]), int(r["SC_LKLARI"]), int(r[f"SC_{agen_lbl}_2"]), int(r["SC_CIKOPO"])]
                        days[idx]["ln_wb_bks"] = [int(r["WB_WADO"]), int(r["WB_DRAJA"]), int(r["WB_SRAJA"]), int(r["WB_SMD"]), int(r["WB_CLNYI"])]
                        days[idx]["ln_wb_wdo"] = [int(r["WB_BEKASI"]), int(r["WB_GT"])]
                        days[idx]["ln_sb_bks"] = [int(r["SB_SMD"]), int(r["SB_GTCITALI"]), int(r["SB_CILEUNYI"])]
                        days[idx]["ln_sb_smd"] = [int(r["SB_BEKASI"]), int(r["SB_GTTIMUR"])]
                    save_app_state(data)
                    st.success("Data Raihan Lintasan tersimpan!")
                    st.rerun()

            with tab_kom:
                rp = m_obj.get("komisiRp", {"klari": 0, "kadipaten": 0, "gtTimur": 0, "gtCitali": 0})
                rk1, rk2, rk3, rk4 = st.columns(4)
                in_klari = rk1.number_input("Komisi Rp KLARI", value=int(rp.get("klari", 0)), step=10000)
                in_kadi = rk2.number_input("Komisi Rp KADIPATEN", value=int(rp.get("kadipaten", 0)), step=10000)
                in_gtt = rk3.number_input("Komisi Rp GT TIMUR", value=int(rp.get("gtTimur", 0)), step=10000)
                in_gtc = rk4.number_input("Komisi Rp GT CITALI", value=int(rp.get("gtCitali", 0)), step=10000)

                df_km = pd.DataFrame([
                    {
                        "TGL": d["tgl"], "HARI": d["hari"],
                        "KLARI_PNP": d["km_pnp"][0], "KADIPATEN_PNP": d["km_pnp"][1],
                        "GT_TIMUR_PNP": d["km_pnp"][2], "GT_CITALI_PNP": d["km_pnp"][3],
                        "TOTAL_PNP": sum(d["km_pnp"])
                    }
                    for d in days
                ])
                ed_km = st.data_editor(df_km, hide_index=True, use_container_width=True, height=400, disabled=["TGL", "HARI", "TOTAL_PNP"])
                if st.button("💾 Simpan Edit Komisi", key="save_km_btn", type="primary"):
                    m_obj["komisiRp"] = {"klari": int(in_klari), "kadipaten": int(in_kadi), "gtTimur": int(in_gtt), "gtCitali": int(in_gtc)}
                    for idx, r in ed_km.iterrows():
                        days[idx]["km_pnp"] = [int(r["KLARI_PNP"]), int(r["KADIPATEN_PNP"]), int(r["GT_TIMUR_PNP"]), int(r["GT_CITALI_PNP"])]
                    save_app_state(data)
                    st.success("Data Komisi tersimpan!")
                    st.rerun()

            with tab_cg:
                df_cg = pd.DataFrame([
                    {
                        "TGL": d["tgl"], "HARI": d["hari"],
                        "CBU_RIT": d.get("cg", [0]*4)[0], "CBU_PNP": d.get("cg", [0]*4)[1],
                        "PRIMAJASA_RIT": d.get("cg", [0]*4)[2], "PRIMAJASA_PNP": d.get("cg", [0]*4)[3],
                        "TOTAL_PNP": int(d.get("cg", [0]*4)[1]) + int(d.get("cg", [0]*4)[3])
                    }
                    for d in days
                ])
                ed_cg = st.data_editor(df_cg, hide_index=True, use_container_width=True, height=420, disabled=["TGL", "HARI", "TOTAL_PNP"])
                if st.button("💾 Simpan Edit Pos Cigasong", key="save_cg_btn", type="primary"):
                    for idx, r in ed_cg.iterrows():
                        days[idx]["cg"] = [int(r["CBU_RIT"]), int(r["CBU_PNP"]), int(r["PRIMAJASA_RIT"]), int(r["PRIMAJASA_PNP"])]
                    save_app_state(data)
                    st.success("Data Pos Cigasong tersimpan!")
                    st.rerun()

        else:
            # REKAP TAHUNAN (JAN-DES)
            ann_rows = []
            for m in year_months:
                t = calc_month_totals(m)
                ann_rows.append({
                    "BULAN": m["monthName"],
                    "POS_SUMBER_CKR": t["totPosSC"],
                    "POS_WADO_BKS": t["totPosWB"],
                    "POS_SMD_BKS": t["totPosSB"],
                    "TOTAL_POS_CONTROL": t["grandPos"],
                    "RAIHAN_LINTASAN": t["grandLn"],
                    "KOMISI_PNP": t["totKomisiPnp"],
                    "KOMISI_RP": t["totKomisiRp"]
                })
            df_ann = pd.DataFrame(ann_rows)

            k1, k2, k3, k4, k5 = st.columns(5)
            k1.metric(f"Total Pos {sel_year}", fmt_num(df_ann["TOTAL_POS_CONTROL"].sum()))
            k2.metric("Sumber - Cikarang", fmt_num(df_ann["POS_SUMBER_CKR"].sum()))
            k3.metric("Wado - Bekasi", fmt_num(df_ann["POS_WADO_BKS"].sum()))
            k4.metric("Sumedang - Bekasi", fmt_num(df_ann["POS_SMD_BKS"].sum()))
            k5.metric("Total Komisi Rp", fmt_rp(df_ann["KOMISI_RP"].sum()))

            fig_ann = go.Figure()
            fig_ann.add_trace(go.Bar(name="Sumber-Cikarang", x=df_ann["BULAN"], y=df_ann["POS_SUMBER_CKR"], marker_color="#2563eb"))
            fig_ann.add_trace(go.Bar(name="Wado-Bekasi", x=df_ann["BULAN"], y=df_ann["POS_WADO_BKS"], marker_color="#059669"))
            fig_ann.add_trace(go.Bar(name="Sumedang-Bekasi", x=df_ann["BULAN"], y=df_ann["POS_SMD_BKS"], marker_color="#f59e0b"))
            fig_ann.update_layout(barmode="group", height=330, margin=dict(l=10, r=10, t=35, b=10), title=f"Rekap Tahunan Pos Control ({sel_year})")
            st.plotly_chart(fig_ann, use_container_width=True)

            st.dataframe(df_ann, hide_index=True, use_container_width=True)


# ==============================================================================
# MODUL 3: DATA SYSTEM (PENDAPATAN, KARCIS, RITASE, BIS OPS 2019-2026)
# ==============================================================================
elif active_module == "💼 DATA SYSTEM":
    ds = data.get("dataSystem", {})
    sheets = ds.get("sheets", {})
    ds_years = sorted(ds.get("years", [2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026]))

    sheet_labels = {
        "GLOBAL": "GLOBAL POOL CIBITUNG",
        "CIKARANG": "CIKARANG - SUMBER",
        "CIAKAR": "BEKASI - SUMEDANG (CIAKAR)",
        "WADO": "BEKASI - WADO",
        "BEKASI": "GLOBAL BEKASI"
    }

    def recalc_ds_aggregates(year_str, month_idx):
        for m in ["PENDAPATAN", "KARCIS", "RITASE", "BIS_OPS"]:
            ckr = ds_num_val(sheets["CIKARANG"]["metrics"][m].get(year_str, [0]*12)[month_idx])
            cia = ds_num_val(sheets["CIAKAR"]["metrics"][m].get(year_str, [0]*12)[month_idx])
            wdo = ds_num_val(sheets["WADO"]["metrics"][m].get(year_str, [0]*12)[month_idx])
            sheets["BEKASI"]["metrics"][m].setdefault(year_str, [0]*12)[month_idx] = int(round(cia + wdo))
            sheets["GLOBAL"]["metrics"][m].setdefault(year_str, [0]*12)[month_idx] = int(round(ckr + cia + wdo))

    c1, c2, c3, c4 = st.columns([3, 3, 2, 2])
    with c1:
        ds_mode = st.radio("Mode Tampilan:", ["📈 Rekap Tahunan (Multi-Tahun)", "📅 Detail Bulanan (Per Rute)"], horizontal=True)
    with c2:
        sel_sheet = st.selectbox("Rute / Pool:", list(sheet_labels.keys()), format_func=lambda k: sheet_labels[k])
    with c3:
        sel_ds_year = st.selectbox("Tahun Fokus:", ds_years, index=len(ds_years)-1)
    with c4:
        sel_ds_month = st.selectbox("Bulan (Mode Bulanan):", list(range(12)), format_func=lambda i: MONTH_NAMES[i], index=10)

    sheet_obj = sheets.get(sel_sheet, sheets.get("GLOBAL", {}))
    yr_str = str(sel_ds_year)
    prev_yr_str = str(sel_ds_year - 1)

    def get_metric_val(s_obj, metric_key, y_s):
        arr = s_obj.get("metrics", {}).get(metric_key, {}).get(y_s, [0]*12)
        if ds_mode.startswith("📈"):
            return sum(ds_num_val(v) for v in arr)
        return ds_num_val(arr[sel_ds_month]) if sel_ds_month < len(arr) else 0.0

    pend_curr = get_metric_val(sheet_obj, "PENDAPATAN", yr_str)
    pend_prev = get_metric_val(sheet_obj, "PENDAPATAN", prev_yr_str)
    karcis_curr = get_metric_val(sheet_obj, "KARCIS", yr_str)
    rit_curr = get_metric_val(sheet_obj, "RITASE", yr_str)
    bo_curr = get_metric_val(sheet_obj, "BIS_OPS", yr_str)
    avg_rit = round(pend_curr / rit_curr) if rit_curr > 0 else 0
    yoy_str = f"{((pend_curr - pend_prev)/pend_prev)*100:+.1f}% YoY" if pend_prev > 0 else "N/A"

    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Pendapatan", fmt_rp(pend_curr), yoy_str)
    k2.metric("Karcis (Penumpang)", f"{fmt_num(karcis_curr)} Pnp")
    k3.metric("Ritase", f"{fmt_num(rit_curr)} Rit")
    k4.metric("Bis Operasi (BO)", f"{fmt_num(bo_curr)} Unit")
    k5.metric("Rata-Rata / Rit", fmt_rp(avg_rit))

    if ds_mode.startswith("📈"):
        sel_metric = st.radio(
            "Pilih Indikator:",
            ["PENDAPATAN", "KARCIS", "RITASE", "BIS_OPS"],
            format_func=lambda k: DS_METRIC_META[k]["label"],
            horizontal=True
        )
        meta = DS_METRIC_META[sel_metric]
        m_data = sheet_obj.get("metrics", {}).get(sel_metric, {})

        # Grafik Perbandingan YoY
        curr_arr = [ds_num_val(v) for v in m_data.get(yr_str, [0]*12)]
        prev_arr = [ds_num_val(v) for v in m_data.get(prev_yr_str, [0]*12)]
        fig_ds = go.Figure()
        fig_ds.add_trace(go.Bar(name=f"Tahun {yr_str}", x=MONTH_NAMES, y=curr_arr, marker_color="#059669"))
        fig_ds.add_trace(go.Bar(name=f"Tahun {prev_yr_str}", x=MONTH_NAMES, y=prev_arr, marker_color="#94a3b8"))
        fig_ds.update_layout(
            barmode="group", height=320, margin=dict(l=10, r=10, t=35, b=10),
            title=f"Grafik {meta['label']} — {sheet_labels[sel_sheet]} ({yr_str} vs {prev_yr_str})"
        )
        st.plotly_chart(fig_ds, use_container_width=True)

        # Tabel Multi-Tahun (Dapat Diedit Langsung)
        table_rows = []
        for m_idx, m_name in enumerate(MONTH_NAMES):
            row_dict = {"BULAN": m_name}
            for y in ds_years:
                ys = str(y)
                arr_y = m_data.get(ys, [0]*12)
                val = arr_y[m_idx] if m_idx < len(arr_y) else 0
                row_dict[ys] = int(round(val)) if isinstance(val, (int, float)) and not pd.isna(val) else 0
            table_rows.append(row_dict)

        df_ds_yr = pd.DataFrame(table_rows)
        st.caption("✏️ Anda dapat mengedit langsung angka pada sel tabel di bawah ini, lalu klik tombol **Simpan Perubahan Tabel**.")
        ed_ds_yr = st.data_editor(df_ds_yr, hide_index=True, use_container_width=True, height=460, disabled=["BULAN"])

        # Ringkasan Total & Rata-rata per Tahun
        sum_row = {"RINGKASAN": "TOTAL (JML)"}
        avg_row = {"RINGKASAN": "RATA-RATA / BLN AKTIF"}
        for y in ds_years:
            ys = str(y)
            col_vals = ed_ds_yr[ys].tolist()
            tot_v = sum(col_vals)
            act_v = [v for v in col_vals if v > 0]
            avg_v = round(sum(act_v)/len(act_v)) if act_v else 0
            sum_row[ys] = fmt_rp(tot_v) if meta["is_rp"] else fmt_num(tot_v)
            avg_row[ys] = fmt_rp(avg_v) if meta["is_rp"] else fmt_num(avg_v)
        st.dataframe(pd.DataFrame([sum_row, avg_row]), hide_index=True, use_container_width=True)

        if st.button("💾 Simpan Perubahan DATA SYSTEM", type="primary"):
            for y in ds_years:
                ys = str(y)
                sheet_obj["metrics"][sel_metric][ys] = [int(v) for v in ed_ds_yr[ys].tolist()]
                if sel_sheet in ["CIKARANG", "CIAKAR", "WADO"]:
                    for m_i in range(12):
                        recalc_ds_aggregates(ys, m_i)
            save_app_state(data)
            st.success("Perubahan DATA SYSTEM berhasil disimpan!")
            st.rerun()

    else:
        # DETAIL BULANAN PER RUTE
        m_name = MONTH_NAMES[sel_ds_month]
        st.subheader(f"Detail Perbandingan Rute — {m_name} {yr_str}")
        detail_rows = []
        for rk, r_lbl in sheet_labels.items():
            s_o = sheets[rk]
            p_v = ds_num_val(s_o["metrics"]["PENDAPATAN"].get(yr_str, [0]*12)[sel_ds_month])
            p_prev = ds_num_val(s_o["metrics"]["PENDAPATAN"].get(prev_yr_str, [0]*12)[sel_ds_month])
            k_v = ds_num_val(s_o["metrics"]["KARCIS"].get(yr_str, [0]*12)[sel_ds_month])
            r_v = ds_num_val(s_o["metrics"]["RITASE"].get(yr_str, [0]*12)[sel_ds_month])
            b_v = ds_num_val(s_o["metrics"]["BIS_OPS"].get(yr_str, [0]*12)[sel_ds_month])
            detail_rows.append({
                "RUTE / POOL": r_lbl,
                "PENDAPATAN": fmt_rp(p_v),
                "YoY (%)": f"{((p_v - p_prev)/p_prev)*100:+.1f}%" if p_prev > 0 else "-",
                "KARCIS (PNP)": fmt_num(k_v),
                "RITASE (RIT)": fmt_num(r_v),
                "BIS OPS (BO)": fmt_num(b_v),
                "RATA2 / RIT": fmt_rp(round(p_v / r_v)) if r_v > 0 else "Rp 0",
                "PNP / RIT": f"{k_v / r_v:.1f}" if r_v > 0 else "0.0"
            })
        st.dataframe(pd.DataFrame(detail_rows), hide_index=True, use_container_width=True)
