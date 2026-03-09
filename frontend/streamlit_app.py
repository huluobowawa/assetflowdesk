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
    ("stock_code", "采购单编号", "Purchase Code"),
    ("item_name", "资产名称", "Item Name"),
    ("brand", "品牌", "Brand"),
    ("description_doc", "配置型号信息", "Model / Configuration"),
    ("asset_type", "资产类型", "Asset Type"),
    ("quantity", "数量", "Quantity"),
    ("unit_cost", "单价", "Unit Cost"),
    ("total_cost", "总价", "Total Cost"),
    ("supplier", "供应商", "Supplier"),
    ("purchase_date", "入库时间", "Purchase Date"),
    ("asset_owner", "领用人/负责人", "Owner"),
    ("reimbursed", "报销状态", "Reimbursed"),
    ("remarks", "备注", "Remarks"),
]

ASSET_DISPLAY_COLUMNS = [
    ("asset_id", "固定资产编号", "Asset ID"),
    ("device_code", "设备编号", "Device Code"),
    ("brand_model", "品牌型号", "Brand / Model"),
    ("user", "使用人", "User"),
    ("status", "状态", "Status"),
    ("category", "类别", "Category"),
    ("location", "使用/存放地点", "Location"),
    ("purchase_code", "采购单编号", "Purchase Code"),
    ("sn_code", "序列号/SN码", "Serial / SN"),
    ("ip_address", "IP地址", "IP Address"),
    ("system_version", "系统版本", "System Version"),
    ("mobile_account", "手机账户", "Mobile Account"),
    ("mobile_number", "手机型号号码", "Mobile Number"),
    ("configuration_details", "配置信息", "Configuration"),
    ("receive_date", "领用日期", "Receive Date"),
    ("remarks", "备注", "Remarks"),
]

EMPLOYEE_DISPLAY_COLUMNS = [
    ("name", "姓名", "Name"),
    ("department", "部门", "Department"),
    ("status", "状态", "Status"),
    ("leave_date", "离职日期", "Leave Date"),
    ("current_asset_count", "名下资产数量", "Asset Count"),
    ("note", "备注", "Note"),
]

FLOW_LOG_DISPLAY_COLUMNS = [
    ("action_type", "动作", "Action"),
    ("old_user", "原使用人", "Previous User"),
    ("new_user", "新使用人", "Current User"),
    ("operator", "操作人", "Operator"),
    ("note", "备注", "Note"),
    ("timestamp", "时间", "Timestamp"),
]

AUDIT_LOG_DISPLAY_COLUMNS = [
    ("action", "动作", "Action"),
    ("operator", "操作人", "Operator"),
    ("note", "备注", "Note"),
    ("changes", "字段变更", "Field Changes"),
    ("created_at", "时间", "Timestamp"),
]

