from __future__ import annotations

import io
import sys
from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    db_path = tmp_path / "test.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path.as_posix()}")
    monkeypatch.setenv("IT_ASSET_ADMIN_USERNAME", "admin")
    monkeypatch.setenv("IT_ASSET_ADMIN_PASSWORD", "admin")

    for module_name in [name for name in list(sys.modules) if name == "backend" or name.startswith("backend.")]:
        sys.modules.pop(module_name, None)

    from backend.app.main import app

    with TestClient(app) as test_client:
        yield test_client


def login_headers(client: TestClient, username: str = "admin", password: str = "admin") -> dict[str, str]:
    response = client.post("/api/auth/login", json={"username": username, "password": password})
    assert response.status_code == 200
    access_token = response.json()["access_token"]
    return {"Authorization": f"Bearer {access_token}"}


def test_asset_lifecycle_and_offboarding_flow(client: TestClient) -> None:
    in_stock = "在库"
    in_use = "使用中"
    headers = login_headers(client)

    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

    response = client.get("/api/dashboard/summary")
    assert response.status_code == 401

    response = client.post(
        "/api/stock",
        headers=headers,
        json={
            "stock_code": "PO-001",
            "item_name": "ThinkPad X1",
            "category": "laptop",
            "quantity": 3,
            "unit_cost": 8000,
            "supplier": "Lenovo",
            "metadata": {"po_no": "PO-001"},
        },
    )
    assert response.status_code == 200
    stock = response.json()
    assert stock["available_quantity"] == 3

    response = client.post(
        "/api/assets",
        headers=headers,
        json={
            "asset_id": "IT-0001",
            "name": "ThinkPad X1 Carbon",
            "category": "laptop",
            "status": in_stock,
            "sn_code": "SN-001",
            "purchase_price": 8000,
            "stock_record_id": stock["id"],
            "metadata": {"os": "Windows 11"},
        },
    )
    assert response.status_code == 200
    asset = response.json()
    assert asset["status"] == in_stock

    response = client.post(
        "/api/assets/IT-0001/checkout",
        headers=headers,
        json={"user": "user_a", "operator": "admin_a", "location": "Shanghai"},
    )
    assert response.status_code == 200
    asset = response.json()
    assert asset["status"] == in_use
    assert asset["user"] == "user_a"
    assert "领用" in asset["remarks"]

    response = client.post(
        "/api/assets/IT-0001/return",
        headers=headers,
        json={"operator": "admin_a", "location": "warehouse"},
    )
    assert response.status_code == 200
    asset = response.json()
    assert asset["status"] == in_stock
    assert asset["user"] is None

    response = client.post(
        "/api/assets/IT-0001/repair",
        headers=headers,
        json={"operator": "admin_a", "note": "screen check"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "维修"

    response = client.post(
        "/api/assets/IT-0001/scrap",
        headers=headers,
        json={"operator": "admin_a", "note": "irreparable"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "报废"

    response = client.post("/api/employees", headers=headers, json={"name": "user_b", "department": "finance"})
    assert response.status_code == 200
    employee = response.json()

    response = client.post(
        "/api/assets",
        headers=headers,
        json={
            "asset_id": "IT-0002",
            "name": "iPhone 15",
            "category": "phone",
            "status": in_use,
            "user": "user_b",
            "sn_code": "SN-002",
            "purchase_price": 6000,
            "metadata": {"account": "user_b@corp"},
        },
    )
    assert response.status_code == 200
    assert response.json()["user"] == "user_b"

    response = client.post(
        f"/api/employees/{employee['id']}/offboard",
        headers=headers,
        json={"operator": "admin_b", "status": "离职处理中", "note": "prepare offboarding"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "离职处理中"

    response = client.get("/api/dashboard/summary", headers=headers)
    assert response.status_code == 200
    summary = response.json()
    assert len(summary["offboarding_alerts"]) == 1
    assert summary["offboarding_alerts"][0]["employee_name"] == "user_b"

    response = client.post(
        f"/api/employees/{employee['id']}/batch-reassign",
        headers=headers,
        json={"operator": "admin_b", "new_user": "user_c", "location": "Shenzhen", "note": "handover"},
    )
    assert response.status_code == 200
    reassigned = response.json()
    assert reassigned[0]["user"] == "user_c"
    assert reassigned[0]["status"] == in_use


def test_excel_import_creates_asset_and_history_log(client: TestClient) -> None:
    headers = login_headers(client)
    frame = pd.DataFrame(
        [
            {
                "资产编号": "IT-1001",
                "设备名称": "Dell U2724D",
                "使用人": "user_c",
                "状态": "使用中",
                "序列号": "SN-1001",
                "类别": "monitor",
                "使用-存放地点": "Shenzhen",
                "备注": "import smoke",
                "ip地址": "",
                "旧-使用人": "user_old",
                "旧-地点": "Beijing",
            }
        ]
    )

    stream = io.BytesIO()
    with pd.ExcelWriter(stream, engine="openpyxl") as writer:
        frame.to_excel(writer, index=False, sheet_name="assets")
    stream.seek(0)

    response = client.post(
        "/api/assets/import",
        headers=headers,
        files={
            "file": (
                "assets.xlsx",
                stream.getvalue(),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
        data={"operator": "importer"},
    )
    assert response.status_code == 200
    result = response.json()
    assert result["imported_assets"] == 1
    assert result["created_logs"] == 1

    response = client.get("/api/assets/IT-1001", headers=headers)
    assert response.status_code == 200
    asset = response.json()
    assert asset["user"] == "user_c"
    assert asset["status"] == "使用中"

    response = client.get("/api/assets/IT-1001/logs", headers=headers)
    assert response.status_code == 200
    logs = response.json()
    assert len(logs) >= 2
    assert any(log["action_type"] == "导入" and "历史使用人" in (log["note"] or "") for log in logs)


def test_login_returns_current_user(client: TestClient) -> None:
    response = client.post("/api/auth/login", json={"username": "admin", "password": "admin"})
    assert response.status_code == 200
    payload = response.json()
    assert payload["token_type"] == "bearer"
    assert payload["user"]["username"] == "admin"

    response = client.get("/api/auth/me", headers={"Authorization": f"Bearer {payload['access_token']}"})
    assert response.status_code == 200
    assert response.json()["display_name"] == "系统管理员"


def test_change_password_rotates_token_version(client: TestClient) -> None:
    response = client.post("/api/auth/login", json={"username": "admin", "password": "admin"})
    assert response.status_code == 200
    old_token = response.json()["access_token"]

    response = client.post(
        "/api/auth/change-password",
        headers={"Authorization": f"Bearer {old_token}"},
        json={"current_password": "admin", "new_password": "admin2026"},
    )
    assert response.status_code == 200
    new_token = response.json()["access_token"]
    assert new_token != old_token

    response = client.get("/api/auth/me", headers={"Authorization": f"Bearer {old_token}"})
    assert response.status_code == 401

    response = client.post("/api/auth/login", json={"username": "admin", "password": "admin"})
    assert response.status_code == 401

    response = client.post("/api/auth/login", json={"username": "admin", "password": "admin2026"})
    assert response.status_code == 200


def test_admin_user_management_flow(client: TestClient) -> None:
    headers = login_headers(client)

    response = client.get("/api/auth/admin-users", headers=headers)
    assert response.status_code == 200
    admin_users = response.json()
    assert len(admin_users) == 1
    assert admin_users[0]["username"] == "admin"

    response = client.post(
        "/api/auth/admin-users",
        headers=headers,
        json={
            "username": "ops_admin",
            "display_name": "运维管理员",
            "password": "ops2026",
            "is_active": True,
        },
    )
    assert response.status_code == 200
    created_user = response.json()
    assert created_user["username"] == "ops_admin"
    assert created_user["display_name"] == "运维管理员"

    response = client.patch(
        f"/api/auth/admin-users/{created_user['id']}",
        headers=headers,
        json={"display_name": "值班管理员", "is_active": False},
    )
    assert response.status_code == 200
    updated_user = response.json()
    assert updated_user["display_name"] == "值班管理员"
    assert updated_user["is_active"] is False

    response = client.post("/api/auth/login", json={"username": "ops_admin", "password": "ops2026"})
    assert response.status_code == 401

    response = client.patch(
        "/api/auth/admin-users/1",
        headers=headers,
        json={"is_active": False},
    )
    assert response.status_code == 400


def test_separate_stock_and_asset_import_export(client: TestClient) -> None:
    headers = login_headers(client)

    stock_frame = pd.DataFrame(
        [
            {
                "采购单编号": "CG-2026-001",
                "固定资产编号": "GD-9001",
                "资产编号（财务）": "CW-9001",
                "资产类型": "笔记本",
                "品牌": "Lenovo",
                "资产管理责任部门": "IT",
                "资产状态": "在库",
                "资产相关说明文档": "ThinkPad X1 Carbon",
                "资产供应商": "京东",
                "单价": 9999,
                "设备位置": "上海办公室",
                "采购申请人": "张三",
                "入库时间": "2026-03-01",
                "资产名称": "ThinkPad X1 Carbon",
                "采购人员": "李四",
                "数量": 1,
                "总价": "¥9999.00",
                "备注": "采购导入测试",
                "设备序列号": "SN-STOCK-001",
                "资产领用人/负责人": "王五",
                "是否报销": 1,
                "父记录 2": "PARENT-001",
            }
        ]
    )
    stock_stream = io.BytesIO()
    with pd.ExcelWriter(stock_stream, engine="openpyxl") as writer:
        stock_frame.to_excel(writer, index=False, sheet_name="Sheet1")
    stock_stream.seek(0)

    response = client.post(
        "/api/stock/import",
        headers=headers,
        files={
            "file": (
                "采购资产清单.xlsx",
                stock_stream.getvalue(),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
        data={"operator": "importer"},
    )
    assert response.status_code == 200
    stock_result = response.json()
    assert stock_result["imported_stock_records"] == 1

    response = client.get("/api/stock", headers=headers)
    assert response.status_code == 200
    stock_record = response.json()[0]
    assert stock_record["stock_code"] == "CG-2026-001"
    assert stock_record["brand"] == "Lenovo"
    assert stock_record["reimbursed"] is True

    response = client.get("/api/stock/export", headers=headers)
    assert response.status_code == 200
    exported_stock = pd.read_excel(io.BytesIO(response.content))
    assert exported_stock.iloc[0]["采购单编号"] == "CG-2026-001"
    assert exported_stock.iloc[0]["品牌"] == "Lenovo"

    asset_frame = pd.DataFrame(
        [
            {
                "固定资产": "GD-9001",
                "设备编号": "NB-001",
                "使用人": "王五",
                "领用日期": "2026-03-02",
                "使用-存放地点": "上海办公室",
                "备注": "固定资产导入测试",
                "ip地址": "10.0.0.8",
                "配置信息": "i7/32G/1T",
                "状态": "使用中",
                "采购单编号": "CG-2026-001",
                "品牌型号": "ThinkPad X1 Carbon Gen 12",
                "序列号/sn码": "SN-ASSET-001",
                "图片": "https://example.com/a.png",
                "类别": "笔记本",
                "系统版本": "Windows 11",
                "手机账户": "",
                "手机型号号码": "",
                "旧-使用人/地点": "历史领用记录",
                "父记录": "PARENT-001",
            }
        ]
    )
    asset_stream = io.BytesIO()
    with pd.ExcelWriter(asset_stream, engine="openpyxl") as writer:
        asset_frame.to_excel(writer, index=False, sheet_name="Sheet1")
    asset_stream.seek(0)

    response = client.post(
        "/api/assets/import",
        headers=headers,
        files={
            "file": (
                "it固定资产清单.xlsx",
                asset_stream.getvalue(),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
        data={"operator": "importer"},
    )
    assert response.status_code == 200
    asset_result = response.json()
    assert asset_result["imported_assets"] == 1
    assert asset_result["created_logs"] == 1

    response = client.get("/api/assets/GD-9001", headers=headers)
    assert response.status_code == 200
    asset = response.json()
    assert asset["purchase_code"] == "CG-2026-001"
    assert asset["brand_model"] == "ThinkPad X1 Carbon Gen 12"
    assert asset["device_code"] == "NB-001"

    response = client.get("/api/assets/export", headers=headers)
    assert response.status_code == 200
    exported_assets = pd.read_excel(io.BytesIO(response.content))
    assert exported_assets.iloc[0]["固定资产"] == "GD-9001"
    assert exported_assets.iloc[0]["采购单编号"] == "CG-2026-001"


def test_stock_reimbursed_defaults_and_filters(client: TestClient) -> None:
    headers = login_headers(client)

    response = client.post(
        "/api/stock",
        headers=headers,
        json={
            "stock_code": "PO-UNPAID-001",
            "item_name": "扩展坞",
            "category": "办公配件",
            "quantity": 2,
            "unit_cost": 399,
        },
    )
    assert response.status_code == 200
    created_stock = response.json()
    assert created_stock["reimbursed"] is False

    response = client.get("/api/stock", headers=headers, params={"reimbursed": "false"})
    assert response.status_code == 200
    unpaid_items = response.json()
    assert any(item["stock_code"] == "PO-UNPAID-001" for item in unpaid_items)
    assert all(item["reimbursed"] is False for item in unpaid_items)

    response = client.patch(
        f"/api/stock/{created_stock['id']}",
        headers=headers,
        json={"reimbursed": True},
    )
    assert response.status_code == 200
    assert response.json()["reimbursed"] is True

    response = client.get("/api/stock", headers=headers, params={"reimbursed": "false"})
    assert response.status_code == 200
    assert all(item["stock_code"] != "PO-UNPAID-001" for item in response.json())

    response = client.get("/api/stock", headers=headers, params={"reimbursed": "true"})
    assert response.status_code == 200
    paid_items = response.json()
    assert any(item["stock_code"] == "PO-UNPAID-001" for item in paid_items)
    assert all(item["reimbursed"] is True for item in paid_items)

    response = client.patch(
        f"/api/stock/{created_stock['id']}",
        headers=headers,
        json={"reimbursed": False},
    )
    assert response.status_code == 200
    assert response.json()["reimbursed"] is False


def test_stock_record_update_can_edit_business_fields(client: TestClient) -> None:
    headers = login_headers(client)

    response = client.post(
        "/api/stock",
        headers=headers,
        json={
            "stock_code": "PO-EDIT-001",
            "item_name": "旧显示器",
            "category": "显示器",
            "quantity": 5,
            "unit_cost": 800,
            "supplier": "旧供应商",
        },
    )
    assert response.status_code == 200
    stock = response.json()

    response = client.patch(
        f"/api/stock/{stock['id']}",
        headers=headers,
        json={
            "stock_code": "PO-EDIT-002",
            "item_name": "新显示器",
            "category": "办公设备",
            "quantity": 6,
            "available_quantity": 6,
            "unit_cost": 900,
            "total_cost": 5400,
            "supplier": "新供应商",
            "brand": "Dell",
            "asset_type": "显示器",
            "description_doc": "27-inch 4K",
            "requester": "张三",
            "purchaser": "李四",
            "remarks": "已更新",
            "reimbursed": True,
            "metadata": {"color": "black"},
        },
    )
    assert response.status_code == 200
    updated = response.json()
    assert updated["stock_code"] == "PO-EDIT-002"
    assert updated["item_name"] == "新显示器"
    assert updated["quantity"] == 6
    assert updated["available_quantity"] == 6
    assert updated["total_cost"] == 5400
    assert updated["supplier"] == "新供应商"
    assert updated["brand"] == "Dell"
    assert updated["description_doc"] == "27-inch 4K"
    assert updated["reimbursed"] is True
    assert updated["metadata"]["color"] == "black"

    response = client.get(f"/api/stock/{stock['id']}/audit-logs", headers=headers)
    assert response.status_code == 200
    logs = response.json()
    assert len(logs) == 1
    assert logs[0]["entity_type"] == "stock_record"
    assert logs[0]["action"] == "update"
    assert logs[0]["operator"] == "系统管理员"
    assert logs[0]["changes"]["stock_code"]["new"] == "PO-EDIT-002"


def test_stock_record_update_with_current_values_succeeds(client: TestClient) -> None:
    headers = login_headers(client)

    response = client.post(
        "/api/stock",
        headers=headers,
        json={
            "stock_code": "PO-UNCHANGED-001",
            "item_name": "原值编辑测试",
            "category": "办公设备",
            "quantity": 1,
            "unit_cost": 1200,
            "supplier": "供应商A",
            "remarks": "原备注",
        },
    )
    assert response.status_code == 200
    stock = response.json()

    response = client.patch(
        f"/api/stock/{stock['id']}",
        headers=headers,
        json={
            "stock_code": stock["stock_code"],
            "item_name": stock["item_name"],
            "category": stock["category"],
            "quantity": stock["quantity"],
            "available_quantity": stock["available_quantity"],
            "unit_cost": stock["unit_cost"],
            "total_cost": stock["total_cost"],
            "supplier": stock["supplier"],
            "remarks": stock["remarks"],
            "metadata": stock["metadata"],
            "reimbursed": stock["reimbursed"],
        },
    )
    assert response.status_code == 200
    assert response.json()["stock_code"] == "PO-UNCHANGED-001"

    response = client.get(f"/api/stock/{stock['id']}/audit-logs", headers=headers)
    assert response.status_code == 200
    logs = response.json()
    assert len(logs) == 1
    assert logs[0]["entity_type"] == "stock_record"
    assert logs[0]["action"] == "update"
    assert "total_cost" in logs[0]["changes"]
    assert logs[0]["changes"]["total_cost"]["new"] == 1200.0


def test_asset_update_can_change_linked_stock_and_sync_purchase_code(client: TestClient) -> None:
    headers = login_headers(client)

    stock_a = client.post(
        "/api/stock",
        headers=headers,
        json={
            "stock_code": "PO-LINK-001",
            "item_name": "Laptop A",
            "category": "laptop",
            "quantity": 1,
            "unit_cost": 5000,
        },
    ).json()
    stock_b = client.post(
        "/api/stock",
        headers=headers,
        json={
            "stock_code": "PO-LINK-002",
            "item_name": "Laptop B",
            "category": "laptop",
            "quantity": 2,
            "unit_cost": 6000,
        },
    ).json()

    response = client.post(
        "/api/assets",
        headers=headers,
        json={
            "asset_id": "ASSET-LINK-001",
            "name": "Laptop",
            "category": "laptop",
            "purchase_code": stock_a["stock_code"],
            "stock_record_id": stock_a["id"],
            "purchase_price": 5000,
        },
    )
    assert response.status_code == 200

    response = client.patch(
        "/api/assets/ASSET-LINK-001",
        headers=headers,
        json={
            "name": "Laptop Updated",
            "brand_model": "ThinkPad X1",
            "stock_record_id": stock_b["id"],
            "purchase_code": "WILL-BE-IGNORED",
            "purchase_price": 0,
        },
    )
    assert response.status_code == 200
    updated = response.json()
    assert updated["name"] == "Laptop Updated"
    assert updated["brand_model"] == "ThinkPad X1"
    assert updated["stock_record_id"] == stock_b["id"]
    assert updated["purchase_code"] == "PO-LINK-002"

    stock_records = client.get("/api/stock", headers=headers).json()
    refreshed_a = next(item for item in stock_records if item["id"] == stock_a["id"])
    refreshed_b = next(item for item in stock_records if item["id"] == stock_b["id"])
    assert refreshed_a["available_quantity"] == 1
    assert refreshed_b["available_quantity"] == 1

    response = client.get("/api/assets/ASSET-LINK-001/audit-logs", headers=headers)
    assert response.status_code == 200
    logs = response.json()
    assert len(logs) == 1
    assert logs[0]["entity_type"] == "asset"
    assert logs[0]["action"] == "update"
    assert logs[0]["changes"]["stock_record_id"]["new"] == stock_b["id"]


def test_viewer_can_view_but_cannot_modify(client: TestClient) -> None:
    admin_headers = login_headers(client)

    response = client.post(
        "/api/auth/admin-users",
        headers=admin_headers,
        json={
            "username": "viewer01",
            "display_name": "普通查看用户",
            "password": "viewer01",
            "role": "viewer",
            "is_active": True,
        },
    )
    assert response.status_code == 200
    assert response.json()["role"] == "viewer"

    viewer_headers = login_headers(client, username="viewer01", password="viewer01")

    response = client.get("/api/auth/me", headers=viewer_headers)
    assert response.status_code == 200
    assert response.json()["role"] == "viewer"

    response = client.get("/api/dashboard/summary", headers=viewer_headers)
    assert response.status_code == 200

    response = client.get("/api/stock", headers=viewer_headers)
    assert response.status_code == 200

    response = client.get("/api/assets", headers=viewer_headers)
    assert response.status_code == 200

    response = client.post(
        "/api/stock",
        headers=viewer_headers,
        json={
            "stock_code": "PO-VIEW-001",
            "item_name": "只读测试",
            "category": "测试",
            "quantity": 1,
            "unit_cost": 1,
        },
    )
    assert response.status_code == 403

    response = client.post(
        "/api/assets",
        headers=viewer_headers,
        json={
            "asset_id": "VIEW-0001",
            "name": "只读资产",
            "category": "测试",
        },
    )
    assert response.status_code == 403

    response = client.post("/api/employees", headers=viewer_headers, json={"name": "只读用户"})
    assert response.status_code == 403

    response = client.get("/api/auth/admin-users", headers=viewer_headers)
    assert response.status_code == 403


def test_admin_can_manage_roles_and_user_can_change_own_password(client: TestClient) -> None:
    admin_headers = login_headers(client)

    response = client.post(
        "/api/auth/admin-users",
        headers=admin_headers,
        json={
            "username": "viewer02",
            "display_name": "只读用户02",
            "password": "viewer02",
            "role": "viewer",
            "is_active": True,
        },
    )
    assert response.status_code == 200
    user_id = response.json()["id"]

    response = client.patch(
        f"/api/auth/admin-users/{user_id}",
        headers=admin_headers,
        json={"role": "admin"},
    )
    assert response.status_code == 200
    assert response.json()["role"] == "admin"

    promoted_headers = login_headers(client, username="viewer02", password="viewer02")
    response = client.post(
        "/api/auth/change-password",
        headers=promoted_headers,
        json={"current_password": "viewer02", "new_password": "viewer02-new"},
    )
    assert response.status_code == 200
    assert response.json()["user"]["role"] == "admin"


def test_sample_workbooks_only_import_relevant_sheets(client: TestClient) -> None:
    headers = login_headers(client)

    stock_file = Path(__file__).with_name("采购记录列表.xlsx")
    asset_file = Path(__file__).with_name("固定资产列表.xlsx")

    response = client.post(
        "/api/stock/import",
        headers=headers,
        files={
            "file": (
                stock_file.name,
                stock_file.read_bytes(),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
        data={"operator": "importer"},
    )
    assert response.status_code == 200
    stock_result = response.json()
    assert stock_result["imported_stock_records"] > 0
    assert stock_result["warnings"] == []

    response = client.post(
        "/api/assets/import",
        headers=headers,
        files={
            "file": (
                asset_file.name,
                asset_file.read_bytes(),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
        data={"operator": "importer"},
    )
    assert response.status_code == 200
    asset_result = response.json()
    assert asset_result["imported_assets"] > 0
    assert all(not warning.startswith("采购资产清单:") for warning in asset_result["warnings"])

    imported_assets = client.get("/api/assets", headers=headers).json()
    imported_asset_ids = {item["asset_id"] for item in imported_assets}
    assert "GB0001" not in imported_asset_ids
    assert "100m6类千兆线" not in imported_asset_ids


def test_default_admin_password_is_synced_before_first_login(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    db_path = tmp_path / "sync-default-admin.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path.as_posix()}")
    monkeypatch.setenv("IT_ASSET_ADMIN_USERNAME", "admin")
    monkeypatch.setenv("IT_ASSET_ADMIN_PASSWORD", "admin")

    for module_name in [name for name in list(sys.modules) if name == "backend" or name.startswith("backend.")]:
        sys.modules.pop(module_name, None)

    from backend.app.auth import ensure_default_admin, hash_password, verify_password
    from backend.app.database import Base, SessionLocal, engine
    from backend.app.models import AdminUser

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    db.add(
        AdminUser(
            username="admin",
            display_name="系统管理员",
            role="admin",
            password_hash=hash_password("CHANGE_ME"),
            token_version=1,
            is_active=True,
        )
    )
    db.commit()
    db.close()

    ensure_default_admin()

    db = SessionLocal()
    user = db.query(AdminUser).filter_by(username="admin").first()
    assert user is not None
    assert verify_password("admin", user.password_hash)
    db.close()
