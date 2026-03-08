from enum import Enum


class AssetStatus(str, Enum):
    IN_STOCK = "在库"
    IN_USE = "使用中"
    REPAIR = "维修"
    SCRAPPED = "报废"


class LogActionType(str, Enum):
    CREATE = "创建"
    IMPORT = "导入"
    CHECKOUT = "领用"
    RETURN = "归还"
    CHANGE = "变更"
    TRANSFER = "转交"
    REPAIR = "维修"
    SCRAP = "报废"


class EmployeeStatus(str, Enum):
    ACTIVE = "在职"
    OFFBOARDING = "离职处理中"
    OFFBOARDED = "已离职"
