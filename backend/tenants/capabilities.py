"""Authoritative single source of truth for Tenant Capabilities
(reconciled per Contract Problem 7)."""

from enum import StrEnum


class TenantCapability(StrEnum):
    # Core Hospitality
    LODGING = "lodging"
    DINING = "dining"
    EXPERIENCES = "experiences"

    # Guest Services & Engagement
    LOYALTY = "loyalty"
    CRM = "crm"
    AI_CONCIERGE = "aiConcierge"
    FAVORITES = "favorites"

    # Restaurant & Operational Extensions
    TABLE_RESERVATIONS = "tableReservations"
    QR_TABLE_ORDERING = "qrTableOrdering"
    POS_QUICK_BILLING = "posQuickBilling"
    HAPPY_HOUR_OFFERS = "happyHourOffers"
    SPLIT_BILL = "splitBill"
    PRINTER_ROUTING = "printerRouting"

    @classmethod
    def values(cls) -> list[str]:
        return [cap.value for cap in cls]
