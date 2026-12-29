"""Compteurs Prometheus propres au service commandes."""

from prometheus_client import Counter

COMMANDES_CREEES = Counter(
    "semishop_commandes_creees",
    "Commandes validees depuis un panier",
    ["statut"],
)
