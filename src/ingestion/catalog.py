"""Gift catalog shared by collectors."""

from __future__ import annotations

GIFT_CATALOG: list[dict[str, str]] = [
    {"slug": "smart-home-speaker", "label": "Smart Home Speaker", "cohort": "25-34"},
    {"slug": "board-games", "label": "Board Games", "cohort": "families"},
    {"slug": "craft-gin-set", "label": "Craft Gin Gift Set", "cohort": "35-44"},
    {"slug": "experience-voucher", "label": "Local Experience Voucher", "cohort": "all_ages"},
    {"slug": "kids-stem-kit", "label": "Kids STEM Kit", "cohort": "families"},
    {"slug": "thermal-mug", "label": "Insulated Thermal Mug", "cohort": "45-54"},
]

GIFT_WIKI_ARTICLE: dict[str, str] = {
    "smart-home-speaker": "Smart_speaker",
    "board-games": "Board_game",
    "craft-gin-set": "Gin",
    "experience-voucher": "Gift_card",
    "kids-stem-kit": "STEM",
    "thermal-mug": "Vacuum_flask",
}

GIFT_WIKI_LABEL: dict[str, str] = {
    "smart-home-speaker": "Smart speaker",
    "board-games": "Board game",
    "craft-gin-set": "Gin",
    "experience-voucher": "Gift card",
    "kids-stem-kit": "STEM",
    "thermal-mug": "Vacuum flask",
}