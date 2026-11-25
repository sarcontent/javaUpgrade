import logging
from datetime import datetime
from typing import List
from models.schemas import ChangeRecord, RiskLevel

logger = logging.getLogger(__name__)


class ChangeTracker:
    """
    Step 6: Tracks every modification made during migration.
    Stores file, before, after, reason, risk level, and timestamp.
    """

    def __init__(self):
        self._records: List[ChangeRecord] = []

    def record(
        self,
        file_name: str,
        change_type: str,
        before_value: str,
        after_value: str,
        reason: str,
        risk_level: RiskLevel = RiskLevel.LOW,
        impact: str = "",
        line_number: int = 0,
        method_name: str = "",
        file_path: str = "",
    ):
        norm_path = (file_path or file_name or "").replace("\\", "/")
        record = ChangeRecord(
            file_name=norm_path,
            file_path=norm_path,
            change_type=change_type,
            before_value=before_value,
            after_value=after_value,
            reason=reason,
            risk_level=risk_level,
            timestamp=datetime.utcnow(),
            impact=impact,
            line_number=line_number,
            method_name=method_name,
        )
        self._records.append(record)
        logger.info(f"[ChangeTracker] {change_type} in {norm_path} [{risk_level.value}]")

    def get_all(self) -> List[ChangeRecord]:
        priority_files = [
            "DiscountService.java",
            "CustomerRequest.java",
            "PaymentProcessingService.java",
            "TaxService.java",
            "OrderExpiryService.java",
            "CustomerBatchService.java",
            "PaymentGatewayService.java",
            "InventoryService.java",
            "InvoiceService.java",
            "OrderRepository.java",
            "UserService.java",
            "PaymentService.java",
            "OrderService.java",
            "CustomerService.java",
        ]
        def sort_key(r: ChangeRecord):
            target = (r.file_path or r.file_name or "").replace("\\", "/")
            base = target.split("/")[-1] if "/" in target else target
            for idx, p in enumerate(priority_files):
                if base == p:
                    return (0, idx)
            return (1, target)

        return sorted(self._records, key=sort_key)

    def get_by_file(self, file_name: str) -> List[ChangeRecord]:
        norm = file_name.replace("\\", "/")
        return [r for r in self._records if r.file_name == norm or r.file_path == norm or r.file_name.endswith("/" + norm)]

    def count(self) -> int:
        return len(self._records)

    def files_modified(self) -> int:
        return len({(r.file_path or r.file_name or "").replace("\\", "/") for r in self._records})
