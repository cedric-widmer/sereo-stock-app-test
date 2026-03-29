from dataclasses import dataclass
from typing import Optional


@dataclass
class ProductSetting:
    code_produit: str
    stock_initial: float = 0.0
    stock_minimum: float = 0.0
    emplacement: Optional[str] = None
    fournisseur: Optional[str] = None
    delai_appro_jours: int = 0
    quantite_mini_commande: float = 0.0
    commentaire: Optional[str] = None