ASSET_WORKBENCH_COLUMNS = [
    ("asset_id", "资产编号", "Asset ID"),
    ("device_code", "设备编号", "Device Code"),
    ("name", "设备名称", "Device Name"),
    ("category", "类别", "Category"),
    ("brand_model", "品牌型号", "Brand / Model"),
    ("purchase_code", "采购单编号", "Purchase Code"),
    ("sn_code", "序列号/SN码", "Serial / SN"),
    ("status", "当前状态", "Current Status"),
    ("user", "当前使用人", "Current User"),
    ("location", "当前位置", "Current Location"),
    ("ip_address", "IP地址", "IP Address"),
    ("system_version", "系统版本", "System Version"),
    ("mobile_account", "手机账户", "Mobile Account"),
    ("mobile_number", "手机型号号码", "Mobile Number"),
    ("configuration_details", "配置信息", "Configuration"),
    ("receive_date", "领用日期", "Receive Date"),
    ("remarks", "资产备注", "Remarks"),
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
    "update": "编辑",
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
    "update": "Updated",
    "transfer": "Reassigned",
    "repair": "Under Repair",
    "scrap": "Scrapped",
}
STATUS_LABELS_EN = {
    "在库": "In Stock",
    "使用中": "In Use",
    "维修": "Under Repair",
    "报废": "Scrapped",
    "在职": "Active",
    "离职处理中": "Offboarding",
    "已离职": "Offboarded",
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


def status_label(value: object) -> object:
    if not is_english():
        return value
    return STATUS_LABELS_EN.get(str(value), value)


def get_action_label(value: object) -> object:
    action_key = str(value)
    return LOG_ACTION_LABELS_EN.get(action_key, value) if is_english() else LOG_ACTION_LABELS.get(action_key, value)


def render_language_switcher() -> None:
    st.sidebar.markdown(f"### {tr('🌐 语言 / Language', '🌐 Language')}")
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
    st.sidebar.caption(tr("切换后立即生效。", "The interface updates immediately."))


def inject_global_styles() -> None:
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


def build_display_rows(rows: list[dict], columns: list[tuple[str, str, str]]) -> list[dict]:
    display_rows: list[dict] = []
    for row in rows:
        display_row: dict[str, object] = {}
        for source_key, zh_name, en_name in columns:
            value = row.get(source_key)
            if source_key == "reimbursed":
                value = reimbursed_status_label(value)
            elif source_key == "status":
                value = status_label(value)
            display_row[en_name if is_english() else zh_name] = value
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
        for source_key, zh_name, en_name in FLOW_LOG_DISPLAY_COLUMNS:
            value = row.get(source_key)
            if source_key == "action_type":
                value = get_action_label(value)
            display_row[en_name if is_english() else zh_name] = value
        display_rows.append(display_row)
    show_table(display_rows, empty_message)


def format_audit_changes(changes: object) -> str:
    if not isinstance(changes, dict) or not changes:
        return tr("无字段变化", "No field changes")

    fragments: list[str] = []
    for field, values in changes.items():
        if not isinstance(values, dict):
            fragments.append(f"{field}: {values}")
            continue
        old_value = values.get("old")
        new_value = values.get("new")
        fragments.append(
            f"{field}: {old_value if old_value not in (None, '') else '-'} -> {new_value if new_value not in (None, '') else '-'}"
        )
    return " | ".join(fragments)


def show_audit_log_table(rows: list[dict], empty_message: str) -> None:
    display_rows: list[dict] = []
    for row in rows:
        display_row: dict[str, object] = {}
        for source_key, zh_name, en_name in AUDIT_LOG_DISPLAY_COLUMNS:
            value = row.get(source_key)
            if source_key == "action":
                value = get_action_label(value)
            elif source_key == "changes":
                value = format_audit_changes(value)
            display_row[en_name if is_english() else zh_name] = value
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
        if reimbursed_filter in {"已报销", "true"} and row.get("reimbursed") is not True:
            continue
        if reimbursed_filter in {"未报销", "false"} and row.get("reimbursed") is not False:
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
    if response.status_code >= 400:
        try:
            payload = response.json()
        except ValueError:
            payload = None

        detail = payload.get("detail") if isinstance(payload, dict) else None
        if isinstance(detail, str):
            message = detail
        elif isinstance(detail, list):
            fragments: list[str] = []
            for item in detail:
                if isinstance(item, dict):
                    location = ".".join(str(part) for part in item.get("loc", []))
                    item_message = str(item.get("msg") or "")
                    fragments.append(f"{location}: {item_message}" if location else item_message)
                else:
                    fragments.append(str(item))
            message = "; ".join(fragment for fragment in fragments if fragment) or response.text
        else:
            message = response.text or f"{response.status_code} {response.reason}"

        if response.status_code == 401:
            clear_auth_state()
            raise requests.HTTPError(tr("登录已失效，请重新登录", "Login expired. Please sign in again."), response=response)
        raise requests.HTTPError(message, response=response)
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


def render_import_result(result: dict) -> None:
    summary_items = [
        (tr("新增资产", "Imported Assets"), result.get("imported_assets", 0)),
        (tr("更新资产", "Updated Assets"), result.get("updated_assets", 0)),
        (tr("新增采购记录", "Imported Stock"), result.get("imported_stock_records", 0)),
        (tr("新增日志", "Created Logs"), result.get("created_logs", 0)),
    ]
    metric_columns = st.columns(len(summary_items))
    for column, (label, value) in zip(metric_columns, summary_items):
        column.metric(label, value)

    warnings = result.get("warnings") or []
    if warnings:
        st.warning(tr("导入完成，但有以下提示：", "Import finished with warnings:"))
        for warning in warnings:
            st.write(f"- {warning}")


def parse_json_or_error(value: str) -> dict:
    try:
        parsed = json.loads(value or "{}")
    except json.JSONDecodeError as exc:
        raise ValueError(tr(f"JSON 格式无效: {exc}", f"Invalid JSON: {exc}")) from exc
    if not isinstance(parsed, dict):
        raise ValueError(tr("JSON 必须是对象。", "JSON must be an object."))
    return parsed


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
            tr("AssetFlow Desk 资产管理平台", "AssetFlow Desk"),
            tr("登录后即可在同一工作台中管理资产、库存、交接与离职流程。", "Manage assets, inventory, handovers, and offboarding in one place after signing in."),
            kicker=tr("欢迎回来", "Welcome Back"),
        )
        with st.form("login_form"):
            username = st.text_input(tr("用户名", "Username"), value="admin")
            password = st.text_input(tr("密码", "Password"), type="password")
            remember_login = st.checkbox(tr("记住登录状态", "Remember this session"), value=True)
            submitted = st.form_submit_button(tr("登录", "Sign In"))
            if submitted:
                try:
                    response = requests.post(
                        f"{API_BASE_URL}/auth/login",
                        json={"username": username, "password": password},
                        timeout=20,
                    )
                    result = handle_api_response(response)
                    save_auth_state(result["access_token"], result["user"], remember_login)
                    st.success(tr(f"欢迎回来，{result['user']['display_name']}", f"Welcome, {result['user']['display_name']}"))
                    st.rerun()
                except Exception as exc:
                    st.error(tr(f"登录失败: {exc}", f"Sign-in failed: {exc}"))

    with right_col:
        st.markdown(
            f"""
            <div class="info-card">
                <div class="page-kicker" style="color:#1d4ed8;opacity:1;">{tr('快速开始', 'Quick Start')}</div>
                <div style="font-size:1.15rem;font-weight:700;color:#0f172a;margin-bottom:.5rem;">{tr('登录前提示', 'Before You Sign In')}</div>
                <div style="color:#475569;line-height:1.8;">
                    • {tr('默认管理员用户名为', 'Default admin username is')} <b>admin</b><br/>
                    • {tr('支持本地记住登录状态', 'Persistent login is supported locally')}<br/>
                    • {tr('登录后可在侧边栏修改密码', 'You can change the password from the sidebar after login')}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def load_assets(status: str | None = None) -> list[dict]:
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
    value_cols[0].metric(tr("库存价值", "Stock Value"), f"¥ {summary['total_stock_value']:.2f}")
    value_cols[1].metric(tr("固定资产总值", "Fixed Asset Value"), f"¥ {summary['total_asset_value']:.2f}")

    chart_cols = st.columns(2)
    with chart_cols[0]:
        st.subheader(tr("按类别统计", "By Category"))
        render_horizontal_breakdown_chart(summary["category_breakdown"], tr("暂无分类数据", "No category data yet"))

    with chart_cols[1]:
        st.subheader(tr("按状态统计", "By Status"))
        render_horizontal_breakdown_chart(summary["status_breakdown"], tr("暂无状态数据", "No status data yet"))


def render_stock_management() -> None:
    render_page_header(
        tr("库存管理", "Stock Management"),
        tr("跟踪采购批次、供应商与库存价值，并保持采购与固定资产数据联动。", "Track purchase batches, suppliers, and inventory value while keeping stock and assets connected."),
        kicker=tr("库存", "Stock"),
    )
    create_tab, list_tab, unreimbursed_tab = st.tabs([
        tr("新增采购记录", "New Purchase"),
        tr("采购记录列表", "Purchase List"),
        tr("未报销列表", "Unreimbursed"),
    ])

    with create_tab:
        if not is_admin_user():
            render_read_only_notice()
        else:
            render_section_hint(
                tr(
                    "字段已对齐采购资产清单，可直接维护采购单编号、品牌、责任部门和报销状态。",
                    "Fields match the purchase workbook, including codes, brands, departments, and reimbursement status.",
                )
            )
            with st.form("create_stock_form", clear_on_submit=True):
                col1, col2, col3 = st.columns(3)
                stock_code = col1.text_input(tr("采购编码", "Purchase Code"))
                item_name = col2.text_input(tr("物品名称", "Item Name"))
                category = col3.text_input(tr("类别", "Category"), value=tr("电脑", "Computer"))
                col4, col5, col6 = st.columns(3)
                quantity = col4.number_input(tr("数量", "Quantity"), min_value=0, value=1, step=1)
                unit_cost = col5.number_input(tr("单价", "Unit Cost"), min_value=0.0, value=0.0, step=100.0)
                supplier = col6.text_input(tr("供应商", "Supplier"))
                col7, col8, col9 = st.columns(3)
                purchase_date = col7.date_input(tr("入库时间", "Purchase Date"), value=date.today())
                brand = col8.text_input(tr("品牌", "Brand"))
                asset_type = col9.text_input(tr("资产类型", "Asset Type"))
                description_doc = st.text_input(tr("配置型号信息", "Model / Configuration"))
                col10, col11, col12 = st.columns(3)
                fixed_asset_id = col10.text_input(tr("固定资产编号", "Fixed Asset ID"))
                finance_asset_id = col11.text_input(tr("财务资产编号", "Finance Asset ID"))
                asset_status = col12.text_input(tr("资产状态", "Asset Status"))
                col13, col14, col15 = st.columns(3)
                responsible_department = col13.text_input(tr("责任部门", "Department"))
                requester = col14.text_input(tr("采购申请人", "Requester"))
                purchaser = col15.text_input(tr("采购人员", "Purchaser"))
                col16, col17, col18 = st.columns(3)
                device_location = col16.text_input(tr("设备位置", "Device Location"))
                serial_number = col17.text_input(tr("设备序列号", "Serial Number"))
                asset_owner = col18.text_input(tr("资产领用人/负责人", "Owner"))
                reimbursed = st.checkbox(tr("是否报销", "Reimbursed"), value=False)
                remarks = st.text_area(tr("备注", "Remarks"))
                metadata_text = st.text_area(tr("扩展信息(JSON)", "Metadata (JSON)"), value="{}")
                submitted = st.form_submit_button(tr("保存采购记录", "Save Purchase Record"))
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
                            "description_doc": description_doc or None,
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
                        st.success(tr("采购记录已创建", "Purchase record created."))
                        st.rerun()
                    except Exception as exc:
                        st.error(tr(f"创建失败: {exc}", f"Create failed: {exc}"))

    with list_tab:
        try:
            stock_records = api_get("/stock")
            search_col, status_col = st.columns([2, 1])
            stock_keyword = search_col.text_input(
                tr("搜索采购记录", "Search purchases"),
                placeholder=tr("按采购单编号、资产名称、品牌、供应商搜索", "Search by code, item name, brand, or supplier"),
                key="stock_list_keyword",
            )
            reimbursed_options = ["all", "false", "true"]
            reimbursed_filter = status_col.selectbox(
                tr("报销筛选", "Reimbursement"),
                options=reimbursed_options,
                format_func=lambda value: {
                    "all": tr("全部", "All"),
                    "false": tr("未报销", "Unreimbursed"),
                    "true": tr("已报销", "Reimbursed"),
                }[value],
                key="stock_list_reimbursed_filter",
            )
            filtered_stock_records = filter_stock_rows(stock_records, stock_keyword, reimbursed_filter)
            paginated_stock_records = paginate_rows(filtered_stock_records, "stock_list")
            show_stock_table(paginated_stock_records, tr("暂无符合条件的采购记录", "No matching purchase records."))
            if filtered_stock_records and is_admin_user():
                stock_options = {
                    f"{item['stock_code']} | {item['item_name']} | {reimbursed_status_label(item.get('reimbursed'))}": item
                    for item in filtered_stock_records
                }
                selected_label = st.selectbox(
                    tr("选择采购记录", "Select purchase record"),
                    options=list(stock_options.keys()),
                    key="stock_status_select",
                )
                selected_stock = stock_options[selected_label]
                render_section_hint(
                    tr(
                        "可直接修改采购记录字段。若该采购记录已关联固定资产，数量不能低于已关联数量；修改采购编码会同步更新关联资产的采购单编号。",
                        "You can edit purchase records here. Quantity cannot drop below linked assets, and changing the purchase code updates linked assets.",
                    )
                )
                with st.form("stock_edit_form"):
                    col1, col2, col3 = st.columns(3)
                    stock_code = col1.text_input(tr("采购编码", "Purchase Code"), value=selected_stock.get("stock_code") or "")
                    item_name = col2.text_input(tr("物品名称", "Item Name"), value=selected_stock.get("item_name") or "")
                    category = col3.text_input(tr("类别", "Category"), value=selected_stock.get("category") or "")
                    col4, col5 = st.columns(2)
                    quantity = col4.number_input(
                        tr("数量", "Quantity"),
                        min_value=0,
                        value=int(selected_stock.get("quantity") or 0),
                        step=1,
                    )
                    unit_cost = col5.number_input(
                        tr("单价", "Unit Cost"),
                        min_value=0.0,
                        value=float(selected_stock.get("unit_cost") or 0.0),
                        step=100.0,
                    )
                    col7, col8, col9 = st.columns(3)
                    total_cost = col7.number_input(
                        tr("总价", "Total Cost"),
                        min_value=0.0,
                        value=float(selected_stock.get("total_cost") or 0.0),
                        step=100.0,
                    )
                    supplier = col8.text_input(tr("供应商", "Supplier"), value=selected_stock.get("supplier") or "")
                    purchase_date_text = col9.text_input(
                        tr("入库时间", "Purchase Date"),
                        value=str(selected_stock.get("purchase_date") or ""),
                        placeholder="YYYY-MM-DD",
                    )
                    col10, col11, col12 = st.columns(3)
                    brand = col10.text_input(tr("品牌", "Brand"), value=selected_stock.get("brand") or "")
                    asset_type = col11.text_input(tr("资产类型", "Asset Type"), value=selected_stock.get("asset_type") or "")
                    asset_status = col12.text_input(tr("资产状态", "Asset Status"), value=selected_stock.get("asset_status") or "")
                    description_doc = st.text_input(
                        tr("配置型号信息", "Model / Configuration"),
                        value=selected_stock.get("description_doc") or "",
                    )
                    col13, col14, col15 = st.columns(3)
                    fixed_asset_id = col13.text_input(tr("固定资产编号", "Fixed Asset ID"), value=selected_stock.get("fixed_asset_id") or "")
                    finance_asset_id = col14.text_input(tr("财务资产编号", "Finance Asset ID"), value=selected_stock.get("finance_asset_id") or "")
                    responsible_department = col15.text_input(
                        tr("责任部门", "Department"),
                        value=selected_stock.get("responsible_department") or "",
                    )
                    col16, col17, col18 = st.columns(3)
                    requester = col16.text_input(tr("采购申请人", "Requester"), value=selected_stock.get("requester") or "")
                    purchaser = col17.text_input(tr("采购人员", "Purchaser"), value=selected_stock.get("purchaser") or "")
                    asset_owner = col18.text_input(tr("资产领用人/负责人", "Owner"), value=selected_stock.get("asset_owner") or "")
                    col19, col20 = st.columns(2)
                    device_location = col19.text_input(
                        tr("设备位置", "Device Location"),
                        value=selected_stock.get("device_location") or "",
                    )
                    serial_number = col20.text_input(
                        tr("设备序列号", "Serial Number"),
                        value=selected_stock.get("serial_number") or "",
                    )
                    reimbursed = st.checkbox(tr("已报销", "Reimbursed"), value=bool(selected_stock.get("reimbursed")))
                    remarks = st.text_area(tr("备注", "Remarks"), value=selected_stock.get("remarks") or "")
                    metadata_text = st.text_area(
                        tr("扩展信息(JSON)", "Metadata (JSON)"),
                        value=json.dumps(selected_stock.get("metadata") or {}, ensure_ascii=False, indent=2),
                    )
                    submitted = st.form_submit_button(tr("保存采购记录修改", "Save purchase changes"))
                    if submitted:
                        try:
                            payload = {
                                "stock_code": stock_code,
                                "item_name": item_name,
                                "category": category,
                                "quantity": int(quantity),
                                "unit_cost": float(unit_cost),
                                "total_cost": float(total_cost),
                                "supplier": supplier or None,
                                "purchase_date": purchase_date_text or None,
                                "fixed_asset_id": fixed_asset_id or None,
                                "finance_asset_id": finance_asset_id or None,
                                "asset_type": asset_type or None,
                                "brand": brand or None,
                                "responsible_department": responsible_department or None,
                                "asset_status": asset_status or None,
                                "description_doc": description_doc or None,
                                "device_location": device_location or None,
                                "requester": requester or None,
                                "purchaser": purchaser or None,
                                "serial_number": serial_number or None,
                                "asset_owner": asset_owner or None,
                                "reimbursed": reimbursed,
                                "remarks": remarks or None,
                                "metadata": parse_json_or_error(metadata_text),
                            }
                            api_patch(f"/stock/{selected_stock['id']}", payload=payload)
                            st.success(tr("采购记录已更新", "Purchase record updated."))
                            st.rerun()
                        except ValueError as exc:
                            st.error(str(exc))
                        except Exception as exc:
                            st.error(tr(f"更新失败: {exc}", f"Update failed: {exc}"))
                st.markdown(f"#### {tr('采购记录审计日志', 'Purchase Audit Logs')}")
                try:
                    audit_logs = api_get(f"/stock/{selected_stock['id']}/audit-logs")
                    show_audit_log_table(audit_logs, tr("暂无审计日志", "No audit logs yet."))
                except Exception as exc:
                    st.error(tr(f"加载审计日志失败: {exc}", f"Failed to load audit logs: {exc}"))
            elif filtered_stock_records:
                render_read_only_notice(
                    tr(
                        "当前账号为普通用户，可查看采购记录，但不能修改报销状态。",
                        "This account can view purchase records but cannot change reimbursement status.",
                    )
                )
        except Exception as exc:
            st.error(tr(f"加载失败: {exc}", f"Load failed: {exc}"))

    with unreimbursed_tab:
        try:
            unreimbursed_records = [
                item for item in api_get("/stock", params={"reimbursed": "false"}) if item.get("reimbursed") is False
            ]
            show_stock_table(unreimbursed_records, tr("当前没有未报销采购记录", "No unreimbursed purchase records."))
            if unreimbursed_records and is_admin_user():
                record_options = {
                    f"{item['stock_code']} | {item['item_name']} | {tr('未报销', 'Unreimbursed')}": item
                    for item in unreimbursed_records
                }
                selected_label = st.selectbox(
                    tr("选择未报销采购记录", "Select unreimbursed record"),
                    options=list(record_options.keys()),
                    key="unreimbursed_select",
                )
                selected_record = record_options[selected_label]
                action_cols = st.columns(2)
                if action_cols[0].button(tr("标记为已报销", "Mark reimbursed"), use_container_width=True):
                    try:
                        api_patch(f"/stock/{selected_record['id']}", payload={"reimbursed": True})
                        st.success(tr("该采购记录已从未报销列表移除", "The record was removed from the unreimbursed list."))
                        st.rerun()
                    except Exception as exc:
                        st.error(tr(f"更新失败: {exc}", f"Update failed: {exc}"))
                if action_cols[1].button(tr("刷新未报销列表", "Refresh list"), use_container_width=True):
                    st.rerun()
            elif unreimbursed_records:
                render_read_only_notice(
                    tr("当前账号为普通用户，仅可查看未报销记录。", "This account can only view unreimbursed records.")
                )
        except Exception as exc:
            st.error(tr(f"加载未报销列表失败: {exc}", f"Failed to load unreimbursed records: {exc}"))


def render_asset_management() -> None:
    render_page_header(
        tr("固定资产管理", "Fixed Asset Management"),
        tr("维护设备档案、关联采购记录，并查看资产分布与使用情况。", "Maintain device records, link purchase entries, and review asset distribution."),
        kicker=tr("资产", "Assets"),
    )
    stock_records = api_get("/stock")
    stock_options = {f"{item['id']} | {item['stock_code']} | {item['item_name']}": item["id"] for item in stock_records}
    unlinked_label = tr("不关联", "No link")
    create_tab, list_tab = st.tabs([tr("新增固定资产", "New Asset"), tr("固定资产列表", "Asset List")])

    with create_tab:
        if not is_admin_user():
            render_read_only_notice()
        else:
            render_section_hint(
                tr(
                    "字段已对齐固定资产清单，可录入设备编号、领用日期、品牌型号和系统版本。",
                    "Fields match the fixed asset workbook, including device code, receive date, model, and system version.",
                )
            )
            with st.form("create_asset_form", clear_on_submit=True):
                col1, col2, col3 = st.columns(3)
                asset_id = col1.text_input(tr("资产编号", "Asset ID"))
                name = col2.text_input(tr("设备名称", "Device Name"))
                category = col3.text_input(tr("类别", "Category"), value=tr("主机", "Desktop"))
                col4, col5, col6 = st.columns(3)
                sn_code = col4.text_input(tr("SN 码", "SN"))
                ip_address = col5.text_input(tr("IP 地址", "IP Address"))
                purchase_price = col6.number_input(tr("采购价格", "Purchase Price"), min_value=0.0, value=0.0, step=100.0)
                col7, col8, col9 = st.columns(3)
                location = col7.text_input(tr("位置", "Location"))
                asset_status_options = ["在库", "使用中", "维修", "报废"]
                status = col8.selectbox(
                    tr("状态", "Status"),
                    asset_status_options,
                    format_func=status_label,
                )
                current_user = col9.text_input(tr("当前使用人", "Current User"))
                col10, col11, col12 = st.columns(3)
                device_code = col10.text_input(tr("设备编号", "Device Code"))
                receive_date = col11.date_input(tr("领用日期", "Receive Date"), value=date.today())
                purchase_code = col12.text_input(tr("采购单编号", "Purchase Code"))
                col13, col14 = st.columns(2)
                brand_model = col13.text_input(tr("品牌型号", "Brand / Model"))
                system_version = col14.text_input(tr("系统版本", "System Version"))
                configuration_details = st.text_area(tr("配置信息", "Configuration"))
                col15, col16 = st.columns(2)
                mobile_account = col15.text_input(tr("手机账户", "Mobile Account"))
                mobile_number = col16.text_input(tr("手机型号号码", "Mobile Number"))
                history_note = st.text_area(tr("旧-使用人/地点", "Previous user / location"))
                stock_label = st.selectbox(tr("关联采购记录", "Linked Purchase Record"), options=[unlinked_label] + list(stock_options.keys()))
                remarks = st.text_area(tr("备注", "Remarks"))
                metadata_text = st.text_area(tr("扩展信息(JSON)", "Metadata (JSON)"), value="{}")
                submitted = st.form_submit_button(tr("保存固定资产", "Save Asset"))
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
                            "stock_record_id": None if stock_label == unlinked_label else stock_options[stock_label],
                        }
                        api_post("/assets", payload=payload)
                        st.success(tr("固定资产已创建", "Asset created."))
                        st.rerun()
                    except Exception as exc:
                        st.error(tr(f"创建失败: {exc}", f"Create failed: {exc}"))

    with list_tab:
        try:
            assets = api_get("/assets")
            search_col, status_col, category_col = st.columns([2, 1, 1])
            asset_keyword = search_col.text_input(
                tr("搜索固定资产", "Search assets"),
                placeholder=tr("按资产编号、设备编号、品牌型号、使用人、采购单编号搜索", "Search by asset ID, device code, model, user, or purchase code"),
                key="asset_list_keyword",
            )
            status_options = ["全部"] + sorted({item.get("status") for item in assets if item.get("status")})
            category_options = ["全部"] + sorted({item.get("category") for item in assets if item.get("category")})
            status_filter = status_col.selectbox(
                tr("状态筛选", "Status"),
                options=status_options,
                format_func=lambda value: tr("全部", "All") if value == "全部" else status_label(value),
                key="asset_list_status_filter",
            )
            category_filter = category_col.selectbox(
                tr("类别筛选", "Category"),
                options=category_options,
                format_func=lambda value: tr("全部", "All") if value == "全部" else value,
                key="asset_list_category_filter",
            )
            filtered_assets = filter_asset_rows(assets, asset_keyword, status_filter, category_filter)
            paginated_assets = paginate_rows(filtered_assets, "asset_list")
            show_asset_table(paginated_assets, tr("暂无符合条件的固定资产", "No matching assets."))
            if filtered_assets and is_admin_user():
                asset_options = {
                    f"{item['asset_id']} | {item['name']} | {status_label(item.get('status'))}": item
                    for item in filtered_assets
                }
                selected_label = st.selectbox(
                    tr("选择固定资产", "Select asset"),
                    options=list(asset_options.keys()),
                    key="asset_edit_select",
                )
                selected_asset = asset_options[selected_label]
                render_section_hint(
                    tr(
                        "这里用于修改固定资产基础信息；领用、归还、维修、报废请继续使用“固定资产登记管理”。",
                        "Edit base asset information here. Use Asset Registry for checkout, return, repair, or scrap actions.",
                    )
                )
                stock_select_options = {unlinked_label: None} | stock_options
                current_stock_label = unlinked_label
                for label, stock_id in stock_options.items():
                    if stock_id == selected_asset.get("stock_record_id"):
                        current_stock_label = label
                        break

                with st.form("asset_edit_form"):
                    col1, col2, col3 = st.columns(3)
                    asset_name = col1.text_input(tr("设备名称", "Device Name"), value=selected_asset.get("name") or "")
                    category_value = col2.text_input(tr("类别", "Category"), value=selected_asset.get("category") or "")
                    sn_code = col3.text_input(tr("SN 码", "SN"), value=selected_asset.get("sn_code") or "")
                    col4, col5, col6 = st.columns(3)
                    device_code = col4.text_input(tr("设备编号", "Device Code"), value=selected_asset.get("device_code") or "")
                    ip_address = col5.text_input(tr("IP 地址", "IP Address"), value=selected_asset.get("ip_address") or "")
                    purchase_price = col6.number_input(
                        tr("采购价格", "Purchase Price"),
                        min_value=0.0,
                        value=float(selected_asset.get("purchase_price") or 0.0),
                        step=100.0,
                    )
                    col7, col8, col9 = st.columns(3)
                    location = col7.text_input(tr("位置", "Location"), value=selected_asset.get("location") or "")
                    purchase_code = col8.text_input(tr("采购单编号", "Purchase Code"), value=selected_asset.get("purchase_code") or "")
                    receive_date_text = col9.text_input(
                        tr("领用日期", "Receive Date"),
                        value=str(selected_asset.get("receive_date") or ""),
                        placeholder="YYYY-MM-DD",
                    )
                    col10, col11, col12 = st.columns(3)
                    brand_model = col10.text_input(tr("品牌型号", "Brand / Model"), value=selected_asset.get("brand_model") or "")
                    system_version = col11.text_input(tr("系统版本", "System Version"), value=selected_asset.get("system_version") or "")
                    stock_label = col12.selectbox(
                        tr("关联采购记录", "Linked Purchase Record"),
                        options=list(stock_select_options.keys()),
                        index=list(stock_select_options.keys()).index(current_stock_label),
                    )
                    configuration_details = st.text_area(
                        tr("配置信息", "Configuration"),
                        value=selected_asset.get("configuration_details") or "",
                    )
                    col13, col14 = st.columns(2)
                    mobile_account = col13.text_input(tr("手机账户", "Mobile Account"), value=selected_asset.get("mobile_account") or "")
                    mobile_number = col14.text_input(tr("手机型号号码", "Mobile Number"), value=selected_asset.get("mobile_number") or "")
                    history_note = st.text_area(
                        tr("旧-使用人/地点", "Previous user / location"),
                        value=selected_asset.get("history_note") or "",
                    )
                    remarks = st.text_area(tr("备注", "Remarks"), value=selected_asset.get("remarks") or "")
                    metadata_text = st.text_area(
                        tr("扩展信息(JSON)", "Metadata (JSON)"),
                        value=json.dumps(selected_asset.get("metadata") or {}, ensure_ascii=False, indent=2),
                    )
                    submitted = st.form_submit_button(tr("保存固定资产修改", "Save asset changes"))
                    if submitted:
                        try:
                            selected_stock_id = stock_select_options[stock_label]
                            payload = {
                                "name": asset_name,
                                "category": category_value,
                                "sn_code": sn_code or None,
                                "device_code": device_code or None,
                                "receive_date": receive_date_text or None,
                                "location": location or None,
                                "remarks": remarks or None,
                                "ip_address": ip_address or None,
                                "purchase_code": purchase_code or None,
                                "brand_model": brand_model or None,
                                "configuration_details": configuration_details or None,
                                "system_version": system_version or None,
                                "mobile_account": mobile_account or None,
                                "mobile_number": mobile_number or None,
                                "history_note": history_note or None,
                                "metadata": parse_json_or_error(metadata_text),
                                "purchase_price": float(purchase_price),
                                "stock_record_id": selected_stock_id,
                                "unlink_stock_record": selected_stock_id is None,
                            }
                            api_patch(f"/assets/{selected_asset['asset_id']}", payload=payload)
                            st.success(tr("固定资产已更新", "Asset updated."))
                            st.rerun()
                        except ValueError as exc:
                            st.error(str(exc))
                        except Exception as exc:
                            st.error(tr(f"更新失败: {exc}", f"Update failed: {exc}"))
                st.markdown(f"#### {tr('固定资产审计日志', 'Asset Audit Logs')}")
                try:
                    audit_logs = api_get(f"/assets/{selected_asset['asset_id']}/audit-logs")
                    show_audit_log_table(audit_logs, tr("暂无审计日志", "No audit logs yet."))
                except Exception as exc:
                    st.error(tr(f"加载审计日志失败: {exc}", f"Failed to load audit logs: {exc}"))
            elif filtered_assets:
                render_read_only_notice(
                    tr(
                        "当前账号为普通用户，可查看固定资产，但不能修改基础信息。",
                        "This account can view assets but cannot edit them.",
                    )
                )
        except Exception as exc:
            st.error(tr(f"加载失败: {exc}", f"Load failed: {exc}"))


def render_flow_management() -> None:
    render_page_header(
        tr("固定资产登记管理", "Asset Registry"),
        tr("在同一个工作台中完成登记、领取、归还、离职归还、交接、维修、报废与流转记录查看。", "Handle registration, checkout, return, offboarding return, reassignment, repair, scrap, and lifecycle logs in one workspace."),
        kicker=tr("资产流转", "Asset Workflow"),
    )
    render_section_hint(tr("在一个工作台中管理单个资产的全生命周期。每次操作都会写入流转记录，并支持填写备注。", "Manage one asset through its full lifecycle. Every action writes a log entry and supports additional notes."))
    assets = load_assets()
    if not assets:
        st.info(tr("请先新增固定资产。", "Create a fixed asset first."))
        return

    search_col, select_col = st.columns([1.4, 1.8])
    asset_keyword = search_col.text_input(
        tr("搜索资产", "Search assets"),
        placeholder=tr("可按资产编号、设备名称、设备编号、品牌型号、使用人或采购单编号搜索", "Search by asset ID, device name, device code, model, user, or purchase code"),
        key="workflow_asset_keyword",
    )
    filtered_assets = [
        item
        for item in assets
        if matches_keyword(item, ["asset_id", "name", "device_code", "brand_model", "user", "purchase_code", "sn_code"], asset_keyword)
    ]
    if not filtered_assets:
        st.info(tr("没有符合条件的固定资产，请调整筛选条件。", "No matching fixed assets. Please adjust your filters."))
        return

    asset_options = {
        f"{item['asset_id']} | {item['name']} | {status_label(item['status'])} | {item.get('user') or tr('未分配', 'Unassigned')}": item["asset_id"]
        for item in filtered_assets
    }
    selected_label = select_col.selectbox(tr("选择资产", "Select Asset"), options=list(asset_options.keys()), key="workflow_asset_select")
    asset_id = asset_options[selected_label]
    selected_asset = next((item for item in filtered_assets if item["asset_id"] == asset_id), None)
    if selected_asset is None:
        st.error(tr("未找到所选资产。", "Selected asset was not found."))
        return

    info_cols = st.columns(5)
    info_cols[0].metric(tr("资产编号", "Asset ID"), selected_asset["asset_id"])
    info_cols[1].metric(tr("状态", "Status"), status_label(selected_asset["status"]))
    info_cols[2].metric(tr("当前使用人", "Current User"), selected_asset.get("user") or tr("未分配", "Unassigned"))
    info_cols[3].metric(tr("位置", "Location"), selected_asset.get("location") or tr("未设置", "Unset"))
    info_cols[4].metric(tr("类别", "Category"), selected_asset.get("category") or tr("未设置", "Unset"))

    asset_tab, checkout_tab, return_tab, repair_tab, scrap_tab, offboarding_tab, logs_tab = st.tabs(
        [
            tr("资产信息", "Asset Info"),
            tr("领取", "Checkout"),
            tr("归还", "Return"),
            tr("维修", "Repair"),
            tr("报废", "Scrap"),
            tr("离职归还 / 交接", "Offboarding / Reassign"),
            tr("流转记录", "Lifecycle Logs"),
        ]
    )

    with asset_tab:
        st.subheader(tr("资产登记信息", "Asset Information"))
        show_asset_workbench_table(selected_asset)

    with checkout_tab:
        st.subheader(tr("资产领取", "Checkout"))
        if not is_admin_user():
            render_read_only_notice(
                tr(
                    "当前账号为普通用户，仅可查看资产信息与流转记录，不能办理领取。",
                    "This account can view asset details and logs but cannot check out assets.",
                )
            )
        else:
            with st.form("checkout_form"):
                user = st.text_input(tr("领用人", "User"))
                operator = st.text_input(tr("管理员", "Operator"), value=current_operator(), key="checkout_operator")
                location = st.text_input(tr("领用地点", "Location"))
                note = st.text_area(tr("备注", "Remarks"), key="checkout_note")
                submitted = st.form_submit_button(tr("确认领取", "Confirm checkout"))
                if submitted:
                    try:
                        api_post(
                            f"/assets/{asset_id}/checkout",
                            payload={"user": user, "operator": operator, "location": location or None, "note": note or None},
                        )
                        st.success(tr("领取成功", "Checked out successfully."))
                        st.rerun()
                    except Exception as exc:
                        st.error(tr(f"领取失败: {exc}", f"Checkout failed: {exc}"))

    with return_tab:
        st.subheader(tr("资产归还", "Return"))
        if not is_admin_user():
            render_read_only_notice(
                tr(
                    "当前账号为普通用户，仅可查看资产信息与流转记录，不能办理归还。",
                    "This account can view asset details and logs but cannot return assets.",
                )
            )
        else:
            with st.form("return_form"):
                operator = st.text_input(tr("管理员", "Operator"), value=current_operator(), key="return_operator")
                location = st.text_input(tr("归还地点", "Return Location"))
                note = st.text_area(tr("备注", "Remarks"), key="return_note")
                submitted = st.form_submit_button(tr("确认归还", "Confirm return"))
                if submitted:
                    try:
                        api_post(
                            f"/assets/{asset_id}/return",
                            payload={"operator": operator, "location": location or None, "note": note or None},
                        )
                        st.success(tr("归还成功", "Returned successfully."))
                        st.rerun()
                    except Exception as exc:
                        st.error(tr(f"归还失败: {exc}", f"Return failed: {exc}"))

    with repair_tab:
        st.subheader(tr("资产维修", "Repair"))
        if not is_admin_user():
            render_read_only_notice(
                tr(
                    "当前账号为普通用户，仅可查看资产信息与流转记录，不能办理维修。",
                    "This account can view asset details and logs but cannot move assets into repair.",
                )
            )
        else:
            with st.form("repair_form"):
                operator = st.text_input(tr("管理员", "Operator"), value=current_operator(), key="repair_operator")
                note = st.text_area(tr("备注", "Remarks"), key="repair_note")
                submitted = st.form_submit_button(tr("转入维修", "Move to repair"))
                if submitted:
                    try:
                        api_post(f"/assets/{asset_id}/repair", payload={"operator": operator, "note": note or None})
                        st.success(tr("已转入维修", "Moved to repair."))
                        st.rerun()
                    except Exception as exc:
                        st.error(tr(f"操作失败: {exc}", f"Action failed: {exc}"))

    with scrap_tab:
        st.subheader(tr("资产报废", "Scrap"))
        if not is_admin_user():
            render_read_only_notice(
                tr(
                    "当前账号为普通用户，仅可查看资产信息与流转记录，不能办理报废。",
                    "This account can view asset details and logs but cannot scrap assets.",
                )
            )
        else:
            with st.form("scrap_form"):
                operator = st.text_input(tr("管理员", "Operator"), value=current_operator(), key="scrap_operator")
                note = st.text_area(tr("备注", "Remarks"), key="scrap_note")
                submitted = st.form_submit_button(tr("确认报废", "Confirm scrap"))
                if submitted:
                    try:
                        api_post(f"/assets/{asset_id}/scrap", payload={"operator": operator, "note": note or None})
                        st.success(tr("资产已报废", "Asset scrapped."))
                        st.rerun()
                    except Exception as exc:
                        st.error(tr(f"操作失败: {exc}", f"Action failed: {exc}"))

    with offboarding_tab:
        st.subheader(tr("离职归还/交接", "Offboarding / Reassign"))
        employees = load_employees()
        offboarding_employees = [item for item in employees if item.get("status") in {"离职处理中", "已离职"}]
        if offboarding_employees:
            st.markdown(f"**{tr('离职相关人员总览', 'Offboarding Overview')}**")
            show_employee_table(offboarding_employees, "")
        else:
            st.info(tr("当前没有离职处理中或已离职的人员", "There are no offboarding employees right now."))

        if not employees:
            st.info(tr("暂无人员数据", "No employee data yet."))
        else:
            employee_search_col, employee_select_col = st.columns([1.2, 1.8])
            employee_keyword = employee_search_col.text_input(
                tr("搜索人员", "Search employees"),
                placeholder=tr("按姓名、部门、状态搜索", "Search by name, department, or status"),
                key="workflow_employee_keyword",
            )
            filtered_employees = [
                item for item in employees if matches_keyword(item, ["name", "department", "status"], employee_keyword)
            ]
            if not filtered_employees:
                st.info(tr("没有匹配的人员，请调整搜索条件", "No matching employees. Please adjust the filters."))
            else:
                employee_options = {
                    f"{item['id']} | {item['name']} | {status_label(item['status'])} | {tr('资产', 'Assets')} {item.get('current_asset_count', 0)}": item["id"]
                    for item in filtered_employees
                }
                employee_label = employee_select_col.selectbox(
                    tr("选择人员", "Select employee"),
                    options=list(employee_options.keys()),
                    key="workflow_employee_select",
                )
                employee_id = employee_options[employee_label]
                selected_employee = next((item for item in filtered_employees if item["id"] == employee_id), None)

                if selected_employee:
                    employee_info_cols = st.columns(4)
                    employee_info_cols[0].metric(tr("人员姓名", "Name"), selected_employee.get("name") or "")
                    employee_info_cols[1].metric(tr("部门", "Department"), selected_employee.get("department") or tr("未设置", "Unset"))
                    employee_info_cols[2].metric(tr("当前状态", "Status"), status_label(selected_employee.get("status") or ""))
                    employee_info_cols[3].metric(tr("名下资产数量", "Asset Count"), selected_employee.get("current_asset_count") or 0)

                employee_assets = api_get(f"/employees/{employee_id}/assets") if selected_employee else []
                st.markdown(f"**{tr('名下固定资产', 'Assigned Assets')}**")
                show_asset_table(employee_assets, tr("该人员当前没有关联固定资产", "This employee has no linked assets."))

                employee_action_tabs = st.tabs(
                    [
                        tr("标记离职", "Mark Offboarding"),
                        tr("离职统一归还", "Batch Return"),
                        tr("离职统一交接", "Batch Reassign"),
                    ]
                )

                with employee_action_tabs[0]:
                    if not is_admin_user():
                        render_read_only_notice(
                            tr(
                                "当前账号为普通用户，仅可查看离职交接信息，不能办理离职。",
                                "This account can view offboarding details but cannot update employee status.",
                            )
                        )
                    else:
                        with st.form("offboard_form"):
                            operator = st.text_input(tr("管理员", "Operator"), value=current_operator(), key="offboard_operator")
                            leave_date = st.date_input(tr("离职日期", "Leave Date"), value=date.today())
                            employee_status_options = ["离职处理中", "已离职"]
                            status = st.selectbox(
                                tr("人员状态", "Employee Status"),
                                employee_status_options,
                                format_func=status_label,
                            )
                            note = st.text_area(tr("备注", "Remarks"), key="offboard_note")
                            submitted = st.form_submit_button(tr("确认标记离职", "Confirm offboarding"))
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
                                    st.success(tr("人员状态已更新", "Employee status updated."))
                                    st.rerun()
                                except Exception as exc:
                                    st.error(tr(f"更新失败: {exc}", f"Update failed: {exc}"))

                with employee_action_tabs[1]:
                    if not is_admin_user():
                        render_read_only_notice(
                            tr(
                                "当前账号为普通用户，仅可查看离职交接信息，不能统一归还。",
                                "This account can view offboarding details but cannot batch-return assets.",
                            )
                        )
                    else:
                        with st.form("batch_return_form"):
                            operator = st.text_input(tr("管理员", "Operator"), value=current_operator(), key="batch_return_operator")
                            note = st.text_area(tr("备注", "Remarks"), key="batch_return_note")
                            submitted = st.form_submit_button(tr("确认统一归还", "Confirm batch return"))
                            if submitted:
                                try:
                                    api_post(
                                        f"/employees/{employee_id}/batch-return",
                                        payload={"operator": operator, "note": note or None},
                                    )
                                    st.success(tr("该人员名下资产已统一归还", "All assets for this employee were returned."))
                                    st.rerun()
                                except Exception as exc:
                                    st.error(tr(f"操作失败: {exc}", f"Action failed: {exc}"))

                with employee_action_tabs[2]:
                    if not is_admin_user():
                        render_read_only_notice(
                            tr(
                                "当前账号为普通用户，仅可查看离职交接信息，不能统一交接。",
                                "This account can view offboarding details but cannot batch-reassign assets.",
                            )
                        )
                    else:
                        with st.form("batch_reassign_form"):
                            new_user = st.text_input(tr("新领用人", "New User"))
                            operator = st.text_input(tr("管理员", "Operator"), value=current_operator(), key="batch_reassign_operator")
                            location = st.text_input(tr("新地点", "New Location"))
                            note = st.text_area(tr("备注", "Remarks"), key="batch_reassign_note")
                            submitted = st.form_submit_button(tr("确认统一交接", "Confirm batch reassign"))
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
                                    st.success(tr("该人员名下资产已统一交接", "All assets for this employee were reassigned."))
                                    st.rerun()
                                except Exception as exc:
                                    st.error(tr(f"操作失败: {exc}", f"Action failed: {exc}"))

    with logs_tab:
        st.subheader(tr("流转记录", "Lifecycle Logs"))
        try:
            logs = api_get(f"/assets/{asset_id}/logs")
            show_flow_log_table(logs, tr("暂无流转记录", "No lifecycle logs yet."))
        except Exception as exc:
            st.error(tr(f"加载流转记录失败: {exc}", f"Failed to load lifecycle logs: {exc}"))


def render_employee_management() -> None:
    render_page_header(
        tr("人员离职与资产提醒", "Employee Offboarding"),
        tr("集中处理人员资料、名下资产和离职交接动作。", "Manage employee records, assigned assets, and offboarding actions."),
        kicker="Employees",
    )

    create_tab, manage_tab = st.tabs([tr("新增人员", "New Employee"), tr("资产与离职处理", "Assets & Offboarding")])

    with create_tab:
        if not is_admin_user():
            render_read_only_notice(
                tr(
                    "当前账号为普通用户，仅可查看人员和资产信息，不能新增人员。",
                    "This account can view employee and asset data but cannot create employees.",
                )
            )
        else:
            with st.form("create_employee_form", clear_on_submit=True):
                col1, col2 = st.columns(2)
                name = col1.text_input(tr("姓名", "Name"))
                department = col2.text_input(tr("部门", "Department"))
                note = st.text_area(tr("备注", "Remarks"))
                submitted = st.form_submit_button(tr("保存人员", "Save Employee"))
                if submitted:
                    try:
                        api_post("/employees", payload={"name": name, "department": department or None, "note": note or None})
                        st.success(tr("人员已创建", "Employee created."))
                        st.rerun()
                    except Exception as exc:
                        st.error(tr(f"创建失败: {exc}", f"Create failed: {exc}"))

    employees = load_employees()
    if not employees:
        st.info(tr("暂无人员数据", "No employee data yet."))
        return

    with manage_tab:
        show_employee_table(employees, tr("暂无人员数据", "No employee data yet."))

        employee_options = {
            f"{item['id']} | {item['name']} | {status_label(item['status'])}": item["id"] for item in employees
        }
        selected_label = st.selectbox(tr("选择人员", "Select employee"), options=list(employee_options.keys()))
        employee_id = employee_options[selected_label]

        assets = api_get(f"/employees/{employee_id}/assets")
        st.subheader(tr("名下资产", "Assigned Assets"))
        show_asset_table(assets, tr("该人员当前没有资产", "This employee has no assigned assets."))

        offboard_tab, return_tab, reassign_tab = st.tabs(
            [tr("标记离职", "Mark Offboarding"), tr("统一归还", "Batch Return"), tr("统一转交", "Batch Reassign")]
        )
        with offboard_tab:
            if not is_admin_user():
                render_read_only_notice(
                    tr(
                        "当前账号为普通用户，仅可查看人员状态，不能办理离职处理。",
                        "This account can view employee status but cannot update offboarding state.",
                    )
                )
            else:
                with st.form("offboard_form"):
                    operator = st.text_input(tr("管理员", "Operator"), value=current_operator(), key="offboard_operator")
                    leave_date = st.date_input(tr("离职日期", "Leave Date"), value=date.today())
                    status = st.selectbox(
                        tr("人员状态", "Employee Status"),
                        ["离职处理中", "已离职"],
                        format_func=status_label,
                    )
                    note = st.text_area(tr("备注", "Remarks"), key="offboard_note")
                    submitted = st.form_submit_button(tr("更新状态", "Update status"))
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
                            st.success(tr("状态已更新", "Status updated."))
                            st.rerun()
                        except Exception as exc:
                            st.error(tr(f"更新失败: {exc}", f"Update failed: {exc}"))

        with return_tab:
            if not is_admin_user():
                render_read_only_notice(
                    tr(
                        "当前账号为普通用户，仅可查看该人员资产，不能统一归还。",
                        "This account can view the employee's assets but cannot batch-return them.",
                    )
                )
            else:
                with st.form("batch_return_form"):
                    operator = st.text_input(tr("管理员", "Operator"), value=current_operator(), key="batch_return_operator")
                    note = st.text_area(tr("备注", "Remarks"), key="batch_return_note")
                    submitted = st.form_submit_button(tr("归还该人员全部资产", "Return all assets"))
                    if submitted:
                        try:
                            api_post(
                                f"/employees/{employee_id}/batch-return",
                                payload={"operator": operator, "note": note or None},
                            )
                            st.success(tr("已统一归还", "Assets returned."))
                            st.rerun()
                        except Exception as exc:
                            st.error(tr(f"操作失败: {exc}", f"Action failed: {exc}"))

        with reassign_tab:
            if not is_admin_user():
                render_read_only_notice(
                    tr(
                        "当前账号为普通用户，仅可查看该人员资产，不能统一转交。",
                        "This account can view the employee's assets but cannot batch-reassign them.",
                    )
                )
            else:
                with st.form("batch_reassign_form"):
                    new_user = st.text_input(tr("新领用人", "New User"))
                    operator = st.text_input(tr("管理员", "Operator"), value=current_operator(), key="batch_reassign_operator")
                    location = st.text_input(tr("新地点", "New Location"))
                    note = st.text_area(tr("备注", "Remarks"), key="batch_reassign_note")
                    submitted = st.form_submit_button(tr("转交该人员全部资产", "Reassign all assets"))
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
                            st.success(tr("已统一转交", "Assets reassigned."))
                            st.rerun()
                        except Exception as exc:
                            st.error(tr(f"操作失败: {exc}", f"Action failed: {exc}"))


def render_import_page() -> None:
    render_page_header(
        tr("Excel 数据导入导出", "Excel Import / Export"),
        tr("采购记录与固定资产使用独立的导入导出通道。", "Purchase records and fixed assets now use two separate import and export channels."),
        kicker=tr("导入导出", "Import / Export"),
    )
    operator = st.text_input(tr("导入操作人", "Import operator"), value=current_operator(), disabled=not is_admin_user())
    stock_tab, asset_tab = st.tabs([tr("采购记录", "Purchase Records"), tr("固定资产", "Fixed Assets")])

    with stock_tab:
        render_section_hint(
            tr(
                "对应文件：采购资产清单.xlsx；导入到库存采购表。",
                "Expected workbook: purchase stock list. Data is imported into stock records.",
            )
        )
        if not is_admin_user():
            render_read_only_notice(
                tr(
                    "当前账号为普通用户，仅可导出数据，不能导入采购资产清单。",
                    "This account can export data but cannot import purchase workbooks.",
                )
            )
        uploaded_stock_file = st.file_uploader(
            tr("上传采购资产清单", "Upload purchase workbook"),
            type=["xlsx"],
            key="stock_import_file",
            disabled=not is_admin_user(),
        )
        action_cols = st.columns([1, 1.2])
        if action_cols[0].button(tr("导入采购资产清单", "Import purchase workbook"), use_container_width=True, disabled=not is_admin_user()):
            if uploaded_stock_file is None:
                st.warning(tr("请先选择采购资产清单文件", "Please choose a purchase workbook first."))
            else:
                try:
                    response = api_post(
                        "/stock/import",
                        files={"file": (uploaded_stock_file.name, uploaded_stock_file.getvalue(), uploaded_stock_file.type)},
                        data={"operator": operator},
                    )
                    st.success(tr("采购资产清单导入完成", "Purchase workbook imported."))
                    render_import_result(response)
                except Exception as exc:
                    st.error(tr(f"导入失败: {exc}", f"Import failed: {exc}"))
        try:
            stock_export = api_get_bytes("/stock/export")
            action_cols[1].download_button(
                tr("导出采购资产清单", "Export purchase workbook"),
                data=stock_export,
                file_name="purchase_stock_records.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
            )
        except Exception as exc:
            st.error(tr(f"导出准备失败: {exc}", f"Export failed to prepare: {exc}"))

    with asset_tab:
        render_section_hint(
            tr(
                "对应文件：it固定资产清单.xlsx；导入到固定资产表。",
                "Expected workbook: fixed asset list. Data is imported into asset records.",
            )
        )
        if not is_admin_user():
            render_read_only_notice(
                tr(
                    "当前账号为普通用户，仅可导出数据，不能导入固定资产清单。",
                    "This account can export data but cannot import fixed asset workbooks.",
                )
            )
        uploaded_asset_file = st.file_uploader(
            tr("上传固定资产清单", "Upload asset workbook"),
            type=["xlsx"],
            key="asset_import_file",
            disabled=not is_admin_user(),
        )
        action_cols = st.columns([1, 1.2])
        if action_cols[0].button(tr("导入固定资产清单", "Import asset workbook"), use_container_width=True, disabled=not is_admin_user()):
            if uploaded_asset_file is None:
                st.warning(tr("请先选择固定资产清单文件", "Please choose an asset workbook first."))
            else:
                try:
                    response = api_post(
                        "/assets/import",
                        files={"file": (uploaded_asset_file.name, uploaded_asset_file.getvalue(), uploaded_asset_file.type)},
                        data={"operator": operator},
                    )
                    st.success(tr("固定资产清单导入完成", "Asset workbook imported."))
                    render_import_result(response)
                except Exception as exc:
                    st.error(tr(f"导入失败: {exc}", f"Import failed: {exc}"))
        try:
            asset_export = api_get_bytes("/assets/export")
            action_cols[1].download_button(
                tr("导出固定资产清单", "Export asset workbook"),
                data=asset_export,
                file_name="fixed_assets.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
            )
        except Exception as exc:
            st.error(tr(f"导出准备失败: {exc}", f"Export failed to prepare: {exc}"))


def render_admin_management() -> None:
    if not is_admin_user():
        render_page_header(
            tr("账号管理", "Account Management"),
            tr("当前账号仅可查看业务数据，无法进入账号管理。", "This account can only view business data and cannot access account management."),
            kicker=tr("账号", "Accounts"),
        )
        render_read_only_notice(tr("普通用户无权访问账号管理。", "View-only users cannot access account management."))
        return

    render_page_header(
        tr("账号管理", "Account Management"),
        tr("查看现有账号、新增账号，并管理角色与启用状态。", "Review accounts, create new ones, and manage roles or activation status."),
        kicker=tr("账号", "Accounts"),
    )

    try:
        admin_users = api_get("/auth/admin-users")
    except Exception as exc:
        st.error(tr(f"加载账号管理数据失败: {exc}", f"Failed to load accounts: {exc}"))
        return

    overview_cols = st.columns(4)
    overview_cols[0].metric(tr("账号数", "Accounts"), len(admin_users))
    overview_cols[1].metric(tr("管理员", "Admins"), sum(1 for user in admin_users if user.get("role") == "admin"))
    overview_cols[2].metric(tr("普通用户", "Viewers"), sum(1 for user in admin_users if user.get("role") == "viewer"))
    overview_cols[3].metric(tr("已启用", "Active"), sum(1 for user in admin_users if user.get("is_active")))

    create_tab, manage_tab = st.tabs([tr("新增账号", "Create Account"), tr("管理账号", "Manage Accounts")])

    with create_tab:
        render_section_hint(
            tr(
                "可新增管理员或普通用户；普通用户登录后只能查看，不能新增、修改或导入业务数据。",
                "You can create admins or viewers. Viewers can only read data.",
            )
        )
        with st.form("create_admin_user_form", clear_on_submit=True):
            col1, col2 = st.columns(2)
            username = col1.text_input(tr("用户名", "Username"))
            display_name = col2.text_input(tr("显示名称", "Display Name"))
            col3, col4, col5 = st.columns([2, 1, 1])
            password = col3.text_input(tr("初始密码", "Initial Password"), type="password")
            role = col4.selectbox(
                tr("账号角色", "Role"),
                options=["admin", "viewer"],
                format_func=role_label,
            )
            is_active = col5.checkbox(tr("创建后启用", "Active"), value=True)
            submitted = st.form_submit_button(tr("创建账号", "Create account"))
            if submitted:
                try:
                    api_post(
                        "/auth/admin-users",
                        payload={
                            "username": username,
                            "display_name": display_name or username,
                            "password": password,
                            "role": role,
                            "is_active": is_active,
                        },
                    )
                    st.success(tr("账号已创建", "Account created."))
                    st.rerun()
                except Exception as exc:
                    st.error(tr(f"创建失败: {exc}", f"Create failed: {exc}"))

    with manage_tab:
        display_users = [
            {
                **item,
                "role": role_label(item.get("role") or "viewer"),
            }
            for item in admin_users
        ]
        show_table(display_users, tr("暂无账号", "No accounts yet"))
        if not admin_users:
            return

        current_username = (st.session_state.get("current_user") or {}).get("username")
        admin_options = {
            f"{item['id']} | {item['display_name']} | {role_label(item.get('role'))} | {tr('已启用', 'Active') if item['is_active'] else tr('停用', 'Disabled')}": item
            for item in admin_users
        }
        selected_label = st.selectbox(tr("选择账号", "Select account"), options=list(admin_options.keys()))
        selected_user = admin_options[selected_label]

        with st.form("update_admin_user_form"):
            display_name = st.text_input(tr("显示名称", "Display Name"), value=selected_user["display_name"])
            role = st.selectbox(
                tr("账号角色", "Role"),
                options=["admin", "viewer"],
                index=0 if selected_user.get("role") == "admin" else 1,
                format_func=role_label,
            )
            is_active = st.checkbox(tr("启用账号", "Active"), value=bool(selected_user["is_active"]))
            submitted = st.form_submit_button(tr("保存设置", "Save settings"))
            if submitted:
                try:
                    api_patch(
                        f"/auth/admin-users/{selected_user['id']}",
                        payload={
                            "display_name": display_name,
                            "role": role,
                            "is_active": is_active,
                        },
                    )
                    st.success(tr("账号设置已更新", "Account updated."))
                    st.rerun()
                except Exception as exc:
                    st.error(tr(f"更新失败: {exc}", f"Update failed: {exc}"))

        if selected_user["username"] == current_username:
            st.info(
                tr(
                    "当前登录账号不能在这里停用自己；如需改密码，请使用侧边栏的“修改密码”。",
                    "You cannot disable the current account here. Use the sidebar to change its password.",
                )
            )


def main() -> None:
    inject_global_styles()
    render_language_switcher()
    st.sidebar.markdown(
        f"""
        <div class="brand-card">
            <div class="page-kicker">{SYSTEM_NAME}</div>
            <div style="font-size:1.2rem;font-weight:700;margin-bottom:.35rem;">{tr('资产运营工作台', 'Asset Operations Console')}</div>
            <div style="font-size:.88rem;line-height:1.6;opacity:.92;">{tr('在同一个工作台中管理库存、固定资产、领取流转和离职交接。', 'Manage stock, fixed assets, checkout flows, and offboarding in one place.')}</div>
            <div class="pill-row"><span class="pill">{tr('语言', 'Language')}: {'English' if is_english() else '中文'}</span><span class="pill">API {API_BASE_URL}</span></div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    try:
        api_get("/health", with_auth=False)
    except Exception as exc:
        st.error(tr(f"后端服务不可用: {exc}", f"Backend unavailable: {exc}"))
        st.stop()

    if not restore_login():
        render_login_page()
        st.stop()

    current_user = current_user_info()
    st.sidebar.success(
        tr(
            f"已登录：{current_user.get('display_name', DEFAULT_OPERATOR)}（{current_user_role_label()}）",
            f"Signed in: {current_user.get('display_name', DEFAULT_OPERATOR)} ({current_user_role_label()})",
        )
    )

    with st.sidebar.expander(tr("修改密码", "Change Password")):
        with st.form("change_password_form"):
            current_password = st.text_input(tr("当前密码", "Current password"), type="password")
            new_password = st.text_input(tr("新密码", "New password"), type="password")
            confirm_password = st.text_input(tr("确认新密码", "Confirm new password"), type="password")
            submitted = st.form_submit_button(tr("更新密码", "Update Password"))
            if submitted:
                if new_password != confirm_password:
                    st.error(tr("两次输入的新密码不一致。", "The two new passwords do not match."))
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
                        st.success(tr("密码已更新。", "Password updated."))
                        st.rerun()
                    except Exception as exc:
                        st.error(tr(f"更新失败: {exc}", f"Update failed: {exc}"))

    if st.sidebar.button(tr("退出登录", "Sign Out"), use_container_width=True):
        clear_auth_state()
        st.rerun()

    page_keys = ["home", "stock", "assets", "workflow", "import"]
    if is_admin_user():
        page_keys.append("accounts")

    page = st.sidebar.radio(
        tr("导航", "Navigation"),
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


if __name__ == "__main__":
    main()
