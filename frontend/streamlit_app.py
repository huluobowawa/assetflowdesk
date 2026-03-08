from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import altair as alt
import pandas as pd
import requests
import streamlit as st
from requests import Response

from backend.app.config import get_api_base_url, get_default_operator, get_session_file


API_BASE_URL = get_api_base_url()
DEFAULT_OPERATOR = get_default_operator()
SESSION_FILE = Path(get_session_file())
SYSTEM_NAME = "AssetFlow Desk"
ROLE_LABELS = {
    "admin": {"zh": "管理员", "en": "Admin"},
    "viewer": {"zh": "普通用户", "en": "Viewer"},
}
NAV_LABELS = {
    "home": {"zh": "首页", "en": "Home"},
    "stock": {"zh": "库存管理", "en": "Stock"},
    "assets": {"zh": "固定资产管理", "en": "Assets"},
    "workflow": {"zh": "固定资产登记管理", "en": "Asset Registry"},
    "import": {"zh": "数据导入", "en": "Import / Export"},
    "accounts": {"zh": "账号管理", "en": "Accounts"},
}

STOCK_DISPLAY_COLUMNS = [
    ("stock_code", "采购单编号"),
    ("item_name", "资产名称"),
    ("brand", "品牌"),
    ("asset_type", "资产类型"),
    ("quantity", "数量"),
    ("available_quantity", "可用数量"),
    ("unit_cost", "单价"),
    ("total_cost", "总价"),
    ("supplier", "供应商"),
    ("purchase_date", "入库时间"),
    ("asset_owner", "领用人/负责人"),
    ("reimbursed", "报销状态"),
    ("remarks", "备注"),
]

ASSET_DISPLAY_COLUMNS = [
    ("asset_id", "固定资产编号"),
    ("device_code", "设备编号"),
    ("brand_model", "品牌型号"),
    ("user", "使用人"),
    ("status", "状态"),
    ("category", "类别"),
    ("location", "使用/存放地点"),
    ("purchase_code", "采购单编号"),
    ("sn_code", "序列号/SN码"),
    ("ip_address", "IP地址"),
    ("system_version", "系统版本"),
    ("mobile_account", "手机账户"),
    ("mobile_number", "手机型号号码"),
    ("configuration_details", "配置信息"),
    ("receive_date", "领用日期"),
    ("remarks", "备注"),
]

EMPLOYEE_DISPLAY_COLUMNS = [
    ("name", "姓名"),
    ("department", "部门"),
    ("status", "状态"),
    ("leave_date", "离职日期"),
    ("current_asset_count", "名下资产数量"),
    ("note", "备注"),
]

FLOW_LOG_DISPLAY_COLUMNS = [
    ("action_type", "动作"),
    ("old_user", "原使用人"),
    ("new_user", "新使用人"),
    ("operator", "操作人"),
    ("note", "备注"),
    ("timestamp", "时间"),
]

ASSET_WORKBENCH_COLUMNS = [
    ("asset_id", "资产编号"),
    ("device_code", "设备编号"),
    ("name", "设备名称"),
    ("category", "类别"),
    ("brand_model", "品牌型号"),
    ("purchase_code", "采购单编号"),
    ("sn_code", "序列号/SN码"),
    ("status", "当前状态"),
    ("user", "当前使用人"),
    ("location", "当前位置"),
    ("ip_address", "IP地址"),
    ("system_version", "系统版本"),
    ("mobile_account", "手机账户"),
    ("mobile_number", "手机型号号码"),
    ("configuration_details", "配置信息"),
    ("receive_date", "领用日期"),
    ("remarks", "资产备注"),
]

LOG_ACTION_LABELS = {
    "创建": "创建",
    "导入": "导入",
    "领用": "领用",
    "归还": "归还",
    "变更": "变更",
    "转交": "转交",
    "维修": "维修",
    "报废": "报废",
    "create": "创建",
    "import": "导入",
    "checkout": "领用",
    "return": "归还",
    "change": "变更",
    "transfer": "转交",
    "repair": "维修",
    "scrap": "报废",
}
LOG_ACTION_LABELS_EN = {
    "创建": "Created",
    "导入": "Imported",
    "领用": "Checked Out",
    "归还": "Returned",
    "变更": "Changed",
    "转交": "Reassigned",
    "维修": "Under Repair",
    "报废": "Scrapped",
    "create": "Created",
    "import": "Imported",
    "checkout": "Checked Out",
    "return": "Returned",
    "change": "Changed",
    "transfer": "Reassigned",
    "repair": "Under Repair",
    "scrap": "Scrapped",
}
LANGUAGE_OPTIONS = {"中文": "zh", "English": "en"}

st.set_page_config(page_title=SYSTEM_NAME, page_icon="💻", layout="wide")


def get_language() -> str:
    language = st.session_state.get("ui_language", "zh")
    return language if language in {"zh", "en"} else "zh"


def is_english() -> bool:
    return get_language() == "en"


def tr(zh_text: str, en_text: str) -> str:
    return en_text if is_english() else zh_text


def role_label(role: str | None) -> str:
    labels = ROLE_LABELS.get(str(role or "viewer").lower(), ROLE_LABELS["viewer"])
    return labels["en"] if is_english() else labels["zh"]


def page_label(page_key: str) -> str:
    labels = NAV_LABELS[page_key]
    return labels["en"] if is_english() else labels["zh"]


def reimbursed_status_label(value: object) -> str:
    return tr("已报销", "Reimbursed") if value else tr("未报销", "Unreimbursed")


def get_action_label(value: object) -> object:
    action_key = str(value)
    return LOG_ACTION_LABELS_EN.get(action_key, value) if is_english() else LOG_ACTION_LABELS.get(action_key, value)


def render_language_switcher() -> None:
    st.sidebar.markdown(f"### {tr('?? ????', '?? Language')}")
    selected_label = st.sidebar.radio(
        "language_switcher",
        options=list(LANGUAGE_OPTIONS.keys()),
        index=0 if get_language() == "zh" else 1,
        horizontal=True,
        label_visibility="collapsed",
        key="language_switcher_choice",
    )
    selected_language = LANGUAGE_OPTIONS[selected_label]
    if selected_language != get_language():
        st.session_state["ui_language"] = selected_language
        st.rerun()
    st.sidebar.caption(tr("??????????", "The interface updates immediately."))


