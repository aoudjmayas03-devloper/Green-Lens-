# Registre des décisions — GreenLens DZ

Référence : GreenLens_DZ_Master_Technical_Guide_AR.docx (v1.0).

## Validées explicitement par le propriétaire
- Outils gratuits uniquement ; projet réel présenté au salon national (16–17 déc. 2026).
- Backend : Python + FastAPI.
- Pas d'hébergement pour l'instant ; dépôt GitHub personnel.
- Début du codage selon le guide (ordre explicite).

## Validées (réponse du propriétaire)
- App utilisateur : PWA React ; Admin : React séparé. Base : PostgreSQL 16 via Docker.
- Hachage : Argon2id. E-mail OTP : réel via SMTP Brevo (validé), pas de mode local.
- Règle OTP confirmée : réinscription immédiate possible ; le nouveau code remplace l'ancien ; 5 min pour saisir.

## Retenues pour démarrer (à confirmer)

- Carte/exploration : INCLUSE dans la première version (décision du propriétaire) ; nécessite DistributionRecords (Phase 3) ; bibliothèque/fond de carte à choisir.

## Toujours non décidées (ne pas implémenter avant accord)
- Fournisseur AI, service e-mail OTP, OAuth Google, stockage d'images,
  politique de rétention, identité visuelle finale.

## Phase 3 (base botanique)
- Google Login : reporté (décision du propriétaire).
- Publication d'une fiche : statut in_review + famille + origine connue + noms ar/fr/en + source
  vérifiée avec licence ; toute modification retire la fiche de la publication.
- Noms amazighs : région + source obligatoires. Rôles : editor, reviewer, admin, superadmin.
- Images : métadonnées/licence seulement ; stockage des fichiers NON décidé.
- Les 5 fiches de démo (cli seed-demo) restent en brouillon, sans source.

## Phase 4 (moteur AI) — décisions prises en délégation par le propriétaire
- Fournisseur : Pl@ntNet API (plan gratuit : 500 identifications/jour, usage commercial permis,
  5 images/requête, images non conservées par le fournisseur — vérifié sur leur site le 30/11/2026).
- À faire AVANT le salon : créer la clé gratuite, vérifier la couverture de la flore algérienne
  (projet régional éventuel via PLANTNET_PROJECT), afficher la mention de crédit exigée par leurs
  conditions d'utilisation (page crédits). Ne pas utiliser leur nom commercial/logo.
- Seuils de confiance (configurables) : élevé ≥ 0.70, moyen ≥ 0.40, sinon « incertain ».
- Images conservées sur disque local seulement si l'utilisateur connecté le choisit (keep) ;
  consentement d'entraînement séparé (allow_training), jamais utilisé pour l'instant.
- Politique de rétention des signalements/images : à définir.

## Phase 5 (application utilisateur) — décisions par délégation
- PWA React + Vite, routage par hash (publiable sur hébergement statique), service worker minimal
  (jamais de cache API). Jeton de session dans localStorage (compromis PWA ; XSS à surveiller).
- Carte : Leaflet + fond OpenStreetMap (gratuit, attribution affichée). Pour un usage intensif,
  prévoir un fournisseur de tuiles dédié (la politique des serveurs OSM limite l'usage lourd).
- Ajouts hors guide : favoris (API + écran), points de carte globaux, 2FA dans le profil.
- Palette/typographie : provisoires, en attente de l'identité visuelle finale (logo, couleurs).

## Phase 6 (administration) — par délégation
- Admin = application React séparée (admin/), appelle uniquement l'API ; RBAC côté serveur
  (editor, reviewer, admin, superadmin) ; 2FA obligatoire : écran d'activation forcé, routes admin refusées sans 2FA.
- Identité visuelle (ordre du propriétaire) : logo « œil + feuille », palette vert foncé + vert clair.
- Ajouts hors guide : suppression des éléments d'une fiche, gestion des comptes (suspension = sessions révoquées),
  changement de rôle réservé au superadmin, analytics de base.

## Phase 7 (exploitation)
- Docker (api + PostgreSQL), sauvegarde/restauration testable, purge des données techniques,
  CI GitHub (pytest + build des deux interfaces), publication de l'app sur GitHub Pages.
- Hébergement public du backend : NON décidé (nécessaire pour les visiteurs du salon).

## Connexion Google (demandée par le propriétaire)
- Jeton d'identité Google vérifié côté serveur (signature, émetteur, audience, expiration) ; email_verified requis.
- Google prouve la propriété de l'adresse : pas de code OTP supplémentaire pour ce parcours.
  Saisie manuelle d'un e-mail (y compris Gmail) : code OTP envoyé à cette adresse (inchangé).
- Même e-mail qu'un compte existant : liaison automatique ; le 2FA du compte reste exigé ; compte suspendu refusé.
