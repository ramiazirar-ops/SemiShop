"""Tests unitaires de la passerelle : profil de developpement, sans secret fourni."""

import os

os.environ["SEMISHOP_PROFILE"] = "dev"
os.environ.pop("JWT_SECRET", None)