def inject_global_stylesdef inject_global_styles() -> None:
    st.markdown(
        """
        <style>
            .stApp {
                background:
                    radial-gradient(circle at top left, rgba(59,130,246,.14), transparent 24%),
                    linear-gradient(180deg, #f8fbff 0%, #f3f6fb 100%);
            }
            .block-container {
                padding-top: 1.4rem;
                padding-bottom: 2.5rem;
            }
            div[data-testid="stMetric"] {
                background: rgba(255,255,255,.88);
                border: 1px solid rgba(148,163,184,.20);
                border-radius: 18px;
                padding: .9rem 1rem;
                box-shadow: 0 12px 30px rgba(15,23,42,.06);
            }
            div[data-testid="stDataFrame"], div[data-testid="stExpander"] {
                background: rgba(255,255,255,.82);
                border-radius: 18px;
                border: 1px solid rgba(148,163,184,.18);
                box-shadow: 0 10px 28px rgba(15,23,42,.05);
            }
            div[data-testid="stForm"] {
                background: rgba(255,255,255,.80);
                border: 1px solid rgba(148,163,184,.18);
                border-radius: 18px;
                padding: 1rem 1rem .4rem 1rem;
                box-shadow: 0 10px 28px rgba(15,23,42,.05);
            }
            .brand-card, .hero-card, .info-card, .section-card {
                background: rgba(255,255,255,.84);
                border: 1px solid rgba(148,163,184,.18);
                border-radius: 22px;
                padding: 1rem 1.1rem;
                box-shadow: 0 16px 36px rgba(15,23,42,.07);
                margin-bottom: 1rem;
            }
            .brand-card {
                background: linear-gradient(135deg, rgba(15,23,42,.96), rgba(37,99,235,.92));
                color: white;
            }
            .hero-card {
                background: linear-gradient(135deg, rgba(30,41,59,.98), rgba(59,130,246,.92));
                color: white;
                padding: 1.2rem 1.25rem;
            }
            .page-kicker {
                font-size: .78rem;
                text-transform: uppercase;
                letter-spacing: .08em;
                opacity: .82;
                margin-bottom: .35rem;
            }
            .page-title {
                font-size: 1.85rem;
                font-weight: 700;
                margin-bottom: .35rem;
            }
            .page-desc {
                font-size: .98rem;
                opacity: .9;
                line-height: 1.6;
            }
            .pill-row {
                display: flex;
                flex-wrap: wrap;
                gap: .5rem;
                margin-top: .9rem;
            }
            .pill {
                background: rgba(255,255,255,.14);
                border: 1px solid rgba(255,255,255,.20);
                border-radius: 999px;
                padding: .3rem .7rem;
                font-size: .82rem;
            }
            .hint-text {
                color: #475569;
                margin: -.2rem 0 1rem 0;
            }
            .stButton > button, div[data-testid="stFormSubmitButton"] button {
                border-radius: 999px;
                border: none;
                background: linear-gradient(135deg, #2563eb, #1d4ed8);
                color: white;
                font-weight: 600;
                box-shadow: 0 10px 22px rgba(37,99,235,.24);
            }
            section[data-testid="stSidebar"] .brand-card {
                margin-top: .2rem;
                margin-bottom: 1rem;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_page_header(title: str, description: str, *, kicker: str = SYSTEM_NAME) -> None:
    st.markdown(
        f"""
        <div class="hero-card">
            <div class="page-kicker">{kicker}</div>
            <div class="page-title">{title}</div>
            <div class="page-desc">{description}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_section_hint(text: str) -> None:
    st.markdown(f"<div class='hint-text'>{text}</div>", unsafe_allow_html=True)


def show_table(rows: list[dict], empty_message: str) -> None:
    if rows:
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    else:
        st.info(empty_message)


def build_display_rows(rows: list[dict], columns: list[tuple[str, str]]) -> list[dict]:
    display_rows: list[dict] = []
    for row in rows:
        display_row: dict[str, object] = {}
        for source_key, display_name in columns:
            value = row.get(source_key)
            if source_key == "reimbursed":
                value = reimbursed_status_label(value)
            display_row[display_name] = value
        display_rows.append(display_row)
    return display_rows


def show_stock_table(rows: list[dict], empty_message: str) -> None:
    show_table(build_display_rows(rows, STOCK_DISPLAY_COLUMNS), empty_message)


def show_asset_table(rows: list[dict], empty_message: str) -> None:
    show_table(build_display_rows(rows, ASSET_DISPLAY_COLUMNS), empty_message)


def show_employee_table(rows: list[dict], empty_message: str) -> None:
    show_table(build_display_rows(rows, EMPLOYEE_DISPLAY_COLUMNS), empty_message)


def show_flow_log_table(rows: list[dict], empty_message: str) -> None:
    display_rows: list[dict] = []
    for row in rows:
        display_row: dict[str, object] = {}
        for source_key, display_name in FLOW_LOG_DISPLAY_COLUMNS:
            value = row.get(source_key)
            if source_key == "action_type":
                value = get_action_label(value)
            display_row[display_name] = value
        display_rows.append(display_row)
    show_table(display_rows, empty_message)


def show_asset_workbench_table(asset: dict) -> None:
    show_table(build_display_rows([asset], ASSET_WORKBENCH_COLUMNS), "")


def render_horizontal_breakdown_chart(rows: list[dict], empty_message: str) -> None:
    chart_df = pd.DataFrame(rows)
    if chart_df.empty:
        st.info(empty_message)
        return

    category_label = tr("分类", "Category")
    count_label = tr("数量", "Count")
    chart_df = chart_df.rename(columns={"label": category_label, "name": category_label, "count": count_label, "value": count_label})
    if category_label not in chart_df.columns or count_label not in chart_df.columns:
        st.error(tr("统计图数据格式不正确", "Invalid chart data format"))
        return

    chart_df = chart_df[[category_label, count_label]].sort_values(count_label, ascending=False)
    chart = (
        alt.Chart(chart_df)
        .mark_bar(cornerRadiusTopRight=6, cornerRadiusBottomRight=6)
        .encode(
            x=alt.X(f"{count_label}:Q", title=count_label),
            y=alt.Y(f"{category_label}:N", sort="-x", title=None),
            tooltip=[f"{category_label}:N", f"{count_label}:Q"],
        )
        .properties(height=max(260, len(chart_df) * 36))
    )
    st.altair_chart(chart, use_container_width=True)


def normalize_text(value: object) -> str:
    if value is None:
        return ""
    return str(value).strip().lower()


def matches_keyword(row: dict, fields: list[str], keyword: str) -> bool:
    normalized_keyword = normalize_text(keyword)
    if not normalized_keyword:
        return True
    return any(normalized_keyword in normalize_text(row.get(field)) for field in fields)


def filter_stock_rows(rows: list[dict], keyword: str, reimbursed_filter: str) -> list[dict]:
    filtered_rows: list[dict] = []
    for row in rows:
        if not matches_keyword(row, ["stock_code", "item_name", "brand", "supplier"], keyword):
            continue
        if reimbursed_filter == "已报销" and row.get("reimbursed") is not True:
            continue
        if reimbursed_filter == "未报销" and row.get("reimbursed") is not False:
            continue
        filtered_rows.append(row)
    return filtered_rows


def filter_asset_rows(rows: list[dict], keyword: str, status_filter: str, category_filter: str) -> list[dict]:
    filtered_rows: list[dict] = []
    for row in rows:
        if not matches_keyword(
            row,
            ["asset_id", "device_code", "brand_model", "user", "purchase_code", "name"],
            keyword,
        ):
            continue
        if status_filter != "全部" and normalize_text(row.get("status")) != normalize_text(status_filter):
            continue
        if category_filter != "全部" and normalize_text(row.get("category")) != normalize_text(category_filter):
            continue
        filtered_rows.append(row)
    return filtered_rows


def paginate_rows(rows: list[dict], state_prefix: str) -> list[dict]:
    if not rows:
        return rows

    page_size_col, page_col, info_col = st.columns([1, 1, 2])
    page_size = page_size_col.selectbox(
        tr("每页条数", "Rows per page"),
        options=[10, 20, 50, 100],
        index=1,
        key=f"{state_prefix}_page_size",
    )
    total_pages = max(1, (len(rows) + page_size - 1) // page_size)
    page = page_col.selectbox(
        tr("页码", "Page"),
        options=list(range(1, total_pages + 1)),
        format_func=lambda value: tr(f"第 {value} / {total_pages} 页", f"Page {value} / {total_pages}"),
        key=f"{state_prefix}_page",
    )
    info_col.caption(tr(f"共 {len(rows)} 条记录", f"{len(rows)} records"))

    start_index = (page - 1) * page_size
    end_index = start_index + page_size
    return rows[start_index:end_index]


def clear_auth_state() -> None:
    st.session_state.pop("auth_token", None)
    st.session_state.pop("current_user", None)
    st.session_state.pop("remember_login", None)
    if SESSION_FILE.exists():
        SESSION_FILE.unlink()


def save_auth_state(token: str, user: dict, remember_login: bool) -> None:
    st.session_state["auth_token"] = token
    st.session_state["current_user"] = user
    st.session_state["remember_login"] = remember_login
    if not remember_login:
        if SESSION_FILE.exists():
            SESSION_FILE.unlink()
        return
    SESSION_FILE.parent.mkdir(parents=True, exist_ok=True)
    SESSION_FILE.write_text(
        json.dumps({"access_token": token, "user": user}, ensure_ascii=False),
        encoding="utf-8",
    )


def load_saved_auth_state() -> bool:
    if not SESSION_FILE.exists():
        return False
    try:
        payload = json.loads(SESSION_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        SESSION_FILE.unlink(missing_ok=True)
        return False
    token = payload.get("access_token")
    user = payload.get("user") or {}
    if not token:
        SESSION_FILE.unlink(missing_ok=True)
        return False
    st.session_state["auth_token"] = token
    st.session_state["current_user"] = user
    st.session_state["remember_login"] = True
    return True


def current_operator() -> str:
    current_user = st.session_state.get("current_user") or {}
    return current_user.get("display_name") or DEFAULT_OPERATOR


def current_user_info() -> dict:
    return st.session_state.get("current_user") or {}


def current_user_role() -> str:
    return str(current_user_info().get("role") or "admin").lower()


def is_admin_user() -> bool:
    return current_user_role() == "admin"


def current_user_role_label() -> str:
    return role_label(current_user_role())


def render_read_only_notice(message: str | None = None) -> None:
    st.info(message or tr("当前账号为普通用户，仅可查看数据，不能新增、修改、导入或执行操作。", "This account is view-only and cannot create, edit, import, or execute actions."))


def build_headers() -> dict[str, str]:
    token = st.session_state.get("auth_token")
    if not token:
        return {}
    return {"Authorization": f"Bearer {token}"}


def handle_api_response(response: Response) -> dict | list:
    if response.status_code == 401:
        clear_auth_state()
        raise requests.HTTPError("登录已失效，请重新登录", response=response)
    response.raise_for_status()
    return response.json()


def api_get(path: str, params: dict | None = None, *, with_auth: bool = True) -> dict | list:
    response = requests.get(
        f"{API_BASE_URL}{path}",
        params=params,
        headers=build_headers() if with_auth else None,
        timeout=20,
    )
    return handle_api_response(response)


def api_get_bytes(path: str) -> bytes:
    response = requests.get(
        f"{API_BASE_URL}{path}",
        headers=build_headers(),
        timeout=60,
    )
    if response.status_code == 401:
        clear_auth_state()
        raise requests.HTTPError("登录已失效，请重新登录", response=response)
    response.raise_for_status()
    return response.content


def api_post(path: str, payload: dict | None = None, files: dict | None = None, data: dict | None = None) -> dict | list:
    request_kwargs = {
        "headers": build_headers(),
        "files": files,
        "data": data,
        "timeout": 60,
    }
    if files:
        response = requests.post(f"{API_BASE_URL}{path}", **request_kwargs)
    else:
        response = requests.post(f"{API_BASE_URL}{path}", json=payload, **request_kwargs)
    return handle_api_response(response)


def api_patch(path: str, payload: dict | None = None) -> dict | list:
    response = requests.patch(
        f"{API_BASE_URL}{path}",
        json=payload,
        headers=build_headers(),
        timeout=30,
    )
    return handle_api_response(response)


def restore_login() -> bool:
    token = st.session_state.get("auth_token")
    if not token and not load_saved_auth_state():
        return False
    token = st.session_state.get("auth_token")
    if not token:
        return False
    try:
        st.session_state["current_user"] = api_get("/auth/me")
        if st.session_state.get("remember_login"):
            save_auth_state(token, st.session_state["current_user"], True)
        return True
    except Exception:
        clear_auth_state()
        return False


def render_login_page() -> None:
    left_col, right_col = st.columns([1.25, 0.95], gap="large")

    with left_col:
        render_page_header(
            tr("AssetFlow Desk ?????", "AssetFlow Desk"),
            tr("????????????????????????????????", "Manage assets, inventory, handovers, and offboarding in one place after signing in."),
            kicker=tr("????", "Welcome Back"),
        )
        with st.form("login_form"):
            username = st.text_input(tr("???", "Username"), value="admin")
            password = st.text_input(tr("??", "Password"), type="password")
            remember_login = st.checkbox(tr("??????", "Remember this session"), value=True)
            submitted = st.form_submit_button(tr("??", "Sign In"))
            if submitted:
                try:
                    response = requests.post(
                        f"{API_BASE_URL}/auth/login",
                        json={"username": username, "password": password},
                        timeout=20,
                    )
                    result = handle_api_response(response)
                    save_auth_state(result["access_token"], result["user"], remember_login)
                    st.success(tr(f"????{result['user']['display_name']}", f"Welcome, {result['user']['display_name']}"))
                    st.rerun()
                except Exception as exc:
                    st.error(tr(f"????: {exc}", f"Sign-in failed: {exc}"))

    with right_col:
        st.markdown(
            f"""
            <div class="info-card">
                <div class="page-kicker" style="color:#1d4ed8;opacity:1;">{tr('????', 'Quick Start')}</div>
                <div style="font-size:1.15rem;font-weight:700;color:#0f172a;margin-bottom:.5rem;">{tr('?????', 'Before You Sign In')}</div>
                <div style="color:#475569;line-height:1.8;">
                    ? {tr('????????', 'Default admin username is')} <b>admin</b><br/>
                    ? {tr('???????????', 'Persistent login is supported locally')}<br/>
                    ? {tr('??????????????', 'You can change the password from the sidebar after login')}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def load_assetsdef load_assets(status: str | None = None) -> list[dict]:
    params = {"status": status} if status else None
    return api_get("/assets", params=params)


def load_employees() -> list[dict]:
    return api_get("/employees")


def render_dashboard() -> None:
    render_page_header(
        tr("AssetFlow Desk 首页", "AssetFlow Desk Home"),
        tr("快速查看资产状态、库存价值与整体资产分布。", "Review asset status, inventory value, and overall asset distribution at a glance."),
        kicker=tr("首页", "Home"),
    )
    summary = api_get("/dashboard/summary")

    cols = st.columns(5)
    cols[0].metric(tr("固定资产总数", "Total Assets"), summary["total_assets"])
    cols[1].metric(tr("在库", "In Stock"), summary["in_stock_assets"])
    cols[2].metric(tr("使用中", "In Use"), summary["in_use_assets"])
    cols[3].metric(tr("维修中", "Under Repair"), summary["repair_assets"])
    cols[4].metric(tr("报废", "Scrapped"), summary["scrapped_assets"])

    value_cols = st.columns(2)
    value_cols[0].metric(tr("库存价值", "Stock Value"), f"? {summary['total_stock_value']:.2f}")
    value_cols[1].metric(tr("固定资产总值", "Fixed Asset Value"), f"? {summary['total_asset_value']:.2f}")

    chart_cols = st.columns(2)
    with chart_cols[0]:
        st.subheader(tr("按类别统计", "By Category"))
        render_horizontal_breakdown_chart(summary["category_breakdown"], tr("暂无分类数据", "No category data yet"))

    with chart_cols[1]:
        st.subheader(tr("按状态统计", "By Status"))
        render_horizontal_breakdown_chart(summary["status_breakdown"], tr("暂无状态数据", "No status data yet"))


def render_stock_management() -> None:
    render_page_header(
        tr("????", "Stock Management"),
        tr("??????????????????????????????", "Track purchase batches, suppliers, and inventory value while keeping stock and assets connected."),
        kicker=tr("??", "Stock"),
    )
    create_tab, list_tab, unreimbursed_tab = st.tabs([
        tr("??????", "New Purchase"),
        tr("??????", "Purchase List"),
        tr("?????", "Unreimbursed"),
    ])

    with create_tab:    with create_tab:
        if not is_admin_user():
            render_read_only_notice()
        else:
            render_section_hint("字段已对齐采购资产清单，可直接维护采购单编号、品牌、责任部门和报销状态。")
            with st.form("create_stock_form", clear_on_submit=True):
                col1, col2, col3 = st.columns(3)
                stock_code = col1.text_input("采购编码")
                item_name = col2.text_input("物品名称")
                category = col3.text_input("类别", value="电脑")
                col4, col5, col6 = st.columns(3)
                quantity = col4.number_input("数量", min_value=0, value=1, step=1)
                unit_cost = col5.number_input("单价", min_value=0.0, value=0.0, step=100.0)
                supplier = col6.text_input("供应商")
                col7, col8, col9 = st.columns(3)
                purchase_date = col7.date_input("入库时间", value=date.today())
                brand = col8.text_input("品牌")
                asset_type = col9.text_input("资产类型")
                col10, col11, col12 = st.columns(3)
                fixed_asset_id = col10.text_input("固定资产编号")
                finance_asset_id = col11.text_input("财务资产编号")
                asset_status = col12.text_input("资产状态")
                col13, col14, col15 = st.columns(3)
                responsible_department = col13.text_input("责任部门")
                requester = col14.text_input("采购申请人")
                purchaser = col15.text_input("采购人员")
                col16, col17, col18 = st.columns(3)
                device_location = col16.text_input("设备位置")
                serial_number = col17.text_input("设备序列号")
                asset_owner = col18.text_input("资产领用人/负责人")
                reimbursed = st.checkbox("是否报销", value=False)
                remarks = st.text_area("备注")
                metadata_text = st.text_area("扩展信息(JSON)", value="{}")
                submitted = st.form_submit_button("保存采购记录")
                if submitted:
                    try:
                        payload = {
                            "stock_code": stock_code,
                            "item_name": item_name,
                            "category": category,
                            "quantity": int(quantity),
                            "unit_cost": float(unit_cost),
                            "supplier": supplier or None,
                            "purchase_date": purchase_date.isoformat() if purchase_date else None,
                            "fixed_asset_id": fixed_asset_id or None,
                            "finance_asset_id": finance_asset_id or None,
                            "asset_type": asset_type or None,
                            "brand": brand or None,
                            "responsible_department": responsible_department or None,
                            "asset_status": asset_status or None,
                            "device_location": device_location or None,
                            "requester": requester or None,
                            "purchaser": purchaser or None,
                            "serial_number": serial_number or None,
                            "asset_owner": asset_owner or None,
                            "reimbursed": reimbursed,
                            "total_cost": float(unit_cost) * int(quantity),
                            "remarks": remarks or None,
                            "metadata": json.loads(metadata_text or "{}"),
                        }
                        api_post("/stock", payload=payload)
                        st.success("采购记录已创建")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"创建失败: {exc}")

    with list_tab:
        try:
            stock_records = api_get("/stock")
            search_col, status_col = st.columns([2, 1])
            stock_keyword = search_col.text_input(
                "搜索采购记录",
                placeholder="按采购单编号、资产名称、品牌、供应商搜索",
                key="stock_list_keyword",
            )
            reimbursed_filter = status_col.selectbox(
                "报销筛选",
                options=["全部", "未报销", "已报销"],
                key="stock_list_reimbursed_filter",
            )
            filtered_stock_records = filter_stock_rows(stock_records, stock_keyword, reimbursed_filter)
            paginated_stock_records = paginate_rows(filtered_stock_records, "stock_list")
            show_stock_table(paginated_stock_records, "暂无符合条件的采购记录")
            if filtered_stock_records and is_admin_user():
                stock_options = {
                    f"{item['stock_code']} | {item['item_name']} | {'已报销' if item.get('reimbursed') else '未报销'}": item
                    for item in filtered_stock_records
                }
                selected_label = st.selectbox("选择采购记录", options=list(stock_options.keys()), key="stock_status_select")
                selected_stock = stock_options[selected_label]
                with st.form("stock_reimbursed_form"):
                    reimbursed = st.checkbox("已报销", value=bool(selected_stock.get("reimbursed")))
                    submitted = st.form_submit_button("保存报销状态")
                    if submitted:
                        try:
                            api_patch(f"/stock/{selected_stock['id']}", payload={"reimbursed": reimbursed})
                            st.success("报销状态已更新")
                            st.rerun()
                        except Exception as exc:
                            st.error(f"更新失败: {exc}")
            elif filtered_stock_records:
                render_read_only_notice("当前账号为普通用户，可查看采购记录，但不能修改报销状态。")
        except Exception as exc:
            st.error(f"加载失败: {exc}")

    with unreimbursed_tab:
        try:
            unreimbursed_records = [
                item for item in api_get("/stock", params={"reimbursed": "false"}) if item.get("reimbursed") is False
            ]
            show_stock_table(unreimbursed_records, "当前没有未报销采购记录")
            if unreimbursed_records and is_admin_user():
                record_options = {
                    f"{item['stock_code']} | {item['item_name']} | 未报销": item
                    for item in unreimbursed_records
                }
                selected_label = st.selectbox("选择未报销采购记录", options=list(record_options.keys()), key="unreimbursed_select")
                selected_record = record_options[selected_label]
                action_cols = st.columns(2)
                if action_cols[0].button("标记为已报销", use_container_width=True):
                    try:
                        api_patch(f"/stock/{selected_record['id']}", payload={"reimbursed": True})
                        st.success("该采购记录已从未报销列表移除")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"更新失败: {exc}")
                if action_cols[1].button("刷新未报销列表", use_container_width=True):
                    st.rerun()
            elif unreimbursed_records:
                render_read_only_notice("当前账号为普通用户，仅可查看未报销记录。")
        except Exception as exc:
            st.error(f"加载未报销列表失败: {exc}")


def render_asset_management() -> None:
    render_page_header(
        tr("??????", "Fixed Asset Management"),
        tr("????????????????????????", "Maintain device records, link purchase entries, and review asset distribution."),
        kicker=tr("??", "Assets"),
    )
    stock_records = api_get("/stock")
    stock_options = {f"{item['id']} | {item['stock_code']} | {item['item_name']}": item["id"] for item in stock_records}
    create_tab, list_tab = st.tabs([tr("??????", "New Asset"), tr("??????", "Asset List")])

    with create_tab:    with create_tab:
        if not is_admin_user():
            render_read_only_notice()
        else:
            render_section_hint("字段已对齐固定资产清单，可录入设备编号、领用日期、品牌型号和系统版本。")
            with st.form("create_asset_form", clear_on_submit=True):
                col1, col2, col3 = st.columns(3)
                asset_id = col1.text_input("资产编号")
                name = col2.text_input("设备名称")
                category = col3.text_input("类别", value="主机")
                col4, col5, col6 = st.columns(3)
                sn_code = col4.text_input("SN 码")
                ip_address = col5.text_input("IP 地址")
                purchase_price = col6.number_input("采购价格", min_value=0.0, value=0.0, step=100.0)
                col7, col8, col9 = st.columns(3)
                location = col7.text_input("位置")
                status = col8.selectbox("状态", ["在库", "使用中", "维修", "报废"])
                current_user = col9.text_input("当前使用人")
                col10, col11, col12 = st.columns(3)
                device_code = col10.text_input("设备编号")
                receive_date = col11.date_input("领用日期", value=date.today())
                purchase_code = col12.text_input("采购单编号")
                col13, col14 = st.columns(2)
                brand_model = col13.text_input("品牌型号")
                system_version = col14.text_input("系统版本")
                configuration_details = st.text_area("配置信息")
                col15, col16 = st.columns(2)
                mobile_account = col15.text_input("手机账户")
                mobile_number = col16.text_input("手机型号号码")
                history_note = st.text_area("旧-使用人/地点")
                stock_label = st.selectbox("关联采购记录", options=["不关联"] + list(stock_options.keys()))
                remarks = st.text_area("备注")
                metadata_text = st.text_area("扩展信息(JSON)", value="{}")
                submitted = st.form_submit_button("保存固定资产")
                if submitted:
                    try:
                        payload = {
                            "asset_id": asset_id,
                            "name": name,
                            "category": category,
                            "sn_code": sn_code or None,
                            "device_code": device_code or None,
                            "receive_date": receive_date.isoformat() if receive_date else None,
                            "ip_address": ip_address or None,
                            "purchase_price": float(purchase_price),
                            "location": location or None,
                            "status": status,
                            "user": current_user or None,
                            "purchase_code": purchase_code or None,
                            "brand_model": brand_model or None,
                            "configuration_details": configuration_details or None,
                            "system_version": system_version or None,
                            "mobile_account": mobile_account or None,
                            "mobile_number": mobile_number or None,
                            "history_note": history_note or None,
                            "remarks": remarks or None,
                            "metadata": json.loads(metadata_text or "{}"),
                            "stock_record_id": None if stock_label == "不关联" else stock_options[stock_label],
                        }
                        api_post("/assets", payload=payload)
                        st.success("固定资产已创建")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"创建失败: {exc}")

    with list_tab:
        try:
            assets = api_get("/assets")
            search_col, status_col, category_col = st.columns([2, 1, 1])
            asset_keyword = search_col.text_input(
                "搜索固定资产",
                placeholder="按资产编号、设备编号、品牌型号、使用人、采购单编号搜索",
                key="asset_list_keyword",
            )
            status_options = ["全部"] + sorted({item.get("status") for item in assets if item.get("status")})
            category_options = ["全部"] + sorted({item.get("category") for item in assets if item.get("category")})
            status_filter = status_col.selectbox("状态筛选", options=status_options, key="asset_list_status_filter")
            category_filter = category_col.selectbox("类别筛选", options=category_options, key="asset_list_category_filter")
            filtered_assets = filter_asset_rows(assets, asset_keyword, status_filter, category_filter)
            paginated_assets = paginate_rows(filtered_assets, "asset_list")
            show_asset_table(paginated_assets, "暂无符合条件的固定资产")
        except Exception as exc:
            st.error(f"加载失败: {exc}")


def render_flow_management() -> None:
    render_page_header(
        tr("????????", "Asset Registry"),
        tr("??????????????????????????????????????????????", "Handle registration, checkout, return, offboarding return, reassignment, repair, scrap, and lifecycle logs in one workspace."),
        kicker=tr("????", "Asset Workflow"),
    )
    render_section_hint(tr("???????????????????????????????????????????", "Manage one asset through its full lifecycle. Every action writes a log entry and supports additional notes."))
    assets = load_assets()
    if not assets:
        st.info(tr("????????", "Create a fixed asset first."))
        return

    search_col, select_col = st.columns([1.4, 1.8])
    asset_keyword = search_col.text_input(
        tr("??????", "Search assets"),
        placeholder=tr("????????????????????????????????", "Search by asset ID, device name, device code, model, user, or purchase code"),
        key="workflow_asset_keyword",
    )
    filtered_assets = [
        item
        for item in assets
        if matches_keyword(item, ["asset_id", "name", "device_code", "brand_model", "user", "purchase_code", "sn_code"], asset_keyword)
    ]
    if not filtered_assets:
        st.info(tr("?????????????????", "No matching fixed assets. Please adjust your filters."))
        return

    asset_options = {
        f"{item['asset_id']} | {item['name']} | {item['status']} | {item.get('user') or tr('???', 'Unassigned')}": item["asset_id"]
        for item in filtered_assets
    }
    selected_label = select_col.selectbox(tr("??????", "Select Asset"), options=list(asset_options.keys()), key="workflow_asset_select")
    asset_id = asset_options[selected_label]
    selected_asset = next((item for item in filtered_assets if item["asset_id"] == asset_id), None)
    if selected_asset is None:
        st.error(tr("??????????", "Selected asset was not found."))
        return

    info_cols = st.columns(5)
    info_cols[0].metric(tr("????", "Asset ID"), selected_asset["asset_id"])
    info_cols[1].metric(tr("????", "Status"), selected_asset["status"])
    info_cols[2].metric(tr("?????", "Current User"), selected_asset.get("user") or tr("???", "Unassigned"))
    info_cols[3].metric(tr("????", "Location"), selected_asset.get("location") or tr("???", "Unset"))
    info_cols[4].metric(tr("??", "Category"), selected_asset.get("category") or tr("???", "Unset"))

    asset_tab, checkout_tab, return_tab, repair_tab, scrap_tab, offboarding_tab, logs_tab = st.tabs(
        [
            tr("????", "Asset Info"),
            tr("??", "Checkout"),
            tr("??", "Return"),
            tr("??", "Repair"),
            tr("??", "Scrap"),
            tr("????/??", "Offboarding / Reassign"),
            tr("????", "Lifecycle Logs"),
        ]
    )

    with asset_tab:    with asset_tab:
        st.subheader("资产登记信息")
        show_asset_workbench_table(selected_asset)

    with checkout_tab:
        st.subheader("资产领取")
        if not is_admin_user():
            render_read_only_notice("当前账号为普通用户，仅可查看资产信息与流转记录，不能办理领取。")
        else:
            with st.form("checkout_form"):
                user = st.text_input("领用人")
                operator = st.text_input("管理员", value=current_operator(), key="checkout_operator")
                location = st.text_input("领用地点")
                note = st.text_area("备注", key="checkout_note")
                submitted = st.form_submit_button("确认领取")
                if submitted:
                    try:
                        api_post(
                            f"/assets/{asset_id}/checkout",
                            payload={"user": user, "operator": operator, "location": location or None, "note": note or None},
                        )
                        st.success("领取成功")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"领取失败: {exc}")

    with return_tab:
        st.subheader("资产归还")
        if not is_admin_user():
            render_read_only_notice("当前账号为普通用户，仅可查看资产信息与流转记录，不能办理归还。")
        else:
            with st.form("return_form"):
                operator = st.text_input("管理员", value=current_operator(), key="return_operator")
                location = st.text_input("归还地点")
                note = st.text_area("备注", key="return_note")
                submitted = st.form_submit_button("确认归还")
                if submitted:
                    try:
                        api_post(
                            f"/assets/{asset_id}/return",
                            payload={"operator": operator, "location": location or None, "note": note or None},
                        )
                        st.success("归还成功")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"归还失败: {exc}")

    with repair_tab:
        st.subheader("资产维修")
        if not is_admin_user():
            render_read_only_notice("当前账号为普通用户，仅可查看资产信息与流转记录，不能办理维修。")
        else:
            with st.form("repair_form"):
                operator = st.text_input("管理员", value=current_operator(), key="repair_operator")
                note = st.text_area("备注", key="repair_note")
                submitted = st.form_submit_button("转入维修")
                if submitted:
                    try:
                        api_post(f"/assets/{asset_id}/repair", payload={"operator": operator, "note": note or None})
                        st.success("已转入维修")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"操作失败: {exc}")

    with scrap_tab:
        st.subheader("资产报废")
        if not is_admin_user():
            render_read_only_notice("当前账号为普通用户，仅可查看资产信息与流转记录，不能办理报废。")
        else:
            with st.form("scrap_form"):
                operator = st.text_input("管理员", value=current_operator(), key="scrap_operator")
                note = st.text_area("备注", key="scrap_note")
                submitted = st.form_submit_button("确认报废")
                if submitted:
                    try:
                        api_post(f"/assets/{asset_id}/scrap", payload={"operator": operator, "note": note or None})
                        st.success("资产已报废")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"操作失败: {exc}")

    with offboarding_tab:
        st.subheader("离职归还/交接")
        employees = load_employees()
        offboarding_employees = [item for item in employees if item.get("status") in {"离职处理中", "已离职"}]
        if offboarding_employees:
            st.markdown("**离职相关人员总览**")
            show_employee_table(offboarding_employees, "")
        else:
            st.info("当前没有离职处理中或已离职的人员")

        if not employees:
            st.info("暂无人员数据")
        else:
            employee_search_col, employee_select_col = st.columns([1.2, 1.8])
            employee_keyword = employee_search_col.text_input(
                "搜索人员",
                placeholder="按姓名、部门、状态搜索",
                key="workflow_employee_keyword",
            )
            filtered_employees = [
                item for item in employees if matches_keyword(item, ["name", "department", "status"], employee_keyword)
            ]
            if not filtered_employees:
                st.info("没有匹配的人员，请调整搜索条件")
            else:
                employee_options = {
                    f"{item['id']} | {item['name']} | {item['status']} | 资产 {item.get('current_asset_count', 0)} 件": item["id"]
                    for item in filtered_employees
                }
                employee_label = employee_select_col.selectbox(
                    "选择人员",
                    options=list(employee_options.keys()),
                    key="workflow_employee_select",
                )
                employee_id = employee_options[employee_label]
                selected_employee = next((item for item in filtered_employees if item["id"] == employee_id), None)

                if selected_employee:
                    employee_info_cols = st.columns(4)
                    employee_info_cols[0].metric("人员姓名", selected_employee.get("name") or "")
                    employee_info_cols[1].metric("部门", selected_employee.get("department") or "未设置")
                    employee_info_cols[2].metric("当前状态", selected_employee.get("status") or "")
                    employee_info_cols[3].metric("名下资产数量", selected_employee.get("current_asset_count") or 0)

                employee_assets = api_get(f"/employees/{employee_id}/assets") if selected_employee else []
                st.markdown("**名下固定资产**")
                show_asset_table(employee_assets, "该人员当前没有关联固定资产")

                employee_action_tabs = st.tabs(["标记离职", "离职统一归还", "离职统一交接"])

                with employee_action_tabs[0]:
                    if not is_admin_user():
                        render_read_only_notice("当前账号为普通用户，仅可查看离职交接信息，不能办理离职。")
                    else:
                        with st.form("offboard_form"):
                            operator = st.text_input("管理员", value=current_operator(), key="offboard_operator")
                            leave_date = st.date_input("离职日期", value=date.today())
                            status = st.selectbox("人员状态", ["离职处理中", "已离职"])
                            note = st.text_area("备注", key="offboard_note")
                            submitted = st.form_submit_button("确认标记离职")
                            if submitted:
                                try:
                                    api_post(
                                        f"/employees/{employee_id}/offboard",
                                        payload={
                                            "operator": operator,
                                            "leave_date": leave_date.isoformat() if leave_date else None,
                                            "status": status,
                                            "note": note or None,
                                        },
                                    )
                                    st.success("人员状态已更新")
                                    st.rerun()
                                except Exception as exc:
                                    st.error(f"更新失败: {exc}")

                with employee_action_tabs[1]:
                    if not is_admin_user():
                        render_read_only_notice("当前账号为普通用户，仅可查看离职交接信息，不能统一归还。")
                    else:
                        with st.form("batch_return_form"):
                            operator = st.text_input("管理员", value=current_operator(), key="batch_return_operator")
                            note = st.text_area("备注", key="batch_return_note")
                            submitted = st.form_submit_button("确认统一归还")
                            if submitted:
                                try:
                                    api_post(
                                        f"/employees/{employee_id}/batch-return",
                                        payload={"operator": operator, "note": note or None},
                                    )
                                    st.success("该人员名下资产已统一归还")
                                    st.rerun()
                                except Exception as exc:
                                    st.error(f"操作失败: {exc}")

                with employee_action_tabs[2]:
                    if not is_admin_user():
                        render_read_only_notice("当前账号为普通用户，仅可查看离职交接信息，不能统一交接。")
                    else:
                        with st.form("batch_reassign_form"):
                            new_user = st.text_input("新领用人")
                            operator = st.text_input("管理员", value=current_operator(), key="batch_reassign_operator")
                            location = st.text_input("新地点")
                            note = st.text_area("备注", key="batch_reassign_note")
                            submitted = st.form_submit_button("确认统一交接")
                            if submitted:
                                try:
                                    api_post(
                                        f"/employees/{employee_id}/batch-reassign",
                                        payload={
                                            "new_user": new_user,
                                            "operator": operator,
                                            "location": location or None,
                                            "note": note or None,
                                        },
                                    )
                                    st.success("该人员名下资产已统一交接")
                                    st.rerun()
                                except Exception as exc:
                                    st.error(f"操作失败: {exc}")

    with logs_tab:
        st.subheader("流转记录")
        try:
            logs = api_get(f"/assets/{asset_id}/logs")
            show_flow_log_table(logs, "暂无流转记录")
        except Exception as exc:
            st.error(f"加载流转记录失败: {exc}")


def render_employee_management() -> None:
    render_page_header("人员离职与资产提醒", "集中处理人员资料、名下资产和离职交接动作。", kicker="Employees")

    create_tab, manage_tab = st.tabs(["新增人员", "资产与离职处理"])

    with create_tab:
        if not is_admin_user():
            render_read_only_notice("当前账号为普通用户，仅可查看人员和资产信息，不能新增人员。")
        else:
            with st.form("create_employee_form", clear_on_submit=True):
                col1, col2 = st.columns(2)
                name = col1.text_input("姓名")
                department = col2.text_input("部门")
                note = st.text_area("备注")
                submitted = st.form_submit_button("保存人员")
                if submitted:
                    try:
                        api_post("/employees", payload={"name": name, "department": department or None, "note": note or None})
                        st.success("人员已创建")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"创建失败: {exc}")

    employees = load_employees()
    if not employees:
        st.info("暂无人员数据")
        return

    with manage_tab:
        show_table(employees, "暂无人员数据")

        employee_options = {f"{item['id']} | {item['name']} | {item['status']}": item["id"] for item in employees}
        selected_label = st.selectbox("选择人员", options=list(employee_options.keys()))
        employee_id = employee_options[selected_label]

        assets = api_get(f"/employees/{employee_id}/assets")
        st.subheader("名下资产")
        show_table(assets, "该人员当前没有资产")

        offboard_tab, return_tab, reassign_tab = st.tabs(["标记离职", "统一归还", "统一转交"])
        with offboard_tab:
            if not is_admin_user():
                render_read_only_notice("当前账号为普通用户，仅可查看人员状态，不能办理离职处理。")
            else:
                with st.form("offboard_form"):
                    operator = st.text_input("管理员", value=current_operator(), key="offboard_operator")
                    leave_date = st.date_input("离职日期", value=date.today())
                    status = st.selectbox("人员状态", ["离职处理中", "已离职"])
                    note = st.text_area("备注", key="offboard_note")
                    submitted = st.form_submit_button("更新状态")
                    if submitted:
                        try:
                            api_post(
                                f"/employees/{employee_id}/offboard",
                                payload={
                                    "operator": operator,
                                    "leave_date": leave_date.isoformat() if leave_date else None,
                                    "status": status,
                                    "note": note or None,
                                },
                            )
                            st.success("状态已更新")
                            st.rerun()
                        except Exception as exc:
                            st.error(f"更新失败: {exc}")

        with return_tab:
            if not is_admin_user():
                render_read_only_notice("当前账号为普通用户，仅可查看该人员资产，不能统一归还。")
            else:
                with st.form("batch_return_form"):
                    operator = st.text_input("管理员", value=current_operator(), key="batch_return_operator")
                    note = st.text_area("备注", key="batch_return_note")
                    submitted = st.form_submit_button("归还该人员全部资产")
                    if submitted:
                        try:
                            api_post(
                                f"/employees/{employee_id}/batch-return",
                                payload={"operator": operator, "note": note or None},
                            )
                            st.success("已统一归还")
                            st.rerun()
                        except Exception as exc:
                            st.error(f"操作失败: {exc}")

        with reassign_tab:
            if not is_admin_user():
                render_read_only_notice("当前账号为普通用户，仅可查看该人员资产，不能统一转交。")
            else:
                with st.form("batch_reassign_form"):
                    new_user = st.text_input("新领用人")
                    operator = st.text_input("管理员", value=current_operator(), key="batch_reassign_operator")
                    location = st.text_input("新地点")
                    note = st.text_area("备注", key="batch_reassign_note")
                    submitted = st.form_submit_button("转交该人员全部资产")
                    if submitted:
                        try:
                            api_post(
                                f"/employees/{employee_id}/batch-reassign",
                                payload={
                                    "new_user": new_user,
                                    "operator": operator,
                                    "location": location or None,
                                    "note": note or None,
                                },
                            )
                            st.success("已统一转交")
                            st.rerun()
                        except Exception as exc:
                            st.error(f"操作失败: {exc}")


def render_import_page() -> None:
    render_page_header(
        tr("Excel ????", "Excel Import / Export"),
        tr("?????????????????????????????????", "Purchase records and fixed assets now use two separate import and export channels."),
        kicker=tr("????", "Import / Export"),
    )
    operator = st.text_input(tr("?????", "Import operator"), value=current_operator(), disabled=not is_admin_user())
    stock_tab, asset_tab = st.tabs([tr("??????", "Purchase Records"), tr("??????", "Fixed Assets")])

    with stock_tab:    with stock_tab:
        render_section_hint("对应文件：采购资产清单.xlsx；导入到库存采购表。")
        if not is_admin_user():
            render_read_only_notice("当前账号为普通用户，仅可导出数据，不能导入采购资产清单。")
        uploaded_stock_file = st.file_uploader("上传采购资产清单", type=["xlsx"], key="stock_import_file", disabled=not is_admin_user())
        action_cols = st.columns([1, 1.2])
        if action_cols[0].button("导入采购资产清单", use_container_width=True, disabled=not is_admin_user()):
            if uploaded_stock_file is None:
                st.warning("请先选择采购资产清单文件")
            else:
                try:
                    response = api_post(
                        "/stock/import",
                        files={"file": (uploaded_stock_file.name, uploaded_stock_file.getvalue(), uploaded_stock_file.type)},
                        data={"operator": operator},
                    )
                    st.success("采购资产清单导入完成")
                    st.json(response)
                except Exception as exc:
                    st.error(f"导入失败: {exc}")
        try:
            stock_export = api_get_bytes("/stock/export")
            action_cols[1].download_button(
                "导出采购资产清单",
                data=stock_export,
                file_name="purchase_stock_records.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
            )
        except Exception as exc:
            st.error(f"导出准备失败: {exc}")

    with asset_tab:
        render_section_hint("对应文件：it固定资产清单.xlsx；导入到固定资产表。")
        if not is_admin_user():
            render_read_only_notice("当前账号为普通用户，仅可导出数据，不能导入固定资产清单。")
        uploaded_asset_file = st.file_uploader("上传固定资产清单", type=["xlsx"], key="asset_import_file", disabled=not is_admin_user())
        action_cols = st.columns([1, 1.2])
        if action_cols[0].button("导入固定资产清单", use_container_width=True, disabled=not is_admin_user()):
            if uploaded_asset_file is None:
                st.warning("请先选择固定资产清单文件")
            else:
                try:
                    response = api_post(
                        "/assets/import",
                        files={"file": (uploaded_asset_file.name, uploaded_asset_file.getvalue(), uploaded_asset_file.type)},
                        data={"operator": operator},
                    )
                    st.success("固定资产清单导入完成")
                    st.json(response)
                except Exception as exc:
                    st.error(f"导入失败: {exc}")
        try:
            asset_export = api_get_bytes("/assets/export")
            action_cols[1].download_button(
                "导出固定资产清单",
                data=asset_export,
                file_name="fixed_assets.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
            )
        except Exception as exc:
            st.error(f"导出准备失败: {exc}")


def render_admin_management() -> None:
    if not is_admin_user():
        render_page_header(
            tr("????", "Account Management"),
            tr("??????????????????????", "This account can only view business data and cannot access account management."),
            kicker=tr("??", "Accounts"),
        )
        render_read_only_notice(tr("??????????????????", "View-only users cannot access account management."))
        return

    render_page_header(
        tr("????", "Account Management"),
        tr("??????????????????????", "Review accounts, create new ones, and manage roles or activation status."),
        kicker=tr("??", "Accounts"),
    )

    try:
        admin_users = api_get("/auth/admin-users")
    except Exception as exc:
        st.error(f"?????????: {exc}")
        return

    overview_cols = st.columns(4)
    overview_cols[0].metric(tr("????", "Accounts"), len(admin_users))
    overview_cols[1].metric(tr("???", "Admins"), sum(1 for user in admin_users if user.get("role") == "admin"))
    overview_cols[2].metric(tr("????", "Viewers"), sum(1 for user in admin_users if user.get("role") == "viewer"))
    overview_cols[3].metric(tr("????", "Active"), sum(1 for user in admin_users if user.get("is_active")))

    create_tab, manage_tab = st.tabs([tr("????", "Create Account"), tr("????", "Manage Accounts")])

    with create_tab:    with create_tab:
        render_section_hint("可新增管理员或普通用户；普通用户登录后只能查看，不能新增、修改或导入业务数据。")
        with st.form("create_admin_user_form", clear_on_submit=True):
            col1, col2 = st.columns(2)
            username = col1.text_input("用户名")
            display_name = col2.text_input("显示名称")
            col3, col4, col5 = st.columns([2, 1, 1])
            password = col3.text_input("初始密码", type="password")
            role = col4.selectbox("账号角色", options=["管理员", "普通用户"])
            is_active = col5.checkbox("创建后启用", value=True)
            submitted = st.form_submit_button("创建账号")
            if submitted:
                try:
                    api_post(
                        "/auth/admin-users",
                        payload={
                            "username": username,
                            "display_name": display_name or username,
                            "password": password,
                            "role": "admin" if role == "管理员" else "viewer",
                            "is_active": is_active,
                        },
                    )
                    st.success("账号已创建")
                    st.rerun()
                except Exception as exc:
                    st.error(f"创建失败: {exc}")

    with manage_tab:
        display_users = [
            {
                **item,
                "role": role_label(item.get("role") or "viewer"),
            }
            for item in admin_users
        ]
        show_table(display_users, tr("????", "No accounts yet"))
        if not admin_users:
            return

        current_username = (st.session_state.get("current_user") or {}).get("username")
        admin_options = {
            f"{item['id']} | {item['display_name']} | {role_label(item.get('role'))} | {tr('??', 'Active') if item['is_active'] else tr('??', 'Disabled')}": item
            for item in admin_users
        }
        selected_label = st.selectbox(tr("????", "Select account"), options=list(admin_options.keys()))
        selected_user = admin_options[selected_label]

        with st.form("update_admin_user_form"):
            display_name = st.text_input("显示名称", value=selected_user["display_name"])
            role = st.selectbox(
                "账号角色",
                options=["管理员", "普通用户"],
                index=0 if selected_user.get("role") == "admin" else 1,
            )
            is_active = st.checkbox("启用账号", value=bool(selected_user["is_active"]))
            submitted = st.form_submit_button("保存设置")
            if submitted:
                try:
                    api_patch(
                        f"/auth/admin-users/{selected_user['id']}",
                        payload={
                            "display_name": display_name,
                            "role": "admin" if role == "管理员" else "viewer",
                            "is_active": is_active,
                        },
                    )
                    st.success("账号设置已更新")
                    st.rerun()
                except Exception as exc:
                    st.error(f"更新失败: {exc}")

        if selected_user["username"] == current_username:
            st.info("当前登录账号不能在这里停用自己；如需改密码，请使用侧边栏的“修改密码”。")


def main() -> None:
    inject_global_styles()
    render_language_switcher()
    st.sidebar.markdown(
        f"""
        <div class="brand-card">
            <div class="page-kicker">{SYSTEM_NAME}</div>
            <div style="font-size:1.2rem;font-weight:700;margin-bottom:.35rem;">{tr('???????', 'Asset Operations Console')}</div>
            <div style="font-size:.88rem;line-height:1.6;opacity:.92;">{tr('????????????????????', 'Manage stock, fixed assets, checkout flows, and offboarding in one place.')}</div>
            <div class="pill-row"><span class="pill">{tr('????', 'Language')}: {'English' if is_english() else '??'}</span><span class="pill">API {API_BASE_URL}</span></div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    try:
        api_get("/health", with_auth=False)
    except Exception as exc:
        st.error(tr(f"?????: {exc}", f"Backend unavailable: {exc}"))
        st.stop()

    if not restore_login():
        render_login_page()
        st.stop()

    current_user = current_user_info()
    st.sidebar.success(
        tr(
            f"????{current_user.get('display_name', DEFAULT_OPERATOR)}?{current_user_role_label()}?",
            f"Signed in: {current_user.get('display_name', DEFAULT_OPERATOR)} ({current_user_role_label()})",
        )
    )

    with st.sidebar.expander(tr("????", "Change Password")):
        with st.form("change_password_form"):
            current_password = st.text_input(tr("????", "Current password"), type="password")
            new_password = st.text_input(tr("???", "New password"), type="password")
            confirm_password = st.text_input(tr("?????", "Confirm new password"), type="password")
            submitted = st.form_submit_button(tr("????", "Update Password"))
            if submitted:
                if new_password != confirm_password:
                    st.error(tr("???????????", "The two new passwords do not match."))
                else:
                    try:
                        result = api_post(
                            "/auth/change-password",
                            payload={
                                "current_password": current_password,
                                "new_password": new_password,
                            },
                        )
                        save_auth_state(
                            result["access_token"],
                            result["user"],
                            bool(st.session_state.get("remember_login")),
                        )
                        st.success(tr("?????", "Password updated."))
                        st.rerun()
                    except Exception as exc:
                        st.error(tr(f"????: {exc}", f"Update failed: {exc}"))

    if st.sidebar.button(tr("????", "Sign Out"), use_container_width=True):
        clear_auth_state()
        st.rerun()

    page_keys = ["home", "stock", "assets", "workflow", "import"]
    if is_admin_user():
        page_keys.append("accounts")

    page = st.sidebar.radio(
        tr("??", "Navigation"),
        page_keys,
        format_func=page_label,
    )

    if page == "home":
        render_dashboard()
    elif page == "stock":
        render_stock_management()
    elif page == "assets":
        render_asset_management()
    elif page == "workflow":
        render_flow_management()
    elif page == "import":
        render_import_page()
    elif page == "accounts":
        render_admin_management()


if __name__ == "__main__":if __name__ == "__main__":
    main()
