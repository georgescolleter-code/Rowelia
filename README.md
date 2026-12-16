# CHEVAL CONNECT - MVP local

Projet web fonctionnel avec comptes utilisateurs, authentification, base SQLite, gestion des chevaux, soins, rappels affichés dans le tableau de bord et dépenses. Données isolées par compte.

## Windows
1. Installer Python 3.11 ou plus récent.
2. Ouvrir PowerShell dans ce dossier.
3. Exécuter : `py -m pip install -r requirements.txt`
4. Exécuter : `py -m uvicorn app:app --reload`
5. Ouvrir http://127.0.0.1:8000

## Limites importantes
Version de développement locale, non commercialisable telle quelle. Manquent : upload et stockage sécurisé des documents, photos, modification des fiches, notifications email/push, essai 7 jours, Stripe et portail de résiliation, abonnements annuels, rôles professionnels et administration, récupération des mots de passe, sécurité renforcée (CSRF, limitation des connexions, HTTPS), sauvegardes automatisées, RGPD et tests de charge. Ne pas exposer sur Internet ni utiliser pour des données sensibles sans ces travaux.
